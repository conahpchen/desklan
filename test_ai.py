import json,os,threading,unittest
import test_connectors
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler

class Chat(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_POST(self):
        if self.path!='/v1/chat/completions' or self.headers.get('Authorization')!='Bearer test-only':
            return self.send_error(401)
        body=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        ctx=json.loads(body['messages'][1]['content'])
        self.server.requests.append((body['model'],ctx))
        refs=[x['id'] for x in ctx['evidence']]
        next_step='gateway' if 'gateway' in ctx['allowed'] else 'human'
        data=dict(hypotheses=['待复核'],refs=refs,next=next_step)
        if body['model']=='primary':data.update(self.server.override)
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps(dict(choices=[dict(message=dict(content=json.dumps(data)))],
                                         usage=dict(total_tokens=55))).encode())

class Agent(unittest.TestCase):
    post=test_connectors.Links.post
    report=test_connectors.Links.report
    def setUp(self):
        test_connectors.Links.setUp(self)
        self.chat=ThreadingHTTPServer(('127.0.0.1',0),Chat)
        self.chat.requests=[]
        self.chat.override={}
        threading.Thread(target=self.chat.serve_forever,daemon=True).start()
        self.addCleanup(self.chat.server_close)
        self.addCleanup(self.chat.shutdown)
        self.url=f'http://127.0.0.1:{self.chat.server_port}/v1'
        self.rev=0
        for name in ['PRIMARY','BACKUP']:
            os.environ['DESK_AI_'+name+'_URL']=self.url
            os.environ['DESK_AI_'+name+'_KEY']='test-only'

    def change(self,op,**kw):
        self.rev=self.post('/ai',op=op,rev=self.rev,**kw)['rev']

    def enable(self,slot='primary',**opts):
        self.change('save',slot=slot,profile=dict(url=self.url,model=slot,**opts))
        self.change('test',slot=slot)
        self.change('enable',slot=slot)
        self.chat.requests.clear()

    def test_two_rounds(self):
        self.enable()
        self.enable('backup')
        self.change('policy',policy=dict(gateway=True,evidence='backup'))
        s=self.report()
        self.assertEqual([x['model'] for x in s['analysis']],['primary','backup'])
        self.assertEqual(s['advice']['refs'],[1,2])
        self.assertEqual(s['route'],'role')
        self.assertNotIn('test01',str(self.chat.requests))
        self.assertNotIn('plan',s)
        out=self.c.get('/catalog',headers={'Authorization':'Bearer '+self.keys()['backend']}).json()
        self.assertEqual(out['ai']['calls'][0]['tokens'],55)
        self.assertNotIn('test-only',str(out))
        self.assertEqual(self.post('/sessions/1/analyze','tech',rev=s['rev'])['rev'],s['rev']+1)
        self.assertEqual(len(self.api.calls),2)

    def keys(self):
        return test_connectors.lab.keys()

    def test_fail_closed(self):
        self.enable()
        self.change('policy',policy=dict(gateway=True))
        for override in [dict(next='execute'),dict(refs=[999]),dict(action='approve')]:
            self.chat.override=override
            s=self.report()
            self.assertIn('退回',s['advice']['mode'])
            self.assertNotIn('grant',s)
        self.assertFalse(self.api.calls)

    def test_retry_backup(self):
        self.enable('backup')
        self.enable(retry=1)
        self.chat.override=dict(next='execute')
        s=self.report(rid='')
        self.assertEqual(s['advice']['slot'],'backup')
        self.assertEqual(len(self.chat.requests),3)

    def test_restricted(self):
        self.post('/ai','tech',403,op='disable',rev=0)
        self.post('/ai',status=422,op='save',rev=0,profile=dict(url='https://wrong.example',model='x'))
        self.change('save',profile=dict(url=self.url,model='primary'))
        self.post('/ai',status=409,op='enable',rev=1)
        self.post('/ai',status=409,op='disable',rev=0)
        self.assertFalse(self.chat.requests)

    def test_local_lookup(self):
        self.post('/catalog','tech',rev=0,op='article',record=dict(title='邮件发送',feature='投递错误',source='实验',answer='核对队列'))
        self.post('/catalog',rev=1,op='publish',role='review',target='1')
        self.enable()
        self.chat.override=dict(next='knowledge',topic='邮件')
        s=self.post('/sessions','tech',description='无法发送邮件')
        self.assertEqual(s['hits'][0]['title'],'邮件发送')
        self.assertNotIn('answer',s)

    def test_known_bypass(self):
        import server
        self.enable()
        seed=server.seed
        s=self.post('/sessions','tech',description='旧视图',**{k:seed[k] for k in ('product','version','os','code','feature')})
        self.assertEqual(s['answer'],seed['answer'])
        self.assertFalse(self.chat.requests)

    def test_evidence_gate(self):
        self.enable()
        self.change('policy',policy=dict(gateway=True))
        self.chat.override=dict(next='ask',question='请确认受影响的浏览器')
        s=self.report()
        self.assertEqual(s['advice']['next'],'ask')
        self.assertFalse(self.api.calls)
        self.chat.override=dict(refs=[])
        t=self.post('/sessions/1/observations','tech',rev=s['rev'],
                    gateway=dict(status='OK',events=[]),oa=dict(status='OK',events=[]))
        self.assertIn('退回',t['advice']['mode'])
        self.assertEqual(t['route'],'ask_endpoint')
        self.assertNotIn('ticket',t)

    def test_fallback_redaction(self):
        self.enable('backup')
        self.enable(local_text=True)
        self.chat.override=dict(next='execute')
        self.post('/sessions','tech',description='邮件无法发送 token=SECRET_TEST')
        self.assertIn('description',self.chat.requests[0][1])
        self.assertNotIn('SECRET_TEST',str(self.chat.requests))
        self.assertNotIn('description',self.chat.requests[1][1])
        self.change('disable')
        self.change('disable',slot='backup')
        self.chat.requests.clear()
        self.report(rid='')
        self.assertFalse(self.chat.requests)
