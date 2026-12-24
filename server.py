import connectors,advisor
from fastapi import BackgroundTasks
import probes,triage,catalog
import json,sqlite3,secrets,time,platform,re
from contextlib import closing
from pathlib import Path
from fastapi import FastAPI,HTTPException,Depends,Header
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field,ConfigDict
from typing import Literal
import lab,policy,reasoning
app=FastAPI(title='Desk Lab',version='0.6')
def db():
    c=sqlite3.connect(lab.root/'desk.db')
    c.executescript('CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,body TEXT); CREATE TABLE IF NOT EXISTS trail(seq INTEGER PRIMARY KEY,sid INTEGER,ts REAL,role TEXT,action TEXT,state TEXT);')
    return c
def check(ok,code=409):
    if not ok:raise HTTPException(code,'身份、状态、范围或参数不匹配')
def auth(authorization:str=Header('')):
    for k,v in lab.keys().items():
        if secrets.compare_digest(authorization.encode(),('Bearer '+v).encode()):return k
    raise HTTPException(401,'密钥无效')
def get(c,i):
    row=c.execute('select body from sessions where id=?',(i,)).fetchone()
    check(row,404)
    return json.loads(row[0])
def save(c,s,r,a):
    s['rev']+=1
    s['updated_at']=time.time()
    s.setdefault('created_at',s['updated_at'])
    c.execute('insert or replace into sessions values(?,?)',(s['id'],json.dumps(s)))
    c.execute('insert into trail(sid,ts,role,action,state) values(?,?,?,?,?)',(s['id'],time.time(),r,a,s['state']))
    c.commit()
def public(s):
    return {k:v for k,v in s.items() if k!='ticket'}
@app.get('/')
def index():return FileResponse(Path(__file__).with_name('index.html'))
@app.get('/console.css', include_in_schema=False)
def stylesheet():
    return FileResponse(Path(__file__).with_name('console.css'), media_type='text/css')


@app.get('/console.js', include_in_schema=False)
def javascript():
    return FileResponse(Path(__file__).with_name('console.js'), media_type='text/javascript')


@app.get('/me')
def identity(r=Depends(auth)):
    check(r in ['user','tech','endpoint','backend','review','execute'],403)
    return {'role':r}


@app.get('/sessions')
def listing(r=Depends(auth)):
    check(r in ['user','tech','endpoint','backend','review','execute'],403)
    with closing(db()) as c:return [public(json.loads(b)) for b, in c.execute('select body from sessions order by id desc')]
@app.get('/audit')
def audit(r=Depends(auth)):
    check(r in ['tech','review'],403)
    with closing(db()) as c:return c.execute('select * from trail order by seq desc limit 300').fetchall()
class Strict(BaseModel):model_config=ConfigDict(extra='forbid')
class Report(triage.Context):
    description:str=Field(min_length=2,max_length=600)
    product:str=Field(default='',max_length=50)
    version:str=Field(default='',max_length=25)
    os:str=Field(default='',max_length=25)
    code:str=Field(default='',max_length=30)
    feature:str=Field(default='',max_length=50)
seed=dict(product='DeskLab',version='1',os=platform.system(),code='VIEW01',feature='旧视图',risk='低',valid=1893456000,verified=True,source='实验 SOP v1',answer='刷新工作台页面，清空筛选框，再确认是否看到最新会话。')
def search(c,d):
    candidates=[seed]+[a for a in catalog.read(c)['articles'] if a['status']=='published']
    for b, in c.execute('select body from sessions'):
        item=json.loads(b)
        if item.get('published'):candidates.append(item['case'])
    hits=[]
    for x in candidates:
        if not x['verified'] or x['valid']<=time.time():continue
        score=sum(w for k,w in zip(['product','version','os','code','feature'],[2,1,1,4,3]) if d[k] and d[k]==x[k])
        if x['feature'] and x['feature'] in d['description']:score+=2
        if x.get('signature') and x['signature'] in d['description']:score+=4
        if score>=2:hits.append((score,x))
    return [x for _,x in sorted(hits,key=lambda it:-it[0])][:5]
@app.post('/sessions')
def create(d:Report,r=Depends(auth)):
    check(r in ('tech','user'),403)
    check(r=='tech' or not (d.engineer_hint or d.confirmed),403)
    with lab.lock,closing(db()) as c:
        data={k:triage.redact(v) for k,v in d.model_dump(exclude=set(triage.Context.model_fields)).items()}
        hits=search(c,data)
        exact=[x for x in hits if x['risk']=='低' and all(data[k] and data[k]==x[k] for k in data if k!='description')]
        s=dict(**data,id=c.execute('select coalesce(max(id),0)+1 from sessions').fetchone()[0],rev=0,hits=hits,evidence=[],attempts=[],notes=[],state='consent',hypotheses=['终端配置偏差','后台配置偏差','应用或策略问题'])
        s['context']=triage.context(d,r)
        s['signals']=triage.signals(s)
        if len(exact)==1 and len(hits)==1 and ((exact[0]==seed and data['description'] in ('旧视图','工作台旧视图')) or (exact[0].get('category')=='维修 SOP' and data['description']==exact[0]['feature'])):s.update(state='confirm',answer=exact[0]['answer'])
        else:
            if s['signals']['service']=='OA' or (r=='tech' and s['product']!='DeskLab' and not probes.enabled(s['product'])):
                triage.start(s)
            s['advice']=initial(c,s)
        save(c,s,r,'report')
    return dispatch(s,r)
@app.post('/sessions/{i}/context')
def revise_context(i:int,d:triage.Amend,r=Depends(auth)):
    check(r=='tech',403)
    with lab.lock,closing(db()) as c:
        s=get(c,i)
        check(s.get('route') and s['rev']==d.rev and s['state'] in ('investigate','human','paused'))
        s.setdefault('history',[]).append(dict(context=s['context'],refs=s['refs'],route=s['route'],at=time.time()))
        s['context']=triage.context(d,r)
        triage.start(s)
        s['advice']=initial(c,s)
        save(c,s,r,'revise_context')
    return dispatch(s,r)


@app.post('/sessions/{i}/observations')
def observations(i:int,d:triage.Import,r=Depends(auth)):
    check(r=='tech',403)
    with lab.lock,closing(db()) as c:
        s=get(c,i)
        check(s['rev']==d.rev and s['state']=='investigate')
        check(s.get('route')==('endpoint_import' if d.endpoint else 'backend'))
        catalog.require(c,'endpoint' if d.endpoint else 'gateway')
        triage.assess(s,d)
        s['advice']=initial(c,s)
        save(c,s,r,'endpoint_records' if d.endpoint else 'backend_records')
    return analyze(s,r,'evidence')


class Config(Strict):
    channel:Literal['blue','gray']
    rev:int=Field(ge=1)
class Row(Strict):
    phase:Literal['before','during','after']
    ms:int=Field(ge=0,le=65000)
    client:Config
    code:Literal['OK','ROUTE409','POLICY_DENY']
    negative:int
class Batch(Strict):
    ticket:str
    os:str=Field(max_length=25)
    rows:list[Row]=Field(min_length=3,max_length=80)
    confirmed:bool
@app.get('/agent/{i}')
def lease(i:int,r=Depends(auth)):
    check(r=='agent',403)
    with closing(db()) as c:
        s=get(c,i)
        if s['state']=='collect':catalog.require(c,catalog.tool(s))
        return {'ticket':s['ticket'],'restricted':s['code']=='POLICY_DENY'} if s['state']=='collect' and s['deadline']>time.time() else {'state':s['state']}
def investigate(s,rows,osname):
    status,cfg=lab.call('/settings','read')
    check(status==200)
    ev=dict(id=len(s['evidence'])+1,at=time.time(),os=osname,rows=rows,backend=cfg,source='DeskLab localhost')
    s['evidence'].append(ev)
    s.update(state='human',finding='证据不足，人工核实',ref=ev['id'])
    last=rows[-1]
    if any(x['negative']!=403 or x['client']!=last['client'] or x['code']!=last['code'] for x in rows):
        s['finding']='安全负例异常或复现结果不稳定，停止修改'
    elif last['code']=='POLICY_DENY':s['finding']='疑似正常策略拒绝，请管理员复核'
    elif last['code']=='ROUTE409' and s['product']=='DeskLab' and s['version']=='1' and osname==platform.system():
        for scope,obj in [('endpoint',last['client']),('backend',cfg)]:
            if obj['channel']=='gray':
                s.update(state='approval',finding='试验应用通道偏离 blue 基线，可能有多个原因',plan=policy.plan_for(s,scope,obj))
                s['hash']=policy.digest(s['plan'])
                break
    else:s['finding']='测试请求正常，无法据此认定原问题已解决'

@app.post('/agent/{i}')
def upload(i:int,b:Batch,tasks:BackgroundTasks,r=Depends(auth)):
    check(r=='agent',403)
    with lab.lock,closing(db()) as c:
        s=get(c,i)
        check(s['state']=='collect' and s['ticket']==b.ticket and time.time()<s['deadline'])
        rows=b.model_dump()['rows']
        check([x['phase'] for x in rows]==['before']+['during']*(len(rows)-2)+['after'])
        check([x['ms'] for x in rows]==sorted(x['ms'] for x in rows))
        catalog.require(c,"lab")
        check(not probes.enabled(s["product"]))
        if b.confirmed:investigate(s,rows,b.os)
        else:s['state']='consent'
        if b.confirmed:
            s['advice']=initial(c,s)
            tasks.add_task(analyze,s,r,'evidence')
        save(c,s,r,'upload' if b.confirmed else 'declined')
        return {'state':s['state']}
class Decision(Strict):
    action:str
    rev:int
    digest:str=''
def execute(c,s,r):
    p=s['plan']
    check(policy.allowed(s,time.time()),403)
    s['grant']['spent']=True
    s['state']='reconcile'
    save(c,s,r,'consume')
    entry=dict(plan=p,grant=s['grant'],at=time.time())
    s['attempts'].append(entry)
    try:
        old=p['old']
        live=lab.probe()
        backend=lab.call('/settings','read')[1]
        ev=s['evidence'][-1]
        if live['negative']!=403 or backend!=ev['backend'] or live['client']!=ev['rows'][-1]['client']:
            entry['result']='环境漂移，未写入'
            s['state']='human'
            return
        if p['scope']=='backend':ok=lab.call('/settings','write',dict(old=old,new=p['new']))[0]==200
        else:ok=lab.change('client',old,p['new'])
        if not ok:
            entry['result']='版本冲突'
            s['state']='human'
            return
        after=lab.probe()
        server=lab.call('/settings','read')[1]
        entry.update(after=after,server=server)
        s['evidence'].append(dict(id=len(s['evidence'])+1,at=time.time(),source='复测',rows=[after],backend=server))
        actual=after['client'] if p['scope']=='endpoint' else server
        check(actual==dict(channel=p['new'],rev=old['rev']+1))
        passed=after['negative']==403 and after['code']=='OK' and not p['reverse']
        entry['result']='复测通过' if passed else '已回滚，重新调查' if p['reverse'] else '复测失败，重新调查'
        s['state']='confirm' if passed else 'human'
    except Exception:
        entry['result']='执行结果未知，需人工对账'
@app.post('/sessions/{i}')
def decision(i:int,d:Decision,r=Depends(auth)):
    with lab.lock,closing(db()) as c:
        s=get(c,i)
        a,t=d.action,s['state']
        check(s['rev']==d.rev)
        if s.get('route'):
            if a=='request_endpoint' and r=='tech' and s['route']=='ask_endpoint' and t=='investigate':
                s.update(route='await_consent',next_step='等待用户同意导入本次终端策略摘要。')
            elif a=='allow_summary' and r=='user' and s['route']=='await_consent' and t=='investigate':
                s.update(route='endpoint_import',next_step='已同意，请工程师导入该请求的终端策略摘要。')
            elif a=='cancel' and r in ('tech','user') and t=='investigate':
                s.update(state='paused',next_step='已暂停。请工程师复核调查信息后再继续。')
            else:
                check(False,403)
        elif a=='consent' and t=='consent' and r=='user':
            s.update(state='collect',ticket=secrets.token_hex(24),deadline=time.time()+catalog.require(c,catalog.tool(s)))
        elif a=='cancel' and t in ('collect','approval','approved','consent','confirm') and r=='user':s['state']='paused'
        elif a=='takeover' and r=='tech' and t in ('approval','collect','consent','approved','paused'):s['state']='human'
        elif a=='retry' and ((r=='tech' and t in ('human','paused')) or (r=='user' and t=='confirm')):
            s['state']='consent'
            s['notes'].append('重新调查')
            for k in ('grant','plan','hash','answer','finding','ref'):s.pop(k,None)
        elif a in ('approve','deny') and t=='approval' and r==s['plan']['scope']:
            check(d.digest==s['hash']==policy.digest(s['plan']) and time.time()<s['plan']['expires'])
            if a=='approve':
                s.update(state='approved',grant=dict(role=r,hash=d.digest,until=time.time()+180,spent=False))
            else:s['state']='human'
        elif a=='execute' and r=='execute' and t=='approved':
            check(d.digest==s['hash'])
            if probes.enabled(s["product"]):probes.apply(c,s,r,save,check)
            else:execute(c,s,r)
        elif a=='rollback' and t in ('human','confirm') and r=='tech' and s['attempts']:
            last=s['attempts'][-1]
            check('after' in last and not last['plan']['reverse'])
            scope=last['plan']['scope']
            p=probes.plan(s,True) if probes.enabled(s['product']) else policy.plan_for(s,scope,last['after']['client'] if scope=='endpoint' else last['server'],True)
            s.update(state='approval',plan=p,hash=policy.digest(p))
        elif a=='resolved' and t=='confirm' and r=='user':
            s['state']='review'
            s['case']=dict(product='DeskLab',version='1',os=platform.system(),code='ROUTE409' if s['attempts'] else seed['code'],
                feature='通道偏差' if s['attempts'] else seed['feature'],signature='ROUTE409' if s['attempts'] else seed['code'],
                risk='中' if s['attempts'] else '低',verified=True,source='会话 '+str(i),valid=time.time()+90*86400,
                answer='核对客户端及服务通道，按域审批后重新测试' if s['attempts'] else seed['answer'],
                details='原始描述、证据、失败步骤和验证结果见同一会话',refs=[x['id'] for x in s['evidence']])
            if probes.enabled(s['product']):
                s['case'].update(product=s['product'],version=s['version'],code=s['product']+'_error',feature=s['finding'],signature=probes.CASES[s['product']][2],answer='仅限隔离样本，核验摘要后恢复已知副本')
        elif a in ('publish','reject') and t=='review' and r=='review':
            s.update(state='closed',published=a=='publish' and bool(s['attempts']))
        else:check(False,403)
        save(c,s,r,a)
        return public(s)

class ProbeRow(Strict):
    phase:Literal['before','during','after']
    ts:float
    elapsed_ms:float
    rc:int
    stderr:str=Field(max_length=480)
    sha:str=Field(pattern='^[0-9a-f]{64}$')
    ok:bool
    negative:int
    collector:dict[str,str]
class ProbeBatch(Strict):
    ticket:str
    rows:list[ProbeRow]=Field(min_length=3,max_length=3)
@app.post('/probe/{i}')
def upload_probe(i:int,b:ProbeBatch,tasks:BackgroundTasks,r=Depends(auth)):
    check(r=='agent',403)
    with lab.lock,closing(db()) as c:
        s=get(c,i)
        check(probes.enabled(s['product']) and s['state']=='collect' and s['ticket']==b.ticket and time.time()<s['deadline'])
        check([x.phase for x in b.rows]==['before','during','after'])
        catalog.require(c,s['product'])
        probes.assess(s,b.model_dump()['rows'])
        s['advice']=initial(c,s)
        tasks.add_task(analyze,s,r,'evidence')
        save(c,s,r,'probe')
        return {'state':s['state']}


@app.get('/catalog')
def configuration(r=Depends(auth)):
    check(r in ('tech','review','endpoint','backend'),403)
    with closing(db()) as c:
        data=catalog.read(c)
        if r in ('tech','review','backend'):data['ai']=advisor.dashboard(c)
        if r in ('backend','tech','review'):data['links']=connectors.read(c)
        if r in ('endpoint','backend'):
            data['articles']=data['templates']=[]
        else:
            data['articles'].append(dict(**seed,id='seed',title='工作台显示旧视图',status='published',category='维修 SOP'))
        return data

@app.post('/catalog')
def configure(d:catalog.Change,r=Depends(auth)):
    with lab.lock,closing(db()) as c:
        return {'rev':catalog.update(c,d,r)['rev']}

@app.post('/connectors')
def configure_link(d:connectors.Change,r=Depends(auth)):
    check(r=='backend',403)
    with closing(db()) as c:return connectors.update(c,d)

def automatic(s,r,ai_rev):
    if r!='tech' or s.get('route')!='backend':return public(s)
    with closing(db()) as c:
        if advisor.read(c)['rev']!=ai_rev:return public(s)
        links=connectors.read(c)
        live=get(c,s['id'])
        if live['rev']!=s['rev'] or live.get('route')!='backend' or live['state']!='investigate':return public(live)
        if not all(t['enabled'] for t in links.values()) or not catalog.read(c)['tools']['gateway']['enabled']:
            return public(s)
        sources={}
        errors={}
        for k,t in links.items():
            try:src,msg=connectors.fetch(k,t,s['context'])
            except HTTPException:src,msg=None,'授权地址已改变'
            if not src:errors[k]=msg
            sources[k]=src
        with lab.lock:
            c.execute('BEGIN IMMEDIATE')
            live=get(c,s['id'])
            if (live['rev']!=s['rev'] or advisor.read(c)['rev']!=ai_rev or connectors.read(c)!=links
                or not catalog.read(c)['tools']['gateway']['enabled']):return public(live)
            try:
                batch=triage.Import(rev=s['rev'],**sources)
            except ValueError:
                s['next_step']='管理端查询未完成，请核对连接或手工导入。'+str(errors or '响应类型不符')
                save(c,s,r,'connector_failed')
            else:
                triage.assess(s,batch)
                for e in s['evidence'][s['phase_start']:]:
                    e.update(origin='connector',connector_rev=links[e['source']]['rev'])
                s['advice']={'mode':'规则模式'}
                save(c,s,r,'connector_query')
            return public(s)

@app.post('/ai')
def ai_settings(d:advisor.Change,r=Depends(auth)):
    check(r=='backend',403)
    with closing(db()) as c:return advisor.update(c,d)

def initial(c,s):
    if not advisor.read(c)['rev']:return reasoning.advisory(s)
    return {'mode':'规则模式'}

def analyze(s,r,phase,query=False,expected=None):
    with closing(db()) as c:
        a=advisor.read(c)
        if not a['rev'] or (expected is not None and expected!=a['rev']):return public(s)
        result=advisor.plan(c,a,s,phase,query)
        if not result:return public(s)
        with lab.lock:
            c.execute('BEGIN IMMEDIATE')
            live=get(c,s['id'])
            if live['rev']!=s['rev'] or advisor.read(c)['rev']!=a['rev']:return public(live)
            result.update(phase=phase,config_rev=a['rev'],at=time.time())
            if result.get('topic'):
                articles=advisor.lookup(c,result['topic'])
                result['articles']=[x['id'] for x in articles]
                live['hits']=(articles+[x for x in live['hits'] if x not in articles])[:10]
            live['advice']=result
            live['analysis']=(live.get('analysis',[])+[result])[-20:]
            save(c,live,r,'ai_plan')
            return public(live)

def dispatch(s,r):
    if s.get('answer'):return public(s)
    with closing(db()) as c:
        a=advisor.read(c)
        ready=(r=='tech' and s.get('route')=='backend' and catalog.read(c)['tools']['gateway']['enabled']
               and all(t['enabled'] for t in connectors.read(c).values()))
    current=analyze(s,r,'intake',ready,a['rev'])
    if not ready or current['rev']!=s['rev']+int('phase' in current.get('advice',{})):return current
    if a['policy']['gateway'] and current.get('advice',{}).get('next')!='gateway':return current
    before=len(current['evidence'])
    after=automatic(current,r,a['rev'])
    if len(after['evidence'])>before and after['evidence'][-1].get('origin')=='connector':
        return analyze(after,r,'evidence',expected=a['rev'])
    return after

class Replan(Strict):
    rev:int

@app.post('/sessions/{i}/analyze')
def replan(i:int,d:Replan,r=Depends(auth)):
    check(r=='tech',403)
    with closing(db()) as c:
        s=get(c,i)
        check(s['rev']==d.rev and s['state'] in ('investigate','human','consent','approval'))
        check(any(p['enabled'] for p in advisor.read(c)['profiles'].values()))
    return analyze(s,r,'evidence' if reasoning.model_input(s)['evidence'] else 'intake')
