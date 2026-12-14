import os,json,urllib.request,re
def advisory(s):
    # Explicit opt-in loopback model. Only canonical labels leave the service.
    if not os.getenv('DESK_MODEL'):return {'mode':'规则模式'}
    context={'terms':[k for k in ('打印','网络','VPN','策略','提交','权限','登录','邮件','软件') if k in s['description']],
             'evidence':[{'id':e['id'],'code':e['rows'][-1]['code']} for e in s['evidence']]}
    payload={'model':os.environ['DESK_MODEL'],'messages':[{'role':'system','content':'只返回 JSON，hypotheses 为最多三个中文假设的数组，refs 为已有证据编号数组。仅供人工核实。'},{'role':'user','content':json.dumps(context)}],'max_tokens':300}
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a):return None
    try:
        req=urllib.request.Request('http://127.0.0.1:11434/v1/chat/completions',json.dumps(payload).encode(),{'Content-Type':'application/json'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=8) as response:
            d=json.loads(json.loads(response.read(32768))['choices'][0]['message']['content'])
        assert type(d['refs'])==list and all(type(i)==int and 1<=i<=len(s['evidence']) for i in d['refs'])
        assert type(d['hypotheses'])==list and all(type(x)==str and len(x)<161 for x in d['hypotheses'])
        return dict(mode='本地模型 · 待核实',hypotheses=d['hypotheses'][:3],refs=d['refs'])
    except Exception:return dict(mode='模型不可用或输出无效，已退回规则')
