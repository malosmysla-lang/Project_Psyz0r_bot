/* Blood Run V2 execution. Independent of the legacy PreAlpha switch.
 * Only own inventory, public item clocks, stock goals and recorded map routes.
 * No writes to player physics except explicitly marked, empty-LAB probe setup.
 */
#include "psyz_v2_red_presets.h"
#include "psyz_v2_spin_reference.h"
#include "psyz_v2_tp_path.h"
#include "psyz_transport_ports.h"
#include "psyz_v2_walk.h"
typedef struct {
    void *bot_state;
    int target,since,progress_at,last_time,combat_until,health,armor,log_at;
    float best_distance,look_yaw,last_pos[3];
    int banned[1024],teleport_until,red_lock_until,damage_at;
    int jump_banned[PSYZ_V2_RED_COUNT];
    int jump,jump_phase,jump_since,launch_at,shot_ammo,shot_at,picked_at,cooldown,probe;
    int jump_probe_active;
    int strafe_since,strafe_until,strafe_last_ground,strafe_jumps,strafe_log,strafe_phase,strafe_beat;
    int strafe_forward,strafe_right,rail_jump_log;
    float strafe_heading,strafe_peak,strafe_view,strafe_cmd_yaw;
    int spin_start,spin_cooldown,spin_probe;float spin_yaw;
    int movement_probe,movement_probe_at,fire_count[16],fire_log_at[16];
    int tp_active,tp_point,tp_since,tp_picked,tp_progress_at,tp_last_point,tp_move_at;
    float tp_best_distance;
    PsyzV2WalkState walk;
    unsigned int lease_generation,lease_vm;
    int lease_active,lease_target,lease_releases,goal_mutations,observed_item;
    void *lease_state;
    unsigned char lease_goal[64],observed_goal[64];
} PsyzV2State;
static PsyzV2State psyz_v2[64];
static unsigned int psyz_v2_vm_generation;
static int psyz_v2_reject_goal;
static int Psyz_V2LabEmpty(void);
static int Psyz_V2Enabled(void){
    cvar_t *v=Cvar_FindVar("qlx_psyzV2"),*m=Cvar_FindVar("mapname"),*t=Cvar_FindVar("qlx_psyzTestInstance"),*p=Cvar_FindVar("net_port");
    cvar_t *lab=Cvar_FindVar("qlx_psyzV2Lab");
    return v && v->integer==1 && t && t->integer==1 && m && !strcmp(m->string,"bloodrun") && p &&
        (Psyz_TrainingPort(p->integer) || (Psyz_LabPort(p->integer) && lab && lab->integer==1));
}
static int Psyz_V2TrainingBound(const gentity_t *own){
    cvar_t *on=Cvar_FindVar("qlx_psyzSpawnTraining"),*slot=Cvar_FindVar("qlx_psyzTrainingSlot");
    return on && on->integer==1 && slot && slot->integer==own->s.number;
}
static void Psyz_V2CommandBegin(gentity_t *own){
    if(!Psyz_V2Enabled() || !Psyz_IsOurBot(own) || own->s.number<0 || own->s.number>=64)return;
    PsyzV2WalkState *w=&psyz_v2[own->s.number].walk;const usercmd_t *c=&own->client->pers.cmd;
    w->raw_valid=1;w->raw_time=c->serverTime;
    w->raw[0]=c->forwardmove;w->raw[1]=c->rightmove;w->raw[2]=c->upmove;w->raw[3]=c->weapon;w->raw[4]=c->buttons;
    w->raw_angles[0]=c->angles[0];w->raw_angles[1]=c->angles[1];
}
static void Psyz_V2CommandFinal(gentity_t *own){
    if(!Psyz_V2Enabled() || !Psyz_IsOurBot(own) || own->s.number<0 || own->s.number>=64)return;
    PsyzV2State *s=&psyz_v2[own->s.number];PsyzV2WalkState *w=&s->walk;const usercmd_t *c=&own->client->pers.cmd;
    const playerState_t *ps=&own->client->ps;w->previous_motion=c->forwardmove!=0 || c->rightmove!=0;
    /* Trusted native clock for the existing FF cursor. Functional freshness
       must not depend on verbose debug tracing or autonomous strafe activity. */
    if(!w->clock_started || c->serverTime<w->clock_log_at || c->serverTime-w->clock_log_at>=500){
        w->clock_started=1;w->clock_log_at=c->serverTime;w->clock_events++;
        fprintf(stderr,"PSYZ_V2_CLOCK t=%d slot=%d\n",c->serverTime,own->s.number);
    }
    cvar_t *trace=Cvar_FindVar("qlx_psyzV2WalkTrace");
    if(!trace || trace->integer!=1 || c->serverTime-w->log_at<200)return;
    w->log_at=c->serverTime;
    fprintf(stderr,"PSYZ_V2_WALK t=%d slot=%d mode=%s reason=%s target=%d lease_active=%d lease_target=%d lease_gen=%u observed_item=%d recovery_until=%d recovery_count=%d motion_ms=%d hold_ms=%d jump=%d phase=%d tp=%d raw=%d,%d,%d,%d,%d out=%d,%d,%d,%d,%d pitch=%.2f yaw=%.2f pos=%.3f,%.3f,%.3f vel=%.3f,%.3f,%.3f ground=%d pmtype=%d\n",
        c->serverTime,own->s.number,Psyz_V2WalkModeName(w->mode),w->reason?w->reason:"none",s->target,s->lease_active,s->lease_target,s->lease_generation,s->observed_item,w->recovery_until,w->recovery_count,
        w->watch_active?c->serverTime-w->watch_since:0,w->hold_ms,s->jump,s->jump_phase,s->tp_active,
        w->raw[0],w->raw[1],w->raw[2],w->raw[3],w->raw[4],c->forwardmove,c->rightmove,c->upmove,c->weapon,c->buttons,
        ps->viewangles[0],ps->viewangles[1],ps->origin[0],ps->origin[1],ps->origin[2],ps->velocity[0],ps->velocity[1],ps->velocity[2],ps->groundEntityNum,ps->pm_type);
}
static void Psyz_V2Reset(void){
    memset(psyz_v2,0,sizeof(psyz_v2));psyz_v2_reject_goal=0;
    if(!++psyz_v2_vm_generation)psyz_v2_vm_generation=1;
    for(int i=0;i<64;i++){psyz_v2[i].target=-1;psyz_v2[i].jump=-1;psyz_v2[i].observed_item=-1;}
}
static int Psyz_V2Ready(const gentity_t *own){
    return own->health>=100 && own->client->ps.stats[STAT_ARMOR]>=100 &&
        Psyz_TrinityReady(own->client->ps.stats[STAT_WEAPONS],own->client->ps.ammo)>=2;
}
static int Psyz_V2Minor(const char *c){
    return !strcmp(c,"item_armor_shard") || !strcmp(c,"item_health_small");
}
static float Psyz_V2Weight(gentity_t *e,gentity_t *own,int combat){
    const char *c=e->item->classname;playerState_t *ps=&own->client->ps;
    int h=own->health,a=ps->stats[STAT_ARMOR],guns=Psyz_TrinityReady(ps->stats[STAT_WEAPONS],ps->ammo);
    if(Psyz_V2Minor(c))return combat || !(Psyz_V2Ready(own) || h<70)?0:!strcmp(c,"item_armor_shard")?(a<190?18:0):(h<100?24:0);
    if(!strcmp(c,"item_health_mega"))return h>=190?0:h<80?350:h<150?285:170;
    if(!strcmp(c,"item_armor_body"))return a>=190?0:a<100?310:220;
    if(!strcmp(c,"item_armor_combat"))return a>=150?0:a<100?260:135;
    if(!strncmp(c,"item_health",11))return h>=100?0:h<60?330:210;
    int w=!strcmp(c,"weapon_rocketlauncher")?5:!strcmp(c,"weapon_lightning")?6:!strcmp(c,"weapon_railgun")?7:
          !strcmp(c,"weapon_shotgun")?3:!strcmp(c,"weapon_plasmagun")?8:!strcmp(c,"weapon_grenadelauncher")?4:0;
    if(w){
        if(!(ps->stats[STAT_WEAPONS]&(1<<w)) || ps->ammo[w]<=0)return w>=5 && w<=7?(h<50?230:guns<2?335:235):w==3?155:w==8?120:55;
        return ps->ammo[w]<Psyz_Reserve(w)?150:0;
    }
    if(!strncmp(c,"ammo_",5))return Psyz_AmmoNeed(ps->stats[STAT_WEAPONS],ps->ammo,e->item->giTag);
    return 0;
}
static int Psyz_V2Red(void){
    for(int i=64;i<1024;i++)if(psyz_goal_known[i] && g_entities[i].inuse && g_entities[i].item &&
        g_entities[i].item->classname && !strcmp(g_entities[i].item->classname,"item_armor_body"))return i;
    return -1;
}
static int Psyz_V2TopGoal(PsyzV2State *s,void *out){
    if(!s->bot_state || !qagame)return 0;
    int gs;void *imports;int (*top)(int,void*);
    memcpy(&gs,(char*)s->bot_state+0x1968,4);memcpy(&imports,(char*)qagame+0x2d8000,sizeof(imports));
    if(!imports)return 0;memcpy(&top,(char*)imports+0x490,sizeof(top));
    memset(out,0,64);return top?top(gs,out):0;
}
static int Psyz_V2SameGoal(const void *a,const void *b){
    /* Verified origin/area/bounds/entity/number/flags prefix only. The tail of
       the bounded64-byte cache is not proof of the complete retail goal ABI. */
    return !memcmp(a,b,52);
}
static int Psyz_V2LeaseValid(const PsyzV2State *s){
    return s->lease_active && s->lease_vm==psyz_v2_vm_generation && s->lease_state==s->bot_state;
}
static int Psyz_V2KnownItemGoal(const void *goal){
    int id,flags;float p[3];memcpy(&id,(const char*)goal+40,4);memcpy(&flags,(const char*)goal+48,4);memcpy(p,goal,12);
    if(flags!=1 || id<64 || id>=1024 || !psyz_goal_known[id] || !g_entities[id].inuse ||
       !g_entities[id].item || !g_entities[id].item->classname || Psyz_Distance(p,g_entities[id].r.currentOrigin)>=64)return -1;
    return id;
}
static void Psyz_V2AcceptGoal(PsyzV2State *s,const void *goal){
    if(!Psyz_V2LeaseValid(s) || !Psyz_V2SameGoal(s->lease_goal,goal))s->lease_generation++;
    memcpy(s->lease_goal,goal,64);memcpy(&s->lease_target,(const char*)goal+40,4);
    s->lease_vm=psyz_v2_vm_generation;s->lease_state=s->bot_state;s->lease_active=1;
}
static int Psyz_V2GoalStack(PsyzV2State *s,void *state,void *output){
    int gs;void *imports;void (*pop)(int);void (*push)(int,void*);
    unsigned char current[64];s->bot_state=state;
    memcpy(&gs,(char*)state+0x1968,4);memcpy(&imports,(char*)qagame+0x2d8000,sizeof(imports));
    if(!imports)return 0;
    memcpy(&pop,(char*)imports+0x468,sizeof(pop));memcpy(&push,(char*)imports+0x460,sizeof(push));
    if(!pop || !push)return 0;
    int present=Psyz_V2TopGoal(s,current);
    if(present && Psyz_V2SameGoal(current,output)){Psyz_V2AcceptGoal(s,current);return 1;}
    /* A temporary NBG above an already accepted lease is stock navigation,
       not permission to pop/push the same V2 goal on every callback. */
    if(Psyz_V2LeaseValid(s) && Psyz_V2SameGoal(s->lease_goal,output))return 0;
    if(present && Psyz_V2KnownItemGoal(current)<0 &&
       !(Psyz_V2LeaseValid(s) && Psyz_V2SameGoal(current,s->lease_goal)))return 0;
    if(present)pop(gs);push(gs,output);s->goal_mutations++;
    if(!Psyz_V2TopGoal(s,current) || !Psyz_V2SameGoal(current,output))return 0;
    Psyz_V2AcceptGoal(s,current);return 1;
}
static void Psyz_V2PointGoal(void *output,const float *p,int area){
    /* Preserve real goal bounds; alter only position, valid AAS area and item flag. */
    int flags=0;memcpy(output,p,12);memcpy((char*)output+12,&area,4);memcpy((char*)output+48,&flags,4);
}
static int Psyz_V2JumpMask(void){cvar_t *m=Cvar_FindVar("qlx_psyzV2JumpMask");return m?m->integer&31:0;}
static int Psyz_V2NearestJump(const gentity_t *own,const PsyzV2State *s,int now){
    const playerState_t *ps=&own->client->ps;
    if(own->health<95 || !(ps->stats[STAT_WEAPONS]&(1<<5)) || ps->ammo[5]<=0 ||
       now<s->cooldown || (s->damage_at && now-s->damage_at<750))return -1;
    int plan=-1,mask=Psyz_V2JumpMask();float nearest=650;
    for(int j=0;j<PSYZ_V2_RED_COUNT;j++)if((mask&(1<<j)) && now>=s->jump_banned[j]){
        const PsyzV2RedPreset *r=&psyz_v2_red_presets[j];
        float d=Psyz_Distance(ps->origin,r->runup);
        if(d<nearest && fabsf(ps->origin[2]-r->start[2])<48){nearest=d;plan=j;}
    }
    return plan;
}
static void Psyz_V2StartJump(gentity_t *own,PsyzV2State *s,int now,int plan){
    s->jump=plan;s->jump_phase=0;s->jump_since=now;s->picked_at=0;s->shot_at=0;
    s->red_lock_until=now+12000;
    fprintf(stderr,"PSYZ_V2_RJ_BEGIN slot=%d t=%d preset=%d target=%d source=observed_trajectory\n",own->s.number,now,plan,s->target);
}
static int Psyz_V2ReleaseRouteGoal(PsyzV2State *s){
    int valid=Psyz_V2LeaseValid(s);s->lease_active=0;
    if(!valid || !s->bot_state)return 0;
    /* A lease is proof of an accepted goal, independent of selector.target.
       Never expire a foreign LTG just because an old target field survived. */
    void *imports;int gs;int (*top)(int,void*);void (*pop)(int);unsigned char current[64];
    memcpy(&imports,(char*)qagame+0x2d8000,sizeof(imports));if(!imports)return 0;
    memcpy(&gs,(char*)s->bot_state+0x1968,4);
    memcpy(&top,(char*)imports+0x490,sizeof(top));memcpy(&pop,(char*)imports+0x468,sizeof(pop));
    if(top && pop && top(gs,current)){
        if(Psyz_V2SameGoal(current,s->lease_goal)){
            float zero=0;memcpy((char*)s->bot_state+0x179c,&zero,4);pop(gs);s->lease_releases++;return 1;
        }
    }
    return 0;
}
static void Psyz_V2TPEnd(gentity_t *own,PsyzV2State *s,int now,const char *reason){
    int red=Psyz_V2Red();
    fprintf(stderr,"PSYZ_V2_TP_END slot=%d t=%d outcome=%s point=%d\n",own->s.number,now,reason,s->tp_point);
    if(!s->tp_picked && red>=0)s->banned[red]=now+4000;
    Psyz_V2ReleaseRouteGoal(s);
    s->tp_active=s->tp_progress_at=s->tp_move_at=s->red_lock_until=0;s->target=-1;
}
static void Psyz_V2MaintainGoal(PsyzV2State *s,const float *position,int area){
    /* A waypoint transition may replace our own top. A temporary stock NBG
       may finish naturally; do not fight it by restoring a goal every tick. */
    if(!s->bot_state || s->target<64 || s->target>=1024 || !psyz_goal_known[s->target])return;
    void *imports;int gs;int (*top)(int,void*);void (*pop)(int);void (*push)(int,void*);
    unsigned char current[64],wanted[64];
    memcpy(&imports,(char*)qagame+0x2d8000,sizeof(imports));
    memcpy(&gs,(char*)s->bot_state+0x1968,4);if(!imports)return;
    memcpy(&top,(char*)imports+0x490,sizeof(top));memcpy(&pop,(char*)imports+0x468,sizeof(pop));
    memcpy(&push,(char*)imports+0x460,sizeof(push));if(!top || !pop || !push)return;
    memcpy(wanted,psyz_goal_cache[s->target],64);
    if(position)Psyz_V2PointGoal(wanted,position,area);
    if(Psyz_V2LeaseValid(s) && Psyz_V2SameGoal(s->lease_goal,wanted))return;
    int present=top(gs,current);
    if(present && Psyz_V2SameGoal(current,wanted)){Psyz_V2AcceptGoal(s,current);return;}
    if(present && !(Psyz_V2LeaseValid(s) && Psyz_V2SameGoal(current,s->lease_goal)))return;
    if(present)pop(gs);push(gs,wanted);s->goal_mutations++;
    memset(current,0,sizeof(current));if(top(gs,current) && Psyz_V2SameGoal(current,wanted))Psyz_V2AcceptGoal(s,current);
}
static void Psyz_V2Goal(void *state,void *output,gentity_t *own){
    if(!Psyz_V2Enabled() || own->s.number<0 || own->s.number>=64)return;
    PsyzV2State *s=&psyz_v2[own->s.number];playerState_t *ps=&own->client->ps;int now=own->client->pers.cmd.serverTime;
    s->bot_state=state;
    unsigned char original[64];memcpy(original,output,64);
    if(now<s->walk.recovery_until || Psyz_V2TrainingBound(own))return;
    int combat=(own->client->pers.cmd.buttons&1) || now<s->combat_until;
    if(s->movement_probe>0 && s->movement_probe<3 && s->movement_probe_at && now-s->movement_probe_at<1800 && Psyz_V2LabEmpty()){
        for(int i=64;i<1024;i++)if(psyz_goal_known[i] && g_entities[i].item && !strcmp(g_entities[i].item->classname,"item_health_mega")){
            s->target=i;memcpy(output,psyz_goal_cache[i],64);
            if(!Psyz_V2GoalStack(s,state,output))memcpy(output,original,64);return;
        }
    }
    int red=Psyz_V2Red();
    if(s->tp_active){
        int available=red>=0 && (g_entities[red].r.contents || (g_entities[red].nextthink>now && g_entities[red].nextthink<s->tp_since+16000));
        if(now-s->tp_since>16000 || !available || s->tp_picked || (combat && own->health<80)){
            Psyz_V2TPEnd(own,s,now,s->tp_picked?"target_pickup":"timeout_unavailable_or_combat");
        }else{
            s->target=red;
            memcpy(output,psyz_goal_cache[red],64);
            if(s->tp_point<PSYZ_V2_TP_COUNT)Psyz_V2PointGoal(output,psyz_v2_tp_points[s->tp_point].p,psyz_v2_tp_points[s->tp_point].area);
            if(!Psyz_V2GoalStack(s,state,output))memcpy(output,original,64);return;
        }
    }
    if(s->jump>=0 && s->target==red && red>=0){
        memcpy(output,psyz_goal_cache[red],64);
        if(s->jump_phase<3)Psyz_V2PointGoal(output,psyz_v2_red_presets[s->jump].runup,psyz_v2_red_presets[s->jump].area);
        if(!Psyz_V2GoalStack(s,state,output))memcpy(output,original,64);return;
    }
    int selected=-1;float best=-1e9f;
    int locked=red>=0 && s->target==red && now<s->red_lock_until && own->health>=80 &&
        ps->stats[STAT_ARMOR]<190 && now>=s->banned[red] &&
        !(s->damage_at && now-s->damage_at<750);
    if(locked && !g_entities[red].r.contents){
        float travel=Psyz_Distance(ps->origin,g_entities[red].r.currentOrigin)/300.f+
            fabsf(ps->origin[2]-g_entities[red].r.currentOrigin[2])/250.f;
        if(g_entities[red].nextthink<=now || g_entities[red].nextthink>now+(travel+2.5f)*1000)locked=0;
    }
    if(!locked)s->red_lock_until=0;
    /* A new resource jump must not replace active combat. An already accepted
       route returns above and still ignores a stock attack request by itself. */
    int red_plan=combat?-1:Psyz_V2NearestJump(own,s,now);
    for(int i=64;i<1024;i++){
        gentity_t *e=&g_entities[i];
        if(!psyz_goal_known[i] || s->banned[i]>now || !e->inuse || !e->item || !e->item->classname)continue;
        if(locked && i!=red)continue;
        float weight=Psyz_V2Weight(e,own,combat);if(weight<=0)continue;
        float distance=Psyz_Distance(ps->origin,e->r.currentOrigin);
        float travel=distance/300.f+fabsf(ps->origin[2]-e->r.currentOrigin[2])/250.f;
        float until=e->r.contents?0:(e->nextthink>now?(e->nextthink-now)/1000.f:10000);
        int major=i==red || !strcmp(e->item->classname,"item_health_mega") || !strcmp(e->item->classname,"item_armor_combat");
        if(until>0 && (!major || until>travel+2.5f || (own->health<60 && until>travel+.5f)))continue;
        float score=weight-travel*26-fmaxf(0,until-travel)*35;
        if(i==red && red_plan>=0 && ps->stats[STAT_ARMOR]<100)score+=180;
        if(i==red && now<s->teleport_until)score+=200;
        if(distance<112 && fabsf(ps->origin[2]-e->r.currentOrigin[2])<40 && e->r.contents)score+=80;
        if(i==s->target && now-s->since<750)score+=30;
        if(score>best){best=score;selected=i;}
    }
    /* Resource recovery replaces only item navigation. Combat aim/fire stay stock. */
    if(selected<0){
        if(Psyz_V2ReleaseRouteGoal(s))psyz_v2_reject_goal=1;
        s->target=-1;s->red_lock_until=0;return;
    }
    float distance=Psyz_Distance(ps->origin,g_entities[selected].r.currentOrigin);
    if(selected!=s->target){
        s->target=selected;s->since=s->progress_at=now;s->best_distance=distance;s->look_yaw=ps->viewangles[1];
        s->red_lock_until=selected==red?now+12000:0;
        fprintf(stderr,"PSYZ_V2_TARGET slot=%d t=%d entity=%d class=%s hp=%d armor=%d guns=%d combat=%d ready=%d due=%d\n",
            own->s.number,now,selected,g_entities[selected].item->classname,own->health,ps->stats[STAT_ARMOR],
            Psyz_TrinityReady(ps->stats[STAT_WEAPONS],ps->ammo),combat,Psyz_V2Ready(own),g_entities[selected].r.contents?now:g_entities[selected].nextthink);
    }else if(distance<s->best_distance-20){s->best_distance=distance;s->progress_at=now;}
    memcpy(output,psyz_goal_cache[selected],64);
    int plan=selected==red?red_plan:-1;
    if(plan>=0)Psyz_V2PointGoal(output,psyz_v2_red_presets[plan].runup,psyz_v2_red_presets[plan].area);
    if(Psyz_V2GoalStack(s,state,output)){
        if(plan>=0)Psyz_V2StartJump(own,s,now,plan);
    }else memcpy(output,original,64);
}
static void Psyz_V2View(usercmd_t *cmd,const playerState_t *ps,float pitch,float yaw){
    cmd->angles[0]=(int)(pitch*65536.f/360.f)-ps->delta_angles[0];
    cmd->angles[1]=(int)(yaw*65536.f/360.f)-ps->delta_angles[1];
}
static void Psyz_V2Wish(usercmd_t *cmd,float yaw,float x,float y,float magnitude){
    float length=hypotf(x,y);if(length<.01f){cmd->forwardmove=cmd->rightmove=0;return;}
    x/=length;y/=length;float a=yaw*.01745329252f;
    float f=x*cosf(a)+y*sinf(a),r=x*sinf(a)-y*cosf(a);
    float scale=magnitude/fmaxf(fabsf(f),fabsf(r));
    cmd->forwardmove=(signed char)fmaxf(-127,fminf(127,f*scale));
    cmd->rightmove=(signed char)fmaxf(-127,fminf(127,r*scale));
}
static float Psyz_V2CircleYaw(float heading,int beat,float speed,int dt){
    /* Ground friction/acceleration differ from the air-strafe projection. */
    float seconds=dt/1000.f,after=fmaxf(0,speed-fmaxf(speed,100)*6*seconds);
    float projection=fmaxf(0,320-320*10*seconds);
    float angle=after>projection?acosf(fminf(1,projection/after))*57.2957795f:0;
    return heading+beat*(45-angle);
}
static float Psyz_V2AirYaw(float heading,int beat,float speed,int dt){
    /* The useful projection is below320 even at nominal run speed. Testing
       speed>320 instead would request a straight wish and plateau at320. */
    float projection=fmaxf(0,320.f-320.f*dt/1000.f);
    float angle=speed>projection?acosf(fminf(1,projection/speed))*57.2957795f:0;
    return heading+beat*(45-angle);
}
static void Psyz_V2JumpEnd(gentity_t *own,PsyzV2State *s,int now,const char *reason){
    fprintf(stderr,"PSYZ_V2_RJ_END slot=%d t=%d preset=%d target=%d outcome=%s pickup_confirmed=%d pos=%.2f,%.2f,%.2f\n",
        own->s.number,now,s->jump,s->target,reason,s->picked_at>0,own->client->ps.origin[0],own->client->ps.origin[1],own->client->ps.origin[2]);
    if(s->jump>=0 && s->jump<PSYZ_V2_RED_COUNT && !s->picked_at)s->jump_banned[s->jump]=now+8000;
    Psyz_V2ReleaseRouteGoal(s);
    s->jump=-1;s->cooldown=now+(s->picked_at?7000:500);s->target=-1;s->red_lock_until=0;
    s->jump_probe_active=0;
}
static int Psyz_V2LabEmpty(void){
    cvar_t *p=Cvar_FindVar("net_port"),*l=Cvar_FindVar("qlx_psyzV2Lab");
    if(!p || !Psyz_LabPort(p->integer) || !l || l->integer!=1)return 0;
    for(int i=0;i<64;i++)if(g_entities[i].inuse && g_entities[i].client && !(g_entities[i].r.svFlags&8))return 0;
    return 1;
}
static void Psyz_V2LabParkOthers(gentity_t *own){
    if(!Psyz_V2LabEmpty())return;
    const float p[3]={960,-1104,88.125f};
    for(int i=0;i<64;i++)if(g_entities[i].inuse && g_entities[i].client && &g_entities[i]!=own && (g_entities[i].r.svFlags&8)){
        memcpy(g_entities[i].client->ps.origin,p,12);memcpy(g_entities[i].r.currentOrigin,p,12);
        memset(g_entities[i].client->ps.velocity,0,12);
    }
}
static void Psyz_V2Probe(gentity_t *own,PsyzV2State *s,int now){
    cvar_t *p=Cvar_FindVar("qlx_psyzV2JumpProbe");int request=p?p->integer:0;
    if(!request){s->probe=0;return;}
    if(request<1 || request>5 || s->probe==request || !Psyz_V2LabEmpty())return;
    int red=Psyz_V2Red();if(red<0 || !g_entities[red].r.contents)return;
    s->probe=request;const PsyzV2RedPreset *r=&psyz_v2_red_presets[request-1];playerState_t *ps=&own->client->ps;
    /* Controlled initial state ONLY. After this all movement is normal usercmd physics. */
    memcpy(ps->origin,r->runup,12);memcpy(own->r.currentOrigin,r->runup,12);memset(ps->velocity,0,12);
    own->health=ps->stats[STAT_HEALTH]=125;ps->stats[STAT_ARMOR]=100;ps->stats[STAT_WEAPONS]|=1<<5;ps->ammo[5]=20;
    s->target=red;s->jump=request-1;s->jump_phase=1;s->jump_since=now;s->picked_at=s->shot_at=0;
    s->jump_probe_active=1;Psyz_V2LabParkOthers(own);
    fprintf(stderr,"PSYZ_V2_PROBE_SETUP slot=%d t=%d preset=%d empty_lab=1 position_write=initial_state_only\n",own->s.number,now,request-1);
}
static int Psyz_V2JumpMove(gentity_t *own,PsyzV2State *s,int now){
    if(s->jump<0)return 0;
    playerState_t *ps=&own->client->ps;usercmd_t *cmd=&own->client->pers.cmd;
    const PsyzV2RedPreset *r=&psyz_v2_red_presets[s->jump];
    if(s->picked_at){Psyz_V2JumpEnd(own,s,now,"target_pickup");return 0;}
    if(now-s->jump_since>6500 || now<s->jump_since || own->health<45 || ps->ammo[5]<=0){Psyz_V2JumpEnd(own,s,now,"timeout_or_resources");return 0;}
    if(s->damage_at && now-s->damage_at<750 && s->jump_phase<3 && !Psyz_V2LabEmpty()){
        Psyz_V2JumpEnd(own,s,now,"incoming_damage");return 0;
    }
    if(s->jump_phase==0){
        Psyz_V2MaintainGoal(s,r->runup,r->area);
        if(Psyz_Distance(ps->origin,r->runup)>28)return 0;
        s->jump_phase=1;s->jump_since=now;
    }
    float heading=atan2f(r->velocity[1],r->velocity[0])*57.2957795f;
    cmd->weapon=5;cmd->buttons&=~1;cmd->upmove=0;
    if(s->jump_phase==1){
        Psyz_V2View(cmd,ps,0,heading);cmd->forwardmove=cmd->rightmove=0;
        if(ps->weapon!=5 || ps->weaponTime>0 || ps->groundEntityNum==1023 || hypotf(ps->velocity[0],ps->velocity[1])>35)return 1;
        s->jump_phase=2;s->jump_since=now;
        fprintf(stderr,"PSYZ_V2_RJ_RUNUP slot=%d t=%d preset=%d\n",own->s.number,now,s->jump);
    }
    if(s->jump_phase==2){
        float dx=r->start[0]-ps->origin[0],dy=r->start[1]-ps->origin[1];float speed=hypotf(r->velocity[0],r->velocity[1]);
        float ux=r->velocity[0]/speed,uy=r->velocity[1]/speed,remaining=dx*ux+dy*uy,lateral=dx*uy-dy*ux;
        Psyz_V2View(cmd,ps,0,heading);
        Psyz_V2Wish(cmd,heading,ux+dx*.006f,uy+dy*.006f,fminf(127,speed/320.f*127.f));
        if(remaining<10 && remaining> -28 && fabsf(lateral)<24 && hypotf(ps->velocity[0],ps->velocity[1])>speed*.85f){
            cmd->upmove=127;s->jump_phase=3;s->launch_at=now;s->shot_ammo=ps->ammo[5];
            fprintf(stderr,"PSYZ_V2_RJ_LAUNCH slot=%d t=%d preset=%d pos=%.2f,%.2f,%.2f speed=%.2f\n",own->s.number,now,s->jump,ps->origin[0],ps->origin[1],ps->origin[2],hypotf(ps->velocity[0],ps->velocity[1]));
        }else if(remaining< -28 || fabsf(lateral)>60 || now-s->jump_since>2000){Psyz_V2JumpEnd(own,s,now,"runup_diverged");return 0;}
        return 1;
    }
    int elapsed=now-s->launch_at;const PsyzV2FlightPoint *point=&r->flight[r->count-1];
    for(int i=1;i<r->count;i++)if(r->flight[i].ms>=elapsed+75){point=&r->flight[i];break;}
    float yaw=point->view[1],pitch=0;
    /* Demo EV_FIRE_WEAPON is observed after PM_Weapon. The first floor-RJ
       needs one command frame of lead to reproduce its recorded blast timing. */
    int fire_delay=r->shot_ms-(s->jump==0?25:0);
    if(elapsed>=fire_delay && !s->shot_at){
        pitch=r->shot_view[0];yaw=r->shot_view[1];
        if(ps->weapon==5 && ps->weaponTime<=0){cmd->buttons|=1;s->shot_at=now;
            fprintf(stderr,"PSYZ_V2_RJ_SHOT slot=%d t=%d preset=%d elapsed=%d pitch=%.2f yaw=%.2f\n",own->s.number,now,s->jump,elapsed,pitch,yaw);}
    }
    Psyz_V2View(cmd,ps,pitch,yaw);
    Psyz_V2Wish(cmd,yaw,point->v[0]+(point->p[0]-ps->origin[0])*4,point->v[1]+(point->p[1]-ps->origin[1])*4,127);
    if(elapsed>r->flight[r->count-1].ms-100 && s->target>=0){
        const float *p=g_entities[s->target].r.currentOrigin;
        Psyz_V2Wish(cmd,yaw,(p[0]-ps->origin[0])*4-ps->velocity[0],(p[1]-ps->origin[1])*4-ps->velocity[1],127);
    }
    if(elapsed>2800){Psyz_V2JumpEnd(own,s,now,"no_target_pickup");return 0;}
    return 1;
}
static int Psyz_V2TPMove(gentity_t *own,PsyzV2State *s,int now){
    if(!s->tp_active)return 0;
    int red=Psyz_V2Red();playerState_t *ps=&own->client->ps;usercmd_t *cmd=&own->client->pers.cmd;
    if(s->tp_picked || red<0 || now-s->tp_since>16000 || own->health<80 || (!g_entities[red].r.contents && g_entities[red].nextthink>s->tp_since+16000)){
        Psyz_V2TPEnd(own,s,now,s->tp_picked?"target_pickup":"timeout_unavailable_or_combat");return 0;
    }
    s->target=red;
    while(s->tp_point<PSYZ_V2_TP_COUNT && !psyz_v2_tp_points[s->tp_point].jump &&
          hypotf(ps->origin[0]-psyz_v2_tp_points[s->tp_point].p[0],ps->origin[1]-psyz_v2_tp_points[s->tp_point].p[1])<18 &&
          fabsf(ps->origin[2]-psyz_v2_tp_points[s->tp_point].p[2])<32)s->tp_point++;
    const float *p=s->tp_point<PSYZ_V2_TP_COUNT?psyz_v2_tp_points[s->tp_point].p:g_entities[red].r.currentOrigin;
    float dx=p[0]-ps->origin[0],dy=p[1]-ps->origin[1],distance=hypotf(dx,dy);
    if(!s->tp_progress_at || s->tp_last_point!=s->tp_point){
        s->tp_progress_at=now;s->tp_last_point=s->tp_point;s->tp_best_distance=distance;
    }else if(distance<s->tp_best_distance-4){s->tp_progress_at=now;s->tp_best_distance=distance;}
    else if(now-s->tp_progress_at>2000){
        Psyz_V2TPEnd(own,s,now,"no_progress");return 0;
    }
    Psyz_V2MaintainGoal(s,s->tp_point<PSYZ_V2_TP_COUNT?p:NULL,
        s->tp_point<PSYZ_V2_TP_COUNT?psyz_v2_tp_points[s->tp_point].area:0);
    int jump=s->tp_point<PSYZ_V2_TP_COUNT && psyz_v2_tp_points[s->tp_point].jump;
    float heading=atan2f(dy,dx)*57.2957795f,yaw=(cmd->angles[1]+ps->delta_angles[1])*360.f/65536.f;
    int dt=s->tp_move_at?now-s->tp_move_at:25;
    if(dt<0)dt=0;if(dt>100)dt=100;s->tp_move_at=now;
    if(!(cmd->buttons&1)){
        yaw=Psyz_TurnToward(ps->viewangles[1],heading,240.f*dt/1000.f);Psyz_V2View(cmd,ps,0,yaw);
    }
    float x=dx*5-ps->velocity[0]*.65f,y=dy*5-ps->velocity[1]*.65f,magnitude=127;
    if(jump){x=dx;y=dy;}
    if(p[2]<ps->origin[2]-48 && distance<70)magnitude=45;
    if(!jump && s->tp_point>=PSYZ_V2_TP_COUNT && distance<35)magnitude=fmaxf(40,distance/35*100);
    Psyz_V2Wish(cmd,yaw,x,y,magnitude);cmd->upmove=0;s->strafe_until=0;
    if(jump && distance<28 && ps->groundEntityNum!=1023 && hypotf(ps->velocity[0],ps->velocity[1])>=280){
        cmd->upmove=127;s->tp_point++;
        fprintf(stderr,"PSYZ_V2_TP_JUMP slot=%d t=%d speed=%.2f\n",own->s.number,now,hypotf(ps->velocity[0],ps->velocity[1]));
    }
    return 1;
}
static int Psyz_V2StraightCorridor(const playerState_t *ps,float heading){
    for(size_t r=0;r<PSYZ_ALL_ROUTE_COUNT;r++){
        const PsyzLearnedRoute *route=Psyz_Route(r);
        for(int i=0;i+3<route->count;i++){
            if(Psyz_Distance(ps->origin,route->points[i].p)>60)continue;
            const float *a=route->points[i].p,*b=route->points[i+3].p;
            if(fabsf(a[2]-b[2])>16 || hypotf(b[0]-a[0],b[1]-a[1])<165)continue;
            float axis=atan2f(b[1]-a[1],b[0]-a[0])*57.2957795f;
            if(fabsf(Psyz_Angle(axis-heading))>12)continue;
            int straight=1;
            for(int j=i+1;j<i+3;j++){
                const float *p=route->points[j].p;float yaw=atan2f(p[1]-a[1],p[0]-a[0])*57.2957795f;
                if(fabsf(Psyz_Angle(yaw-axis))>10 || fabsf(p[2]-a[2])>16)straight=0;
            }
            if(straight)return 1;
        }
    }
    return 0;
}
static void Psyz_V2RememberStrafe(PsyzV2State *s,const usercmd_t *cmd,const playerState_t *ps){
    s->strafe_forward=cmd->forwardmove;s->strafe_right=cmd->rightmove;
    s->strafe_view=s->strafe_cmd_yaw=(cmd->angles[1]+ps->delta_angles[1])*360.f/65536.f;
}
static void Psyz_V2StrafeEnd(gentity_t *own,PsyzV2State *s,int now,const char *reason){
    if(s->strafe_until && now-s->strafe_log>=250){s->strafe_log=now;
        fprintf(stderr,"PSYZ_V2_STRAFE_END slot=%d t=%d reason=%s\n",own->s.number,now,reason);}
    s->strafe_until=0;
}
static void Psyz_V2RailGroundCombat(gentity_t *own,PsyzV2State *s,int now){
    playerState_t *ps=&own->client->ps;usercmd_t *cmd=&own->client->pers.cmd;
    if(s->jump>=0 || s->tp_active || ps->groundEntityNum==1023 || ps->weapon!=7 || cmd->weapon!=7 || cmd->upmove<=0)return;
    int attack=cmd->buttons&1,cooldown=ps->weaponTime>0 && now<s->combat_until;
    if(!attack && !cooldown)return;
    /* Only the grounded combat takeoff is suppressed. Route controllers have
       priority, and neither airborne commands nor physical velocity are reset. */
    cmd->upmove=0;
    if(now-s->rail_jump_log>=500){s->rail_jump_log=now;
        fprintf(stderr,"PSYZ_V2_RG_GROUND slot=%d t=%d reason=%s\n",own->s.number,now,attack?"attack":"combat_cooldown");}
}
static void Psyz_V2ObserveWalkGoal(PsyzV2State *s){
    s->observed_item=-1;
    if(Psyz_V2TopGoal(s,s->observed_goal))s->observed_item=Psyz_V2KnownItemGoal(s->observed_goal);
    else s->lease_active=0; /* Stock completion/pop must not leave a shadow lease. */
}
static void Psyz_V2WalkRecover(gentity_t *own,PsyzV2State *s,int now,int outcome){
    int item=s->observed_item>=0?s->observed_item:s->lease_active?s->lease_target:-1;
    int released=Psyz_V2ReleaseRouteGoal(s);
    if(outcome==1 && !released && s->observed_item>=0 && s->bot_state){
        /* A verified stock item NBG can also stall after selector.target was
           cleared. Pop that exact observed top only; never expire its LTG. */
        unsigned char current[64];
        if(Psyz_V2TopGoal(s,current) && Psyz_V2SameGoal(current,s->observed_goal) && Psyz_V2KnownItemGoal(current)==item){
            void *imports;void (*pop)(int);int gs;
            memcpy(&imports,(char*)qagame+0x2d8000,sizeof(imports));
            memcpy(&gs,(char*)s->bot_state+0x1968,4);memcpy(&pop,(char*)imports+0x468,sizeof(pop));
            if(pop){pop(gs);s->lease_releases++;}
        }
    }
    if(outcome==1 && item>=64 && item<1024)s->banned[item]=now+8000;
    if(s->jump>=0 && outcome==1)Psyz_V2JumpEnd(own,s,now,"stock_approach_stalled");
    s->jump=-1;s->target=-1;s->tp_active=s->strafe_until=s->spin_start=s->red_lock_until=s->teleport_until=0;
    s->walk.recovery_until=now+3000;s->walk.recovery_count++;
    Psyz_V2WalkWatchReset(&s->walk);
    const char *reason=outcome==2?(s->walk.reason && !strcmp(s->walk.reason,"bounded_item_wait")?"item_wait_handoff":"combat_hold_handoff"):"physical_stall_handoff";
    Psyz_V2WalkMode(&s->walk,PSYZ_WALK_HANDBACK,now,reason);
    fprintf(stderr,"PSYZ_V2_WALK_RECOVERY slot=%d t=%d item=%d reason=%s stock_ms=3000\n",own->s.number,now,item,s->walk.reason);
}
static int Psyz_V2WalkLabMovement(void){
    if(!Psyz_V2LabEmpty())return 0;
    cvar_t *move=Cvar_FindVar("qlx_psyzV2MoveProbe"),*spin=Cvar_FindVar("qlx_psyzV2SpinProbe");
    cvar_t *jump=Cvar_FindVar("qlx_psyzV2JumpProbe"),*combat=Cvar_FindVar("qlx_psyzV2CombatProbe");
    return (move && move->integer>=1 && move->integer<=3) || (spin && spin->integer==1) ||
        (jump && jump->integer>=1 && jump->integer<=5) || (combat && combat->integer>=1 && combat->integer<=2);
}
static void Psyz_V2Move(gentity_t *own){
    if(!Psyz_V2Enabled() || !Psyz_IsOurBot(own) || own->s.number<0 || own->s.number>=64 || !own->client)return;
    PsyzV2State *s=&psyz_v2[own->s.number];playerState_t *ps=&own->client->ps;usercmd_t *cmd=&own->client->pers.cmd;int now=cmd->serverTime;
    if(own->health<=0 || ps->pm_type!=0){s->jump=-1;s->target=-1;s->lease_active=0;s->strafe_until=s->spin_start=s->jump_probe_active=s->tp_active=s->red_lock_until=s->damage_at=0;
        Psyz_V2WalkWatchReset(&s->walk);Psyz_V2WalkMode(&s->walk,PSYZ_WALK_INACTIVE,now,"dead_or_intermission");return;}
    if(now<s->last_time){memset(s,0,sizeof(*s));s->target=s->jump=-1;}
    if(!s->walk.raw_valid || s->walk.raw_time!=now)Psyz_V2CommandBegin(own);
    int dt=s->last_time?now-s->last_time:(now<25?now:25);
    if(dt>100){Psyz_V2StrafeEnd(own,s,now,"command_gap");dt=25;}
    if(dt<0)dt=0;
    int damaged=s->last_time && (s->health-own->health>1 || s->armor-ps->stats[STAT_ARMOR]>1);
    /* Before takeoff a stack loss is incoming pressure. After launch the
       expected rocket self-damage must not cancel the accepted flight. */
    int incoming=damaged && (s->jump<0 || s->jump_phase<3);
    if(incoming)s->damage_at=now;
    if((cmd->buttons&1) || incoming)s->combat_until=now+700;
    if(now>=s->walk.recovery_until && !Psyz_V2TrainingBound(own) && s->last_time && Psyz_Distance(ps->origin,s->last_pos)>256 &&
        ps->origin[0]< -480 && ps->origin[0]> -640 && ps->origin[1]>200 && ps->origin[2]>500){
        s->teleport_until=now+4000;fprintf(stderr,"PSYZ_V2_TELEPORT_EXIT slot=%d t=%d red_priority=1\n",own->s.number,now);
        s->tp_active=1;s->tp_point=0;s->tp_since=now;s->tp_picked=0;s->tp_progress_at=s->tp_move_at=0;
    }
    s->last_time=now;s->health=own->health;s->armor=ps->stats[STAT_ARMOR];memcpy(s->last_pos,ps->origin,12);
    Psyz_V2ObserveWalkGoal(s);
    if(now<s->walk.recovery_until){
        Psyz_V2WalkMode(&s->walk,PSYZ_WALK_HANDBACK,now,"stock_handoff");return;
    }
    if(Psyz_V2TrainingBound(own)){
        if(s->walk.mode!=PSYZ_WALK_TRAINING){Psyz_V2ReleaseRouteGoal(s);s->jump=-1;s->target=-1;s->tp_active=s->strafe_until=s->spin_start=s->red_lock_until=0;}
        Psyz_V2WalkWatchReset(&s->walk);Psyz_V2WalkMode(&s->walk,PSYZ_WALK_TRAINING,now,"explicit_training");return;
    }
    Psyz_V2Probe(own,s,now);
    if(Psyz_V2JumpMove(own,s,now) || (s->jump>=0 && s->jump_phase>0)){
        Psyz_V2WalkWatchReset(&s->walk);Psyz_V2WalkMode(&s->walk,PSYZ_WALK_RJ_EXECUTE,now,"accepted_rj");return;
    }
    cvar_t *move_probe=Cvar_FindVar("qlx_psyzV2MoveProbe");int request=move_probe?move_probe->integer:0;
    if(!request)s->movement_probe=0;
    if(request>=1 && request<=3 && request!=s->movement_probe && Psyz_V2LabEmpty()){
        float p[3]={385.1714f,-231.685f,88.3296f};
        if(request==3){p[0]=672;p[1]=-1296;p[2]=96;s->teleport_until=now+10000;}
        memcpy(ps->origin,p,12);memcpy(own->r.currentOrigin,p,12);memset(ps->velocity,0,12);
        if(request==2)ps->velocity[0]=400;
        own->health=ps->stats[STAT_HEALTH]=125;ps->stats[STAT_ARMOR]=100;
        if(request==3){ps->stats[STAT_WEAPONS]|=(1<<5)|(1<<6)|(1<<7);ps->ammo[5]=20;ps->ammo[6]=100;ps->ammo[7]=10;}
        s->movement_probe=request;s->movement_probe_at=now;s->combat_until=s->strafe_until=0;
        Psyz_V2LabParkOthers(own);
        fprintf(stderr,"PSYZ_V2_MOVE_PROBE slot=%d t=%d type=%d initial_speed=%d empty_lab=1\n",own->s.number,now,request,request==2?400:0);
    }
    if(s->movement_probe>0 && s->movement_probe<3 && s->movement_probe_at && now-s->movement_probe_at<1800 && Psyz_V2LabEmpty()){
        Psyz_V2View(cmd,ps,0,0);cmd->forwardmove=127;cmd->rightmove=0;cmd->buttons=0;
        s->combat_until=0;
    }
    if(Psyz_V2TPMove(own,s,now)){
        Psyz_V2WalkWatchReset(&s->walk);Psyz_V2WalkMode(&s->walk,PSYZ_WALK_TP,now,"accepted_tp");return;
    }
    Psyz_V2RailGroundCombat(own,s,now);
    int combat=now<s->combat_until;
    int lab=Psyz_V2WalkLabMovement();
    if(!lab){
        int lease=Psyz_V2LeaseValid(s);
        int commanded=cmd->forwardmove!=0 || cmd->rightmove!=0 || s->walk.raw[0]!=0 || s->walk.raw[1]!=0;
        int expected=lease || s->observed_item>=0 || commanded || s->walk.previous_motion;
        int waiting=0,id=s->observed_item>=0?s->observed_item:lease?s->lease_target:-1;
        if(id>=64 && id<1024 && g_entities[id].inuse && g_entities[id].item)
            waiting=Psyz_ItemWaitAllowed(Psyz_Distance(ps->origin,g_entities[id].r.currentOrigin),
                ps->origin[2]-g_entities[id].r.currentOrigin[2],g_entities[id].r.contents,g_entities[id].nextthink,now);
        Psyz_V2WalkMode(&s->walk,s->jump>=0?PSYZ_WALK_RJ_APPROACH:expected?PSYZ_WALK_NAV:PSYZ_WALK_STOCK,now,
            s->jump>=0?"stock_rj_approach":waiting?"bounded_item_wait":combat?"stock_combat":"stock_aas");
        int outcome=Psyz_V2WalkWatch(&s->walk,now,ps->origin,expected,combat || waiting,commanded);
        if(outcome)Psyz_V2WalkRecover(own,s,now,outcome);
        s->strafe_until=0;return;
    }
    Psyz_V2WalkWatchReset(&s->walk);Psyz_V2WalkMode(&s->walk,PSYZ_WALK_LAB,now,"explicit_lab_probe");
    /* A short measured corridor licenses a bounded strafe burst, never a blind
       map-wide straight run or a cosmetic spin during combat/item approach. */
    cvar_t *strafe=Cvar_FindVar("qlx_psyzV2Strafe");
    if(!strafe || !strafe->integer || combat){Psyz_V2StrafeEnd(own,s,now,combat?"combat":"disabled");return;}
    float yaw=(cmd->angles[1]+ps->delta_angles[1])*360.f/65536.f,speed=hypotf(ps->velocity[0],ps->velocity[1]);
    if(s->strafe_until){
        /* Our diagonal command and camera turn are not a fresh stock request.
           A genuinely changed stock stop/turn may still reclaim movement. */
        int owned=cmd->forwardmove==s->strafe_forward && cmd->rightmove==s->strafe_right &&
            fabsf(Psyz_Angle(yaw-s->strafe_cmd_yaw))<.1f;
        if(!owned && (cmd->forwardmove<90 || abs(cmd->rightmove)>50 || fabsf(Psyz_Angle(yaw-s->strafe_heading))>22)){
            Psyz_V2StrafeEnd(own,s,now,"stock_stop_or_turn");return;
        }
    }else if(cmd->forwardmove<90 || abs(cmd->rightmove)>50)return;
    if(!dt)return; /* A duplicate command time earns no new turn/wish budget. */
    if(!s->strafe_until && ps->groundEntityNum!=1023 && Psyz_V2StraightCorridor(ps,yaw)){
        s->strafe_since=now;s->strafe_until=now+1800;s->strafe_heading=yaw;s->strafe_peak=speed;s->strafe_jumps=0;s->strafe_last_ground=0;
        s->strafe_phase=speed<300?1:2;s->strafe_beat=cmd->rightmove<0?-1:1;s->strafe_view=yaw;
    }
    if(!s->strafe_until)return;
    float heading=speed>50?atan2f(ps->velocity[1],ps->velocity[0])*57.2957795f:s->strafe_heading;
    if(now>=s->strafe_until || fabsf(Psyz_Angle(heading-s->strafe_heading))>22 || (s->strafe_phase>1 && speed<160)){
        Psyz_V2StrafeEnd(own,s,now,"timeout_or_course");return;
    }
    int ground=ps->groundEntityNum!=1023;
    if(s->strafe_phase==1 && (now-s->strafe_since>=375 || speed>=340)){s->strafe_phase=2;s->strafe_last_ground=0;}
    if(ground && !s->strafe_last_ground && s->strafe_phase>1)s->strafe_jumps++;
    s->strafe_last_ground=ground;
    int beat=s->strafe_beat;
    float ideal=s->strafe_phase==1?Psyz_V2CircleYaw(heading,beat,speed,dt):Psyz_V2AirYaw(heading,beat,speed,dt);
    if(fabsf(Psyz_Angle(ideal-s->strafe_heading))>50){Psyz_V2StrafeEnd(own,s,now,"wish_outside_corridor");return;}
    float view=Psyz_TurnToward(s->strafe_view,ideal,240.f*dt/1000.f);
    /* The camera may lag the physical wish direction. Reproject that same
       world wish into the limited view, retaining PM_CmdScale's max axis. */
    float wish=(ideal-beat*45)*.01745329252f;
    Psyz_V2View(cmd,ps,0,view);Psyz_V2Wish(cmd,view,cosf(wish),sinf(wish),127);
    /* Avoid losing the intended max axis to float-to-byte truncation here.
       Leave the established RJ/TP Wish executor unchanged. */
    int axis=abs(cmd->forwardmove)>abs(cmd->rightmove)?abs(cmd->forwardmove):abs(cmd->rightmove);
    if(axis>0 && axis<127){
        cmd->forwardmove=(signed char)roundf(cmd->forwardmove*127.f/axis);
        cmd->rightmove=(signed char)roundf(cmd->rightmove*127.f/axis);
    }
    cmd->upmove=0;
    if(ground && s->strafe_phase>1){
        /* PM_CmdScale includes upmove. Preserve the ideal 127/127/127
           horizontal/up ratio after camera reprojection; >=10 requests
           the same fixed-height jump, it is not an analog jump strength. */
        int up=(int)roundf(hypotf(cmd->forwardmove,cmd->rightmove)*.70710678118f);
        if(up<90)up=90;if(up>127)up=127;cmd->upmove=(signed char)up;
    }
    Psyz_V2RememberStrafe(s,cmd,ps);
    if(speed>s->strafe_peak)s->strafe_peak=speed;
    if(now-s->strafe_log>250){s->strafe_log=now;fprintf(stderr,"PSYZ_V2_STRAFE slot=%d t=%d speed=%.2f peak=%.2f jumps=%d phase=%d beat=%d view=%.2f ideal=%.2f measured_corridor=1\n",own->s.number,now,speed,s->strafe_peak,s->strafe_jumps,s->strafe_phase,beat,view,ideal);}
}
static void Psyz_V2Spin(gentity_t *own){
    if(!Psyz_V2Enabled() || !Psyz_IsOurBot(own) || own->s.number<0 || own->s.number>=64 || !own->client)return;
    PsyzV2State *s=&psyz_v2[own->s.number];playerState_t *ps=&own->client->ps;usercmd_t *cmd=&own->client->pers.cmd;int now=cmd->serverTime;
    if(now<s->walk.recovery_until || Psyz_V2TrainingBound(own)){s->spin_start=0;return;}
    cvar_t *on=Cvar_FindVar("qlx_psyzV2Spin"),*probe=Cvar_FindVar("qlx_psyzV2SpinProbe");
    int forced=probe && probe->integer==1 && Psyz_V2LabEmpty();
    if(!forced){s->spin_probe=s->spin_start=0;return;}
    if(!on || !on->integer || own->health<=0 || ps->pm_type!=0 || (cmd->buttons&1) || now<s->combat_until || s->jump>=0){
        if(s->spin_start)fprintf(stderr,"PSYZ_V2_SPIN_END slot=%d t=%d outcome=interrupted\n",own->s.number,now);
        s->spin_start=0;return;
    }
    float speed=hypotf(ps->velocity[0],ps->velocity[1]);
    if(!s->spin_start){
        if(s->spin_probe || speed<=250)return;
        s->spin_start=now;s->spin_cooldown=now+20000;s->spin_probe=forced;
        s->spin_yaw=(cmd->angles[1]+ps->delta_angles[1])*360.f/65536.f;
        fprintf(stderr,"PSYZ_V2_SPIN_BEGIN slot=%d t=%d duration=950 source=owner_pov_template lab_probe=%d\n",own->s.number,now,forced);
    }
    int elapsed=now-s->spin_start;if(elapsed<0){s->spin_start=0;return;}
    float sample=fminf(38,elapsed/25.f);int index=(int)sample;
    float offset=psyz_v2_spin_yaw[index];if(index<38)offset+=(psyz_v2_spin_yaw[index+1]-offset)*(sample-index);
    float previous=(cmd->angles[1]+ps->delta_angles[1])*360.f/65536.f;
    float view=s->spin_yaw+offset,rotation=(view-previous)*.01745329252f;
    float f=cmd->forwardmove*cosf(rotation)-cmd->rightmove*sinf(rotation),r=cmd->forwardmove*sinf(rotation)+cmd->rightmove*cosf(rotation);
    /* Rotate the whole normalized command, including the takeoff/crouch
       component. XY-only rescaling would change PM_CmdScale while up!=0. */
    int up=cmd->upmove;
    float maximum=fmaxf(fmaxf(abs(cmd->forwardmove),abs(cmd->rightmove)),abs(up));
    float new_max=fmaxf(fmaxf(fabsf(f),fabsf(r)),abs(up));
    float scale=new_max>.01f?maximum/new_max:0;
    cmd->forwardmove=(signed char)roundf(f*scale);cmd->rightmove=(signed char)roundf(r*scale);
    int scaled_up=(int)roundf(up*scale);
    /* Preserve the engine's discrete jump intent for tiny stock up commands.
       Owned route jumps (up90..127) never need this threshold correction. */
    if(up>0 && up<10 && scaled_up>=10)scaled_up=9;
    if(up>=10 && scaled_up<10)scaled_up=10;
    cmd->upmove=(signed char)scaled_up;
    cmd->angles[1]=(int)(view*65536.f/360.f)-ps->delta_angles[1];
    if(s->strafe_until)Psyz_V2RememberStrafe(s,cmd,ps);
    if(elapsed>=950){fprintf(stderr,"PSYZ_V2_SPIN_END slot=%d t=%d outcome=completed degrees=360\n",own->s.number,now);s->spin_start=0;}
}
static void Psyz_V2Pickup(gentity_t *item,gentity_t *own,int now){
    if(!Psyz_V2Enabled() || !Psyz_IsOurBot(own) || own->s.number<0 || own->s.number>=64)return;
    PsyzV2State *s=&psyz_v2[own->s.number];
    if(s->jump>=0 && s->target==item->s.number)s->picked_at=now;
    if(s->tp_active && item->s.number==Psyz_V2Red() && !strcmp(item->item->classname,"item_armor_body")){s->tp_picked=now;
        fprintf(stderr,"PSYZ_V2_TP_PICKUP slot=%d t=%d entity=%d elapsed=%d\n",own->s.number,now,item->s.number,now-s->tp_since);}
    fprintf(stderr,"PSYZ_V2_PICKUP slot=%d t=%d entity=%d class=%s target=%d jump=%d hp=%d armor=%d\n",own->s.number,now,item->s.number,item->item->classname,s->target,s->jump,own->health,own->client->ps.stats[STAT_ARMOR]);
    if(s->lease_active && s->lease_target==item->s.number)Psyz_V2ReleaseRouteGoal(s);
    if(s->jump<0 && s->target==item->s.number){s->target=-1;s->red_lock_until=0;}
}
