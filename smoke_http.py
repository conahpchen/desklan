"""Run while run.py is stopped. Disposable local service and agent process."""
import tempfile,subprocess,os,sys,time,json
from pathlib import Path
def main(home):
    os.environ['DESK_HOME']=home
    os.environ.pop('DESK_MODEL',None)
    import lab
    lab.setup()
    lab.change('service',lab.read('service'),'gray')
    srv=subprocess.Popen([sys.executable,'run.py'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        def api(role,path,data=None):
            status,res=lab.call(path,role,data,18741)
            assert status==200,status
            return res
        for _ in range(100):
            if srv.poll() is not None:raise RuntimeError('start failed')
            try:api('tech','/sessions');break
            except OSError:time.sleep(.1)
        assert lab.probe()['code']=='ROUTE409'
        s=api('user','/sessions',dict(description='无法提交',product='DeskLab',version='1'))
        def act(r,a,expected):
            nonlocal s
            s=api(r,'/sessions/1',dict(action=a,rev=s['rev'],digest=s.get('hash','')))
            print(r,a,s['state'])
            assert s['state']==expected
        act('user','consent','collect')
        subprocess.run([sys.executable,'agent.py','1'],input='y\n',text=True,check=True,timeout=12)
        s=api('tech','/sessions')[0]
        act('backend','approve','approved')
        act('execute','execute','confirm')
        print(lab.probe())
        assert lab.probe()['negative']==403 and lab.probe()['code']=='OK'
        act('user','resolved','review')
        act('review','publish','closed')
        assert 'consume' in str(api('tech','/audit'))
        print('PASS HTTP')
    finally:srv.terminate();srv.wait(timeout=10)
if __name__=='__main__':
    if sys.platform=='win32':raise SystemExit('Linux smoke only. Windows uses interactive dialog.')
    with tempfile.TemporaryDirectory() as h:main(h)
