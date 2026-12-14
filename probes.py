"""Isolated regression probes only. No request-supplied paths or commands."""
import lab,policy,subprocess,time,os,hashlib,gzip,json,re,shutil
from pathlib import Path
CASES={'git':('git','配置文件语法错误','bad config line'),
       'gzip':('gzip','压缩文件被截断','unexpected end of file'),
       'pdf':('pdfinfo','PDF 尾部缺失','Error'),
       'curl':('curl','本地下载路径不存在','404')}
def sha(data):return hashlib.sha256(data).hexdigest()
def path(k):return lab.root/('asset-'+k)
def parts(k):
    if k=='git':return b'[desk]\nvalue = valid\n',b'[desk\nvalue = valid\n'
    if k=='gzip':
        a=gzip.compress(b'DeskLab regression data',mtime=0)
        return a,a[:-6]
    if k=='pdf':
        from reportlab.pdfgen.canvas import Canvas
        from io import BytesIO
        f=BytesIO();c=Canvas(f,invariant=1);c.drawString(20,20,'DeskLab');c.save()
        return f.getvalue(),f.getvalue()[:32]
    if k=='curl':return b'/sample.gz',b'/absent.gz'
    raise ValueError()
def enabled(k):return os.getenv('DESK_TEST_PROBES')=='1' and k in CASES
def run(k):
    if not enabled(k):raise ValueError()
    p=path(k)
    if p.is_symlink() or not p.is_file():raise ValueError()
    data=p.read_bytes()
    if data not in parts(k):raise ValueError()
    binary=shutil.which(CASES[k][0])
    args={'git':['config','--file',p.name,'--get','desk.value'],'gzip':['-t',p.name],'pdf':[p.name]}
    if k=='curl':
        args[k]=['-q','--noproxy','*','--fail','--silent','--show-error','--max-time','3','http://127.0.0.1:18743'+data.decode()]
    start=time.monotonic()
    out=subprocess.run([binary,*args[k]],cwd=lab.root,env=dict(PATH=os.environ['PATH'],HOME=str(lab.root),LC_ALL='C',GIT_CONFIG_NOSYSTEM='1'),capture_output=True,timeout=5)
    ok=out.returncode==0
    if k=='git':ok=ok and out.stdout.strip()==b'valid'
    if k=='pdf':ok=ok and bool(re.search(rb'Pages:\s+1\b',out.stdout))
    if k=='curl' and ok:
        ok=out.stdout==parts('gzip')[0] and gzip.decompress(out.stdout)==b'DeskLab regression data'
    counts={line.split(':')[0]:line.split(':')[1].strip() for line in Path('/proc/self/status').read_text().splitlines() if line.startswith(('VmRSS:','Threads:'))}
    return dict(ts=time.time(),elapsed_ms=round((time.monotonic()-start)*1000,2),rc=out.returncode,
        stderr=out.stderr.decode(errors='replace').replace(str(lab.root),'<lab>')[:480],sha=sha(data),
        ok=ok,negative=lab.call('/restricted')[0],collector=counts)
def plan(s,reverse=False):
    k=s['product'];a,b=parts(k)
    if reverse:a,b=b,a
    return dict(scope='endpoint',session=s['id'],target=path(k).name,old=sha(b),new=sha(a),reverse=reverse,
        evidence=len(s['evidence']),risk='实验专用',impact='单个临时文件',steps='原子恢复预置样本',rollback='另行审批恢复原始字节',verify='检查返回码、输出和受限路径',expires=int(time.time())+600)
def assess(s,rows):
    k=s['product']
    s['evidence'].append(dict(id=len(s['evidence'])+1,rows=rows,source=CASES[k][0]))
    s.update(state='human',finding='证据不足',ref=len(s['evidence']))
    if all(x['rc']!=0 and CASES[k][2] in x['stderr'] and x['sha']==sha(parts(k)[1]) and x['negative']==403 for x in rows):
        p=plan(s)
        s.update(state='approval',plan=p,hash=policy.digest(p),finding=CASES[k][1])
def apply(c,s,r,save,check):
    p=s['plan'];g=s['grant'];k=s['product']
    check(g['role']=='endpoint' and not g['spent'] and g['hash']==policy.digest(p) and time.time()<min(g['until'],p['expires']) and p==dict(plan(s,p['reverse']),expires=p['expires']),403)
    g['spent']=True;s['state']='reconcile';save(c,s,r,'consume')
    target=path(k)
    if target.is_symlink() or sha(target.read_bytes())!=p['old'] or lab.call('/restricted')[0]!=403:
        s['state']='human';s['notes'].append('版本或安全检查失败');return
    temp=target.with_suffix('.next')
    with temp.open('xb') as f:f.write(parts(k)[int(p['reverse'])])
    temp.replace(target)
    result=run(k)
    good=result['sha']==p['new'] and result['negative']==403 and (result['ok'] if not p['reverse'] else result['rc']!=0 and CASES[k][2] in result['stderr'])
    s['evidence'].append(dict(id=len(s['evidence'])+1,source='复测',rows=[result]))
    s['attempts'].append(dict(plan=p,grant=g,after=result,passed=good))
    s['state']='confirm' if good and not p['reverse'] else 'human'
if __name__=='__main__':
    import sys,agent
    i=int(sys.argv[1]);k=sys.argv[2]
    task=agent.api('/agent/'+str(i))
    rows=[]
    for phase in ['before','during','after']:
        rows.append(dict(phase=phase,**run(k)))
        time.sleep(.1)
    print(agent.api('/probe/'+str(i),dict(ticket=task['ticket'],rows=rows)))
