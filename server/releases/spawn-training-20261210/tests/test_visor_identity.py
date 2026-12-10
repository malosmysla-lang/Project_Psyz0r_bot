from pathlib import Path
import importlib.util,json,sys,types,unittest
ROOT=Path(__file__).resolve().parents[1]
class IdentityTests(unittest.TestCase):
 def setUp(self):
  self.prev=sys.modules.get('minqlx');self.p=types.SimpleNamespace(id=0,steam_id=0x0140000100000005,name='^5Psy^6z0r',clan='^7(v2.0.8)');outer=self
  class Plugin:
   def __init__(s):s.logger=types.SimpleNamespace(warning=lambda *a:None)
   def get_cvar(s,*a):return '28031'
   def set_cvar(s,*a):pass
   def add_command(s,*a):pass
   def add_hook(s,*a,**k):pass
   def players(s):return [outer.p]
   def player(s,i):return outer.p if i==0 else None
  m=types.ModuleType('minqlx');m.Plugin=Plugin;m.delay=lambda *a:(lambda f:f);m.PRI_LOWEST=5;m.NonexistentPlayerError=RuntimeError;m.parse_variables=lambda s,**k:dict(zip(s.split('\\')[1::2],s.split('\\')[2::2]));sys.modules['minqlx']=m
  spec=importlib.util.spec_from_file_location('identity_test',ROOT/'overlay/pracc_psyz_identity.py');self.mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.mod);self.mod.mapped_build=lambda:('F01-C+SpawnTraining-pilot','test-sha');self.x=self.mod.pracc_psyz_identity()
 def tearDown(self):
  if self.prev is None:sys.modules.pop('minqlx',None)
  else:sys.modules['minqlx']=self.prev
 def value(self,model='sarge'):return '\\n\\Psyz0r\\cn\\^7(v2.0.8)\\xcn\\^7(v2.0.8)\\model\\'+model+'\\hmodel\\'+model
 def test_visor_body_and_head_with_tag_already_correct(self):
  result=self.x.on_configstring(529,self.value());fields=sys.modules['minqlx'].parse_variables(result);self.assertEqual(fields['model'],'visor');self.assertEqual(fields['hmodel'],'visor');self.assertEqual(fields['n'],'Psyz0r');self.assertEqual(self.x.version,'v2.0.8')
 def test_idempotent(self):self.assertIsNone(self.x.on_configstring(529,self.value('visor')))
 def test_human_same_name_not_changed(self):self.p.steam_id=76561198000000001;self.assertIsNone(self.x.on_configstring(529,self.value()))
 def test_stock_xaero_not_changed(self):self.p.name='Xaero [skill 5]';self.assertIsNone(self.x.on_configstring(529,self.value()))
 def test_other_index_not_changed(self):self.assertIsNone(self.x.on_configstring(715,self.value()))
if __name__=='__main__':unittest.main(verbosity=2)
