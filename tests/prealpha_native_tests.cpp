#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cstddef>
#include <cmath>
#include <stdexcept>
#include <iostream>
#include <array>
#include <vector>
// A small ABI-independent world. Retail ABI is separately fingerprinted on Linux.
enum {STAT_HEALTH,STAT_HOLDABLE_ITEM,STAT_RUNE,STAT_WEAPONS,STAT_ARMOR};
struct usercmd_t {int serverTime,buttons,angles[3];unsigned char weapon;signed char forwardmove,rightmove,upmove;};
struct playerState_t {float origin[3],velocity[3],viewangles[3];int delta_angles[3],stats[18],ammo[16],groundEntityNum,weapon,weaponTime,pm_type;};
struct Client {playerState_t ps;struct {usercmd_t cmd;char netname[40];} pers;};
struct gitem_t {const char *classname,*pickup_name;int giTag;};
struct gentity_t {int inuse,health,nextthink;struct {int number,modelindex;} s;struct {int svFlags,contents;float currentOrigin[3];} r;gitem_t *item;Client *client;};
struct trace_t {};
struct cvar_t {int integer;const char *string;};
static gentity_t world[1024];static gentity_t *g_entities=world;
static unsigned char game_memory[0x2d8010],imports_memory[0x600];static void *qagame=game_memory;
static cvar_t enabled{1,"1"},mapvar{0,"bloodrun"},testvar{1,"1"},portvar{27961,"27961"};
static cvar_t openingvar{0,"0"},phasevar{0,"PRE_GAME"};
static cvar_t combatvar{0,"0"},aimvar{0,"0"};
static cvar_t preparevar{0,"0"};
static cvar_t timervar{0,"0"};
static cvar_t v2var{0,"0"},v2lab{0,"0"},v2mask{0,"0"},v2probe{0,"0"};
static cvar_t v2strafe{0,"0"};
static cvar_t v2spin{0,"0"},v2spinprobe{0,"0"};
static cvar_t v2moveprobe{0,"0"},trainingvar{0,"0"},trainingslot{-1,"-1"},walktrace{0,"0"};
#define Cvar_FindVar Legacy_FindVar
static cvar_t *Cvar_FindVar(const char *name){return !strcmp(name,"qlx_psyzItemTiming")?&timervar:!strcmp(name,"qlx_psyzLoadoutPreparation")?&preparevar:!strcmp(name,"qlx_psyzAimHumanize")?&aimvar:!strcmp(name,"qlx_psyzGroundCombat")?&combatvar:!strcmp(name,"qlx_psyzOpening")?&openingvar:!strcmp(name,"g_gameState")?&phasevar:!strcmp(name,"qlx_psyzPreAlpha")?&enabled:!strcmp(name,"mapname")?&mapvar:!strcmp(name,"qlx_psyzTestInstance")?&testvar:!strcmp(name,"net_port")?&portvar:nullptr;}
static int Hook(void*,void(*)(gentity_t*,gentity_t*,trace_t*),void*){return 0;}
#undef Cvar_FindVar
static cvar_t *Cvar_FindVar(const char *name){
 if(!strcmp(name,"qlx_psyzV2"))return &v2var;
 if(!strcmp(name,"qlx_psyzV2Lab"))return &v2lab;
 if(!strcmp(name,"qlx_psyzV2JumpMask"))return &v2mask;
 if(!strcmp(name,"qlx_psyzV2JumpProbe"))return &v2probe;
 if(!strcmp(name,"qlx_psyzV2Strafe"))return &v2strafe;
 if(!strcmp(name,"qlx_psyzV2Spin"))return &v2spin;
 if(!strcmp(name,"qlx_psyzV2SpinProbe"))return &v2spinprobe;
 if(!strcmp(name,"qlx_psyzV2MoveProbe"))return &v2moveprobe;
 if(!strcmp(name,"qlx_psyzSpawnTraining"))return &trainingvar;
 if(!strcmp(name,"qlx_psyzTrainingSlot"))return &trainingslot;
 if(!strcmp(name,"qlx_psyzV2WalkTrace"))return &walktrace;
 return Legacy_FindVar(name);
}
#include "../adapter/native/psyz_prealpha.h"
static void check(bool v,const char *message){if(!v)throw std::runtime_error(message);}
static unsigned char pushed[64];
static int pop_calls,push_calls;
static int top_valid;static unsigned char top_goal[64];
static bool stacked_goals;
static std::vector<std::array<unsigned char,64>> goal_stack;
static void pop(int){pop_calls++;if(stacked_goals){if(!goal_stack.empty())goal_stack.pop_back();}else top_valid=0;}
static void push(int,void *p){push_calls++;memcpy(pushed,p,64);if(stacked_goals){std::array<unsigned char,64> entry;memcpy(entry.data(),p,64);goal_stack.push_back(entry);}else{memcpy(top_goal,p,64);top_valid=1;}}
static int registry_ready;static unsigned char late_goal[64];
static int get_top(int,void *out){
 if(stacked_goals){if(goal_stack.empty())return 0;memcpy(out,goal_stack.back().data(),64);return 1;}
 if(top_valid)memcpy(out,top_goal,64);return top_valid;
}
static int get_item(int cursor,const char *name,void *out){
 if(registry_ready && cursor<0 && !strcmp(name,"Heavy Armor")){memcpy(out,late_goal,64);return 1;}
 return -1;
}
static Client client;
static gitem_t red{"item_armor_body","Heavy Armor",0},mega{"item_health_mega","Mega Health",0};
static void reset(){
 memset(world,0,sizeof(world));memset(&client,0,sizeof(client));Psyz_PreAlphaReset();enabled.integer=1;
 v2var.integer=v2lab.integer=v2mask.integer=v2probe.integer=0;
 v2strafe.integer=top_valid=0;
 v2spin.integer=v2spinprobe.integer=0;
 v2moveprobe.integer=trainingvar.integer=walktrace.integer=0;trainingslot.integer=-1;
 pop_calls=push_calls=0;
 stacked_goals=false;goal_stack.clear();
 openingvar.integer=0;phasevar.string="PRE_GAME";portvar.integer=27961;
 registry_ready=0;combatvar.integer=0;aimvar.integer=0;preparevar.integer=0;timervar.integer=0;
 world[0].client=&client;world[0].inuse=1;world[0].health=100;world[0].r.svFlags=8;
 strcpy(client.pers.netname,"Psyz0r_bot");
 client.ps.groundEntityNum=1022;client.pers.cmd.serverTime=20000;
 void *im=imports_memory;memcpy(game_memory+0x2d8000,&im,sizeof(im));
 auto p=pop;auto u=push;auto g=get_item;memcpy(imports_memory+0x468,&p,sizeof(p));memcpy(imports_memory+0x460,&u,sizeof(u));memcpy(imports_memory+0x4d0,&g,sizeof(g));
 auto top=get_top;memcpy(imports_memory+0x490,&top,sizeof(top));
}
static void goal(unsigned char *out,int id,int area,const float *position){memset(out,0,64);memcpy(out,position,12);memcpy(out+12,&area,4);memcpy(out+40,&id,4);int flags=1;memcpy(out+48,&flags,4);}
static void take_item(gentity_t *item,gentity_t*,trace_t*){item->r.contents=0;}
static void target_jump(){
 reset();psyz_real_touch=take_item;
 psyz_rj=0;psyz_rj_phase=1;psyz_rj_time=19500;psyz_rj_attempt_since=19500;
 psyz_rj_target=200;psyz_rj_actor=0;psyz_rj_ground=1;psyz_rj_start_z=0;
 psyz_last_move_time=19975;client.ps.origin[2]=128;client.ps.weapon=5;
 world[200].inuse=1;world[200].s.number=200;world[200].r.contents=1;world[200].item=&red;
 world[201].inuse=1;world[201].s.number=201;world[201].r.contents=1;world[201].item=&mega;
}
static void v2_route_world(){
 reset();enabled.integer=0;v2var.integer=1;
 world[0].health=125;client.ps.stats[STAT_ARMOR]=100;
 client.ps.stats[STAT_WEAPONS]=(1<<5)|(1<<6);client.ps.ammo[5]=20;client.ps.ammo[6]=100;client.ps.weapon=5;
 world[201].inuse=1;world[201].item=&red;world[201].s.number=201;world[201].r.contents=1;
 const auto &r=psyz_v2_red_presets[0];
 memcpy(world[201].r.currentOrigin,r.flight[r.count-1].p,12);
 goal(psyz_goal_cache[201],201,10,world[201].r.currentOrigin);psyz_goal_known[201]=1;
 memcpy(client.ps.origin,r.runup,12);
}
static void v2_f01c_regressions(){
 unsigned char state[0x1970]{},out[64]{};
 // New route acquisition must yield to both a current attack and recent
 // confirmed combat, even with ample stack and an accepted nearby preset.
 for(int recent=0;recent<2;recent++){
  v2_route_world();v2mask.integer=1;auto &s=psyz_v2[0];
  client.pers.cmd.buttons=recent?0:1;s.combat_until=recent?20700:0;
  client.pers.cmd.forwardmove=47;client.pers.cmd.rightmove=13;
  Psyz_V2Goal(state,out,&world[0]);Psyz_V2Move(&world[0]);
  check(s.jump<0 && client.pers.cmd.buttons==(recent?0:1) && client.pers.cmd.forwardmove==47 && client.pers.cmd.rightmove==13,"New Red RJ cannot interrupt current or recent combat");
  client.pers.cmd.buttons=0;s.combat_until=0;Psyz_V2Goal(state,out,&world[0]);
  check(s.jump==0,"Accepted Red preset can start after combat ends");
 }
 // Damage during approach, weapon preparation and runup must release the route
 // before it overwrites the stock defensive movement. Flight may self-damage.
 for(int phase=0;phase<3;phase++){
  v2_route_world();auto &s=psyz_v2[0];s.target=201;s.jump=0;s.jump_phase=phase;s.jump_since=20000;
  s.last_time=19975;s.health=125;s.armor=100;s.red_lock_until=32000;
  client.ps.origin[0]+=60;world[0].health=105;client.pers.cmd.forwardmove=47;client.pers.cmd.rightmove=13;
  Psyz_V2Move(&world[0]);
  check(s.damage_at==20000 && s.jump<0 && s.target<0 && !s.red_lock_until,"Preflight incoming damage cancels every approach phase");
  check(s.jump_banned[0]==28000 && s.cooldown==20500,"Failed route bans that preset and has a bounded short retry");
  check(client.pers.cmd.forwardmove==47 && client.pers.cmd.rightmove==13,"Damage cancellation preserves stock defensive movement");
 }
 v2_route_world();auto &flight=psyz_v2[0];flight.target=201;flight.jump=0;flight.jump_phase=3;
 flight.jump_since=19900;flight.launch_at=19950;flight.shot_at=19975;flight.last_time=19975;flight.health=125;flight.armor=100;
 world[0].health=95;client.ps.stats[STAT_ARMOR]=85;client.ps.groundEntityNum=1023;
 Psyz_V2Move(&world[0]);
 check(flight.jump==0 && !flight.damage_at && !flight.combat_until,"Rocket flight self-damage does not invent incoming pressure or abort flight");
 v2_route_world();auto &approach=psyz_v2[0];approach.target=201;approach.jump=0;approach.jump_phase=0;approach.jump_since=20000;
 approach.bot_state=state;client.ps.origin[0]+=60;client.pers.cmd.buttons=1;client.pers.cmd.forwardmove=47;client.pers.cmd.rightmove=13;
 Psyz_V2Move(&world[0]);
 check(approach.jump==0 && client.pers.cmd.forwardmove==47 && client.pers.cmd.rightmove==13,"Stock attack alone cannot steal an accepted runup or start competing movement");
 // Install once, then let stock temporary NBGs finish without per-frame churn.
 top_valid=0;approach.lease_active=0;pop_calls=push_calls=0;
 Psyz_V2MaintainGoal(&approach,psyz_v2_red_presets[0].runup,psyz_v2_red_presets[0].area);
 check(pop_calls==0 && push_calls==1,"Accepted route can restore an empty goal stack without underflow");
 memcpy(top_goal,pushed,64);top_valid=1;Psyz_V2MaintainGoal(&approach,psyz_v2_red_presets[0].runup,psyz_v2_red_presets[0].area);
 check(pop_calls==0 && push_calls==1,"Unchanged route goal does not churn the botlib stack");
 goal(top_goal,202,10,world[202].r.currentOrigin);Psyz_V2MaintainGoal(&approach,psyz_v2_red_presets[0].runup,psyz_v2_red_presets[0].area);
 check(pop_calls==0 && push_calls==1,"Accepted approach does not fight a temporary stock nearby goal");
 float goal_deadline=123;memcpy(state+0x179c,&goal_deadline,4);
 goal(top_goal,202,10,world[202].r.currentOrigin);pop_calls=0;
 Psyz_V2ReleaseRouteGoal(&approach);memcpy(&goal_deadline,state+0x179c,4);
 check(goal_deadline==123 && pop_calls==0,"Route release never expires a foreign LTG or pops a nearby goal");
 top_valid=0;unsigned char owned_goal[64];memcpy(owned_goal,psyz_goal_cache[201],64);
 check(Psyz_V2GoalStack(&approach,state,owned_goal)==1,"A verified push creates an accepted lease");
 approach.target=-1;Psyz_V2ReleaseRouteGoal(&approach);memcpy(&goal_deadline,state+0x179c,4);
 check(!goal_deadline && pop_calls==1,"Lease release works once after selector.target changes");
 Psyz_V2ReleaseRouteGoal(&approach);check(pop_calls==1,"Repeated lease release is idempotent");
 // Model the real botlib stack: an LTG remains below temporary NBG pushes.
 // Repeated detours must not grow [unrelated, acceptedRed] into duplicates.
 v2_route_world();auto &owned=psyz_v2[0];owned.target=201;owned.bot_state=state;stacked_goals=true;
 unsigned char unrelated[64],accepted[64],nearby[64];
 goal(unrelated,300,10,world[300].r.currentOrigin);push(0,unrelated);
 memcpy(accepted,psyz_goal_cache[201],64);Psyz_V2PointGoal(accepted,psyz_v2_red_presets[0].runup,psyz_v2_red_presets[0].area);push(0,accepted);
 check(Psyz_V2GoalStack(&owned,state,accepted)==1,"Existing exact stock top can be adopted without mutation");
 goal(nearby,202,10,world[202].r.currentOrigin);
 for(int detour=0;detour<8;detour++){
  push(0,nearby);Psyz_V2MaintainGoal(&owned,psyz_v2_red_presets[0].runup,psyz_v2_red_presets[0].area);
  check(goal_stack.size()==3 && !memcmp(goal_stack.back().data(),nearby,64),"A route lease does not pop temporary stock NBGs");
  pop(0);Psyz_V2MaintainGoal(&owned,psyz_v2_red_presets[0].runup,psyz_v2_red_presets[0].area);
  check(goal_stack.size()==2 && !memcmp(goal_stack.back().data(),accepted,64),"Native NBG completion exposes exactly one unchanged accepted goal");
 }
 Psyz_V2ReleaseRouteGoal(&owned);
 check(goal_stack.size()==1 && !memcmp(goal_stack.back().data(),unrelated,64),"Route release leaves no stale duplicate Red and preserves an unrelated lower goal");
 goal_stack.clear();push(0,nearby);Psyz_V2MaintainGoal(&owned,psyz_v2_red_presets[0].runup,psyz_v2_red_presets[0].area);
 check(goal_stack.size()==1 && !memcmp(goal_stack.back().data(),nearby,64),"A stale lease cannot overwrite an unrelated sole NBG");
 // A preference lock is finite and yields immediately to danger, low stack,
 // unavailable resources and the failed-target ban.
 for(int reason=0;reason<5;reason++){
  v2_route_world();auto &s=psyz_v2[0];s.target=201;s.since=s.progress_at=20000;s.red_lock_until=32000;
  s.best_distance=Psyz_Distance(client.ps.origin,world[201].r.currentOrigin);
  world[200].inuse=1;world[200].item=&mega;world[200].s.number=200;world[200].r.contents=1;
  memcpy(world[200].r.currentOrigin,client.ps.origin,12);goal(psyz_goal_cache[200],200,10,world[200].r.currentOrigin);psyz_goal_known[200]=1;
  if(reason==0){Psyz_V2Goal(state,out,&world[0]);check(s.target==201,"Valid Red lock survives a tempting nearby Mega");client.pers.cmd.serverTime=32000;}
  if(reason==1)world[0].health=50;
  if(reason==2)s.damage_at=20000;
  if(reason==3){world[201].r.contents=0;world[201].nextthink=60000;}
  if(reason==4)s.banned[201]=24000;
  Psyz_V2Goal(state,out,&world[0]);
  check(s.target==200 && !s.red_lock_until,"Expired or unsafe Red lock yields to reachable recovery resources");
 }
 v2_route_world();auto &stalled=psyz_v2[0];stalled.target=201;stalled.since=stalled.progress_at=20000;
 stalled.best_distance=Psyz_Distance(client.ps.origin,world[201].r.currentOrigin);stalled.red_lock_until=32000;
 client.pers.cmd.serverTime=24501;Psyz_V2Goal(state,out,&world[0]);
 check(stalled.target==201 && !stalled.banned[201],"A goal callback alone is not physical evidence of a stalled route");
 v2_route_world();v2mask.integer=1;auto &retry=psyz_v2[0];retry.target=201;retry.jump=0;
 Psyz_V2JumpEnd(&world[0],&retry,20000,"regression_failure");
 check(Psyz_V2NearestJump(&world[0],&retry,27999)<0 && Psyz_V2NearestJump(&world[0],&retry,28000)==0,"Failed preset can retry exactly after its eight-second ban");
 retry.target=201;retry.jump=0;retry.picked_at=28000;Psyz_V2JumpEnd(&world[0],&retry,28000,"target_pickup");
 check(Psyz_V2NearestJump(&world[0],&retry,34999)<0 && Psyz_V2NearestJump(&world[0],&retry,35000)==0,"Successful pickup keeps its seven-second cooldown without banning the preset");
 // Exercise TP through V2Move, which updates last_time before dispatch. The
 // controller must retain its own previous timestamp and scale actual dt.
 v2_route_world();auto &tp=psyz_v2[0];tp.target=201;tp.tp_active=1;tp.tp_since=20000;tp.tp_move_at=19975;
 tp.last_time=19975;tp.health=125;tp.armor=100;memcpy(client.ps.origin,psyz_v2_tp_points[0].p,12);client.ps.origin[0]-=100;
 memcpy(tp.last_pos,client.ps.origin,12);client.ps.viewangles[1]=90;
 for(int step: {25,100,10,0}){
  if(step!=25)client.pers.cmd.serverTime+=step;
  float previous=client.ps.viewangles[1];Psyz_V2Move(&world[0]);
  float yaw=client.pers.cmd.angles[1]*360.f/65536.f;
  check(fabsf(fabsf(Psyz_Angle(yaw-previous))-240.f*step/1000.f)<.012f,"TP view rate follows real frame elapsed time through V2Move");
  client.ps.viewangles[1]=yaw;
 }
 client.pers.cmd.serverTime=22001;Psyz_V2Move(&world[0]);
 check(!tp.tp_active && tp.target<0 && !tp.red_lock_until && tp.banned[201]==26001,"Two seconds without TP progress releases route and bans the failed target briefly");
 v2_route_world();auto &progress=psyz_v2[0];progress.target=201;progress.tp_active=1;progress.tp_since=20000;
 memcpy(client.ps.origin,psyz_v2_tp_points[0].p,12);client.ps.origin[0]-=100;
 Psyz_V2TPMove(&world[0],&progress,20000);client.ps.origin[0]+=10;
 Psyz_V2TPMove(&world[0],&progress,21900);Psyz_V2TPMove(&world[0],&progress,22001);
 check(progress.tp_active && progress.tp_progress_at==21900,"Measured waypoint progress renews the short TP watchdog");
 progress.tp_picked=22001;Psyz_V2TPMove(&world[0],&progress,22001);
 check(!progress.tp_active && progress.target<0 && !progress.banned[201],"Confirmed TP pickup releases route without a failure ban");
}
static float v2_command_yaw(){return (client.pers.cmd.angles[1]+client.ps.delta_angles[1])*360.f/65536.f;}
static float v2_physics_wish(const usercmd_t &cmd,const playerState_t &ps){
 // Independent PM_CmdScale calculation from the primary bg_pmove.c model.
 float f=cmd.forwardmove,r=cmd.rightmove,u=cmd.upmove;
 float total=sqrtf(f*f+r*r+u*u),maximum=fmaxf(fmaxf(fabsf(f),fabsf(r)),fabsf(u));
 if(total==0)return 0;
 float yaw=(cmd.angles[1]+ps.delta_angles[1])*.00009587379924f;
 float x=f*cosf(yaw)+r*sinf(yaw),y=f*sinf(yaw)-r*cosf(yaw);
 return hypotf(x,y)*320*maximum/(127*total);
}
static void v2_strafe_world(float speed){
 reset();enabled.integer=0;v2var.integer=v2strafe.integer=1;
 v2lab.integer=v2moveprobe.integer=1;portvar.integer=27962;
 psyz_v2[0].movement_probe=1;psyz_v2[0].movement_probe_at=18000;
 memcpy(client.ps.origin,psyz_routes[11].points[0].p,12);
 client.ps.velocity[0]=speed;client.pers.cmd.forwardmove=127;
 client.ps.weapon=7;client.pers.cmd.weapon=7;
}
static void v2_movement_continuity_regressions(){
 v2_strafe_world(320);client.pers.cmd.serverTime=0;Psyz_V2Move(&world[0]);
 check(!psyz_v2[0].strafe_until && client.pers.cmd.angles[1]==0,"Clock origin zero earns no fictitious initial view budget");
 // Echo our diagonal/yaw on one run, feed a fresh straight stock command on
 // the other. The latter isolates the former 90-degree flips at 300ms.
 for(int fresh=0;fresh<2;fresh++){
  v2_strafe_world(320);float previous=0;
  for(int frame=0;frame<=40;frame++){
   client.pers.cmd.serverTime=20000+frame*25;client.ps.groundEntityNum=frame%8==0?1022:1023;
   if(fresh){client.pers.cmd.forwardmove=127;client.pers.cmd.rightmove=0;client.pers.cmd.angles[1]=0;}
   Psyz_V2Move(&world[0]);auto &s=psyz_v2[0];float yaw=v2_command_yaw();
   check(s.strafe_since==20000 && s.strafe_until==21800 && s.strafe_beat==1,"Sequential diagonal/camera output and 300ms boundaries cannot restart or flip a valid strafe leg");
   check(fabsf(Psyz_Angle(yaw-previous))<=6.012f,"Navigation strafe camera is bounded to 240 degrees per real second");
   float a=yaw*.01745329252f,x=client.pers.cmd.forwardmove*cosf(a)+client.pers.cmd.rightmove*sinf(a);
   float y=client.pers.cmd.forwardmove*sinf(a)-client.pers.cmd.rightmove*cosf(a);
   float wish=(Psyz_V2AirYaw(0,1,320,25)-45)*.01745329252f;
   check(x>0 && fabsf((y*cosf(wish)-x*sinf(wish))/hypotf(x,y))<.012f,"Limited camera turn retains the intended air-acceleration world wish at speed320");
   check(abs(client.pers.cmd.forwardmove)>=126 || abs(client.pers.cmd.rightmove)>=126,"Reprojection retains QL max-axis command scale throughout the leg");
   int ground=client.ps.groundEntityNum!=1023;
   float expected=ground?320*sqrtf(2.f/3.f):320;
   check(fabsf(v2_physics_wish(client.pers.cmd,client.ps)-expected)<1.6f,"Three-axis PM_CmdScale preserves the ideal horizontal takeoff and airborne wish speeds");
   check(ground?(client.pers.cmd.upmove>=90 && client.pers.cmd.upmove<=127):client.pers.cmd.upmove==0,"Owned takeoff stays beyond the engine jump threshold and releases upmove in flight");
   previous=client.ps.viewangles[1]=yaw;
  }
  usercmd_t duplicate=client.pers.cmd;Psyz_V2Move(&world[0]);
  check(!memcmp(&duplicate,&client.pers.cmd,sizeof(duplicate)),"Same-timestamp continuation changes neither view nor world wish");
  client.pers.cmd.serverTime+=25;client.pers.cmd.forwardmove=client.pers.cmd.rightmove=0;
  Psyz_V2Move(&world[0]);
  check(!psyz_v2[0].strafe_until && client.pers.cmd.forwardmove==0 && client.pers.cmd.rightmove==0,"A fresh stock stop reclaims movement immediately");
 }
 v2_strafe_world(520);Psyz_V2Move(&world[0]);
 float yaw=v2_command_yaw(),a=yaw*.01745329252f;
 float x=client.pers.cmd.forwardmove*cosf(a)+client.pers.cmd.rightmove*sinf(a);
 float y=client.pers.cmd.forwardmove*sinf(a)-client.pers.cmd.rightmove*cosf(a);
 check(fabsf(520*x/hypotf(x,y)-312)<2,"Camera smoothing retains the air-strafe acceleration projection at high speed");
 for(float speed: {321.f,340.f,400.f,700.f})for(int elapsed: {0,10,25,100})for(int beat: {-1,1}){
  check(fabsf(Psyz_V2AirYaw(0,beat,speed,elapsed)-Psyz_StrafeViewYaw(0,beat,speed,elapsed))<.001f,"V2 boundary correction preserves the existing air formula above320");
 }
 // One synthetic straight-air physics step uses the existing controller's
 // assumptions: wishspeed320, air acceleration1, dt25ms. No live result implied.
 auto air_step=[](float wish_yaw){
  float angle=wish_yaw*.01745329252f,wx=cosf(angle),wy=sinf(angle);
  float available=fmaxf(0,320-320*wx),accelerate=fminf(8,available);
  return hypotf(320+wx*accelerate,wy*accelerate);
 };
 float old_wish=Psyz_StrafeViewYaw(0,1,320,25)-45,new_wish=Psyz_V2AirYaw(0,1,320,25)-45;
 check(fabsf(air_step(old_wish)-320)<.001f && air_step(new_wish)>327,"At320 the old straight wish plateaus while corrected projection accelerates in a25ms air step");
 check(fabsf(320*cosf(new_wish*.01745329252f)-312)<.01f,"Nominal run speed receives the same useful312 acceleration projection");
 client.pers.cmd.serverTime+=25;client.pers.cmd.forwardmove=127;client.pers.cmd.rightmove=0;client.pers.cmd.angles[1]=16384;
 Psyz_V2Move(&world[0]);
 check(!psyz_v2[0].strafe_until && client.pers.cmd.angles[1]==16384,"A fresh stock corner turn is not mistaken for our own camera output");
 v2_strafe_world(320);Psyz_V2Move(&world[0]);
 for(int elapsed: {10,50,0,100,25}){
  float previous=v2_command_yaw();client.pers.cmd.serverTime+=elapsed;Psyz_V2Move(&world[0]);
  check(psyz_v2[0].strafe_since==20000 && fabsf(Psyz_Angle(v2_command_yaw()-previous))<=240.f*elapsed/1000.f+.012f,"Variable frame times and duplicate commands retain continuity with a real elapsed-time view budget");
 }
 client.pers.cmd.serverTime+=101;Psyz_V2Move(&world[0]);
 check(!psyz_v2[0].strafe_until,"A long command gap releases old diagonal ownership instead of continuing a stale burst");
 v2_strafe_world(320);Psyz_V2Move(&world[0]);client.pers.cmd.serverTime+=25;
 client.pers.cmd.buttons=1;client.pers.cmd.upmove=127;client.ps.weaponTime=0;
 Psyz_V2Move(&world[0]);
 check(!psyz_v2[0].strafe_until && client.pers.cmd.upmove==0,"First grounded Rail attack cancels the old strafe leg before a gratuitous hop");
 // Preserve the established 950ms spin template and its world wish while
 // latching the final post-spin command for next-frame strafe ownership.
 v2_strafe_world(400);v2lab.integer=v2spin.integer=v2spinprobe.integer=1;portvar.integer=27962;
 for(int frame=0;frame<=39;frame++){
  client.pers.cmd.serverTime=20000+frame*25;client.ps.groundEntityNum=frame%8==0?1022:1023;
  Psyz_V2Move(&world[0]);Psyz_V2Spin(&world[0]);
  check(psyz_v2[0].strafe_since==20000 && psyz_v2[0].strafe_until==21800,"Post-spin command reprojection remains owned by the same strafe leg");
  float view=v2_command_yaw(),r=view*.01745329252f;
  float wx=client.pers.cmd.forwardmove*cosf(r)+client.pers.cmd.rightmove*sinf(r);
  float wy=client.pers.cmd.forwardmove*sinf(r)-client.pers.cmd.rightmove*cosf(r);
  float wish=(Psyz_StrafeViewYaw(0,1,400,25)-45)*.01745329252f;
  check(fabsf((wy*cosf(wish)-wx*sinf(wish))/hypotf(wx,wy))<.02f,"Combined navigation and 360 preserve the physical world wish");
  check(abs(client.pers.cmd.forwardmove)>=125 || abs(client.pers.cmd.rightmove)>=125,"Combined 360 retains the command scale");
  float expected=frame%8==0?320*sqrtf(2.f/3.f):320;
  if(fabsf(v2_physics_wish(client.pers.cmd,client.ps)-expected)>=2.f)std::cerr<<"spin takeoff frame="<<frame<<" cmd="<<(int)client.pers.cmd.forwardmove<<","<<(int)client.pers.cmd.rightmove<<","<<(int)client.pers.cmd.upmove<<" speed="<<v2_physics_wish(client.pers.cmd,client.ps)<<" expected="<<expected<<'\n';
  check(fabsf(v2_physics_wish(client.pers.cmd,client.ps)-expected)<2.f,"A takeoff during the 360 also preserves full three-axis horizontal wish speed");
  check(frame%8==0?client.pers.cmd.upmove>=10:client.pers.cmd.upmove==0,"The 360 preserves jump intent at landings and never requests a jump in flight");
  client.ps.viewangles[1]=view;
 }
 check(!psyz_v2[0].spin_start,"The existing owner 360 still completes after950ms");
 for(int up: {9,10,127,-127})for(int diagonal: {0,1})for(int direction: {-1,1}){
  reset();enabled.integer=0;v2var.integer=v2lab.integer=v2spin.integer=v2spinprobe.integer=1;portvar.integer=27962;
  client.ps.velocity[0]=400;client.pers.cmd.forwardmove=127;client.pers.cmd.rightmove=diagonal?127:0;client.pers.cmd.upmove=(signed char)up;
  auto &spin=psyz_v2[0];spin.spin_start=20000;spin.spin_yaw=direction*45.f;
  float before=v2_physics_wish(client.pers.cmd,client.ps);Psyz_V2Spin(&world[0]);
  check((client.pers.cmd.upmove>=10)==(up>=10),"Three-axis spin scaling does not create or remove a jump at the engine threshold");
  if(abs(up)==127)check(fabsf(v2_physics_wish(client.pers.cmd,client.ps)-before)<2,"Axis-aligned and diagonal spin preserve full CmdScale with takeoff and crouch commands");
 }
 // Weapon ownership is concrete: actual Rail plus selected Rail. Only attack
 // or its recent combat cooldown may block a grounded takeoff.
 reset();enabled.integer=0;v2var.integer=1;client.ps.weapon=7;client.pers.cmd.weapon=7;
 client.pers.cmd.upmove=127;client.ps.weaponTime=900;Psyz_V2Move(&world[0]);
 check(client.pers.cmd.upmove==127,"Rail cooldown without an observed combat window does not ban navigation jumps");
 for(int frame=1;frame<=4;frame++){
  client.pers.cmd.serverTime=20000+frame*25;client.pers.cmd.upmove=127;client.pers.cmd.buttons=frame==1?1:0;
  client.ps.weaponTime=frame==1?0:900;Psyz_V2Move(&world[0]);
  check(client.pers.cmd.upmove==0,"Grounded Rail attack and subsequent verified combat cooldown suppress repeated hops");
 }
 client.pers.cmd.serverTime=20726;client.pers.cmd.upmove=127;Psyz_V2Move(&world[0]);
 check(client.pers.cmd.upmove==127,"Stock navigation jump is restored after the bounded combat window");
 client.ps.groundEntityNum=1023;client.pers.cmd.serverTime+=25;client.pers.cmd.upmove=127;client.pers.cmd.buttons=1;
 client.ps.velocity[2]=250;Psyz_V2Move(&world[0]);
 check(client.pers.cmd.upmove==127 && client.ps.velocity[2]==250,"Airborne Rail and physical knockback are never forced to land");
 client.ps.groundEntityNum=1022;client.ps.weapon=6;client.pers.cmd.serverTime+=25;client.pers.cmd.upmove=127;
 Psyz_V2Move(&world[0]);check(client.pers.cmd.upmove==127,"A pending switch to Rail does not suppress another actual weapon's jump");
 reset();enabled.integer=0;v2var.integer=1;client.ps.weapon=7;client.pers.cmd.weapon=7;client.ps.weaponTime=500;
 Psyz_V2Move(&world[0]);client.pers.cmd.serverTime+=25;world[0].health-=10;client.pers.cmd.upmove=127;
 Psyz_V2Move(&world[0]);
 check(client.pers.cmd.upmove==0 && psyz_v2[0].damage_at==20025,"Fresh incoming damage also bounds grounded Rail hops during native cooldown without an attack button");
 // Explicit AAS TP jump keeps priority even while Rail is selected and firing.
 v2_route_world();client.ps.weapon=7;client.pers.cmd.weapon=7;client.pers.cmd.buttons=1;client.ps.weaponTime=900;
 auto &tp=psyz_v2[0];tp.target=201;tp.tp_active=1;tp.tp_since=20000;
 int point=0;while(!psyz_v2_tp_points[point].jump)point++;
 tp.tp_point=point;memcpy(client.ps.origin,psyz_v2_tp_points[point].p,12);client.ps.velocity[0]=-320;
 Psyz_V2Move(&world[0]);
 check(client.pers.cmd.upmove==127 && tp.tp_point==point+1,"Accepted TP normal-jump link takes priority over grounded Rail combat suppression");
}
static void v2_walk_world(unsigned char *state){
 reset();enabled.integer=0;v2var.integer=v2strafe.integer=v2spin.integer=1;
 world[0].health=180;client.ps.stats[STAT_ARMOR]=189;
 client.ps.stats[STAT_WEAPONS]=(1<<5)|(1<<6)|(1<<7);client.ps.ammo[5]=20;client.ps.ammo[6]=100;client.ps.ammo[7]=10;
 client.ps.weapon=7;client.pers.cmd.weapon=7;
 const float p[3]={170,-136,48.125f};memcpy(client.ps.origin,p,12);
 static gitem_t shard{"item_armor_shard","Armor Shard",0};
 for(int id: {123,124,128}){
  world[id].inuse=world[id].r.contents=1;world[id].s.number=id;world[id].item=&shard;
  memcpy(world[id].r.currentOrigin,p,12);world[id].r.currentOrigin[1]+=20;
  goal(psyz_goal_cache[id],id,10,world[id].r.currentOrigin);psyz_goal_known[id]=1;
 }
 psyz_v2[0].bot_state=state;
}
static void v2_walk_tick(int now){
 client.pers.cmd.serverTime=now;Psyz_V2CommandBegin(&world[0]);
 Psyz_V2Move(&world[0]);Psyz_V2Spin(&world[0]);Psyz_V2CommandFinal(&world[0]);
}
static void v2_walk_regressions(){
 unsigned char state[0x1970]{},out[64]{};
 reset();enabled.integer=0;v2var.integer=1;
 for(int t: {20000,20000,20100,20499}){client.pers.cmd.serverTime=t;Psyz_V2CommandFinal(&world[0]);}
 check(psyz_v2[0].walk.clock_events==1,"Trusted clock emits with verbose trace off and does not repeat within500ms");
 client.pers.cmd.serverTime=20500;Psyz_V2CommandFinal(&world[0]);walktrace.integer=1;
 for(int t: {20500,20600,20999}){client.pers.cmd.serverTime=t;Psyz_V2CommandFinal(&world[0]);}
 check(psyz_v2[0].walk.clock_events==2,"Verbose trace uses a separate interval and cannot change trusted clock cadence");
 client.pers.cmd.serverTime=21000;Psyz_V2CommandFinal(&world[0]);
 client.pers.cmd.serverTime=100;Psyz_V2CommandFinal(&world[0]);Psyz_V2CommandFinal(&world[0]);
 check(psyz_v2[0].walk.clock_events==4,"Native clock reset is emitted once while duplicate timestamps stay bounded");
 v2_walk_world(state);auto &s=psyz_v2[0];s.target=128;
 check(Psyz_V2GoalStack(&s,state,psyz_goal_cache[128])==1,"Ordinary resource target has a proved accepted lease");
 unsigned int generation=s.lease_generation;int mutations=s.goal_mutations;
 memset(top_goal+52,0xa5,12);unsigned char padded_goal[64];memcpy(padded_goal,psyz_goal_cache[128],64);memset(padded_goal+52,0x5a,12);
 int pad_pops=pop_calls,pad_pushes=push_calls;
 for(int n=0;n<8;n++)check(Psyz_V2GoalStack(&s,state,padded_goal)==1,"Unverified goal tail bytes are not a change of semantic identity");
 check(pop_calls==pad_pops && push_calls==pad_pushes && s.lease_generation==generation,"Reserved-tail poisoning cannot recreate per-callback goal churn");
 for(int tick=0;tick<18;tick++){
  client.pers.cmd.forwardmove=(signed char)(tick&1?-112:80);client.pers.cmd.rightmove=(signed char)(tick&1?58:-31);
  client.pers.cmd.angles[0]=1000+tick*43;client.pers.cmd.angles[1]=-11000+tick*97;client.pers.cmd.upmove=tick==3?127:0;
  usercmd_t stock=client.pers.cmd;v2_walk_tick(20000+tick*100);
  check(client.pers.cmd.forwardmove==stock.forwardmove && client.pers.cmd.rightmove==stock.rightmove && client.pers.cmd.upmove==stock.upmove &&
      client.pers.cmd.angles[0]==stock.angles[0] && client.pers.cmd.angles[1]==stock.angles[1],"Nearby available item preserves changing stock translation and both real view axes");
  check(s.lease_generation==generation && s.goal_mutations==mutations,"Ordinary walking does not churn identical goals or start autonomous strafe/Spin");
 }
 client.pers.cmd.upmove=0;v2_walk_tick(21800);
 check(s.walk.recovery_count==1 && s.walk.recovery_until==24800 && s.banned[128]==29800 && s.target<0 && !s.lease_active,"Blocked available item inside80 units enters one bounded stock handback");
 int released=s.lease_releases,popped=pop_calls,pushed_before=push_calls;
 // Even explicitly enabled LAB writers cannot steal the live handback.
 portvar.integer=27962;v2lab.integer=v2probe.integer=v2moveprobe.integer=v2spinprobe.integer=1;
 for(int t=21900;t<24800;t+=100){
  client.pers.cmd.forwardmove=37;client.pers.cmd.rightmove=-19;client.pers.cmd.upmove=127;client.pers.cmd.buttons=1;
  client.pers.cmd.angles[0]=3456;client.pers.cmd.angles[1]=12345;
  Psyz_V2Goal(state,out,&world[0]);v2_walk_tick(t);
  check(client.pers.cmd.forwardmove==37 && client.pers.cmd.rightmove==-19 && client.pers.cmd.upmove==127 && client.pers.cmd.angles[0]==3456 && client.pers.cmd.angles[1]==12345,"Handback suppresses all V2 route/probe/strafe/Spin/Rail writes");
 }
 check(s.walk.recovery_count==1 && s.lease_releases==released && pop_calls==popped && push_calls==pushed_before && world[0].health==180,"Recovery release is one-shot and no probe setup runs during handback");
 // A real known stock NBG must be observed even after selector.target=-1.
 v2_walk_world(state);stacked_goals=true;unsigned char foreign[64];goal(foreign,5,10,client.ps.origin);push(0,foreign);push(0,psyz_goal_cache[123]);
 float deadline=123;memcpy(state+0x179c,&deadline,4);
 for(int t=20000;t<=21800;t+=100)v2_walk_tick(t);
 memcpy(&deadline,state+0x179c,4);
 check(psyz_v2[0].walk.recovery_count==1 && psyz_v2[0].banned[123]==29800 && goal_stack.size()==1 && !memcmp(goal_stack.back().data(),foreign,64) && deadline==123,
   "Idle stale stock item is popped once without expiring an unrelated combat LTG");
 // Selector/nearby-goal swaps and small oscillations cannot reset physical time.
 v2_walk_world(state);
 for(int tick=0;tick<=18;tick++){
  int id=tick&1?123:124;memcpy(top_goal,psyz_goal_cache[id],64);top_valid=1;psyz_v2[0].target=id;
  client.ps.origin[0]=tick&1?160:180;client.pers.cmd.forwardmove=30;v2_walk_tick(20000+tick*100);
 }
 check(psyz_v2[0].walk.recovery_count==1,"Physical watchdog survives target changes and motion confined inside32 units");
 v2_walk_world(state);memcpy(top_goal,psyz_goal_cache[128],64);top_valid=1;
 for(int tick=0;tick<=60;tick++){client.ps.origin[0]=170+tick*4.f;client.pers.cmd.forwardmove=64;v2_walk_tick(20000+tick*100);}
 check(!psyz_v2[0].walk.recovery_count,"Measured travel beyond the physical window remains valid even when item distance grows");
 reset();enabled.integer=0;v2var.integer=1;
 for(int t=20000;t<27000;t+=100){client.pers.cmd.buttons=1;v2_walk_tick(t);}
 check(!psyz_v2[0].walk.recovery_count && !pop_calls,"A genuine stock stop/cover with no accepted or observed item goal is not a navigation stall");
 // Cover with an old resource lease gets a finite handback, not a collision ban.
 v2_walk_world(state);auto &cover=psyz_v2[0];cover.target=128;Psyz_V2GoalStack(&cover,state,psyz_goal_cache[128]);
 for(int t=20000;t<=25800;t+=100){client.pers.cmd.buttons=1;v2_walk_tick(t);}
 check(cover.walk.recovery_count==1 && !cover.banned[128] && !strcmp(cover.walk.reason,"combat_hold_handoff"),"Repeated attack holds share one4s budget and hand back without a false obstacle ban");
 v2_walk_world(state);auto &cover_after_step=psyz_v2[0];cover_after_step.target=128;Psyz_V2GoalStack(&cover_after_step,state,psyz_goal_cache[128]);
 for(int t=20000;t<=25800;t+=100){client.pers.cmd.forwardmove=t==20000?32:0;client.pers.cmd.buttons=1;v2_walk_tick(t);}
 check(cover_after_step.walk.recovery_count==1 && !cover_after_step.banned[128],"One earlier movement request does not turn a later bounded cover handoff into an item ban");
 // Explicit training has its own deliberate stop semantics, bound by slot.
 for(int matching=0;matching<2;matching++){
  v2_walk_world(state);memcpy(top_goal,psyz_goal_cache[128],64);top_valid=1;trainingvar.integer=1;trainingslot.integer=matching?0:1;
  for(int t=20000;t<=21800;t+=100)v2_walk_tick(t);
  check(matching?!psyz_v2[0].walk.recovery_count:psyz_v2[0].walk.recovery_count==1,"Only the bound training slot exempts an intentional native hold");
 }
 // Completion releases its own still-present item before selector state clears.
 v2_walk_world(state);auto &pickup=psyz_v2[0];pickup.target=128;Psyz_V2GoalStack(&pickup,state,psyz_goal_cache[128]);
 Psyz_V2Pickup(&world[128],&world[0],20000);int completion_pops=pop_calls;
 check(pickup.target<0 && !pickup.lease_active && !top_valid && completion_pops==1,"Ordinary own pickup releases the accepted top lease before clearing target");
 push(0,foreign);deadline=123;memcpy(state+0x179c,&deadline,4);Psyz_V2Pickup(&world[128],&world[0],20025);memcpy(&deadline,state+0x179c,4);
 check(pop_calls==completion_pops && deadline==123 && top_valid,"Duplicate pickup cannot release a newly installed foreign goal");
 v2_walk_world(state);auto &old=psyz_v2[0];old.target=128;Psyz_V2GoalStack(&old,state,psyz_goal_cache[128]);old.lease_vm++;
 deadline=123;memcpy(state+0x179c,&deadline,4);Psyz_V2ReleaseRouteGoal(&old);memcpy(&deadline,state+0x179c,4);
 check(deadline==123 && top_valid && !old.lease_active,"An old VM generation is never proof to expire the current LTG");
 v2_walk_world(state);auto &other_state=psyz_v2[0];other_state.target=128;Psyz_V2GoalStack(&other_state,state,psyz_goal_cache[128]);
 unsigned char replacement[0x1970]{};other_state.bot_state=replacement;deadline=123;memcpy(replacement+0x179c,&deadline,4);
 Psyz_V2ReleaseRouteGoal(&other_state);memcpy(&deadline,replacement+0x179c,4);
 check(deadline==123 && top_valid,"A different native bot_state pointer invalidates lease release proof");
 v2_walk_world(state);auto &popped_lease=psyz_v2[0];popped_lease.target=128;Psyz_V2GoalStack(&popped_lease,state,psyz_goal_cache[128]);
 pop(0);v2_walk_tick(20000);
 check(!popped_lease.lease_active && popped_lease.walk.mode==PSYZ_WALK_STOCK && !top_valid,"An empty real stack invalidates a completed lease instead of claiming permanent navigation ownership");
 // Accepted RJ approach is AAS translation, not a suspension of the watchdog.
 v2_route_world();v2mask.integer=1;Psyz_V2Goal(state,out,&world[0]);client.ps.origin[0]+=60;
 for(int t=20000;t<=21800;t+=100){client.pers.cmd.forwardmove=47;client.pers.cmd.rightmove=13;v2_walk_tick(t);}
 check(psyz_v2[0].jump<0 && psyz_v2[0].walk.recovery_count==1 && psyz_v2[0].jump_banned[0]==29800,"Blocked RJ phase0 releases its lease and returns to stock before a stale approach can repeat");
}
int main(){try{
 target_jump();Psyz_PreAlphaMove(&world[0]);
 check(psyz_rj==0 && psyz_rj_phase==2 && psyz_rj_landed_higher,"Higher landing alone cannot complete the target-resource route");
 client.pers.cmd.serverTime=20025;Psyz_PreAlphaTouch(&world[201],&world[0],nullptr);
 Psyz_PreAlphaMove(&world[0]);
 check(psyz_rj==0 && !Psyz_RJTargetPickupConfirmed(20025),"An unrelated Mega pickup cannot complete a Red route");
 client.pers.cmd.serverTime=20050;Psyz_PreAlphaTouch(&world[200],&world[0],nullptr);
 check(Psyz_RJTargetPickupConfirmed(20050),"Actual target pickup is latched before the current goal changes");
 // A later pickup must not erase the positive target evidence.
 world[201].r.contents=1;Psyz_PreAlphaTouch(&world[201],&world[0],nullptr);
 Psyz_PreAlphaMove(&world[0]);
 check(psyz_rj<0,"Only the target pickup completes the route even after another item is collected");
 target_jump();Psyz_PreAlphaMove(&world[0]);
 client.pers.cmd.serverTime=21500;psyz_last_move_time=21475;Psyz_PreAlphaMove(&world[0]);
 check(psyz_rj<0 && !Psyz_RJTargetPickupConfirmed(21500),"Landing without the target ends in bounded failure rather than a false success");
 target_jump();Client other=client;world[1].client=&other;world[1].s.number=1;world[1].r.svFlags=8;
 other.pers.cmd.serverTime=20000;Psyz_PreAlphaTouch(&world[200],&world[1],nullptr);
 check(!Psyz_RJTargetPickupConfirmed(20000),"Another bot taking the target cannot satisfy this actor's jump");
 target_jump();psyz_rj_target_picked_at=19499;
 check(!Psyz_RJTargetPickupConfirmed(20000),"Pickup from before the attempt is rejected");
 psyz_rj_target_picked_at=20001;check(!Psyz_RJTargetPickupConfirmed(20000),"A future pickup timestamp is rejected");
 psyz_rj_phase=2;psyz_rj_landed_at=20000;psyz_rj_target_picked_at=21501;
 check(!Psyz_RJTargetPickupConfirmed(21501),"Pickup after the landing deadline is not credited to this jump");
 reset();client.ps.pm_type=5;client.pers.cmd.forwardmove=127;psyz_goal_target=119;
 for(int t=20000;t<30000;t+=100){client.pers.cmd.serverTime=t;Psyz_PreAlphaMove(&world[0]);}
 check(psyz_stock_escape_until==0,"Fixed intermission camera never triggers navigation recovery");
 check(Psyz_ItemWaitAllowed(30,8,0,22000,20000),"Near same-floor future item allows a short wait");
 check(!Psyz_ItemWaitAllowed(60,-55,0,22000,20000),"Standing below a platform cannot mask a stall as item waiting");
 check(!Psyz_ItemWaitAllowed(80,0,0,22000,20000),"Remote item timer cannot mask a route stall");
 check(!Psyz_ItemWaitAllowed(30,8,1,22000,20000),"Already available item is not a timer wait");
 check(!Psyz_ItemWaitAllowed(30,8,0,24000,20000),"Long wait remains unprotected");
 reset();client.pers.cmd.forwardmove=127;
 for(int t=20000;t<=21800;t+=100){client.pers.cmd.serverTime=t;Psyz_PreAlphaMove(&world[0]);}
 check(psyz_stock_escape_until>21800,"Stock-only wall collision triggers recovery without an overlay item");
 reset();check(Psyz_IsOurBot(&world[0]),"Controlled bot is identified by flag and name");
 world[0].r.svFlags=0;check(!Psyz_IsOurBot(&world[0]),"Human in slot zero is never our bot");
 world[0].r.svFlags=8;strcpy(client.pers.netname,"Xaero");check(!Psyz_IsOurBot(&world[0]),"Baseline Xaero is not modified by overlay");
 strcpy(client.pers.netname,"^2Psyz0r_bot");world[5]=world[0];world[0].inuse=0;
 check(Psyz_ControlledEntity()==&world[5],"Psyz0r in nonzero slot remains controlled");
 reset();world[200].item=&mega;world[200].r.contents=1;
 check(Psyz_ItemBaseWeight(&world[200],&world[0],1)>=200,"Available Mega is valuable during recovery without Trinity");
 world[201].item=&red;world[201].r.contents=1;
 check(Psyz_ItemBaseWeight(&world[201],&world[0],1)>=190,"Available red is not rejected just because opponent has larger stack");
 client.ps.stats[STAT_ARMOR]=200;
 check(Psyz_ItemBaseWeight(&world[201],&world[0],1)<10,"Do not chase red when armor already full");
 reset();usercmd_t stable{};
 float stable_scale=1;
 for(int t=1000;t<=4000;t+=25)stable_scale=Psyz_LGContextScale(&stable,t);
 check(stable_scale<.3f,"Stable stock aim must not receive full LG shaking");
 float moving_scale=0;
 for(int t=4025;t<=7025;t+=25){stable.angles[1]+=1000;moving_scale=Psyz_LGContextScale(&stable,t);}
 check(moving_scale>.85f,"Rapid direction changes restore ordinary LG error");
 check(Psyz_LGContextScale(&stable,100)==1.f,"Clock reset discards previous LG context");
 check(Psyz_MacroMode(70,0,2,0)==PSYZ_MACRO_RECOVER,"Low stack recovers even with guns");
 check(Psyz_MacroMode(140,100,2,0)==PSYZ_MACRO_CYCLE,"Prepared stack can run resource cycle");
 check(Psyz_MacroMode(100,50,1,0)==PSYZ_MACRO_ANCHOR,"Intermediate stack uses anchor resources");
 check(Psyz_MacroWeight(PSYZ_MACRO_RECOVER,"item_armor_combat",100)>100,"Recovery values yellow armor");
 check(Psyz_MacroWeight(PSYZ_MACRO_CYCLE,"item_health",2)==2,"Cycle does not chase redundant health");
 for(int beat=-1;beat<=1;beat+=2){
     float yaw=Psyz_StrafeViewYaw(0,beat,400,25);
     float wish=yaw-beat*45;
     check(fabsf(400*cosf(wish*.01745329252f)-312)<.1f,"W plus strafe projects velocity onto useful acceleration direction");
 }
 {
 reset();world[200].inuse=1;world[200].item=&red;world[200].r.contents=1;psyz_goal_known[200]=1;
 psyz_opening_red_followup=1;psyz_banned[200]=21000;
 check(Psyz_OpeningRedTarget(&world[0])<0,"Opening red reservation respects failed-goal cooldown");
 client.pers.cmd.serverTime=21001;
 check(Psyz_OpeningRedTarget(&world[0])==200,"Opening red may retry only after cooldown");
 }
 {
 reset();gitem_t med{"item_health","25 Health",0};unsigned char st[0x1970]{},go[64];
 world[200].inuse=world[201].inuse=1;world[200].item=&red;world[201].item=&med;
 world[200].r.contents=world[201].r.contents=1;
 world[200].r.currentOrigin[0]=800;world[201].r.currentOrigin[0]=60;
 client.ps.stats[STAT_ARMOR]=40;client.ps.stats[STAT_WEAPONS]=(1<<5)|(1<<6);client.ps.ammo[5]=10;client.ps.ammo[6]=100;
 world[0].health=90;psyz_debug_logged=1;psyz_registry_retry=20000;
 goal(psyz_goal_cache[200],200,10,world[200].r.currentOrigin);psyz_goal_known[200]=1;
 goal(psyz_goal_cache[201],201,10,world[201].r.currentOrigin);psyz_goal_known[201]=1;
 psyz_goal_target=200;psyz_goal_since=19000;goal(go,200,10,world[200].r.currentOrigin);
 Psyz_PreAlphaGoal(st,0,go);check(psyz_goal_target==201,"Nearby useful health interrupts retained distant route");
 }
 reset();world[200].item=&red;world[200].inuse=1;world[200].r.contents=1;
 client.ps.stats[STAT_ARMOR]=190;
 check(Psyz_ItemWeight(&world[200],&world[0],0)<10,"Do not chase redundant armor at full stack");
 world[200].item=&mega;world[0].health=50;client.ps.stats[STAT_ARMOR]=0;
 check(Psyz_ItemWeight(&world[200],&world[0],0)>100,"Mega is valuable below full health");

 // Exact opponent stack changes recovery choices; no opponent coordinates are supplied.
 reset();gitem_t yellow{"item_armor_combat","Armor",0};
 world[200].inuse=world[201].inuse=1;world[200].item=&mega;world[201].item=&yellow;
 world[200].r.contents=world[201].r.contents=1;world[200].r.currentOrigin[0]=world[201].r.currentOrigin[0]=100;
 client.ps.stats[STAT_ARMOR]=50;unsigned char state[0x1970]{},out[64];
 goal(out,200,10,world[200].r.currentOrigin);goal(psyz_goal_cache[201],201,10,world[201].r.currentOrigin);psyz_goal_known[201]=1;psyz_debug_logged=1;
 Psyz_PreAlphaGoal(state,0,out);check(psyz_goal_target==200,"At adequate stack prefer Mega");
 Client enemy{};world[1].inuse=1;world[1].client=&enemy;world[1].health=200;enemy.ps.stats[STAT_ARMOR]=200;
 psyz_goal_target=-1;goal(out,200,10,world[200].r.currentOrigin);Psyz_PreAlphaGoal(state,0,out);
 check(psyz_goal_target==200,"Larger rival stack alone cannot veto an available nearby Mega");
 // Entity IDs change between FFA and Duel; position and class must retain the route.
 const auto &r=psyz_routes[0];gitem_t mapped{r.classname,"test",0};world[333].item=&mapped;
 memcpy(world[333].r.currentOrigin,r.target,12);memcpy(client.ps.origin,r.points[0].p,12);
 Psyz_SelectDemoRoute(&world[0],333);check(psyz_active_route>=0,"Route should survive entity renumbering");
 reset();const auto &jump=psyz_jumps[0];memcpy(client.ps.origin,jump.start,12);world[200].item=&red;
 memcpy(world[200].r.currentOrigin,jump.landing,12);psyz_goal_target=200;client.ps.stats[STAT_WEAPONS]=1<<5;
 client.ps.weapon=5;client.ps.ammo[5]=0;psyz_last_move_time=19975;
 Psyz_PreAlphaMove(&world[0]);check(psyz_rj<0,"No rocket jump without ammunition");
 client.ps.ammo[5]=5;world[0].health=200;client.pers.cmd.serverTime+=25;Psyz_PreAlphaMove(&world[0]);
 check(psyz_rj>=0,"Valid recorded launch point should begin jump");
 client.ps.velocity[1]=320;client.pers.cmd.serverTime+=25;Psyz_PreAlphaMove(&world[0]);
 int start=psyz_rj_time;client.pers.cmd.serverTime=start+jump.shot_delay+25;psyz_last_move_time=client.pers.cmd.serverTime-25;
 Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.buttons&1,"A late frame must still issue the rocket shot");
 client.pers.cmd.serverTime+=25;Psyz_PreAlphaMove(&world[0]);check(!(client.pers.cmd.buttons&1),"Recorded jump must not spam rockets");
 reset();const auto &plasma_jump=psyz_jumps[PSYZ_JUMP_COUNT-1];
 check(plasma_jump.weapon==8 && plasma_jump.shot_count==3,"Reviewed red climb must retain three plasma impulses");
 memcpy(client.ps.origin,plasma_jump.start,12);world[200].item=&red;world[200].inuse=1;
 memcpy(world[200].r.currentOrigin,plasma_jump.landing,12);psyz_goal_target=200;psyz_rj_plan=(int)PSYZ_JUMP_COUNT-1;
 client.ps.stats[STAT_WEAPONS]=1<<8;client.ps.weapon=8;client.ps.ammo[8]=10;world[0].health=200;psyz_last_move_time=19975;
 Psyz_PreAlphaMove(&world[0]);check(psyz_rj>=0 && client.pers.cmd.weapon==8,"Plasma probe begins with plasma selected");
 client.ps.velocity[1]=320;client.pers.cmd.serverTime+=25;Psyz_PreAlphaMove(&world[0]);
 int plasma_start=psyz_rj_time;
 for(int shot_index=0;shot_index<3;shot_index++){
  client.pers.cmd.serverTime=plasma_start+plasma_jump.shot_delay+shot_index*plasma_jump.shot_interval+25;
  psyz_last_move_time=client.pers.cmd.serverTime-25;client.ps.weaponTime=0;Psyz_PreAlphaMove(&world[0]);
  check(client.pers.cmd.buttons&1,"Each recorded plasma impulse must fire exactly once");
  client.pers.cmd.serverTime+=25;Psyz_PreAlphaMove(&world[0]);check(!(client.pers.cmd.buttons&1),"Plasma climb must release attack between impulses");
 }
 check(psyz_rj_shots==3,"Plasma climb must emit the recorded impulse count");
 reset();client.pers.cmd.upmove=-127;psyz_last_move_time=19975;Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==0,"Crouch disabled by default");
 enabled.integer=0;client.pers.cmd.upmove=-127;client.pers.cmd.serverTime+=25;Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==-127,"Disabled policy preserves stock commands");
 // Attach-in-progress is not a new opening. A real phase transition is required.
 reset();openingvar.integer=1;phasevar.string="IN_PROGRESS";
 Psyz_OpeningTick(&world[0]);check(!psyz_opening_active,"No invented opening on midgame attach");
 phasevar.string="PRE_GAME";Psyz_OpeningTick(&world[0]);
 psyz_goal_known[210]=1;psyz_goal_target=210;
 Psyz_PreAlphaVmReset();
 check(psyz_opening_seen && !psyz_opening_playing && !psyz_goal_known[210] && psyz_goal_target<0,"VM reload retains phase but invalidates old goal pointers");
 phasevar.string="IN_PROGRESS";Psyz_OpeningTick(&world[0]);
 check(psyz_opening_active,"Warmup-to-match transition begins opening");
 const auto &op=psyz_openings[0];memcpy(client.ps.origin,op.start,12);
 gitem_t first_item{op.steps[0].classname,"opening",0};
 world[210].inuse=1;world[210].item=&first_item;world[210].r.contents=1;world[210].s.number=210;
 memcpy(world[210].r.currentOrigin,op.steps[0].position,12);psyz_goal_known[210]=1;
 memcpy(psyz_opening_start,op.start,12);
 gitem_t opening_items[3]{};
 for(int s=1;s<op.count;s++){
  opening_items[s]={op.steps[s].classname,"opening",0};world[210+s].inuse=1;world[210+s].item=&opening_items[s];world[210+s].r.contents=1;
  memcpy(world[210+s].r.currentOrigin,op.steps[s].position,12);psyz_goal_known[210+s]=1;
 }
 check(Psyz_OpeningTarget(&world[0],0)==210,"Observed opening maps class and position to current entity");
 Psyz_OpeningPickup(&world[210],20001);check(psyz_opening_step==1,"Only actual matched pickup advances plan");
 for(int s=1;s<op.count;s++)Psyz_OpeningPickup(&world[210+s],20001+s);
 check(psyz_opening_red_followup,"Completed first-cycle order must reserve second-cycle red");
 world[220].inuse=1;world[220].item=&red;world[220].r.contents=0;world[220].r.currentOrigin[0]=300;
 psyz_goal_known[220]=1;
 check(Psyz_OpeningRedTarget(&world[0])<0,"First-cycle completion reserves red without early camping");
 client.pers.cmd.serverTime=psyz_opening_since+21000;world[220].nextthink=client.pers.cmd.serverTime+5000;
 check(Psyz_OpeningRedTarget(&world[0])==220,"Red follow-up targets Heavy Armor even before it respawns");
 Psyz_OpeningAnyPickup(&world[220],client.pers.cmd.serverTime+100);check(!psyz_opening_red_followup,"Actual second-cycle red pickup ends mandatory follow-up");
 psyz_opening_active=1;psyz_opening_plan=0;psyz_opening_step=1;
 world[0].health=60;Psyz_OpeningTarget(&world[0],1);check(!psyz_opening_active,"Emergency recovery preempts opening");world[0].health=100;
 phasevar.string="PRE_GAME";Psyz_OpeningTick(&world[0]);phasevar.string="IN_PROGRESS";Psyz_OpeningTick(&world[0]);
 client.pers.cmd.serverTime+=30000;Psyz_OpeningTick(&world[0]);check(!psyz_opening_active,"Opening ends after 30 seconds");
 check(psyz_opening_red_followup,"Second-cycle red is mandatory even when the learned opening times out");
 phasevar.string="PRE_GAME";Psyz_OpeningTick(&world[0]);phasevar.string="IN_PROGRESS";Psyz_OpeningTick(&world[0]);
 world[0].health=0;Psyz_OpeningTick(&world[0]);check(!psyz_opening_active,"Death does not replay opening on respawn");
 portvar.integer=27960;enabled.integer=1;check(!Psyz_PreAlphaEnabled(),"Policy must never activate on primary port");
 reset();world[200].inuse=1;world[200].item=&mega;world[200].r.contents=1;world[200].r.currentOrigin[0]=100;
 client.ps.stats[STAT_ARMOR]=50;psyz_debug_logged=1;
 goal(out,200,10,world[200].r.currentOrigin);goal(psyz_goal_cache[200],200,10,world[200].r.currentOrigin);
 psyz_goal_known[200]=1;psyz_goal_target=200;psyz_active_route=0;psyz_progress_time=0;psyz_goal_since=0;
 Psyz_PreAlphaGoal(state,0,out);
 check(psyz_goal_target==200 && psyz_active_route<0,"Failed demo approach retries same item with stock AAS");
 check(psyz_demo_retry_after[200]>20000 && psyz_route_banned[0]>20000,"Failed approach is not immediately reselected");
 client.pers.cmd.serverTime=27001;goal(out,200,10,world[200].r.currentOrigin);Psyz_PreAlphaGoal(state,0,out);
 check(psyz_goal_target<0 && psyz_banned[200]>27001,"A second no-progress timeout releases failed stock goal");
 reset();gitem_t red_display{"item_armor_body","Red Armor",0};world[201].inuse=1;world[201].item=&red_display;world[201].r.contents=1;world[201].r.currentOrigin[0]=100;
 goal(late_goal,201,10,world[201].r.currentOrigin);psyz_debug_logged=1;psyz_registry_retry=20000;
 goal(out,201,10,world[201].r.currentOrigin);int bad_flags=0;memcpy(out+48,&bad_flags,4);
 Psyz_PreAlphaGoal(state,0,out);check(!psyz_goal_known[201],"Unavailable registry entry is not fabricated");
 registry_ready=1;client.pers.cmd.serverTime=21001;goal(out,201,10,world[201].r.currentOrigin);memcpy(out+48,&bad_flags,4);
 Psyz_PreAlphaGoal(state,0,out);check(psyz_goal_known[201],"Late stock red goal is discovered on retry");
 reset();combatvar.integer=1;psyz_last_move_time=19975;client.pers.cmd.buttons=1;client.pers.cmd.upmove=127;
 Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==0,"Ground combat blocks new jump");
 client.pers.cmd.serverTime+=50;client.pers.cmd.buttons=0;client.pers.cmd.upmove=127;
 Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==0,"Ground combat persists between shots");
 client.pers.cmd.serverTime+=50;client.ps.groundEntityNum=1023;client.pers.cmd.upmove=127;
 Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==127,"Combat gate does not rewrite existing flight");
 client.pers.cmd.serverTime+=1500;psyz_last_move_time=client.pers.cmd.serverTime-25;client.ps.groundEntityNum=1022;client.pers.cmd.upmove=127;
 Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==127,"Combat hold expires outside firing");
 reset();gitem_t rocket{"weapon_rocketlauncher","Rocket Launcher",5};world[200].item=&rocket;
 client.ps.stats[STAT_WEAPONS]=1<<5;client.ps.ammo[5]=0;
 check(Psyz_ItemWeight(&world[200],&world[0],0)==180,"Empty rocket launcher is not ready");
 client.ps.ammo[5]=5;check(Psyz_ItemWeight(&world[200],&world[0],0)==8,"Armed rocket no longer missing");
 reset();aimvar.integer=1;usercmd_t shot{};shot.buttons=1;
 Psyz_HumanizeAim(&shot,7,20100);check(shot.angles[0]==0 && shot.angles[1]==0,"Rail aim unchanged");
 shot.weapon=6;Psyz_HumanizeAim(&shot,6,20100);check(shot.angles[0]!=0 || shot.angles[1]!=0,"LG aim error applied");
 check(std::abs(shot.angles[0])<=228 && std::abs(shot.angles[1])<=228,"LG angular error bounded");
 usercmd_t before{},after{};before.buttons=after.buttons=1;before.weapon=after.weapon=8;Psyz_HumanizeAim(&before,8,20159);Psyz_HumanizeAim(&after,8,20160);
 check(std::abs(before.angles[0]-after.angles[0])<10 && std::abs(before.angles[1]-after.angles[1])<10,"Aim interpolation continuous across noise boundary");
 shot={};Psyz_HumanizeAim(&shot,8,20100);check(shot.angles[0]==0 && shot.angles[1]==0,"Non-firing navigation aim unchanged");
 reset();world[200].inuse=1;world[200].item=&mega;world[200].r.contents=1;world[200].r.currentOrigin[0]=300;
 world[201].inuse=1;world[201].item=&rocket;world[201].r.contents=1;world[201].r.currentOrigin[0]=80;
 goal(psyz_goal_cache[200],200,10,world[200].r.currentOrigin);psyz_goal_known[200]=1;
 goal(psyz_goal_cache[201],201,10,world[201].r.currentOrigin);psyz_goal_known[201]=1;
 psyz_goal_target=200;psyz_goal_since=20000;psyz_debug_logged=1;client.ps.stats[STAT_ARMOR]=50;
 goal(out,200,10,world[200].r.currentOrigin);Psyz_PreAlphaGoal(state,0,out);
 check(psyz_goal_target==201,"Nearby missing main weapon interrupts retained resource target");
 reset();combatvar.integer=1;preparevar.integer=1;psyz_last_move_time=19975;
 client.pers.cmd.buttons=1;client.pers.cmd.forwardmove=127;client.pers.cmd.rightmove=64;
 Psyz_PreAlphaMove(&world[0]);
 check(client.pers.cmd.forwardmove==127 && client.pers.cmd.rightmove==64 && (client.pers.cmd.buttons&1),"Unarmed defensive fire must preserve stock movement instead of freezing MG bot");
 client.ps.stats[STAT_WEAPONS]=(1<<5)|(1<<6);client.ps.ammo[5]=3;client.ps.ammo[6]=40;
 client.pers.cmd.serverTime+=25;client.pers.cmd.forwardmove=127;Psyz_PreAlphaMove(&world[0]);
 check(client.pers.cmd.forwardmove==127,"Two adequately supplied main weapons permit stock push");
 client.ps.ammo[6]=1;check(Psyz_TrinityReady(client.ps.stats[STAT_WEAPONS],client.ps.ammo)==1,"Last LG cell is not a full combat reserve");
 check(Psyz_AmmoNeed(client.ps.stats[STAT_WEAPONS],client.ps.ammo,6)==125,"Low LG reserve prioritizes cells");
 check(Psyz_AmmoNeed(client.ps.stats[STAT_WEAPONS],client.ps.ammo,7)==0,"Do not chase ammo for unowned weapon");
 reset();combatvar.integer=1;client.ps.stats[STAT_ARMOR]=100;psyz_last_move_time=19975;
 Psyz_PreAlphaMove(&world[0]);client.ps.stats[STAT_ARMOR]=60;client.pers.cmd.serverTime+=25;client.pers.cmd.upmove=127;
 Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==0,"Armor-only damage triggers grounded combat");
 reset();timervar.integer=1;psyz_debug_logged=1;
 world[200].inuse=1;world[200].item=&mega;world[200].r.contents=0;world[200].nextthink=28000;world[200].r.currentOrigin[0]=900;
 world[201].inuse=1;world[201].item=&yellow;world[201].r.contents=1;world[201].r.currentOrigin[0]=50;
 goal(psyz_goal_cache[200],200,10,world[200].r.currentOrigin);psyz_goal_known[200]=1;
 goal(psyz_goal_cache[201],201,10,world[201].r.currentOrigin);psyz_goal_known[201]=1;
 client.ps.stats[STAT_WEAPONS]=(1<<5)|(1<<6);client.ps.ammo[5]=5;client.ps.ammo[6]=100;client.ps.stats[STAT_ARMOR]=50;
 psyz_goal_target=201;psyz_goal_since=20000;goal(out,201,10,world[201].r.currentOrigin);
 Psyz_PreAlphaGoal(state,0,out);
 check(psyz_item_clocks[200].due==28000,"Observer clock preserves future engine deadline");
 check(psyz_goal_target==200,"Eight-second Mega approach preempts retained secondary resource");
 world[200].nextthink=40000;psyz_goal_target=-1;goal(out,201,10,world[201].r.currentOrigin);Psyz_PreAlphaGoal(state,0,out);
 check(psyz_goal_target!=200,"Do not idle twenty seconds for Mega");
 auto unknown=Psyz_ReadItemClock(0,0,20000);
 check(unknown.due<0 && !Psyz_TimerCandidate(unknown,20000,5,1),"Unknown timer is not invented as available");
 check(!Psyz_TimerCandidate(Psyz_ReadItemClock(0,28000,20000),20000,5,0),"Ordinary item keeps short waiting window");
 check(!Psyz_OpeningRedCanApproach(Psyz_ReadItemClock(0,30000,6000),6000,6000,4),"Second-red reservation cannot camp from second six");
 check(Psyz_OpeningRedCanApproach(Psyz_ReadItemClock(0,27000,21000),21000,21000,4),"Approach second red by actual due time");
 check(!Psyz_OpeningRedCanApproach(Psyz_ReadItemClock(0,45000,21000),21000,21000,4),"Late first pickup shifts red timing instead of invented 25 seconds");
 reset();world[201].inuse=1;world[201].item=&red_display;world[201].r.contents=1;world[201].r.currentOrigin[0]=100;
 goal(late_goal,0,10,world[201].r.currentOrigin);registry_ready=1;
 goal(out,201,10,world[201].r.currentOrigin);memcpy(out+48,&bad_flags,4);Psyz_PreAlphaGoal(state,0,out);
 int mapped_entity=-1;memcpy(&mapped_entity,psyz_goal_cache[201]+40,4);
 check(psyz_goal_known[201] && mapped_entity==201,"Red Armor display resolves Heavy Armor botlib name and remaps static entity after restart");
 reset();psyz_opening_active=1;psyz_opening_since=20000;memcpy(psyz_opening_start,op.start,12);
 check(Psyz_OpeningTarget(&world[0],0)<0 && psyz_opening_active,"Opening waits briefly for item registry instead of aborting immediately");
 // A stopped route runner performs a measured circle-jump setup, releases
 // jump in flight and requests the second jump immediately on landing.
 reset();const auto &sr=psyz_routes[1];psyz_active_route=1;psyz_route_point=0;
 memcpy(client.ps.origin,sr.points[0].p,12);client.ps.viewangles[1]=0;
 client.pers.cmd.forwardmove=127;psyz_last_move_time=19975;
 Psyz_PreAlphaMove(&world[0]);
 check(psyz_strafe_phase==1 && client.pers.cmd.rightmove!=0 && client.pers.cmd.upmove==0,"Stopped route begins circle-jump preparation");
 client.pers.cmd.serverTime=20350;psyz_last_move_time=20325;client.ps.velocity[0]=350;client.pers.cmd.forwardmove=127;
 Psyz_PreAlphaMove(&world[0]);check(client.pers.cmd.upmove==127,"Prepared first jump is requested after measured ground acceleration");
 client.pers.cmd.serverTime=20375;client.ps.groundEntityNum=1023;client.pers.cmd.forwardmove=127;
 Psyz_PreAlphaMove(&world[0]);check(psyz_strafe_phase==2 && client.pers.cmd.upmove==0,"First flight releases jump");
 client.pers.cmd.serverTime=21050;psyz_last_move_time=21025;client.ps.groundEntityNum=1022;client.pers.cmd.forwardmove=127;
 Psyz_PreAlphaMove(&world[0]);check(psyz_strafe_phase==3 && client.pers.cmd.upmove==127,"Landing immediately requests second jump");
 client.pers.cmd.serverTime=21075;client.ps.groundEntityNum=1023;client.pers.cmd.forwardmove=127;
 Psyz_PreAlphaMove(&world[0]);check(psyz_strafe_phase==4 && client.pers.cmd.upmove==0,"Second flight is recognized");
 reset();combatvar.integer=1;psyz_active_route=1;psyz_route_point=0;memcpy(client.ps.origin,sr.points[0].p,12);
 client.pers.cmd.forwardmove=127;client.pers.cmd.buttons=1;psyz_last_move_time=19975;
 Psyz_PreAlphaMove(&world[0]);check(psyz_strafe_phase==0,"Combat cannot start route strafe controller");
 // V2 works with legacy navigation disabled and never enables public ports.
 reset();v2var.integer=1;enabled.integer=0;
 check(Psyz_V2Enabled() && !Psyz_PreAlphaEnabled(),"V2 execution is independent of legacy PreAlpha");
 portvar.integer=27960;check(!Psyz_V2Enabled(),"Public port cannot run V2");
 portvar.integer=27962;check(!Psyz_V2Enabled(),"LAB needs an explicit second opt-in");
 v2lab.integer=1;check(Psyz_V2Enabled(),"Explicit private LAB can test V2");portvar.integer=27961;
 gitem_t shard{"item_armor_shard","Armor Shard",0};world[202].item=&shard;
 check(Psyz_V2Weight(&world[202],&world[0],1)==0,"Combat never detours for a shard");
 check(Psyz_V2Weight(&world[202],&world[0],0)==0,"Intermediate stack ignores shards");
 client.ps.stats[STAT_WEAPONS]=(1<<5)|(1<<6);client.ps.ammo[5]=5;client.ps.ammo[6]=100;client.ps.stats[STAT_ARMOR]=100;
 check(Psyz_V2Ready(&world[0]) && Psyz_V2Weight(&world[202],&world[0],0)>0,"Dominant stack may collect nearby shards");
 client.ps.stats[STAT_ARMOR]=99;check(!Psyz_V2Ready(&world[0]),"99 armor cannot satisfy the 100/100 fight gate");
 world[201].inuse=1;world[201].item=&red;world[201].s.number=201;world[201].r.contents=1;
 memcpy(world[201].r.currentOrigin,psyz_v2_red_presets[0].flight[psyz_v2_red_presets[0].count-1].p,12);
 goal(psyz_goal_cache[201],201,10,world[201].r.currentOrigin);psyz_goal_known[201]=1;
 memcpy(client.ps.origin,psyz_v2_red_presets[0].runup,12);
 Psyz_V2Goal(state,out,&world[0]);check(psyz_v2[0].target==201 && psyz_v2[0].jump<0,"Unaccepted RJ presets cannot execute automatically");
 v2mask.integer=1;Psyz_V2Goal(state,out,&world[0]);check(psyz_v2[0].jump==0,"Accepted preset can acquire a Red route");
 psyz_real_touch=take_item;world[200].inuse=1;world[200].s.number=200;world[200].item=&mega;world[200].r.contents=1;
 Psyz_PreAlphaTouch(&world[200],&world[0],nullptr);check(psyz_v2[0].picked_at==0,"Mega cannot confirm a Red jump");
 Psyz_PreAlphaTouch(&world[201],&world[0],nullptr);check(psyz_v2[0].picked_at==20000,"Exact bot Red pickup confirms the V2 route");
 Psyz_V2JumpMove(&world[0],&psyz_v2[0],20025);check(psyz_v2[0].jump<0,"Confirmed route relinquishes command ownership");
 usercmd_t wish{};Psyz_V2Wish(&wish,0,0,1,127);check(wish.forwardmove==0 && wish.rightmove==-127,"World movement uses QL right-vector handedness");
 world[202].inuse=1;goal(top_goal,202,10,world[202].r.currentOrigin);top_valid=1;client.pers.cmd.buttons=1;
 int before_pop=pop_calls;Psyz_V2Move(&world[0]);
 check(!psyz_v2_reject_goal && pop_calls==before_pop,"Movement no longer pops and restores stock shard NBGs every frame");
 portvar.integer=27962;v2lab.integer=1;world[3].inuse=1;world[3].client=&client;
 check(!Psyz_V2LabEmpty(),"Any human entity forbids probe setup");
 v2_strafe_world(0);
 const auto &corridor=psyz_routes[11];memcpy(client.ps.origin,corridor.points[0].p,12);client.pers.cmd.forwardmove=127;
 Psyz_V2Move(&world[0]);check(psyz_v2[0].strafe_phase==1 && client.pers.cmd.upmove==0,"V2 prepares a circle start in a recorded straight corridor");
 client.pers.cmd.serverTime+=375;client.ps.velocity[0]=340;client.pers.cmd.angles[1]=0;client.pers.cmd.forwardmove=127;client.pers.cmd.rightmove=0;
 Psyz_V2Move(&world[0]);check(client.pers.cmd.upmove>=10 && psyz_v2[0].strafe_jumps==1,"Prepared V2 ground acceleration leads to the first fixed-height jump");
 client.pers.cmd.serverTime+=25;client.ps.groundEntityNum=1023;client.pers.cmd.angles[1]=0;client.pers.cmd.forwardmove=127;client.pers.cmd.rightmove=0;
 Psyz_V2Move(&world[0]);check(client.pers.cmd.upmove==0,"V2 releases jump during flight");
 // A whole observed camera turn must retain the world wish direction and
 // PM_CmdScale's maximum-axis magnitude on every frame, including diagonals.
 reset();enabled.integer=0;v2var.integer=v2lab.integer=v2spin.integer=v2spinprobe.integer=1;portvar.integer=27962;
 client.ps.velocity[0]=400;
 for(int t=20000;t<=20950;t+=25){client.pers.cmd.serverTime=t;client.pers.cmd.angles[1]=0;client.pers.cmd.forwardmove=127;client.pers.cmd.rightmove=0;
   Psyz_V2Spin(&world[0]);float a=client.pers.cmd.angles[1]*6.28318530718f/65536.f;
   float x=client.pers.cmd.forwardmove*cosf(a)+client.pers.cmd.rightmove*sinf(a),y=client.pers.cmd.forwardmove*sinf(a)-client.pers.cmd.rightmove*cosf(a);
   check(x>0 && fabsf(y/hypotf(x,y))<.012f,"Camera turn preserves world movement direction");
   check(abs(client.pers.cmd.forwardmove)>=126 || abs(client.pers.cmd.rightmove)>=126,"Camera turn preserves QL command scale");
 }
 check(psyz_v2[0].spin_start==0,"Observed full turn finishes after 950ms");
 float ground_yaw=Psyz_V2CircleYaw(0,1,320,25);
 check(fabsf(272*cosf((ground_yaw-45)*.01745329252f)-240)<.02f,"Circle preparation accounts for ground friction before acceleration");
 reset();enabled.integer=0;v2var.integer=1;world[0].health=125;client.ps.stats[STAT_ARMOR]=125;
 Psyz_V2Move(&world[0]);client.pers.cmd.serverTime+=1000;world[0].health=124;client.ps.stats[STAT_ARMOR]=124;
 Psyz_V2Move(&world[0]);check(psyz_v2[0].combat_until<=client.pers.cmd.serverTime,"Natural overheal/overarmor decay is not incoming combat damage");
 world[201].inuse=1;world[201].item=&red;world[201].r.contents=1;psyz_goal_known[201]=1;
 auto &tp=psyz_v2[0];tp.tp_active=1;tp.tp_since=client.pers.cmd.serverTime;
 int jump_point=0;while(!psyz_v2_tp_points[jump_point].jump)jump_point++;
 tp.tp_point=jump_point;memcpy(client.ps.origin,psyz_v2_tp_points[jump_point].p,12);client.ps.velocity[0]=-320;
 check(Psyz_V2TPMove(&world[0],&tp,client.pers.cmd.serverTime)==1 && client.pers.cmd.upmove==127,"TP route executes its real AAS normal-jump link at the takeoff");
 client.ps.groundEntityNum=1023;client.pers.cmd.serverTime+=25;Psyz_V2TPMove(&world[0],&tp,client.pers.cmd.serverTime);
 check(client.pers.cmd.upmove==0,"TP normal jump releases upmove in flight");
 Psyz_V2TPMove(&world[0],&tp,tp.tp_since+16001);check(!tp.tp_active,"TP route has a finite control budget");
 v2_f01c_regressions();
 v2_movement_continuity_regressions();
 v2_walk_regressions();
 std::cout<<"Native prealpha and V2 contextual scenarios passed\n";return 0;
 }catch(const std::exception &e){std::cerr<<e.what()<<'\n';return 1;}}
