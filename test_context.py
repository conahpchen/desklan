import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
import lab
import reasoning
import server


def result(*events):
    return {'status':'OK', 'events':list(events)}


def event(reason, user='A', rid='test01'):
    return dict(reason=reason, user=user, rid=rid)


class Investigation(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        previous = lab.root
        self.addCleanup(setattr,lab,'root',previous)
        lab.root = Path(temp.name)
        lab.setup()
        env = patch.dict(os.environ,{'DESK_MODEL':''})
        env.start()
        self.addCleanup(env.stop)
        self.client = TestClient(server.app)
        self.addCleanup(self.client.close)

    def post(self, path, role='tech', status=200, **data):
        response = self.client.post(path, headers={'Authorization':'Bearer '+lab.keys()[role]},json=data)
        self.assertEqual(response.status_code,status,response.text)
        return response.json()

    def report(self, **kw):
        return self.post('/sessions',**dict(dict(description='OA 返回 HTTP 403',subject='A',request_id='test01'),**kw))

    def observe(self,s,**kw):
        return self.post('/sessions/1/observations',rev=s['rev'],**kw)

    def test_tech_can_create_and_user_cannot_forge_confirmation(self):
        self.post('/sessions','user',403,description='OA 403',confirmed=['已检查'])
        self.post('/sessions','execute',403,description='OA 403')
        s=self.report(checks_done=['清缓存无效'],confirmed=['其他同事正常'])
        self.assertEqual(s['signals']['scope'],'疑似单人')
        self.assertEqual(s['context']['checks_done'],['清缓存无效'])

    def test_no_id_no_link(self):
        s=self.report(request_id='')
        self.assertEqual(s['route'],'identify')
        self.observe(s,gateway=result(event('RULE_BLOCK')),oa=result(),status=409)
        self.post('/sessions/1/context','user',403,rev=s['rev'],subject='A',request_id='test01')

    def test_same_user_old_request_and_wrong_user(self):
        s=self.report()
        t=self.observe(s,gateway=result(event('RULE_BLOCK',rid='old'),event('RULE_BLOCK',user='B')),oa=result())
        self.assertEqual(t['route'],'ask_endpoint')
        self.assertEqual(t['evidence'][0]['excluded'],2)
        self.assertNotIn('old',json.dumps(t['evidence']))

    def test_approval_order_and_cancel(self):
        s=self.observe(self.report(),gateway=result(),oa=result())
        ep=result(event('LOCAL_POLICY_DENY'))
        self.observe(s,endpoint=ep,status=409)
        t=self.post('/sessions/1',action='request_endpoint',rev=s['rev'])
        self.post('/sessions/1',action='allow_summary',rev=t['rev'],status=403)
        a=self.post('/sessions/1','user',action='allow_summary',rev=t['rev'])
        b=self.post('/sessions/1','user',action='cancel',rev=a['rev'])
        self.observe(b,endpoint=ep,status=409)

    def test_failed_source_is_not_no_match(self):
        for n,reason in enumerate(['TIMEOUT','DATA_LOST','NOT_ENABLED','PARTIAL','ACCESS_DENIED'],1):
            s=self.report()
            row=self.post(f'/sessions/{n}/observations',rev=s['rev'],gateway=result(),oa={'status':reason})
            self.assertEqual(row['route'],'unavailable')

    def test_ambiguous_forward_only(self):
        t=self.observe(self.report(),gateway=result(event('FORWARD')),oa=result())
        self.assertEqual(t['route'],'inconclusive')

    def test_wrong_source_and_bad_roles(self):
        s=self.report()
        self.observe(s,gateway=result(event('ROLE_REQUIRED')),oa=result(),status=422)
        self.observe(s,gateway=result(),oa=result(),role='user',status=403)
        self.observe(s,gateway=result(),oa=result(),endpoint=result(),status=422)
        self.observe(s,gateway=result(),oa={'status':'OK'},status=422)

    def test_replay_and_unsupported_write_rejected(self):
        s=self.report()
        t=self.observe(s,gateway=result(event('RULE_BLOCK')),oa=result())
        self.observe(s,gateway=result(),oa=result(),status=409)
        self.assertNotIn('plan',t)
        for role,action in [('user','consent'),('tech','retry'),('backend','approve'),('execute','execute')]:
            self.post('/sessions/1',role,403,rev=t['rev'],action=action)

    def test_new_round_does_not_reuse_old_records(self):
        s=self.observe(self.report(),gateway=result(event('RULE_BLOCK')),oa=result())
        a=self.post('/sessions/1/context',rev=s['rev'],subject='A',request_id='new')
        self.assertEqual(a['refs'],[])
        t=self.observe(a,gateway=result(event('FORWARD',rid='new')),oa=result(event('ROLE_REQUIRED',rid='new')))
        self.assertEqual(t['route'],'role')
        self.assertEqual(t['refs'],[3,4])
        self.assertEqual([v['id'] for v in reasoning.model_input(t)['evidence']],[3,4])

    def test_hint_not_proof_and_no_identifier_leakage(self):
        s=self.report(description='OA 403 Chrome 和 Edge 均失败。已清缓存和重启，无效。',engineer_hint='怀疑终端 DLP token=private123')
        self.assertNotIn('private123',str(s))
        t=self.observe(s,gateway=result(event('FORWARD')),oa=result(event('ROLE_REQUIRED')))
        self.assertEqual(t['route'],'role')
        payload=reasoning.model_input(t)
        self.assertNotIn('test01',str(payload))
        self.assertIn('DLP',payload['unverified_hint'])
        self.assertEqual(payload['facts']['browsers'],['Chrome','Edge'])
        self.assertIn('缓存',payload['completed'])

    def test_no_probe_on_timeout_or_ambiguous_symptoms(self):
        s=self.report(description='OA 多人访问超时，代理变更')
        self.assertEqual(s['route'],'shared')
        t=self.report(description='OA 403，另一次访问超时')
        self.assertEqual(t['route'],'clarify')
        self.post('/sessions/1/observations',rev=s['rev'],gateway=result(),oa=result(),status=409)

    def test_blank_initial_report_can_be_supplemented(self):
        s=self.report(description='OA 打不开')
        self.assertEqual(s['route'],'clarify')
        t=self.post('/sessions/1/context',rev=s['rev'],subject='A',request_id='test01',confirmed=['HTTP 403'])
        self.assertEqual(t['route'],'backend')

    def test_uncertainty_negation_and_shared_impact(self):
        for description, route in [('OA 打不开，怀疑 HTTP 403','clarify'),
                                   ('OA 不是 403，访问超时','connectivity'),
                                   ('多人 OA 请求返回 403','shared')]:
            self.assertEqual(self.report(description=description)['route'],route)

    def test_random_identifiers_and_event_order(self):
        import random, secrets
        for n in range(1,21):
            user=secrets.token_hex(4)
            rid=secrets.token_hex(8)
            s=self.report(subject=user,request_id=rid,engineer_hint='网关拒绝')
            rows=[event('RULE_BLOCK',user,'wrong'),event('FORWARD',user,rid),event('RULE_BLOCK','other',rid)]
            random.SystemRandom().shuffle(rows)
            t=self.post(f'/sessions/{n}/observations',rev=s['rev'],gateway=result(*rows),
                        oa=result(event('ROLE_REQUIRED',user,rid)))
            self.assertEqual(t['route'],'role')
            self.assertEqual(t['evidence'][0]['excluded'],2)
