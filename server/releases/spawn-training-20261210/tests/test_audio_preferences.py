"""Reproduce real Plugin.db behavior, including qlx_database=none."""
from pathlib import Path
import importlib,sys,types,unittest
ROOT=Path(__file__).resolve().parents[1]

class AudioPreferenceTests(unittest.TestCase):
 def setUp(self):
  self.previous=sys.modules.get('minqlx');self.flag=True;self.errors=0;self.sent=[];self.db_reads=0;outer=self
  self.human=types.SimpleNamespace(id=1,steam_id=76561198000000001,name='Player',team='free',score=0)
  self.bot=types.SimpleNamespace(id=0,steam_id=0x0140000100000005,name='^5Psy^6z0r',team='free',score=0)
  class Redis:
   def __init__(s,plugin):pass
   def get_flag(s,*a,**k):
    outer.db_reads+=1
    if isinstance(outer.flag,Exception):raise outer.flag
    return outer.flag
  class Plugin:
   database=None
   def __init__(s):
    s.values={'net_port':'28031'};s.game=types.SimpleNamespace(type_short='duel',map='bloodrun',factory='duel',state='in_progress');s.plugins={'pracc_voice_events':types.SimpleNamespace(native_audio_busy=lambda:False,reserve_command_audio=lambda *a:None)};s.logger=types.SimpleNamespace(info=lambda *a:None)
   @property
   def db(s):
    if s.database is None:raise RuntimeError('Plugin does not have a database driver')
    if not hasattr(s,'_driver'):s._driver=s.database(s)
    return s._driver
   def get_cvar(s,k,t=str):
    v=s.values.get(k)
    return v=='1' if t is bool else (t(v) if v is not None else None)
   def set_cvar_once(s,k,v):s.values.setdefault(k,v)
   def add_command(s,*a,**k):pass
   def add_hook(s,*a,**k):pass
   def players(s):return [outer.bot,outer.human]
   def play_sound(s,path,p):outer.sent.append((path,p.id));return True
  m=types.ModuleType('minqlx');m.Plugin=Plugin;m.database=types.SimpleNamespace(Redis=Redis);m.PRI_LOWEST=5;m.next_frame=lambda f:f;m.delay=lambda *a:(lambda f:f);m.get_configstring=lambda i:r'\g_gameState\IN_PROGRESS';m.parse_variables=lambda s:dict(zip(s.split('\\')[1::2],s.split('\\')[2::2]));m.log_exception=lambda:setattr(self,'errors',self.errors+1);sys.modules['minqlx']=m
  pkg=types.ModuleType('audio_pref_test_pkg');pkg.__path__=[str(ROOT/'overlay')];sys.modules[pkg.__name__]=pkg
  identity=types.ModuleType(pkg.__name__+'.pracc_psyz_identity');identity.own_bot=lambda p:p is self.bot;sys.modules[identity.__name__]=identity
  self.main=importlib.import_module(pkg.__name__+'.pracc_voice_events').pracc_voice_events()
  self.char=importlib.import_module(pkg.__name__+'.pracc_psyz_character_voice').pracc_psyz_character_voice();self.char.guid='m'
 def tearDown(self):
  for name in list(sys.modules):
   if name=='audio_pref_test_pkg' or name.startswith('audio_pref_test_pkg.'):sys.modules.pop(name,None)
  if self.previous is None:sys.modules.pop('minqlx',None)
  else:sys.modules['minqlx']=self.previous
 def test_glhf_reads_preferences_with_global_driver_disabled(self):
  self.assertEqual(self.main.emit_cue('glhf','one')['status'],'sent');self.assertEqual(len(self.sent),1);self.assertEqual(self.db_reads,1);self.assertEqual(self.errors,0)
 def test_glhf_opt_out_preserved(self):
  self.flag=False;self.assertEqual(self.main.emit_cue('glhf','one')['status'],'no_listeners');self.assertFalse(self.sent)
 def test_glhf_preference_failure_does_not_bypass(self):
  self.flag=RuntimeError('offline');self.assertEqual(self.main.emit_cue('glhf','one')['status'],'no_listeners');self.assertFalse(self.sent);self.assertEqual(self.errors,1)
 def test_visor_reads_preferences_with_global_driver_disabled(self):
  self.assertEqual(self.char.emit_event('forfeit',('test',)),'sent');self.assertEqual(len(self.sent),1);self.assertEqual(self.errors,0)
 def test_visor_opt_out_preserved(self):
  self.flag=False;self.assertEqual(self.char.emit_event('forfeit',('test',)),'no_listeners');self.assertFalse(self.sent)
 def test_visor_preference_failure_does_not_bypass(self):
  self.flag=RuntimeError('offline');self.assertEqual(self.char.emit_event('forfeit',('test',)),'no_listeners');self.assertFalse(self.sent)
 def test_chat_hook_does_not_return_unrecognized_dictionary(self):
  self.assertIsNone(self.main.on_chat(self.human,'gl hf','chat'));self.assertEqual(len(self.sent),1)

if __name__=='__main__':unittest.main(verbosity=2)
