import os,json,urllib.request,re
def model_input(s):
    # Only canonical tags cross the loopback adapter. Never include free text or identifiers.
    signals = s.get('signals',{})
    checks = ' '.join(signals.get('checks_done',[]))
    hint = signals.get('hint','').upper()
    evidence = []
    for e in s['evidence']:
        if 'route' in s and e['id'] not in s['refs']:
            continue
        if 'reasons' in e:
            evidence.append({k:e[k] for k in ('id','source','status','reasons')})
        elif e.get('rows'):
            evidence.append(dict(id=e['id'],code=e['rows'][-1].get('code','UNKNOWN')))
    return dict(terms=[k for k in ('打印','网络','VPN','策略','提交','权限','登录','邮件','软件') if k in s['description']],
                facts={k:signals[k] for k in ('service','symptom','scope','browsers','proxy_change','checks_ineffective') if k in signals},
                completed=[k for k in ('缓存','重启') if k in checks],
                unverified_hint=[k for k in ('DLP','终端','账号','权限','代理') if k in hint],
                evidence=evidence)


def advisory(s):
    if not os.getenv('DESK_MODEL'):return {'mode':'规则模式'}
    context=model_input(s)
    payload={'model':os.environ['DESK_MODEL'],'messages':[{'role':'system','content':'只返回 JSON，hypotheses 为最多三个中文假设的数组，refs 为已有证据编号数组。仅供人工核实。'},{'role':'user','content':json.dumps(context)}],'max_tokens':300}
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a):return None
    try:
        req=urllib.request.Request('http://127.0.0.1:11434/v1/chat/completions',json.dumps(payload).encode(),{'Content-Type':'application/json'})
        with urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=8) as response:
            d=json.loads(json.loads(response.read(32768))['choices'][0]['message']['content'])
        valid={e['id'] for e in context['evidence']}
        if type(d['refs'])!=list or len(d['refs'])>20 or not all(type(i)==int and i in valid for i in d['refs']):
            raise ValueError('Unknown evidence')
        if type(d['hypotheses'])!=list or not all(type(x)==str and len(x)<161 for x in d['hypotheses']):
            raise ValueError('Invalid hypothesis')
        return dict(mode='本地模型 · 待核实',hypotheses=d['hypotheses'][:3],refs=d['refs'])
    except Exception:return dict(mode='模型不可用或输出无效，已退回规则')
