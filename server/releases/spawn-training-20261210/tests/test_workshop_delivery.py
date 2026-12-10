from pathlib import Path
import importlib.util,sys,types,unittest
ROOT=Path(__file__).resolve().parents[1]

class WorkshopTests(unittest.TestCase):
 def setUp(self):
  self.previous=sys.modules.get('minqlx');self.value='';self.refs=['3847304914','3848929280','691078677','3849170539','3853704118'];self.hooks=[];outer=self
  class Plugin:
   game=True;logger=types.SimpleNamespace(info=lambda *a:None)
   def add_hook(s,*a,**k):outer.hooks.append(a[0])
   def set_cvar_once(s,*a):pass
   @staticmethod
   def get_cvar(*a):return outer.refs
  m=types.ModuleType('minqlx');m.Plugin=Plugin;m.next_frame=lambda f:f;m.PRI_LOWEST=5;m.get_configstring=lambda i:self.value;m.set_configstring=lambda i,v:setattr(self,'value',v);sys.modules['minqlx']=m
  s=importlib.util.spec_from_file_location('workshop_test_module',ROOT/'overlay/workshop.py');self.mod=importlib.util.module_from_spec(s);s.loader.exec_module(self.mod);self.plugin=self.mod.workshop()
 def tearDown(self):
  if self.previous is None:sys.modules.pop('minqlx',None)
  else:sys.modules['minqlx']=self.previous
 def test_initial_loading_repairs_empty(self):self.assertEqual(self.value.split(),self.refs)
 def test_same_map_restart_empty_cs_repaired(self):self.assertEqual(self.plugin.on_configstring(715,'').split(),self.refs)
 def test_other_map_workshop_is_retained(self):self.assertEqual(self.plugin.on_configstring(715,'733837124 ').split(),['733837124']+self.refs)
 def test_idempotent_no_recursion(self):self.assertIsNone(self.plugin.on_configstring(715,self.value))
 def test_dedup_and_invalid_items(self):self.assertEqual(self.mod.merge_references('12 12 13 ',['13','14','-1','abc','0','1;quit','9'*40]),'12 13 14 ')
 def test_other_configstrings_untouched(self):self.assertIsNone(self.plugin.on_configstring(0,'foo'))
 def test_new_game_map_and_config_hooks_registered(self):self.assertEqual(set(self.hooks),{'new_game','map','set_configstring'})

if __name__=='__main__':unittest.main(verbosity=2)
