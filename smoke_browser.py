"""Optional Linux only. Uses isolated Chromium and a disposable server."""
import sys,subprocess,tempfile,os,json,urllib.request,time
from pathlib import Path
from playwright.sync_api import sync_playwright
def smoke(home):
    env={**os.environ,'DESK_HOME':home}
    env.pop('DESK_MODEL',None)
    srv=subprocess.Popen([sys.executable,'run.py'],env=env,stdout=subprocess.DEVNULL)
    try:
        url='http://127.0.0.1:18741/'
        for _ in range(80):
            if srv.poll() is not None:raise RuntimeError('server exited')
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url,timeout=.5):break
            except OSError:time.sleep(.1)
        keys=json.loads((Path(home)/'keys.json').read_text())
        subprocess.run([sys.executable,'lab.py','service'],check=True,env=env)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path='/usr/bin/chromium')
            page=browser.new_page(viewport={'width':1280,'height':900})
            page.set_default_timeout(3500)
            errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(url)
            def click(label):page.get_by_role('button',name=label,exact=True).click()
            def see(label):page.locator('#detail h2').filter(has_text=label).wait_for()
            def login(r):
                if page.locator('.identity').count():page.locator('.identity').click()
                page.fill('#key',keys[r])
                click('载入会话')
                page.wait_for_selector('#cards strong')
                if page.locator('[data-open="1"]').count():page.locator('[data-open="1"]').first.click()
            def act(name):
                click(name)
                page.locator('#editor .primary').click()
            login('user')
            click('新建工单')
            for k,v in dict(description='测试应用无法提交',product='DeskLab',version='1').items():page.fill('[name='+k+']',v)
            click('提交');see('待用户同意')
            act('同意采集');see('等待助手复现')
            result=subprocess.run([sys.executable,'agent.py','1'],env=env,text=True,input='y\n',capture_output=True,timeout=12,check=True)
            assert 'approval' in result.stdout,result.stdout
            login('backend');see('待审批');act('批准');see('已授权')
            login('execute');act('执行变更');see('待确认恢复')
            login('user');act('确认恢复');see('案例审核')
            login('review');act('审核通过');see('已归档')
            click('审计日志');page.locator('#rows').filter(has_text='使用授权').wait_for()
            assert not errors,errors
            print('PASS Chromium -> FastAPI -> agent subprocess -> approval -> connector -> retest -> review -> audit')
            browser.close()
    finally:
        srv.terminate();srv.wait(timeout=10)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as h:smoke(h)
