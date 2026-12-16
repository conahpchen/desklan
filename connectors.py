"""Read-only, operator-pinned API adapters for OA investigations."""
import json, os, time, re, sqlite3
from typing import Literal
from urllib.parse import urlsplit
import httpx
from fastapi import HTTPException
from pydantic import Field
import triage

KINDS=('gateway','oa')

class Change(triage.Strict):
    kind:Literal['gateway','oa']
    rev:int=Field(ge=0)
    op:Literal['save','test','enable','disable']
    url:str=Field(default='',max_length=250)
    timeout:int=Field(default=3,ge=1,le=5)
    auth:Literal['Bearer','X-API-Key']='Bearer'

def read(c):
    c.execute('CREATE TABLE IF NOT EXISTS links(kind TEXT,rev INTEGER,body TEXT,PRIMARY KEY(kind,rev))')
    out={}
    for k in KINDS:
        row=c.execute('SELECT body FROM links WHERE kind=? ORDER BY rev DESC LIMIT 1',(k,)).fetchone()
        out[k]=json.loads(row[0]) if row else dict(rev=0,url='',auth='Bearer',timeout=3,enabled=False,status='未配置')
    return out

def validate(kind,url):
    prefix='DESK_'+kind.upper()
    try:
        u=urlsplit(url)
        ok=(url and url==os.getenv(prefix+'_URL') and u.hostname and not u.username and not u.password
            and not u.query and not u.fragment and not url.endswith('/') and u.port!=0
            and re.fullmatch(r'https?://[a-zA-Z0-9.-]+(:[0-9]+)?(/[a-zA-Z0-9_-]+)*',url)
            and (u.scheme=='https' or u.hostname=='127.0.0.1'))
    except ValueError:
        ok=False
    if not ok:raise HTTPException(422,'地址必须与部署端授权地址一致')
    return prefix

def fetch(k,t,ctx=None):
    prefix=validate(k,t['url'])
    token=os.getenv(prefix+'_TOKEN','')
    if not re.fullmatch(r'[!-~]{1,2048}',token):return None,'缺少有效凭据'
    headers={'Authorization':'Bearer '+token} if t['auth']=='Bearer' else {'X-API-Key':token}
    path='/events' if ctx else '/health'
    params={'user':ctx['subject'],'rid':ctx['request_id']} if ctx else {}
    try:
        with httpx.stream('GET',t['url']+path,headers={**headers,'Accept-Encoding':'identity'},
                          params=params,timeout=t['timeout'],trust_env=False,follow_redirects=False) as r:
            if r.status_code!=200:return None,'HTTP '+str(r.status_code)
            if r.headers.get('content-encoding','identity')!='identity':return None,'响应编码异常'
            raw=bytearray()
            for chunk in r.iter_raw():
                raw.extend(chunk)
                if len(raw)>65536:return None,'响应超限'
        data=json.loads(raw)
        if not ctx:
            if data!={'status':'ok','source':k}:return None,'接口不匹配'
            return True,'测试通过'
        src=triage.Source.model_validate(data)
        if any(e.user!=ctx['subject'] or e.rid!=ctx['request_id'] for e in src.events):
            return None,'请求标识不符'
        return src,'已查询'
    except httpx.TimeoutException:return None,'请求超时'
    except (httpx.HTTPError,ValueError,RecursionError):return None,'连接或响应异常'

def update(c,d):
    k=d.kind
    t=read(c)[k]
    if t['rev']!=d.rev:raise HTTPException(409)
    if d.op=='save':
        validate(k,d.url)
        t.update(url=d.url,timeout=d.timeout,auth=d.auth,enabled=False,status='待测试',tested=0)
    elif d.op=='test':
        result,status=fetch(k,t)
        t.update(status=status,tested=time.time(),enabled=t['enabled'] and bool(result))
    elif d.op=='enable':
        validate(k,t['url'])
        if t['status']!='测试通过':raise HTTPException(409)
        t['enabled']=True
    else:t['enabled']=False
    t.update(rev=d.rev+1,op=d.op,at=time.time())
    try:
        c.execute('INSERT INTO links VALUES(?,?,?)',(k,t['rev'],json.dumps(t)))
        c.commit()
    except sqlite3.IntegrityError:raise HTTPException(409)
    return t
