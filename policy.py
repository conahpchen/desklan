import json,hashlib,time
def digest(plan):
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def plan_for(s,scope,old,back=False):
    target='client' if scope=='endpoint' else 'service'
    return dict(session=s['id'],scope=scope,target=target,old=old,new='gray' if back else 'blue',
        evidence=s['evidence'][-1]['id'],risk='中',impact='仅本地试验应用 '+target,
        steps='比较版本后原子替换 channel',rollback='恢复 '+old['channel']+'，另行审批',
        verify='提交返回 OK 且限制路径仍为 403' if not back else '恢复原通道且限制路径仍为 403',
        reverse=back,expires=int(time.time())+600)
def allowed(s,now):
    p=s['plan']
    a=s['grant']
    return (s['state']=='approved' and p==dict(plan_for(s,p['scope'],p['old'],p['reverse']),expires=p['expires'])
       and p['scope'] in ('backend','endpoint') and a['role']==p['scope'] and a['hash']==digest(p)
       and now<min(a['until'],p['expires']) and not a['spent'] and p['old']['channel']!=p['new'])
