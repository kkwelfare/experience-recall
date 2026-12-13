import unittest,sys,json,importlib.util,tempfile
from pathlib import Path
P=Path(__file__).resolve().parent
import os
external=os.environ.get('JEV_SOURCE')
if external:
 sys.path.insert(0,str(Path(external).resolve()))
 import test_revision_notes as fixture
spec=importlib.util.spec_from_file_location('exp_test',P/'__init__.py');mod=importlib.util.module_from_spec(spec);sys.modules['exp_test']=mod;spec.loader.exec_module(mod)
@unittest.skipUnless(external, 'Set JEV_SOURCE for revision integration tests')
class Test(unittest.TestCase):
 def setUp(self):
  c=self.c=fixture.RevisionTests('test_isolation');c.setUp();self.addCleanup(c.doCleanups)
  self.a=mod.Learning(c.store.path.parent/'ratings.sqlite3');self.a.host(**c.host)
  self.scope=dict(change=['手首'],preserve=['肘','指'],basis='v1 trial')
  self.first=self.runcheck('v2',**self.scope,checks=[self.obs('手首','pass'),self.obs('肘','fail')]);self.token=self.first['experience']['receipt']
 def obs(self,p,v):return dict(part=p,method='video',result=v,evidence='frame 25 '+p)
 def runcheck(self,v,**args):
  args['candidate']=v;r=self.c.call(**args);self.assertTrue(r['ok']);q=self.a.transform(tool_name='request_goal_revision',args={**self.c.key,**args},result=json.dumps(r),**self.c.host)
  if q:
   data=json.loads(q);self.assertEqual({k:v for k,v in data.items() if k!='experience'},r);return data
  return r
 def rate(self,id,out='changed',lesson='sequence',turn='t'):
  return json.loads(self.a.evaluate(dict(receipt=self.token,lesson=lesson,check_id=id,outcome=out),session_id='s',turn_id=turn))['ok']
 def later(self,v='v3'):return list(self.runcheck(v,**self.scope,checks=[self.obs('手首','pass')])['experience']['lessons'])
 def test_feedback(self):
  self.assertEqual(self.first['decision_context']['review_parts'],['肘','指']);self.assertFalse(self.a.path.exists());self.assertEqual(self.later(),['coverage','sequence'])
  self.assertFalse(self.rate(self.first['active_ids']['肘'][0]));r=self.runcheck('v2',checks=[self.obs('指','fail')]);ref=r['active_ids']['指'][0]
  self.assertFalse(self.rate(ref,turn='other'));self.assertTrue(self.rate(ref));self.assertFalse(self.rate(ref));self.assertEqual(self.later('v4'),['sequence','coverage']);self.assertNotIn('手首'.encode(),self.a.path.read_bytes())
 def test_negative(self):
  r=self.runcheck('v2',checks=[self.obs('指','pass')]);self.assertTrue(self.rate(r['active_ids']['指'][0],'irrelevant'));self.assertEqual(self.later(),['coverage'])
 def test_neutral(self):
  r=self.runcheck('v2',checks=[self.obs('指','pass')]);self.assertTrue(self.rate(r['active_ids']['指'][0],'no_effect'));self.assertEqual(self.later(),['coverage','sequence'])
 def test_missing(self):
  r=self.runcheck('v5',change=['手首'],preserve=['口形'],basis='trial',checks=[self.obs('手首','pass')]);self.token=r['experience']['receipt'];r=self.runcheck('v5',checks=[self.obs('口形','fail')]);self.assertTrue(self.rate(r['active_ids']['口形'][0],'missing','mouth'));self.assertIn('mouth',self.runcheck('v6',change=['手首'],preserve=['口形'],basis='trial',checks=[self.obs('手首','pass')])['experience']['lessons'])
 def test_isolation(self):
  r=self.runcheck('v3',**self.scope,checks=[self.obs('指','fail')]);self.assertFalse(self.rate(r['active_ids']['指'][0]));self.assertNotIn('experience',self.runcheck('v4',**self.scope,checks=[self.obs(p,'pass') for p in ['手首','肘','指']]))
  self.assertIsNone(self.a.transform(tool_name='other',result='{}',**self.c.host));self.assertIsNone(self.a.transform(tool_name='request_goal_revision',result='bad',**self.c.host));self.assertNotIn('experience',self.runcheck('v3',**dict(self.scope,basis='new')))
 def test_review(self):self.assertEqual(self.runcheck('v2')['experience']['phase'],'review')
