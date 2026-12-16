import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
import lab
import server


class Console(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(patch.object(lab, 'root', Path(tmp.name)))
        lab.setup()
        self.client = self.enterContext(TestClient(server.app))

    def test_identity(self):
        self.assertEqual(self.client.get('/me').status_code, 401)
        for role, key in lab.keys().items():
            res = self.client.get('/me', headers={'Authorization': 'Bearer '+key})
            if role in ('agent', 'read', 'write'):
                self.assertEqual(res.status_code, 403)
            else:
                self.assertEqual(res.json(), {'role':role})

    def test_assets(self):
        for path in ('/', '/console.js', '/console.css'):
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200)
            for key in lab.keys().values():
                self.assertNotIn(key, res.text)
        self.assertEqual(self.client.get('/keys.json').status_code, 404)
        self.assertEqual(self.client.get('/sessions').status_code, 401)

    def post(self, role, path, status=200, **data):
        res=self.client.post(path,headers={'Authorization':'Bearer '+lab.keys()[role]},json=data)
        self.assertEqual(res.status_code,status,res.text)
        return res.json()

    def test_knowledge_lifecycle(self):
        fields=dict(product='App7',version='3',os='Linux',code='T501',feature='显示过期')
        report=dict(**fields,description='显示过期')
        article=dict(**fields,title='视图问题',answer='刷新页面',category='维修 SOP',risk='低',source='lab test')
        self.post('tech','/catalog',op='article',rev=0,record=article)
        self.assertFalse(self.post('tech','/sessions',**report)['hits'])
        self.post('tech','/catalog',403,op='publish',rev=1,target='1')
        self.post('review','/catalog',op='publish',rev=1,target='1')
        self.assertEqual(self.post('tech','/sessions',**report)['answer'],'刷新页面')
        self.assertNotIn('answer',self.post('tech','/sessions',**dict(report,version='4')))
        self.post('review','/catalog',op='retire',rev=2,target='1')
        self.assertFalse(self.post('tech','/sessions',**report)['hits'])

    def test_tool_controls(self):
        s=self.post('user','/sessions',description='无法打开',product='DeskLab')
        self.post('tech','/catalog',403,op='toggle',target='lab',rev=0)
        self.post('endpoint','/catalog',422,op='toggle',target='custom-command',rev=0)
        self.post('endpoint','/catalog',op='limit',ttl=75,target='lab',rev=0)
        self.post('endpoint','/catalog',409,op='toggle',target='lab',rev=0)
        import time
        before=time.time()
        x=self.post('user','/sessions/1',rev=s['rev'],action='consent')
        self.assertAlmostEqual(x['deadline']-before,75,delta=2)
        self.post('endpoint','/catalog',op='toggle',target='lab',rev=1)
        res=self.client.get('/agent/1',headers={'Authorization':'Bearer '+lab.keys()['agent']})
        self.assertEqual(res.status_code,403)
        self.post('user','/sessions',description='无法打开',product='DeskLab')
        self.post('user','/sessions/2',403,rev=1,action='consent')

    def test_templates(self):
        self.post('tech','/catalog',op='template',rev=0,record={'title':'内部系统','answer':'确认浏览器范围'})
        self.post('user','/catalog',403,op='retire',target='1',rev=1)
        self.post('tech','/catalog',op='retire',target='1',rev=1)
