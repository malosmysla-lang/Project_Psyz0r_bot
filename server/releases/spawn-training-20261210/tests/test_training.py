import importlib.util
from pathlib import Path
import sys,types,unittest
ROOT=Path(__file__).resolve().parents[1]
PLUGINS=ROOT/'overlay' if (ROOT/'overlay/pracc_psyz_training.py').exists() else ROOT/'candidate-plugins'
def load(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
policy=load('training_policy_test',PLUGINS/'psyz_training_policy.py')

class PolicyTests(unittest.TestCase):
 def test_first_offer_at_five_zero_and_once(self):
  t=policy.OfferTracker();t.start('m')
  self.assertEqual([t.kill('m',i,True,i,0) for i in range(1,11)],[False]*4+[True]+[False]*5)
 def test_two_confirmed_events_not_just_changed_score(self):
  t=policy.OfferTracker();t.start('m');self.assertFalse(t.kill('m',1,True,10,0));self.assertTrue(t.kill('m',2,True,11,0))
 def test_repeated_start_cannot_rearm(self):
  t=policy.OfferTracker();t.start('m');t.kill('m',1,True,5,0);self.assertTrue(t.kill('m',2,True,6,0));self.assertFalse(t.start('m'));self.assertFalse(t.kill('m',3,True,7,0))
 def test_new_match_resets(self):
  t=policy.OfferTracker();t.start('m');t.kill('m',1,True,5,0);t.kill('m',2,True,6,0);self.assertTrue(t.start('next'));self.assertFalse(t.offered)
 def test_human_answer_resets_streak_but_later_pressure_can_offer(self):
  t=policy.OfferTracker();t.start('m');t.kill('m',1,True,4,0);t.kill('m',2,False,4,1)
  self.assertFalse(t.kill('m',3,True,5,1));self.assertTrue(t.kill('m',4,True,6,1))
 def test_duplicate_and_stale_events(self):
  t=policy.OfferTracker();t.start('m');self.assertFalse(t.kill('old',1,True,10,0));self.assertFalse(t.kill('m',1,True,5,0));self.assertFalse(t.kill('m',1,True,5,0));self.assertEqual(t.bot_streak,1)
 def test_invalid_guid_and_scores(self):
  t=policy.OfferTracker();self.assertFalse(t.start(None));self.assertFalse(t.start(''));t.start('m');self.assertFalse(t.kill('m',1,True,'5',0));self.assertFalse(t.kill('m',1,True,True,0))
 def test_small_lead_does_not_offer(self):
  t=policy.OfferTracker();t.start('m');self.assertFalse(any(t.kill('m',i,True,i,i-3) for i in range(4,15)))
 def test_label_owner_four_zones(self):
  for p,expected in [((1232,-1312,280.125),1),((-640,-848,408),2),((240,-1136,272),3),((1120,224,88),4)]:self.assertEqual(policy.spawn_label(p)['zone'],expected)
 def test_all_ten_bsp_spawns_have_names(self):
  for row in policy.SPAWNS:self.assertEqual(policy.spawn_label(row[0])['name'],row[2])
 def test_unknown_point_and_invalid_input(self):
  for p in [(10000,0,0),None,[],(1,2),(float('nan'),0,0),(float('inf'),0,0),'abc']:self.assertIsNone(policy.spawn_label(p))

class AdapterTests(unittest.TestCase):
 def setUp(self):
  self.old={n:sys.modules.get(n) for n in ['minqlx','training_test_pkg','training_test_pkg.pracc_psyz_identity','training_test_pkg.pracc_native_kill','training_test_pkg.psyz_training_policy','training_test_pkg.pracc_psyz_training']}
  self.cv={'net_port':'28031','qlx_psyzSpawnTrainingNativeVersion':'20261210.1','qlx_psyzForfeitEnabled':'1','qlx_psyzTrainingEpoch':'0'};self.messages=[];outer=self
  self.bot=types.SimpleNamespace(id=0,steam_id=0x0140000100000005,name='^5Psy^6z0r',team='free',score=0,stats=types.SimpleNamespace(ping=0));self.bot.position=lambda:(1232,-1312,280)
  self.person=types.SimpleNamespace(id=1,steam_id=76561198000000001,name='Player',team='free',score=0,stats=types.SimpleNamespace(ping=30));self.person.tell=lambda t:self.messages.append(t);self.roster=[self.bot,self.person]
  class Plugin:
   def __init__(s):s.game=types.SimpleNamespace(type_short='duel',map='bloodrun',state='in_progress');s.logger=types.SimpleNamespace(info=lambda *a:None)
   def get_cvar(s,n,t=str):return t(outer.cv.get(n,''))
   def set_cvar(s,n,v):outer.cv[n]=str(v)
   def set_cvar_once(s,n,v):outer.cv.setdefault(n,str(v))
   def add_command(s,*a,**k):pass
   def add_hook(s,*a,**k):pass
   def players(s):return list(outer.roster)
   def msg(s,t):outer.messages.append(t)
  fake=types.ModuleType('minqlx');fake.Plugin=Plugin;fake.next_frame=lambda f:f;fake.player_info=lambda slot:next((types.SimpleNamespace(steam_id=p.steam_id) for p in self.roster if p.id==slot),None);sys.modules['minqlx']=fake
  pkg=types.ModuleType('training_test_pkg');pkg.__path__=[];sys.modules[pkg.__name__]=pkg
  ident=types.ModuleType(pkg.__name__+'.pracc_psyz_identity');ident.own_bot=lambda p:p.name=='^5Psy^6z0r';sys.modules[ident.__name__]=ident
  load(pkg.__name__+'.psyz_training_policy',PLUGINS/'psyz_training_policy.py')
  load(pkg.__name__+'.pracc_native_kill',ROOT/'overlay/pracc_native_kill.py')
  self.mod=load(pkg.__name__+'.pracc_psyz_training',PLUGINS/'pracc_psyz_training.py');self.mod.mapped_native_sha=lambda:self.mod.EXPECTED_NATIVE_SHA
  self.plugin=self.mod.pracc_psyz_training()
 def tearDown(self):
  for n,m in self.old.items():
   if m is None:sys.modules.pop(n,None)
   else:sys.modules[n]=m
 def command(self,text='on',person=None):self.plugin.command(person or self.person,['!training',text],None)
 def test_on_and_off_restores_exact_ff_and_native_cvars(self):
  self.command();self.assertTrue(self.plugin.mode);self.assertEqual(self.cv['qlx_psyzSpawnTraining'],'1');self.assertEqual(self.cv['qlx_psyzForfeitEnabled'],'0');self.assertEqual(self.cv['qlx_psyzTrainingOwner'],str(self.person.steam_id));self.command('off');self.assertFalse(self.plugin.mode);self.assertEqual(self.cv['qlx_psyzForfeitEnabled'],'1');self.assertEqual(self.cv['qlx_psyzSpawnTraining'],'0')
 def test_preexisting_ff_disabled_stays_disabled(self):
  self.cv['qlx_psyzForfeitEnabled']='0';self.command();self.command('off');self.assertEqual(self.cv['qlx_psyzForfeitEnabled'],'0')
 def test_native_unverified_no_changes(self):
  self.plugin.native_sha='wrong';self.command();self.assertFalse(self.plugin.mode);self.assertEqual(self.cv['qlx_psyzForfeitEnabled'],'1')
 def test_native_hooks_not_ready_no_changes(self):
  self.cv['qlx_psyzSpawnTrainingNativeVersion']='0';self.command();self.assertFalse(self.plugin.mode)
 def test_spectator_cannot_enable(self):
  self.person.team='spectator';self.command();self.assertFalse(self.plugin.mode)
 def test_two_bots_or_third_player_cannot_enable(self):
  self.roster.append(types.SimpleNamespace(**{**vars(self.person),'id':2,'steam_id':76561197961758498}));self.command();self.assertFalse(self.plugin.mode)
 def test_countdown_refuses(self):
  self.plugin.game.state='countdown';self.command();self.assertFalse(self.plugin.mode)
 def test_disconnect_and_team_change_restore(self):
  self.command();self.plugin.disconnect(self.person);self.assertFalse(self.plugin.mode);self.assertEqual(self.cv['qlx_psyzForfeitEnabled'],'1');self.command();self.person.team='spectator';self.plugin.team_switch(self.person,'free','spectator');self.assertFalse(self.plugin.mode)
 def test_map_and_unload_restore(self):
  self.command();self.plugin.map_changed();self.assertFalse(self.plugin.mode);self.command();self.plugin.unload(self.plugin);self.assertFalse(self.plugin.mode)
 def test_normal_mode_does_not_send_spawn_hint(self):
  self.plugin.spawn(self.bot);self.assertFalse(self.messages)
 def test_training_spawn_hint_and_unknown_are_honest(self):
  self.command();self.messages.clear();self.plugin.spawn(self.bot);self.assertIn('Рокет',self.messages[-1]);self.bot.position=lambda:(9000,9000,9000);self.plugin.spawn(self.bot);self.assertIn('не подписанной',self.messages[-1])
 def test_changed_bot_identity_disables(self):
  self.command();self.bot.steam_id+=1;self.plugin.spawn(self.bot);self.assertFalse(self.plugin.mode)
 def kill(self,i,warmup=False,human=False):
  self.bot.score=i
  a={'BOT':True,'STEAM_ID':'0','NAME':'Psyz0r'};b={'BOT':False,'STEAM_ID':str(self.person.steam_id),'NAME':'Player'}
  self.plugin.stats({'TYPE':'PLAYER_KILL','DATA':{'MATCH_GUID':'m','TIME':i*10,'WARMUP':warmup,'SUICIDE':False,'TEAMKILL':False,'MOD':'ROCKET','KILLER':b if human else a,'VICTIM':a if human else b}})
 def test_public_offer_five_zero_once(self):
  self.plugin.stats({'TYPE':'MATCH_STARTED','DATA':{'MATCH_GUID':'m'}})
  for i in range(1,11):self.kill(i)
  self.assertEqual(sum('тяжело выбраться' in m for m in self.messages),1)
 def test_no_offer_for_warmup_stale_or_training(self):
  self.plugin.stats({'TYPE':'MATCH_STARTED','DATA':{'MATCH_GUID':'m'}})
  for i in range(1,6):self.kill(i,warmup=True)
  self.assertFalse(self.messages);self.command();self.messages.clear()
  for i in range(6,11):self.kill(i)
  self.assertFalse(self.messages)
 def test_small_lead_after_human_frag_does_not_offer(self):
  self.plugin.stats({'TYPE':'MATCH_STARTED','DATA':{'MATCH_GUID':'m'}});self.kill(1,human=True)
  for i in range(2,12):self.person.score=i-3;self.kill(i)
  self.assertFalse(self.messages)

if __name__=='__main__':unittest.main(verbosity=2)
