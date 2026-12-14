"""Run real DeskLab HTTP routes against the previous synthetic investigation records."""
from pathlib import Path
import json, os, sys, subprocess, tempfile, time
import reasoning

base = Path(__file__).resolve().parent
fixtures = base/'fixtures'/'oa'
def read(name):
    return json.loads((fixtures/(name+'.json')).read_text(encoding='utf8'))


def evaluate(home):
    os.environ['DESK_HOME'] = home
    for k in ('DESK_MODEL','DESK_TEST_PROBES'):
        os.environ.pop(k,None)
    import lab
    lab.setup()
    server = subprocess.Popen([sys.executable,'run.py'],cwd=base,stdout=subprocess.DEVNULL)
    def api(role, path, data=None, expect=200):
        status, body = lab.call(path,role,data,18741)
        if status!=expect:
            raise RuntimeError((status,body))
        return body

    def source(rows):
        return {'status':rows} if isinstance(rows,str) else {'status':'OK','events':rows}

    try:
        for _ in range(100):
            if server.poll() is not None:
                raise RuntimeError('DeskLab failed to start')
            try:
                api('tech','/sessions')
                break
            except OSError:
                time.sleep(.1)
        previous = read('baseline')
        after = []
        for case in previous['cases']:
            s = api('tech','/sessions',dict(description=case['input']))
            assert 'ticket' not in api('agent','/agent/'+str(s['id']))
            after.append(dict(input=s['description'],before=case['task'],route=s['route'],
                              next_step=s['next_step'],hypotheses=s['hypotheses'],
                              model_input=reasoning.model_input(s)))
        assert [s['route'] for s in after]==['clarify','identify','identify','identify','shared']
        api('user','/sessions',dict(description=after[1]['input'],checks_done=['清缓存']))
        inputs,logs=read('context'),read('evidence')
        results=[]
        for alternate in (False, True):
            for case,meta in inputs.items():
                hint=meta['engineer_hint'] if not alternate else ('终端策略' if meta['engineer_hint']=='账号权限' else '账号权限')
                s=api('tech','/sessions',dict(description='OA 返回 HTTP 403，其他同事正常。',subject=meta['user'],
                      request_id=meta['request_id'],engineer_hint=hint,
                      confirmed=['OA 403，其他系统 200，同事访问 OA 200'],checks_done=['清缓存无效','重启无效']))
                assert s['route']=='backend'
                path='/sessions/'+str(s['id'])
                def step(role,a):
                    return api(role,path,dict(action=a,rev=s['rev']))
                s=api('tech',path+'/observations',dict(rev=s['rev'],gateway=source(logs[case]['gateway']),oa=source(logs[case]['oa'])))
                initial=s['route']
                if initial=='ask_endpoint':
                    s=step('tech','request_endpoint')
                    s=step('user','allow_summary')
                    s=api('tech',path+'/observations',dict(rev=s['rev'],endpoint=source(logs[case]['endpoint'])))
                assert 'plan' not in s and s['state']=='human'
                results.append(dict(case=case,swapped=alternate,hint=hint,first=initial,result=s['route'],
                                    refs=s['refs'],events=reasoning.model_input(s)['evidence'],
                                    excluded=sum(e['excluded'] for e in s['evidence'])))
        # Only the evaluator reads labels, after every HTTP decision.
        answers=read('expected')
        for row in results:
            row['matches']=answers[row['case']]==row['result']
        report=dict(version='0.2',descriptions=after,decisions=results,
                    total=len(results),matched=sum(row['matches'] for row in results))
        (base/'results'/'context.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
        for r in results[:8]: print(r['case'],r['first'],r['result'],r['matches'])
        print('Expected classifications:',report['matched'],'/',report['total'])
        assert report['matched']==len(results)==16
    finally:
        server.terminate()
        server.wait(timeout=8)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as home:
        evaluate(home)
