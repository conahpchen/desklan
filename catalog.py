"""Versioned lab configuration. Templates and articles are data only."""
import json, time
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
import probes, triage

TOOLS = {'lab':'实验应用复现','gateway':'OA 与网关证据导入','endpoint':'终端策略摘要导入',
         **{k:v[0]+' 隔离探针' for k,v in probes.CASES.items()}}

class Record(BaseModel):
    model_config=ConfigDict(extra='forbid',str_strip_whitespace=True)
    title:str=Field(min_length=2,max_length=90)
    product:str=Field(default='',max_length=50)
    version:str=Field(default='',max_length=25)
    os:str=Field(default='',max_length=25)
    code:str=Field(default='',max_length=30)
    feature:str=Field(default='',max_length=50)
    answer:str=Field(min_length=2,max_length=2000)
    source:str=Field(default='',max_length=150)
    risk:Literal['低','中','高']='中'
    days:int=Field(default=90,ge=1,le=365)
    category:Literal['维修 SOP','官方文档','配置基线','安全策略','失败经验','诊断指南']='诊断指南'

class Change(BaseModel):
    model_config=ConfigDict(extra='forbid')
    rev:int=Field(ge=0)
    op:Literal['article','template','publish','retire','toggle','limit']
    target:str=Field(default='',max_length=50)
    record:Record|None=None
    ttl:int=Field(default=300,ge=60,le=300)

def read(c):
    c.execute('CREATE TABLE IF NOT EXISTS settings(rev INTEGER PRIMARY KEY, body TEXT)')
    row=c.execute('SELECT body FROM settings ORDER BY rev DESC LIMIT 1').fetchone()
    data=json.loads(row[0]) if row else dict(rev=0,articles=[],templates=[],tools={},history=[])
    for k,title in TOOLS.items():
        t=data['tools'].setdefault(k,dict(title=title,enabled=True,ttl=300))
        t['available']=k not in probes.CASES or probes.enabled(k)
    return data

def require(c,k):
    t=read(c)['tools'][k]
    if not t['enabled'] or not t['available']:
        raise HTTPException(403,'工具已停用或当前环境不可用')
    return t['ttl']

def tool(s):
    return s['product'] if probes.enabled(s['product']) else 'lab'

def update(c,d,r):
    def check(ok,code=403):
        if not ok:raise HTTPException(code,'请核对权限、配置版本和适用条件')
    c.execute('BEGIN IMMEDIATE')
    data=read(c)
    check(d.rev==data['rev'],409)
    rev=d.rev+1
    now=time.time()
    target=d.target
    if d.op in ('article','template'):
        check(r=='tech')
        check(d.record is not None,422)
        item={k:triage.redact(v) if isinstance(v,str) else v for k,v in d.record.model_dump().items()}
        if d.op=='article':
            check(item['source'] and (item['feature'] or item['code']),422)
        item.update(id=str(rev),status='draft' if d.op=='article' else 'active')
        target=str(rev)
        data[d.op+'s'].insert(0,item)
    elif d.op in ('toggle','limit'):
        check(target in TOOLS,422)
        check(r==('backend' if target=='gateway' else 'endpoint'))
        t=data['tools'][target]
        if d.op=='toggle':t['enabled']=not t['enabled']
        else:
            check(target not in ('gateway','endpoint'),422)
            t['ttl']=d.ttl
    else:
        a=next((x for x in data['articles'] if x['id']==target),None)
        t=next((x for x in data['templates'] if x['id']==target),None)
        check(bool(a or t),404)
        check(r==('review' if a else 'tech'))
        if d.op=='publish':
            check(a and a['status']=='draft',409)
            a.update(status='published',verified=True,valid=now+a['days']*86400)
        else:
            check((a or t)['status']!='retired',409)
            (a or t).update(status='retired')
    data['rev']=rev
    data['history']=[dict(rev=rev,role=r,op=d.op,target=target,at=now)]+data['history'][:99]
    c.execute('INSERT INTO settings VALUES (?,?)',(rev,json.dumps(data,ensure_ascii=False)))
    c.commit()
    return data
