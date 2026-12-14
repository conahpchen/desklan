import json,io,unittest,os
from unittest.mock import patch
import reasoning
@patch.dict(os.environ,{'DESK_MODEL':'contract-only'})
class Advisor(unittest.TestCase):
    sample={'description':'邮件故障','evidence':[{'id':1,'rows':[{'code':'ABC'}]}]}
    def run_response(self,content):
        raw=json.dumps({'choices':[{'message':{'content':json.dumps(content)}}]}).encode()
        with patch('urllib.request.OpenerDirector.open',return_value=io.BytesIO(raw)):
            return reasoning.advisory(self.sample)
    def test_invalid_reference(self):
        self.assertIn('退回',self.run_response(dict(refs=[2],hypotheses=['test']))['mode'])
    def test_no_actions(self):
        result=self.run_response(dict(refs=[1],hypotheses=['仅为猜想'],action='execute'))
        self.assertEqual(set(result),{'mode','hypotheses','refs'})
    def test_unreachable(self):
        with patch('urllib.request.OpenerDirector.open',side_effect=ConnectionRefusedError()):
            self.assertIn('退回',reasoning.advisory(self.sample)['mode'])
