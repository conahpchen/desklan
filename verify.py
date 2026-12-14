import tempfile,subprocess,threading,os,json,time,sys
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
def main(home):
    os.environ.update(DESK_HOME=home,DESK_TEST_PROBES='1')
    os.environ.pop('DESK_MODEL',None)
    import lab,probes
    lab.setup()
    records=[]
    class Files(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            code=200 if self.path=='/sample.gz' else 404
            records.append([time.time(),self.path,code])
            self.send_response(code);self.end_headers()
            if code==200:self.wfile.write(probes.parts('gzip')[0])
    web=ThreadingHTTPServer(('127.0.0.1',18743),Files)
    threading.Thread(target=web.serve_forever,daemon=True).start()
    srv=subprocess.Popen([sys.executable,'run.py'],stdout=subprocess.DEVNULL)
    def api(role,path,body=None,status=200):
        rc,data=lab.call(path,role,body,18741)
        assert rc==status,(rc,data)
        return data
    try:
        for _ in range(80):
            if srv.poll() is not None:raise RuntimeError('startup failed')
            try:api('tech','/sessions');break
            except OSError:time.sleep(.1)
        report=[]
        for k in probes.CASES:
            version=subprocess.run([probes.CASES[k][0],'-v' if k=='pdf' else '--version'],capture_output=True,text=True)
            v=(version.stdout+version.stderr).splitlines()[0]
            good,bad=probes.parts(k)
            asset=probes.path(k)
            asset.write_bytes(good)
            base=probes.run(k)
            assert base['ok'],base
            asset.write_bytes(bad)
            s=api('user','/sessions',dict(description='测试样本处理失败',product=k,version=v[:25]))
            sid=str(s['id'])
            def step(role,action,expect,status=200):
                nonlocal s
                ret=api(role,'/sessions/'+sid,dict(rev=s['rev'],action=action,digest=s.get('hash','')),status)
                if status==200:s=ret
                assert s['state']==expect,(k,action,s['state'])
            def observe():
                nonlocal s
                step('user','consent','collect')
                subprocess.run([sys.executable,'probes.py',sid,k],check=True,timeout=25)
                s=api('tech','/sessions')[0]
                print(k,s['state'],s['evidence'][0]['rows'][0]['stderr'][:145])
                assert s['state']=='approval'
            def fix():
                step('user','execute','approval',403)
                step('backend','approve','approval',403)
                assert asset.read_bytes()==bad
                step('endpoint','approve','approved')
                step('execute','execute','confirm')
                step('execute','execute','confirm',403)
                assert asset.read_bytes()==good
            observe();fix()
            step('tech','rollback','approval')
            step('endpoint','approve','approved')
            step('execute','execute','human')
            assert asset.read_bytes()==bad and s['attempts'][-1]['passed']
            step('tech','retry','consent')
            observe();fix()
            step('user','resolved','review')
            step('review','publish','closed')
            assert s['case']['product']==k and s['published']
            report.append(dict(tool=k,version=v,baseline=base,session=s,events=[e for e in api('tech','/audit') if e[1]==s['id']][::-1]))
            print('PASS',k)
        Path('results/software.json').write_text(json.dumps(dict(cases=report,http=records),ensure_ascii=False,indent=2))
    finally:
        srv.terminate();srv.wait(timeout=8)
        web.shutdown();web.server_close()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as home:main(home)
