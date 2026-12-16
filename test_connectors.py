import os,threading,json,tempfile,unittest
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from unittest.mock import patch
from fastapi.testclient import TestClient
import server,lab

class Api(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        u=urlsplit(self.path)
        _,kind,path=u.path.split('/')
        if self.headers.get('Authorization')!='Bearer test-only':
            self.send_error(401)
            return
        if path=='health':data=dict(status='ok',source=kind)
        else:
            q=parse_qs(u.query)
            self.server.calls.append(kind)
            data=dict(status='OK',events=[dict(user=q['user'][0],rid='old' if self.server.stale else q['rid'][0],
                reason='FORWARD' if kind=='gateway' else 'ROLE_REQUIRED')])
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(data).encode())

class Links(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(lab,'root',Path(tmp.name)))
        lab.setup()
        self.enterContext(patch.dict(os.environ,{'DESK_MODEL':''}))
        self.api=ThreadingHTTPServer(('127.0.0.1',0),Api)
        self.api.calls=[]
        self.api.stale=False
        threading.Thread(target=self.api.serve_forever,daemon=True).start()
        self.addCleanup(self.api.server_close)
        self.addCleanup(self.api.shutdown)
        self.c=self.enterContext(TestClient(server.app))
        for k in ('gateway','oa'):
            addr=f'http://127.0.0.1:{self.api.server_port}/{k}'
            os.environ['DESK_'+k.upper()+'_URL']=addr
            os.environ['DESK_'+k.upper()+'_TOKEN']='test-only'
            self.post(kind=k,op='save',url=addr,rev=0)
            self.assertEqual(self.post(kind=k,op='test',rev=1)['status'],'测试通过')
            self.post(kind=k,op='enable',rev=2)

    def post(self,path='/connectors',role='backend',status=200,**data):
        r=self.c.post(path,headers={'Authorization':'Bearer '+lab.keys()[role]},json=data)
        self.assertEqual(r.status_code,status,r.text)
        self.assertNotIn('test-only',r.text)
        return r.json()

    def report(self,role='tech',rid='test01'):
        return self.post('/sessions',role,description='OA 返回 HTTP 403',subject='A',request_id=rid)

    def test_route(self):
        self.report('user')
        self.assertEqual(self.report(rid='')['route'],'identify')
        self.assertFalse(self.api.calls)
        s=self.report()
        self.assertEqual(s['route'],'role')
        self.assertEqual(self.api.calls,['gateway','oa'])
        self.assertEqual([x['origin'] for x in s['evidence']],['connector']*2)

    def test_scope(self):
        self.post(role='tech',kind='oa',op='disable',rev=3,status=403)
        self.post(kind='oa',op='save',rev=3,url='https://invalid.example',status=422)
        self.post(kind='oa',op='disable',rev=3)
        self.assertEqual(self.report()['route'],'backend')
        self.assertFalse(self.api.calls)

    def test_stale(self):
        self.api.stale=True
        s=self.report()
        self.assertFalse(s['evidence'])
        self.assertIn('请求标识不符',s['next_step'])

    def test_auth_failure(self):
        os.environ['DESK_OA_TOKEN']='wrong'
        self.assertIn('401',self.post(kind='oa',op='test',rev=3)['status'])
        self.post(kind='oa',op='enable',rev=4,status=409)
        self.assertEqual(self.report()['route'],'backend')
