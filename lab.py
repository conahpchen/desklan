"""Only operates inside a dedicated synthetic application directory."""
import json, os, secrets, threading, urllib.request, urllib.error, hashlib
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
root=Path(os.getenv("DESK_HOME",".desk-lab")).resolve()
root.mkdir(mode=0o700,exist_ok=True)
lock=threading.RLock()
config_lock=threading.RLock()
def write(name,data):
    p=root/name
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    tmp.replace(p)
def read(name):
    return json.loads((root/name).read_text(encoding='utf8'))
def setup():
    if not (root/'keys.json').exists():
        write('keys.json',{k:secrets.token_urlsafe(28) for k in ['user','tech','endpoint','backend','review','agent','read','write','execute']})
    for name in ['client','service']:
        if not (root/name).exists(): write(name,{'channel':'blue','rev':1})
def keys():return read('keys.json')
def change(name,expected,value):
    with config_lock:
        if value not in ('blue','gray') or read(name)!=expected:return False
        write(name,dict(channel=value,rev=expected['rev']+1))
        return True
class App(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def reply(self,status,obj):
        data=json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def auth(self,role):return secrets.compare_digest(self.headers.get('Authorization',''), 'Bearer '+keys()[role])
    def do_GET(self):
        if self.path=='/settings' and self.auth('read'):return self.reply(200,read('service'))
        if self.path=='/restricted':return self.reply(403,{'code':'POLICY_DENY'})
        if self.path in ['/submit/blue','/submit/gray']:
            if read('service')['channel']!='blue' or self.path!='/submit/blue':return self.reply(409,{'code':'ROUTE409'})
            return self.reply(200,{'code':'OK'})
        self.reply(404,{})
    def do_POST(self):
        if self.path!='/settings' or not self.auth('write'):return self.reply(403,{})
        data=json.loads(self.rfile.read(min(int(self.headers['Content-Length']),1024)))
        ok=change('service',data['old'],data['new'])
        self.reply(200 if ok else 409,{'ok':ok})
def call(path,role=None,data=None,port=18742):
    req=urllib.request.Request(f'http://127.0.0.1:{port}'+path,None if data is None else json.dumps(data).encode(),
        {'Content-Type':'application/json',**({'Authorization':'Bearer '+keys()[role]} if role else {})})
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a):return None
    try:
        resp=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect()).open(req,timeout=4)
    except urllib.error.HTTPError as e:resp=e
    with resp:return resp.status,json.load(resp)
def probe():
    cfg=read('client')
    assert cfg['channel'] in ['blue','gray']
    return dict(client=cfg,code=call('/submit/'+cfg['channel'])[1]['code'],negative=call('/restricted')[0])
def serve(port=18742):return ThreadingHTTPServer(('127.0.0.1',port),App)
if __name__=='__main__':
    import sys
    setup()
    action=sys.argv[1] if len(sys.argv)>1 else 'serve'
    if action=='serve':serve().serve_forever()
    elif action=='keys':print(json.dumps({k:v for k,v in keys().items() if k in ['user','tech','endpoint','backend','review','execute']},indent=2))
    elif action=='test':print(probe())
    elif action in ('client','service','both','reset'):
        for n in ['client','service']:change(n,read(n),'gray' if action in (n,'both') else 'blue')
