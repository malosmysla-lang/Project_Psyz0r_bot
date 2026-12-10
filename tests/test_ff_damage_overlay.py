from collections import deque
from dataclasses import replace
from pathlib import Path
import functools,importlib,json,sys,threading,types,unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'server/releases/ff-damage-20261210/plugins'))
from psyz_ff_policy import Snapshot,OneRoll,eligibility
from psyz_ff_pickups import NativeCursor
BASE=Snapshot(300000,0,8,1000,1400,(),(290000,),0)

class PolicyTest(unittest.TestCase):
 def test_exact_boundaries(self):
  for field,values in {'elapsed_ms':(240000,360000),'human_score':(7,10),'human_damage':(1300,1500)}.items():
   for value in values:
    with self.subTest(field=field,value=value):
     s=replace(BASE,**{field:value});s=replace(s,human_major_ms=(value-1000,) if field=='elapsed_ms' else s.human_major_ms)
     self.assertEqual(eligibility(s),'eligible')
 def test_strict_outside(self):
  for field,values in {'elapsed_ms':(239999,360001),'human_score':(6,11),'human_damage':(1299,1501),'bot_score':(-1,1)}.items():
   for value in values:
    with self.subTest(field=field,value=value):self.assertNotEqual(eligibility(replace(BASE,**{field:value})),'eligible')
 def test_zero_damage_not_infinite_advantage(self):self.assertEqual(eligibility(replace(BASE,bot_damage=0)),'undefined_damage_ratio')
 def test_exact_fraction_no_rounding(self):
  self.assertEqual(eligibility(replace(BASE,bot_damage=3,human_damage=4)),'eligible')
  self.assertNotEqual(eligibility(replace(BASE,bot_damage=3,human_damage=5)),'eligible')
 def test_control_window(self):
  self.assertEqual(eligibility(replace(BASE,bot_major_ms=(239999,))),'eligible')
  self.assertEqual(eligibility(replace(BASE,bot_major_ms=(240000,))),'bot_has_major_control')
  self.assertEqual(eligibility(replace(BASE,human_major_ms=(239999,))),'human_has_no_recent_major')
  self.assertEqual(eligibility(replace(BASE,human_major_ms=(240000,))),'eligible')
 def test_unknown_control_not_absence(self):self.assertEqual(eligibility(replace(BASE,coverage_since_ms=240001)),'incomplete_pickup_coverage')
 def test_invalid_sensor(self):
  for value in (True,1.0,None,'0'):
   with self.subTest(value=value):self.assertEqual(eligibility(replace(BASE,bot_score=value)),'invalid_sensor')
 def test_future_pickup_rejected(self):self.assertEqual(eligibility(replace(BASE,human_major_ms=(300001,))),'invalid_pickup_time')
 def test_one_roll_not_repeated(self):
  count=[0]
  def draw():count[0]+=1;return .625
  r=OneRoll()
  for _ in range(100):self.assertFalse(r.decide(draw))
  self.assertEqual(count[0],1)
 def test_probability_edge(self):
  self.assertTrue(OneRoll().decide(lambda:.6249999));self.assertFalse(OneRoll().decide(lambda:.625))
 def test_native_pickup_parser(self):
  cursor=object.__new__(NativeCursor);cursor.pickups=deque(maxlen=4096);cursor.latest_ms=None;cursor.coverage_since=None;cursor.updated_wall=0.;cursor.status='waiting'
  for line in ('PSYZ_CLOCK_PICKUP t=1000 entity=1 class=item_armor_body picker=2 nextthink=26000 source=engine_nextthink',
               'PSYZ_CLOCK_PICKUP t=2000 entity=2 class=item_health_mega picker=1 nextthink=37000 source=engine_nextthink',
               'PSYZ_CLOCK_PICKUP t=3000 entity=3 class=item_armor_combat picker=2 nextthink=28000 source=engine_nextthink'):
   cursor._line(line)
  self.assertEqual(len(cursor.pickups),2)
  cursor._line('player: PSYZ_CLOCK_PICKUP t=4000 entity=1 class=item_armor_body picker=2 nextthink=26000 source=engine_nextthink')
  self.assertEqual(len(cursor.pickups),2)
  cursor._line('PSYZ_V2_STRAFE slot=1 t=100 speed=300');self.assertEqual(len(cursor.pickups),0)

clock=[1000.];phase=['IN_PROGRESS'];client_commands=[]
bot=types.SimpleNamespace(id=1,steam_id=(0x01400001<<32)+1,name='^5Psy^6z0r',team='free',ip='bot',score=0,
 stats=types.SimpleNamespace(ping=0,damage_dealt=1000,time=300000))
opponent=types.SimpleNamespace(id=2,steam_id=76561198000000000,name='human',team='free',ip='192.0.2.1',score=8,
 stats=types.SimpleNamespace(ping=10,damage_dealt=1400,time=300000))
bot.kick=lambda reason:client_commands.append(('kick_bot',reason))
def delay(seconds):
 def decorator(fn):
  @functools.wraps(fn)
  def scheduled(*a,**k):return None
  return scheduled
 return decorator
class Cursor:
 def __init__(self,path):self.data={'latest_ms':400000,'coverage_since':100000,'updated_wall':1000.,'status':'live','pickups':((390000,2,'item_health_mega'),)}
 def snapshot(self):return self.data
 def reset(self):pass
 def close(self):pass
class Plugin:
 def __init__(self):
  self.values={'net_port':'28031','fs_homepath':'/tmp','qlx_psyzForfeitEnabled':'1','bot_minplayers':'0','sv_paused':'0','g_allowForfeit':'1'}
  self.game=types.SimpleNamespace(type_short='duel',state='in_progress');self.roster_players=[bot,opponent];self.messages=[]
  self.plugins={'psyz_chat':types.SimpleNamespace(say=lambda *a,**k:self.messages.append(a)),
                'pracc_psyz_character_voice':types.SimpleNamespace(before_forfeit=lambda:self.messages.append('voice'))}
  self.logger=types.SimpleNamespace(info=lambda *a:None)
 def get_cvar(self,k,cast=str):return cast(self.values[k]) if k in self.values else None
 def set_cvar(self,k,v):self.values[k]=v
 def set_cvar_once(self,k,v):self.values.setdefault(k,v)
 def add_hook(self,*a,**k):pass
 def add_command(self,*a,**k):pass
 def players(self):return list(self.roster_players)
_prior_minqlx=sys.modules.get('minqlx')
fake=types.ModuleType('minqlx');fake.Plugin=Plugin;fake.delay=delay;fake.next_frame=lambda f:f;fake.log_exception=lambda:None
fake.client_command=lambda slot,cmd:client_commands.append((slot,cmd));fake.get_configstring=lambda i:'\\g_gameState\\'+phase[0] if i==0 else '100000'
fake.player_info=lambda slot:types.SimpleNamespace(steam_id=bot.steam_id if slot==1 else opponent.steam_id)
fake.parse_variables=lambda s:dict(zip(s.split('\\')[1::2],s.split('\\')[2::2]))
sys.modules['minqlx']=fake
package=types.ModuleType('ff_candidate');package.__path__=[str(ROOT/'server/releases/ff-damage-20261210/plugins')];sys.modules['ff_candidate']=package
identity=types.ModuleType('ff_candidate.pracc_psyz_identity');identity.own_bot=lambda p:p.steam_id>>32==0x01400001 and 'Psy' in p.name
sys.modules[identity.__name__]=identity
mod=importlib.import_module('ff_candidate.pracc_psyz_forfeit')
if _prior_minqlx is None:sys.modules.pop('minqlx',None)
else:sys.modules['minqlx']=_prior_minqlx

class IntegrationTest(unittest.TestCase):
 def setUp(self):
  phase[0]='IN_PROGRESS';clock[0]=1000.;client_commands.clear();bot.score=0;opponent.score=8;bot.stats.damage_dealt=1000;opponent.stats.damage_dealt=1400
  self.cursor=patch.object(mod,'NativeCursor',Cursor);self.cursor.start();self.addCleanup(self.cursor.stop)
  self.t=patch.object(mod.time,'monotonic',side_effect=lambda:clock[0]);self.t.start();self.addCleanup(self.t.stop)
  self.p=mod.pracc_psyz_forfeit();self.p.guid='m';self.p.roster=((1,bot.steam_id),(2,opponent.steam_id));self.p.base_damage=(0,0);self.p.clock_verified=True
 def tick(self):
  with patch.object(mod.random,'random',return_value=.1):self.p.poll.__wrapped__(self.p)
 def execute(self):self.p.execute.__wrapped__(self.p,self.p.epoch,self.p.guid,self.p.roster)
 def test_selected_requests_native_no_kick(self):
  self.tick();self.assertTrue(self.p.pending);self.assertEqual(client_commands,[]);self.execute();self.assertEqual(client_commands,[(1,'forfeit')]);self.assertIn('voice',self.p.messages)
 def test_completed_result_then_leave(self):
  self.tick();self.execute();identity=self.p.result['bot'];phase[0]='POST_GAME';self.p.on_configstring(0,'\\g_gameState\\POST_GAME')
  self.p.consume({'TYPE':'MATCH_REPORT','DATA':{'MATCH_GUID':'m','ABORTED':False}},self.p.epoch)
  self.assertTrue(self.p.result['native_report_received']);self.p.leave_after_result.__wrapped__(self.p,identity,'m');self.assertEqual(client_commands[-1][0],'kick_bot')
 def test_aborted_result_no_leave(self):
  self.tick();self.execute();phase[0]='POST_GAME';self.p.consume({'TYPE':'MATCH_REPORT','DATA':{'MATCH_GUID':'m','ABORTED':True}},self.p.epoch)
  self.assertNotIn('bot_left_after_result',self.p.result)
 def test_comeback_during_voice_cancels(self):self.tick();bot.score=1;self.execute();self.assertEqual(client_commands,[])
 def test_zero_humans_never_ff(self):self.p.roster_players=[bot];self.tick();self.assertFalse(self.p.roll.checked)
 def test_bot_vs_bot_never_ff(self):
  self.p.roster_players=[bot,types.SimpleNamespace(id=3,steam_id=(0x01400001<<32)+3,team='free',ip='bot',name='Xaero',stats=types.SimpleNamespace(ping=0))];self.tick();self.assertFalse(self.p.roll.checked)
 def test_pause_no_roll(self):self.p.values['sv_paused']='1';self.tick();self.assertFalse(self.p.roll.checked)
 def test_stale_clock_no_roll(self):clock[0]=1003.;self.tick();self.assertFalse(self.p.roll.checked)
 def test_unverified_clock_no_roll(self):self.p.clock_verified=False;self.tick();self.assertFalse(self.p.roll.checked)
 def test_counter_reset_no_roll(self):self.p.base_damage=(1200,0);self.tick();self.assertFalse(self.p.roll.checked)
 def test_replaced_roster_no_roll(self):self.p.roster=((1,123),(2,opponent.steam_id));self.tick();self.assertFalse(self.p.roll.checked)
 def test_epoch_cancels_pending(self):self.tick();old=self.p.epoch;self.p._reset('test');self.p.execute.__wrapped__(self.p,old,'m',((1,bot.steam_id),(2,opponent.steam_id)));self.assertFalse(client_commands)
 def test_reconnected_bot_not_kicked_for_old_result(self):
  self.tick();self.execute();identity=self.p.result['bot'];phase[0]='POST_GAME';self.p.on_connect(bot);self.p.leave_after_result.__wrapped__(self.p,identity,'m');self.assertEqual(len(client_commands),1)
 def test_rejected_roll_is_final(self):
  with patch.object(mod.random,'random',return_value=.9):self.p.poll.__wrapped__(self.p)
  self.tick();self.assertFalse(self.p.roll.selected);self.assertEqual(client_commands,[])
 def test_range_escape_during_voice_cancels(self):self.tick();opponent.score=11;self.execute();self.assertEqual(client_commands,[])
 def test_only_confirmed_engine_bot(self):
  with patch.object(fake,'player_info',return_value=types.SimpleNamespace(steam_id=76561198000000000)):
   self.tick();self.assertFalse(self.p.roll.checked)

if __name__=='__main__':unittest.main(verbosity=2)
