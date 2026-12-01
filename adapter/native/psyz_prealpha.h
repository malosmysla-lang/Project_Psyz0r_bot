/* Experimental Blood Run prealpha. Uses valid goals produced by stock QL. */
#include <math.h>
#include <ctype.h>
#include "psyz_transport_ports.h"
static int Psyz_IsOurBot(const gentity_t *ent){
    if(!ent || !ent->inuse || !ent->client || !(ent->r.svFlags&8))return 0;
    char name[40];int n=0;
    for(int i=0;i<39 && ent->client->pers.netname[i];i++){
        unsigned char c=(unsigned char)ent->client->pers.netname[i];
        if(c=='^' && i<38 && isdigit((unsigned char)ent->client->pers.netname[i+1])){i++;continue;}
        name[n++]=(char)tolower(c);
    }
    name[n]=0;
    return !strcmp(name,"psyz0r") || !strcmp(name,"psyz0r_bot") || !strcmp(name,"pzyz0r-bot") || !strcmp(name,"pzyz0r_bot");
}
static gentity_t *Psyz_ControlledEntity(void){
    if(!g_entities)return NULL;
    for(int i=0;i<64;i++)if(Psyz_IsOurBot(&g_entities[i]))return &g_entities[i];
    return NULL;
}
#include "psyz_loadout.h"
#include "psyz_macro.h"
#include "psyz_lg_style.h"
static PsyzLGSmooth psyz_lg_smooth;
static PsyzLGFeet psyz_lg_feet;
static int psyz_lg_style_log;
#include "psyz_item_timing.h"
static PsyzItemClock psyz_item_clocks[1024];
static int psyz_timer_log;
#include "psyz_bloodrun_bank.h"
#include "psyz_red_routes.h"
#define PSYZ_ALL_ROUTE_COUNT (PSYZ_ROUTE_COUNT+PSYZ_RED_ROUTE_COUNT)
static const PsyzLearnedRoute *Psyz_Route(size_t i) { return i<PSYZ_ROUTE_COUNT?&psyz_routes[i]:&psyz_red_routes[i-PSYZ_ROUTE_COUNT]; }
#include "psyz_nav_recovery.h"
static PsyzNavRecovery psyz_nav;
static PsyzMotionWatch psyz_motion;
static int psyz_stock_escape_until,psyz_stock_escape_pending;
static int psyz_nav_health,psyz_nav_armor,psyz_nav_damage_time;
static int psyz_prepare_log;
static int psyz_macro_anchor=-1,psyz_macro_anchor_since,psyz_macro_log;
static int psyz_combat_until,psyz_diagnostic_time;
static int psyz_combat_log;
static int psyz_aim_log;
/* Read only stock AI's own aim commands: never hidden target coordinates.
   Stable aim (stationary target or predictable tracking) needs less added noise.
   This is an execution heuristic, not a measured per-situation hit percentage. */
static int psyz_lg_time,psyz_lg_angles[2];
static float psyz_lg_rate=180.f,psyz_lg_scale=1.f;
static float Psyz_LGContextScale(const usercmd_t *cmd,int now){
    int dt=now-psyz_lg_time;
    if(dt<=0 || dt>150 || psyz_lg_time==0){
        psyz_lg_rate=180.f;psyz_lg_scale=1.f;
    }else{
        float sum=0;
        for(int a=0;a<2;a++){
            int delta=(cmd->angles[a]-psyz_lg_angles[a])&65535;
            if(delta>32767)delta-=65536;
            float degrees=delta*360.f/65536.f;sum+=degrees*degrees;
        }
        float blend=dt/(250.f+dt);
        psyz_lg_rate+=(sqrtf(sum)*1000.f/dt-psyz_lg_rate)*blend;
        float wanted=psyz_lg_rate<8.f?.18f:psyz_lg_rate<35.f?.4f:psyz_lg_rate<90.f?.7f:1.f;
        psyz_lg_scale+=(wanted-psyz_lg_scale)*dt/(300.f+dt);
    }
    psyz_lg_time=now;
    for(int a=0;a<2;a++)psyz_lg_angles[a]=cmd->angles[a];
    return psyz_lg_scale;
}
/* Smooth angular error, never modify damage, projectiles or registered hits.
   Match accuracy still needs empirical calibration at each distance. */
static float Psyz_AimNoise(unsigned int bucket,unsigned int salt){
    unsigned int x=bucket*747796405u+salt*2891336453u+277803737u;
    x=(x^(x>>16))*2246822519u;x^=x>>13;
    return (float)(x&65535u)/32767.5f-1.f;
}
static void Psyz_HumanizeAim(usercmd_t *cmd,int weapon,int now){
    cvar_t *on=Cvar_FindVar("qlx_psyzAimHumanize");
    cvar_t *all=Cvar_FindVar("qlx_psyzAllWeaponAim");int all_weapons=all && all->integer;
    if(!on || !on->integer || !(cmd->buttons&1) || cmd->weapon!=weapon || weapon<2 || weapon>8 ||
       (!all_weapons && weapon!=6 && weapon!=8))return;
    const float initial[9]={0,0,1.1f,1.5f,3.f,2.5f,1.25f,.45f,3.f};
    cvar_t *amplitude=Cvar_FindVar(weapon==6?"qlx_psyzLGAimError":weapon==8?"qlx_psyzPlasmaAimError":"qlx_psyzOtherAimError");
    float degrees=amplitude?(float)atof(amplitude->string):initial[weapon];
    // Отдельная ошибка каждой пушки: MG не наследует разброс RL/plasma.
    char per_weapon[48];snprintf(per_weapon,sizeof(per_weapon),"qlx_psyzAimError%d",weapon);
    cvar_t *specific=Cvar_FindVar(per_weapon);if(specific)degrees=(float)atof(specific->string);
    if(!isfinite(degrees))degrees=initial[weapon];
    if(degrees<0)degrees=0;if(degrees>10)degrees=10;
    if(all_weapons){
        char name[64];snprintf(name,sizeof(name),"qlx_psyzAcc%dBase",weapon);cvar_t *base=Cvar_FindVar(name);
        snprintf(name,sizeof(name),"qlx_psyzAcc%dMin",weapon);cvar_t *low=Cvar_FindVar(name);
        snprintf(name,sizeof(name),"qlx_psyzAcc%dMax",weapon);cvar_t *high=Cvar_FindVar(name);
        float center=base?(float)atof(base->string):0,lo=low?(float)atof(low->string):0,hi=high?(float)atof(high->string):0;
        if(isfinite(center)&&isfinite(lo)&&isfinite(hi)&&lo>0&&center>=lo&&hi>=center&&hi<=100){
            unsigned int window=(unsigned int)(now/15000);
            float blend=(now%15000)/15000.f;blend=blend*blend*(3-2*blend);
            float f=(Psyz_AimNoise(window,(unsigned int)weapon)*(1-blend)+Psyz_AimNoise(window+1,(unsigned int)weapon)*blend+1)*.5f;
            float target=lo+(hi-lo)*f;
            if(psyz_nav_damage_time>0 && now-psyz_nav_damage_time<2000)target=lo;
            degrees*=center/target;
            if(now-psyz_aim_log>=3000){psyz_aim_log=now;fprintf(stderr,"PSYZ_AIM_PROFILE t=%d weapon=%d target=%.2f error_degrees=%.3f calibrated=0\n",now,weapon,target,degrees);}
        }
    }
    cvar_t *context=Cvar_FindVar("qlx_psyzLGContextAim");
    if(weapon==6 && context && context->integer){
        degrees*=Psyz_LGContextScale(cmd,now);
        if(now-psyz_aim_log>=1000){psyz_aim_log=now;fprintf(stderr,"PSYZ_LG_CONTEXT t=%d rate=%.2f noise_scale=%.3f calibrated=0\n",now,psyz_lg_rate,psyz_lg_scale);}
    }
    // Для шафта используем сопровождение с задержкой и постоянной ошибкой очереди.
    // Прежний шум остаётся у других пушек, но не добавляется поверх LG-фильтра.
    cvar_t *smooth=Cvar_FindVar("qlx_psyzLGSmoothTracking");
    gentity_t *controlled=Psyz_ControlledEntity();
    if(weapon==6 && smooth && smooth->integer && controlled){
        cvar_t *cap=Cvar_FindVar("qlx_psyzLGTurnRate");float rate=cap?(float)atof(cap->string):240.f;
        if(!isfinite(rate) || rate<30 || rate>720)rate=240.f;
        float current[2],seed[2];
        for(int a=0;a<2;a++){
            current[a]=controlled->client->ps.viewangles[a]-controlled->client->ps.delta_angles[a]*360.f/65536.f;
            seed[a]=Psyz_AimNoise((unsigned int)(now/1000),(unsigned int)(91+a));
        }
        Psyz_LGSmoothCommand(&psyz_lg_smooth,cmd->angles,current,now,degrees,rate,seed);
        if(now-psyz_lg_style_log>=1500){
            psyz_lg_style_log=now;
            fprintf(stderr,"PSYZ_LG_STYLE t=%d smooth=1 cap=%.1f bias_degrees=%.3f calibrated=0\n",now,rate,degrees);
        }
        return; /* LG has an engagement bias, never the oscillating noise below. */
    }
    unsigned int bucket=(unsigned int)(now/240);float t=(now%240)/240.f;t=t*t*(3-2*t);
    for(int axis=0;axis<2;axis++){
        unsigned int salt=(unsigned int)(weapon*11+axis);
        float error=Psyz_AimNoise(bucket,salt)*(1-t)+Psyz_AimNoise(bucket+1,salt)*t;
        cmd->angles[axis]+=(int)(error*degrees*65536.f/360.f);
    }
}
static unsigned char psyz_goal_cache[1024][64];
static unsigned char psyz_goal_known[1024];
static int psyz_route_banned[PSYZ_ALL_ROUTE_COUNT];
static int psyz_goal_target=-1,psyz_goal_since,psyz_registry_logged;
static int psyz_rj_plan=-1,psyz_active_route=-1,psyz_route_point,psyz_last_move_time;
static float psyz_progress_distance;
static int psyz_strafe_log;
static int psyz_strafe_phase,psyz_strafe_since,psyz_strafe_direction,psyz_strafe_route;
static float psyz_strafe_start_speed,psyz_strafe_first_peak;
static int psyz_strafe_begin,psyz_strafe_jumps;
static float psyz_strafe_peak;
static int psyz_progress_time,psyz_banned[1024];
static int psyz_demo_retry_after[1024];
static int psyz_rj=-1,psyz_rj_phase,psyz_rj_time,psyz_rj_ground,psyz_rj_last,psyz_rj_shots,psyz_rj_landed_at;
/* Latch the intended item and actor before goal changes; unrelated pickups
   and higher landings are not proof that this resource route succeeded. */
static int psyz_rj_target=-1,psyz_rj_actor=-1,psyz_rj_attempt_since,psyz_rj_target_picked_at=-1,psyz_rj_landed_higher;
static int Psyz_RJTargetPickupConfirmed(int now){
    int deadline=psyz_rj_phase==2?psyz_rj_landed_at+1500:psyz_rj_time+3000;
    return psyz_rj_target>=0 && psyz_rj_actor>=0 &&
        psyz_rj_target_picked_at>=psyz_rj_attempt_since &&
        psyz_rj_target_picked_at<=now && psyz_rj_target_picked_at<=deadline;
}
static float psyz_rj_start_z;
static int psyz_debug_logged;
static int psyz_registry_retry;
/* Successful VM hooks occupy a contiguous tail of the NOPY trampoline pool. */
static int psyz_vm_hook_count;
static int psyz_last_pickup=-1,psyz_last_pickup_time;

static float Psyz_Distance(const float *a,const float *b) {
    float x=a[0]-b[0],y=a[1]-b[1],z=a[2]-b[2];return sqrtf(x*x+y*y+z*z);
}
static float Psyz_Angle(float a) { while(a>180)a-=360;while(a< -180)a+=360;return a; }
static float Psyz_TurnToward(float current,float target,float limit) {
    float delta=Psyz_Angle(target-current);
    if(delta>limit)delta=limit;if(delta< -limit)delta=-limit;
    return current+delta;
}
static float Psyz_StrafeViewYaw(float velocity_heading,int beat,float speed,int dt){
    float angle=speed>320?acosf(fminf(1,(320.f-320.f*dt/1000.f)/speed))*57.2957795f:0;
    return velocity_heading+beat*(45-angle);
}
static int Psyz_PreAlphaEnabled(void) {
    cvar_t *v=Cvar_FindVar("qlx_psyzPreAlpha");cvar_t *m=Cvar_FindVar("mapname");
    cvar_t *test=Cvar_FindVar("qlx_psyzTestInstance"),*port=Cvar_FindVar("net_port");
    return test && test->integer==1 && port && Psyz_TrainingPort(port->integer) && v && v->integer==1 && m && !strcmp(m->string,"bloodrun");
}
// Эксперимент разрешает кандидаты из уже существующего банка, не создаёт
// телепортацию или бесплатный импульс. Геометрия/оружие/запас HP проверяются ниже.
static int Psyz_JumpAutoAllowed(int sample){
    cvar_t *experimental=Cvar_FindVar("qlx_psyzExperimentalJumps");
    return sample==0 || (experimental && experimental->integer==1);
}
#include "psyz_opening.h"
static void Psyz_V2Reset(void);
static void Psyz_PreAlphaReset(void) {
    Psyz_V2Reset();
    Psyz_NavReset(&psyz_nav);psyz_nav_health=psyz_nav_armor=psyz_nav_damage_time=psyz_prepare_log=0;
    Psyz_MotionReset(&psyz_motion);psyz_stock_escape_until=psyz_stock_escape_pending=0;
    memset(psyz_item_clocks,0,sizeof(psyz_item_clocks));psyz_timer_log=0;
    psyz_combat_until=psyz_diagnostic_time=0;
    psyz_combat_log=psyz_aim_log=0;
    psyz_macro_anchor=-1;psyz_macro_anchor_since=psyz_macro_log=0;
    psyz_lg_time=0;psyz_lg_rate=180.f;psyz_lg_scale=1.f;
    Psyz_LGSmoothReset(&psyz_lg_smooth);
    Psyz_LGFeetReset(&psyz_lg_feet);
    psyz_lg_style_log=0;
    Psyz_OpeningReset();
    psyz_debug_logged=0;
    psyz_registry_retry=0;
    memset(psyz_goal_known,0,sizeof(psyz_goal_known));memset(psyz_route_banned,0,sizeof(psyz_route_banned));memset(psyz_banned,0,sizeof(psyz_banned));
    memset(psyz_demo_retry_after,0,sizeof(psyz_demo_retry_after));
    psyz_rj_plan=psyz_goal_target=psyz_active_route=psyz_rj=psyz_last_pickup=-1;

    psyz_registry_logged=psyz_rj_phase=psyz_rj_last=psyz_last_move_time=0;
    psyz_last_pickup_time=psyz_rj_landed_at=psyz_strafe_log=0;
    psyz_rj_target=psyz_rj_actor=psyz_rj_target_picked_at=-1;
    psyz_rj_attempt_since=psyz_rj_landed_higher=0;
    psyz_strafe_phase=psyz_strafe_since=0;psyz_strafe_direction=1;psyz_strafe_route=-1;
    psyz_strafe_start_speed=psyz_strafe_first_peak=0;
    psyz_strafe_begin=psyz_strafe_jumps=0;psyz_strafe_peak=0;
}
static void Psyz_PreAlphaVmReset(void) {
    int seen=psyz_opening_seen,playing=psyz_opening_playing;
    Psyz_PreAlphaReset();
    psyz_opening_seen=seen;psyz_opening_playing=playing;
}
static float Psyz_ItemBaseWeight(gentity_t *item,gentity_t *own,int recovering) {
    const char *c=item->item->classname;int h=own->health,a=own->client->ps.stats[STAT_ARMOR];
    int weapons=own->client->ps.stats[STAT_WEAPONS];
    if(!strcmp(c,"weapon_rocketlauncher"))return !(weapons&(1<<5)) || own->client->ps.ammo[5]<=0?180:own->client->ps.ammo[5]<Psyz_Reserve(5)?105:8;
    if(!strcmp(c,"weapon_lightning"))return !(weapons&(1<<6)) || own->client->ps.ammo[6]<=0?150:own->client->ps.ammo[6]<Psyz_Reserve(6)?95:8;
    if(!strcmp(c,"weapon_railgun"))return !(weapons&(1<<7)) || own->client->ps.ammo[7]<=0?145:own->client->ps.ammo[7]<Psyz_Reserve(7)?90:8;
    if(!strcmp(c,"weapon_shotgun"))return (weapons&(1<<3)) && own->client->ps.ammo[3]>0?6:90;
    if(!strcmp(c,"weapon_plasmagun"))return (weapons&(1<<8)) && own->client->ps.ammo[8]>0?6:75;
    if(!strcmp(c,"weapon_grenadelauncher"))return weapons&(1<<4)?5:50;
    // Свободная Mega восстанавливает стек лучше аптечки. Больший стек врага
    // сам по себе не является сведением об опасности на точке подбора.
    if(!strcmp(c,"item_health_mega"))return h>=190?5:item->r.contents?(h<150?225:155):recovering?100:135;
    if(!strcmp(c,"item_armor_body"))return a>=190?4:item->r.contents?(h>=70 && a<150?195:115):recovering?85:110;
    if(!strcmp(c,"item_armor_combat"))return a>=150?4:recovering?160:80;
    if(!strncmp(c,"item_health",11))return h>=100?2:recovering?180:120;
    if(!strcmp(c,"item_armor_shard"))return a>=190?1:recovering?35:12;
    if(!strncmp(c,"ammo_",5))return Psyz_AmmoNeed(weapons,own->client->ps.ammo,item->item->giTag);
    return 1;
}
static float Psyz_ItemWeight(gentity_t *item,gentity_t *own,int recovering){
    int mode=Psyz_MacroMode(own->health,own->client->ps.stats[STAT_ARMOR],
        Psyz_TrinityReady(own->client->ps.stats[STAT_WEAPONS],own->client->ps.ammo),recovering);
    float weight=Psyz_MacroWeight(mode,item->item->classname,Psyz_ItemBaseWeight(item,own,recovering));
    if(mode==PSYZ_MACRO_ANCHOR && psyz_macro_anchor>=0 && item!=&g_entities[psyz_macro_anchor] &&
       (!strcmp(item->item->classname,"item_health_mega") || !strcmp(item->item->classname,"item_armor_body")))weight*=.65f;
    return weight;
}
static void Psyz_SelectDemoRoute(gentity_t *own,int target) {
    float best=97;psyz_active_route=-1;psyz_route_point=0;
    if(target>=0 && target<1024 && psyz_demo_retry_after[target]>own->client->pers.cmd.serverTime)return;
    for(size_t i=0;i<PSYZ_ALL_ROUTE_COUNT;i++) {
        const PsyzLearnedRoute *r=Psyz_Route(i);
        cvar_t *red=Cvar_FindVar("qlx_psyzRedRoutes");if(i>=PSYZ_ROUTE_COUNT && (!red || !red->integer))continue;if(psyz_route_banned[i]>own->client->pers.cmd.serverTime)continue;
        if(target<0 || r->count<2 || !g_entities[target].item || strcmp(r->classname,g_entities[target].item->classname) || Psyz_Distance(r->target,g_entities[target].r.currentOrigin)>16)continue;
        float d=Psyz_Distance(own->client->ps.origin,r->points[0].p);
        if(d<best){best=d;psyz_active_route=(int)i;}
    }
    if(psyz_active_route>=0)fprintf(stderr,"PSYZ_DEMO_ROUTE t=%d target=%d route=%d source=demo_bank\n",own->client->pers.cmd.serverTime,target,psyz_active_route);
}
#include "psyz_v2.h"
static void Psyz_PreAlphaGoal(void *state,int travel_flags,void *output) {
    (void)travel_flags;if(!g_entities)return;
    int client;memcpy(&client,(char*)state+8,4);
    if(client<0 || client>=64 || !Psyz_IsOurBot(&g_entities[client]))return;
    gentity_t *own=&g_entities[client];int now=own->client->pers.cmd.serverTime;
    // Intermission использует живые HP и камеру на фиксированной точке.
    // Это не тупик маршрута: управление и сторож нужны только PM_NORMAL.
    if(own->client->ps.pm_type!=0)return;
    unsigned char raw[64];memcpy(raw,output,64);
    int entity,area,raw_flags;memcpy(&raw_flags,raw+48,4);float pos[3];memcpy(pos,raw,12);memcpy(&area,raw+12,4);memcpy(&entity,raw+40,4);
    if(raw_flags==1 && entity>=0 && entity<1024 && area>0 && area<2393 && g_entities[entity].inuse && g_entities[entity].item &&
       Psyz_Distance(pos,g_entities[entity].r.currentOrigin)<64) {
        memcpy(psyz_goal_cache[entity],raw,64);psyz_goal_known[entity]=1;
    }
    if(!psyz_registry_logged) {
        psyz_registry_logged=1;
        for(int i=0;i<1024;i++) {
            gentity_t *e=&g_entities[i];if(!e->inuse||!e->item||!e->item->classname)continue;
            fprintf(stderr,"PSYZ_ITEM entity=%d class=%s pos=%.3f,%.3f,%.3f contents=%d next=%d model=%d\n",i,e->item->classname,e->r.currentOrigin[0],e->r.currentOrigin[1],e->r.currentOrigin[2],e->r.contents,e->nextthink,e->s.modelindex);
        }
    }
    if(!Psyz_PreAlphaEnabled() && !Psyz_V2Enabled())return;
    if(Psyz_PreAlphaEnabled() && now<psyz_stock_escape_until){
        if(psyz_stock_escape_pending){
            // Освобождаем только свою верхнюю цель тем же проверенным API,
            // который уже используется штатным отказом от плохого маршрута.
            int gs;memcpy(&gs,(char*)state+0x1968,4);void *im;memcpy(&im,(char*)qagame+0x2d8000,sizeof(im));
            void (*pop)(int);memcpy(&pop,(char*)im+0x468,sizeof(pop));pop(gs);
            float expired=0;memcpy((char*)state+0x179c,&expired,4);psyz_stock_escape_pending=0;
        }
        return; // На 3с goal и движение полностью принадлежат штатному AAS.
    }
    if(Psyz_PreAlphaEnabled())Psyz_OpeningTick(own);
    cvar_t *clock_mode=Cvar_FindVar("qlx_psyzItemTiming");int timed=clock_mode && clock_mode->integer;
    if(timed){
        int clocks=0,unknown=0;
        for(int n=0;n<1024;n++){
            gentity_t *e=&g_entities[n];
            if(!e->inuse || !e->item || !e->item->classname){psyz_item_clocks[n].valid=0;continue;}
            psyz_item_clocks[n]=Psyz_ReadItemClock(e->r.contents,e->nextthink,now);clocks++;
            if(psyz_item_clocks[n].due<0)unknown++;
            if(now-psyz_timer_log>=2000 && (!strcmp(e->item->classname,"item_health_mega") || !strcmp(e->item->classname,"item_armor_body")))
                fprintf(stderr,"PSYZ_ITEM_TIMER t=%d entity=%d class=%s available=%d due=%d remaining_ms=%d known_goal=%d source=engine_nextthink\n",now,n,e->item->classname,psyz_item_clocks[n].available,psyz_item_clocks[n].due,psyz_item_clocks[n].due<0?-1:psyz_item_clocks[n].due-now,psyz_goal_known[n]);
        }
        if(now-psyz_timer_log>=2000){psyz_timer_log=now;fprintf(stderr,"PSYZ_CLOCK_REGISTRY t=%d items=%d unknown_deadlines=%d opponent_positions=0\n",now,clocks,unknown);}
    }
    if(!psyz_debug_logged || now-psyz_registry_retry>=1000){
        psyz_registry_retry=now;
        psyz_debug_logged=1;void *im;memcpy(&im,(char*)qagame+0x2d8000,sizeof(im));
        int (*get_item)(int,const char*,void*);memcpy(&get_item,(char*)im+0x4d0,sizeof(get_item));
        int count=0;
        for(int n=0;n<1024;n++){
            gentity_t *e=&g_entities[n];if(psyz_goal_known[n] || !e->inuse || !e->item || !e->item->pickup_name)continue;
            const char *query=!strcmp(e->item->classname,"item_armor_body")?"Heavy Armor":e->item->pickup_name;
            unsigned char candidate[256];int cursor=-1;
            for(int j=0;j<64;j++){
                memset(candidate,0,sizeof(candidate));int next=get_item(cursor,query,candidate);
                if(j==0 && !strcmp(e->item->classname,"item_armor_body")){
                    int candidate_area;memcpy(&candidate_area,candidate+12,4);
                    fprintf(stderr,"PSYZ_RED_REGISTRY t=%d display=%s query=%s result=%d area=%d\n",now,e->item->pickup_name,query,next,candidate_area);
                }
                if(next<0 || next==cursor)break;
                cursor=next;
                int id,area,flags;float p[3];memcpy(p,candidate,12);memcpy(&area,candidate+12,4);memcpy(&id,candidate+40,4);memcpy(&flags,candidate+48,4);
                /* Botlib can retain entitynum=0 until its item observation
                   catches up after restart. Match the stock item goal by name
                   and static position; preserve its real area/item number. */
                if(id>=0 && id<1024 && area>0 && area<2393 && flags==1 && Psyz_Distance(p,e->r.currentOrigin)<(id==n?64:16)){
                    memcpy(candidate+40,&n,4);memcpy(psyz_goal_cache[n],candidate,64);psyz_goal_known[n]=1;count++;
                    if(id!=n)fprintf(stderr,"PSYZ_GOAL_REMAP t=%d entity=%d source_entity=%d class=%s static_position_match=1\n",now,n,id,e->item->classname);
                    break;
                }
            }
        }
        if(count)fprintf(stderr,"PSYZ_GOAL_REGISTRY newly_valid_item_goals=%d weapons=%d ammo_rl=%d\n",count,own->client->ps.stats[STAT_WEAPONS],own->client->ps.ammo[5]);
    }
    if(Psyz_V2Enabled()){Psyz_V2Goal(state,output,own);return;}
    // Готовность к восстановлению выводим из своего состояния, не скрытого стека соперника.
    int ready_for_battle=Psyz_TrinityReady(own->client->ps.stats[STAT_WEAPONS],own->client->ps.ammo);
    int recovering=own->health<80 || ready_for_battle==0 ||
        (own->health<120 && own->client->ps.stats[STAT_ARMOR]<40 && ready_for_battle<2);
    int macro=Psyz_MacroMode(own->health,own->client->ps.stats[STAT_ARMOR],Psyz_TrinityReady(own->client->ps.stats[STAT_WEAPONS],own->client->ps.ammo),recovering);
    if(macro!=PSYZ_MACRO_ANCHOR)psyz_macro_anchor=-1;
    else if(psyz_macro_anchor<0 || now-psyz_macro_anchor_since>=15000){
        int best_id=-1;float best=-1e9f;
        for(int i=0;i<1024;i++){
            gentity_t *e=&g_entities[i];
            if(!psyz_goal_known[i] || psyz_banned[i]>now || !e->inuse || !e->item)continue;
            const char *c=e->item->classname;
            if(strcmp(c,"item_health_mega") && strcmp(c,"item_armor_body"))continue;
            float travel=Psyz_ItemTravelSeconds(Psyz_Distance(own->client->ps.origin,e->r.currentOrigin));
            if(!e->r.contents && (!timed || !Psyz_TimerCandidate(psyz_item_clocks[i],now,travel,1)))continue;
            float score=Psyz_ItemBaseWeight(e,own,recovering)-Psyz_Distance(own->client->ps.origin,e->r.currentOrigin)*.035f;
            if(score>best){best=score;best_id=i;}
        }
        psyz_macro_anchor=best_id;psyz_macro_anchor_since=now;
    }
    if(now-psyz_macro_log>=3000){psyz_macro_log=now;fprintf(stderr,"PSYZ_MACRO t=%d mode=%d anchor=%d health=%d armor=%d hidden_positions=0\n",now,macro,psyz_macro_anchor,own->health,own->client->ps.stats[STAT_ARMOR]);}
    int was_opening=psyz_opening_active;
    int opening_target=Psyz_OpeningTarget(own,recovering);
    if(opening_target<0)opening_target=Psyz_OpeningRedTarget(own);
    if(was_opening && !psyz_opening_active){psyz_goal_target=-1;psyz_active_route=-1;}
    cvar_t *nav=Cvar_FindVar("qlx_psyzNavRecovery");
    int nav_hold=nav && nav->integer && !recovering && psyz_nav.target==psyz_goal_target &&
        now-psyz_nav.start<30000;
    int keep=opening_target<0 && psyz_goal_target>=0 && psyz_goal_known[psyz_goal_target] &&
        g_entities[psyz_goal_target].inuse && g_entities[psyz_goal_target].item &&
        (g_entities[psyz_goal_target].r.contents || (timed && Psyz_TimerCandidate(psyz_item_clocks[psyz_goal_target],now,Psyz_ItemTravelSeconds(Psyz_Distance(own->client->ps.origin,g_entities[psyz_goal_target].r.currentOrigin)),
        !strcmp(g_entities[psyz_goal_target].item->classname,"item_health_mega") || !strcmp(g_entities[psyz_goal_target].item->classname,"item_armor_body")))) &&
        Psyz_ItemWeight(&g_entities[psyz_goal_target],own,recovering)>15 &&
        (now-psyz_goal_since<3000 || nav_hold);
    /* A nearby needed main weapon may interrupt a long resource route.
       Use only registered available goals; do not fabricate a path. */
    int nearby_main=-1;float nearby_best=192;
    for(int i=0;i<1024;i++){
        gentity_t *e=&g_entities[i];if(!psyz_goal_known[i] || psyz_banned[i]>now || !e->inuse || !e->item || !e->r.contents)continue;
        const char *c=e->item->classname;
        if(strcmp(c,"weapon_rocketlauncher") && strcmp(c,"weapon_lightning") && strcmp(c,"weapon_railgun"))continue;
        if(Psyz_ItemWeight(e,own,recovering)<140)continue;
        float d=Psyz_Distance(own->client->ps.origin,e->r.currentOrigin);
        if(d<nearby_best){nearby_best=d;nearby_main=i;}
    }
    int weapon_recovery=nearby_main>=0 && own->health>=45 && Psyz_TrinityReady(own->client->ps.stats[STAT_WEAPONS],own->client->ps.ammo)<2;
    if(nearby_main>=0 && (!recovering || weapon_recovery) && opening_target<0 && nearby_main!=psyz_goal_target)keep=0;
    /* Finish a useful pickup already within a short, same-floor approach.
       Do not walk past it because an old route is retained for 30 seconds.
       No detour during combat, learned jumps, or a reserved opening. */
    int touch_target=-1;float touch_best=0;
    if(opening_target<0 && psyz_rj<0 && !(own->client->pers.cmd.buttons&1) && now>=psyz_combat_until){
        for(int i=0;i<1024;i++){
            gentity_t *e=&g_entities[i];
            if(!psyz_goal_known[i] || psyz_banned[i]>now || !e->inuse || !e->item || !e->r.contents)continue;
            float distance=Psyz_Distance(own->client->ps.origin,e->r.currentOrigin);
            if(distance>112 || fabsf(own->client->ps.origin[2]-e->r.currentOrigin[2])>40)continue;
            float weight=Psyz_ItemWeight(e,own,recovering);
            if(weight<35)continue;
            float score=weight-distance*.25f;
            if(score>touch_best){touch_best=score;touch_target=i;}
        }
        if(touch_target>=0 && touch_target!=psyz_goal_target)keep=0;
    }
    /* A timed major-item opportunity can interrupt the old 30s navigation
       hold. Keep emergency recovery, missing nearby guns and openings first. */
    int major_target=-1;float major_best=-1;
    if(timed && opening_target<0 && nearby_main<0){
        for(int i=0;i<1024;i++){
            gentity_t *e=&g_entities[i];
            if(!psyz_goal_known[i] || psyz_banned[i]>now || !e->inuse || !e->item || !e->item->classname)continue;
            const char *c=e->item->classname;
            if(strcmp(c,"item_health_mega") && strcmp(c,"item_armor_body"))continue;
            // На ещё не появившийся предмет идём с боевым набором. Уже лежащую
            // Mega/RA нельзя игнорировать только из-за отсутствия двух пушек.
            if(!e->r.contents && (own->health<70 || Psyz_TrinityReady(own->client->ps.stats[STAT_WEAPONS],own->client->ps.ammo)<2))continue;
            if(!strcmp(c,"item_armor_body") && own->health<40)continue;
            float weight=Psyz_ItemWeight(e,own,recovering);if(weight<=15)continue;
            float distance=Psyz_Distance(own->client->ps.origin,e->r.currentOrigin),travel=Psyz_ItemTravelSeconds(distance);
            if(!Psyz_TimerCandidate(psyz_item_clocks[i],now,travel,1))continue;
            /* Do not downrank a reachable red merely because the rival's
               stack is larger; the stack check has no positional danger data. */
            if(!strcmp(c,"item_armor_body") && own->client->ps.stats[STAT_ARMOR]<150)weight=fmaxf(weight,125);
            float score=weight+35-distance*.035f-Psyz_TimerIdle(psyz_item_clocks[i],now,travel)*12;
            if(score>major_best){major_best=score;major_target=i;}
        }
        if(major_target>=0 && major_target!=psyz_goal_target){
            float old=psyz_goal_target>=0?Psyz_ItemWeight(&g_entities[psyz_goal_target],own,recovering)-Psyz_Distance(own->client->ps.origin,g_entities[psyz_goal_target].r.currentOrigin)*.035f:0;
            if(major_best>old+20)keep=0;else major_target=-1;
        }
    }
    if(!keep) {
        float best=-1;int selected=-1;
        for(int i=0;i<1024;i++) {
            if(!psyz_goal_known[i] || psyz_banned[i]>now)continue;
            gentity_t *e=&g_entities[i];if(!e->inuse||!e->item||!e->item->classname)continue;
            float weight=Psyz_ItemWeight(e,own,recovering);if(weight<=0)continue;
            float distance=Psyz_Distance(own->client->ps.origin,e->r.currentOrigin);
            float wait=e->r.contents?0:fmaxf(0,(e->nextthink-now)/1000.f);
            int major=!strcmp(e->item->classname,"item_health_mega") || !strcmp(e->item->classname,"item_armor_body");
            float travel=Psyz_ItemTravelSeconds(distance);
            if(timed){if(!Psyz_TimerCandidate(psyz_item_clocks[i],now,travel,major))continue;wait=Psyz_TimerIdle(psyz_item_clocks[i],now,travel);}
            else if(!e->r.contents && (e->nextthink<=now || wait>3))continue;
            float score=weight-distance*.035f-wait*15;
            if(score>best){best=score;selected=i;}
        }
        if(nearby_main>=0 && (!recovering || weapon_recovery) && opening_target<0)selected=nearby_main;
        else if(major_target>=0)selected=major_target;
        if(touch_target>=0 && major_target<0)selected=touch_target;
        if(opening_target>=0)selected=opening_target;
        if(selected!=psyz_goal_target) {
            psyz_goal_target=selected;psyz_goal_since=now;psyz_progress_time=now;
            psyz_progress_distance=selected>=0?Psyz_Distance(own->client->ps.origin,g_entities[selected].r.currentOrigin):0;
            Psyz_SelectDemoRoute(own,selected);
            fprintf(stderr,"PSYZ_TARGET t=%d entity=%d recover=%d stock_original=%d known_only=1\n",now,selected,recovering,entity);
            if(timed && selected>=0)fprintf(stderr,"PSYZ_TIMED_TARGET t=%d entity=%d class=%s due=%d travel_estimate=%.2f available=%d\n",now,selected,g_entities[selected].item->classname,psyz_item_clocks[selected].due,Psyz_ItemTravelSeconds(psyz_progress_distance),psyz_item_clocks[selected].available);
        }
    }
    cvar_t *probe=Cvar_FindVar("qlx_psyzRJProbe");
    int probe_jump=probe && probe->integer>0 && probe->integer<=(int)PSYZ_JUMP_COUNT?probe->integer-1:-1;
    if(probe_jump>=0){
        float best=160;int target=-1;
        for(int i=0;i<1024;i++)if(psyz_goal_known[i] && g_entities[i].inuse && g_entities[i].item){
            float d=Psyz_Distance(g_entities[i].r.currentOrigin,psyz_jumps[probe_jump].landing);if(d<best){best=d;target=i;}
        }
        if(target>=0){psyz_goal_target=target;psyz_progress_time=now;}
    }
    cvar_t *diagnostics=Cvar_FindVar("qlx_psyzItemDiagnostics");
    if(diagnostics && diagnostics->integer && now-psyz_diagnostic_time>=2000){
        psyz_diagnostic_time=now;
        int ready=0;for(int w=5;w<=7;w++)if((own->client->ps.stats[STAT_WEAPONS]&(1<<w)) && own->client->ps.ammo[w]>0)ready++;
        fprintf(stderr,"PSYZ_LOADOUT t=%d trinity_ready=%d rl_ammo=%d lg_ammo=%d rg_ammo=%d target=%d\n",now,ready,own->client->ps.ammo[5],own->client->ps.ammo[6],own->client->ps.ammo[7],psyz_goal_target);
        for(int i=0;i<1024;i++){
            gentity_t *e=&g_entities[i];if(!e->inuse || !e->item)continue;
            float d=Psyz_Distance(own->client->ps.origin,e->r.currentOrigin);if(d>192)continue;
            float w=Psyz_ItemWeight(e,own,recovering);
            const char *reason=i==psyz_goal_target?"selected":!e->r.contents?"unavailable":!psyz_goal_known[i]?"no_aas_goal":psyz_banned[i]>now?"temporarily_banned":w<=15?"low_need":"other_goal_retained_or_ranked_higher";
            fprintf(stderr,"PSYZ_NEAR_ITEM t=%d entity=%d class=%s distance=%.1f available=%d known=%d weight=%.1f target=%d reason=%s\n",now,i,e->item->classname,d,e->r.contents!=0,psyz_goal_known[i]!=0,w,psyz_goal_target,reason);
        }
    }
    if(psyz_goal_target<0)return;
    float distance=Psyz_Distance(own->client->ps.origin,g_entities[psyz_goal_target].r.currentOrigin);
    if(distance<psyz_progress_distance-32){psyz_progress_distance=distance;psyz_progress_time=now;}
    int nav_action=0;
    if(nav && nav->integer){
        gentity_t *target=&g_entities[psyz_goal_target];
        // Ждать появления можно у самого предмета. Чужой таймер не должен
        // маскировать застревание в другом конце маршрута.
        int waiting=Psyz_ItemWaitAllowed(distance,own->client->ps.origin[2]-target->r.currentOrigin[2],
            target->r.contents!=0,target->nextthink,now);
        int combat=(own->client->pers.cmd.buttons&1) || (psyz_nav_damage_time>0 && now-psyz_nav_damage_time<1000);
        nav_action=Psyz_NavUpdate(&psyz_nav,psyz_goal_target,now,own->client->ps.origin,distance,
                    psyz_active_route>=0?psyz_route_point:-1,psyz_active_route>=0,combat,waiting);
    }
    if((nav && nav->integer)?nav_action!=0:now-psyz_progress_time>6000) {
        if(nav && nav->integer)fprintf(stderr,"PSYZ_NAV_RECOVERY t=%d target=%d action=%d elapsed=%d paused=%d visited=%d waypoint=%d\n",now,psyz_goal_target,nav_action,now-psyz_nav.start,psyz_nav.paused,psyz_nav.cell_count,psyz_nav.waypoint);
        if(psyz_active_route>=0 && (!nav || !nav->integer || nav_action==1)){
            fprintf(stderr,"PSYZ_REPATH t=%d target=%d route=%d reason=demo_failed_fallback_aas\n",now,psyz_goal_target,psyz_active_route);
            psyz_route_banned[psyz_active_route]=now+60000;
            psyz_demo_retry_after[psyz_goal_target]=now+15000;
            psyz_active_route=-1;psyz_progress_time=now;psyz_progress_distance=distance;
        } else {
        Psyz_OpeningEnd(now,"no_progress");
        fprintf(stderr,"PSYZ_REPATH t=%d target=%d route=%d reason=no_progress\n",now,psyz_goal_target,psyz_active_route);
        if(psyz_active_route>=0)psyz_route_banned[psyz_active_route]=now+60000;
        psyz_banned[psyz_goal_target]=now+8000;psyz_goal_target=-1;psyz_active_route=-1;
        Psyz_NavReset(&psyz_nav);
        int gs;memcpy(&gs,(char*)state+0x1968,4);void *imports;memcpy(&imports,(char*)qagame+0x2d8000,sizeof(imports));
        void (*pop)(int);memcpy(&pop,(char*)imports+0x468,sizeof(pop));pop(gs);
        float expired=0;memcpy((char*)state+0x179c,&expired,4);return;
        }
    }
    memcpy(output,psyz_goal_cache[psyz_goal_target],64);
    if(psyz_active_route<0)Psyz_SelectDemoRoute(own,psyz_goal_target);
    if(psyz_active_route>=0) {
        const PsyzLearnedRoute *r=Psyz_Route((size_t)psyz_active_route);
        while(psyz_route_point<r->count && Psyz_Distance(own->client->ps.origin,r->points[psyz_route_point].p)<48)psyz_route_point++;
        if(psyz_route_point<r->count-1) {
            const PsyzRoutePoint *p=&r->points[psyz_route_point];int flags=0;
            memcpy(output,p->p,12);memcpy((char*)output+12,&p->area,4);memcpy((char*)output+48,&flags,4);
        } else psyz_active_route=-1;
    }
    psyz_rj_plan=-1;
    if(psyz_rj<0 && now-psyz_rj_last>15000){
        float best=probe_jump>=0?100000:256;
        for(size_t j=0;j<PSYZ_JUMP_COUNT;j++){
            if(probe_jump>=0 && j!=(size_t)probe_jump)continue;
            if(probe_jump<0 && !Psyz_JumpAutoAllowed((int)j))continue;
            const PsyzLearnedJump *r=&psyz_jumps[j];float d=Psyz_Distance(own->client->ps.origin,r->start);
            int armed=(own->client->ps.stats[STAT_WEAPONS]&(1<<r->weapon)) && own->client->ps.ammo[r->weapon]>=r->shot_count;
            if(r->start_area>0 && armed && d<best && own->health>r->health_cost+50 && Psyz_Distance(g_entities[psyz_goal_target].r.currentOrigin,r->landing)<160){best=d;psyz_rj_plan=(int)j;}
        }
        if(psyz_rj_plan>=0){const PsyzLearnedJump *r=&psyz_jumps[psyz_rj_plan];int flags=0;memcpy(output,r->start,12);memcpy((char*)output+12,&r->start_area,4);memcpy((char*)output+48,&flags,4);psyz_active_route=-1;}
    }
    /* Keep botlib's top goal consistent with the goal passed to its mover.
       Slots verified from this SHA-pinned qagame call sites. */
    int goal_state;memcpy(&goal_state,(char*)state+0x1968,4);
    void *imports;memcpy(&imports,(char*)qagame+0x2d8000,sizeof(imports));
    void (*pop_goal)(int);void (*push_goal)(int,void*);
    memcpy(&pop_goal,(char*)imports+0x468,sizeof(pop_goal));
    memcpy(&push_goal,(char*)imports+0x460,sizeof(push_goal));
    pop_goal(goal_state);push_goal(goal_state,output);
}
static void Psyz_PreAlphaMove(gentity_t *own) {
    if(!Psyz_PreAlphaEnabled())return;
    usercmd_t *cmd=&own->client->pers.cmd;playerState_t *ps=&own->client->ps;int now=cmd->serverTime;
    if(ps->pm_type!=0){Psyz_MotionReset(&psyz_motion);Psyz_NavReset(&psyz_nav);return;}
    if(now<psyz_last_move_time)Psyz_PreAlphaReset();
    if(psyz_nav_health-own->health>1 || psyz_nav_armor-ps->stats[STAT_ARMOR]>1)psyz_nav_damage_time=now;
    psyz_nav_health=own->health;
    psyz_nav_armor=ps->stats[STAT_ARMOR];
    // Проверяем фактическое перемещение на каждом think, не только когда AI
    // запрашивает новую цель. Так смена целей не обнуляет сторожа застревания.
    if(now<psyz_stock_escape_until)return;
    int waiting=0;
    if(psyz_goal_target>=0){gentity_t *item=&g_entities[psyz_goal_target];
        waiting=Psyz_ItemWaitAllowed(Psyz_Distance(ps->origin,item->r.currentOrigin),
            ps->origin[2]-item->r.currentOrigin[2],item->r.contents!=0,item->nextthink,now);
    }
    int motion_expected=Psyz_MotionExpected(own->health>0,psyz_rj>=0,psyz_goal_target,cmd->forwardmove,cmd->rightmove);
    if(Psyz_MotionStalled(&psyz_motion,now,ps->origin,motion_expected,
                         waiting || (cmd->buttons&1) || (psyz_nav_damage_time>0 && now-psyz_nav_damage_time<750))){
        fprintf(stderr,"PSYZ_STOCK_ESCAPE t=%d target=%d route=%d stock_ms=3000 reason=motion_stall\n",now,psyz_goal_target,psyz_active_route);
        if(psyz_active_route>=0)psyz_route_banned[psyz_active_route]=now+60000;
        if(psyz_goal_target>=0){psyz_banned[psyz_goal_target]=now+4000;psyz_demo_retry_after[psyz_goal_target]=now+15000;}
        Psyz_OpeningEnd(now,"motion_stall");
        psyz_goal_target=psyz_active_route=psyz_rj_plan=-1;
        psyz_stock_escape_until=now+3000;psyz_stock_escape_pending=1;
        Psyz_NavReset(&psyz_nav);Psyz_MotionReset(&psyz_motion);return;
    }
    Psyz_OpeningTick(own);
    int dt=now-psyz_last_move_time;psyz_last_move_time=now;
    if(dt<=0 || dt>100 || own->health<=0){psyz_rj=-1;return;}
    // Never inherit habitual crouching. Agreed exceptions are not enabled yet.
    if(cmd->upmove<0)cmd->upmove=0;
    cvar_t *prepare=Cvar_FindVar("qlx_psyzLoadoutPreparation");
    if(prepare && prepare->integer && psyz_rj<0 && (cmd->buttons&1) && cmd->forwardmove>0 &&
       Psyz_TrinityReady(ps->stats[STAT_WEAPONS],ps->ammo)<2){
        // Недобор пушек повышает приоритет ресурсов, но не обнуляет ходьбу.
        // Прежний запрет forward превращал защитный огонь с MG в остановку.
        if(now-psyz_prepare_log>=2000){psyz_prepare_log=now;fprintf(stderr,"PSYZ_PREPARE t=%d ready=%d stock_movement_preserved=1\n",now,Psyz_TrinityReady(ps->stats[STAT_WEAPONS],ps->ammo));}
    }
    Psyz_HumanizeAim(cmd,ps->weapon,now);
    // Плавно набираем силу нового наземного стрейфа, сохраняя безопасное
    // направление stock AI. Прыжки, RJ и остановки этим блоком не заменяются.
    cvar_t *lg_feet=Cvar_FindVar("qlx_psyzLGFootwork");
    if(lg_feet && lg_feet->integer && ps->weapon==6 && cmd->weapon==6 &&
       (cmd->buttons&1) && ps->groundEntityNum!=1023 && psyz_rj<0)
        Psyz_LGFeetCommand(&psyz_lg_feet,&cmd->forwardmove,&cmd->rightmove,now);
    cvar_t *ground_combat=Cvar_FindVar("qlx_psyzGroundCombat");
    if(ground_combat && ground_combat->integer){
        int triggered=(cmd->buttons&1) || (psyz_nav_damage_time>0 && now-psyz_nav_damage_time<1000);
        if(triggered && psyz_rj<0)psyz_combat_until=now+1200;
        if(now<psyz_combat_until && psyz_rj<0){
            /* Preserve stock ground strafes and existing flight; block new jumps
               and route/RJ steering for the whole observed combat episode. */
            if(ps->groundEntityNum!=1023 && cmd->upmove>0){
                cmd->upmove=0;
                if(now-psyz_combat_log>=500){psyz_combat_log=now;fprintf(stderr,"PSYZ_COMBAT_GROUND t=%d weapon=%d until=%d jump_suppressed=1\n",now,ps->weapon,psyz_combat_until);}
            }
            return;
        }
    }
    if(psyz_rj_plan>=0)cmd->weapon=psyz_jumps[psyz_rj_plan].weapon;
    if(psyz_goal_target>=0 && psyz_rj<0 && now-psyz_rj_last>15000 && !(cmd->buttons&1) &&
       1) {
        for(size_t j=0;j<PSYZ_JUMP_COUNT;j++) {
            if(psyz_rj_plan>=0 && j!=(size_t)psyz_rj_plan)continue;
            if(psyz_rj_plan<0 && !Psyz_JumpAutoAllowed((int)j))continue;
            const PsyzLearnedJump *r=&psyz_jumps[j];
            if(Psyz_Distance(ps->origin,r->start)<40 && Psyz_Distance(g_entities[psyz_goal_target].r.currentOrigin,r->landing)<160 &&
               (ps->stats[STAT_WEAPONS]&(1<<r->weapon)) && ps->ammo[r->weapon]>=r->shot_count &&
               own->health>r->health_cost+50 && ps->groundEntityNum!=1023) {
                psyz_rj=(int)j;psyz_rj_phase=0;psyz_rj_time=now;psyz_rj_start_z=ps->origin[2];psyz_rj_ground=0;psyz_rj_shots=0;
                psyz_rj_target=psyz_goal_target;psyz_rj_actor=own->s.number;
                psyz_rj_attempt_since=now;psyz_rj_target_picked_at=-1;psyz_rj_landed_higher=0;
                fprintf(stderr,"PSYZ_RJ_BEGIN t=%d sample=%d target=%d health=%d\n",now,psyz_rj,psyz_goal_target,own->health);break;
            }
        }
    }
    if(psyz_rj>=0) {
        const PsyzLearnedJump *r=&psyz_jumps[psyz_rj];int elapsed=now-psyz_rj_time;
        if(Psyz_RJTargetPickupConfirmed(now)){
            fprintf(stderr,"PSYZ_RJ_END t=%d sample=%d target=%d actor=%d higher=%d pickup=1 outcome=target_pickup reconstructed_input=1\n",now,psyz_rj,psyz_rj_target,psyz_rj_actor,psyz_rj_landed_higher);
            psyz_rj=-1;psyz_rj_last=now;return;
        }
        if(elapsed>3000 && psyz_rj_phase!=2){fprintf(stderr,"PSYZ_RJ_END t=%d outcome=timeout\n",now);psyz_rj=-1;psyz_rj_last=now;return;}
        if(psyz_rj_phase==2){
            if(now-psyz_rj_landed_at>=1500){fprintf(stderr,"PSYZ_RJ_END t=%d sample=%d target=%d actor=%d higher=%d pickup=0 outcome=target_not_picked reconstructed_input=1\n",now,psyz_rj,psyz_rj_target,psyz_rj_actor,psyz_rj_landed_higher);psyz_rj=-1;psyz_rj_last=now;}
            return;
        }
        cmd->weapon=r->weapon;
        if(psyz_rj_phase==0) {
            cmd->forwardmove=cmd->rightmove=cmd->upmove=0;cmd->buttons&=~1;
            if(Psyz_Distance(ps->origin,r->start)>90){psyz_rj=-1;psyz_rj_last=now;return;}
            if(ps->weapon!=r->weapon || ps->weaponTime>0 || hypotf(ps->velocity[0],ps->velocity[1])>30)return;
            psyz_rj_phase=3;
        }
        if(psyz_rj_phase==3){
            float heading=atan2f(r->landing[1]-ps->origin[1],r->landing[0]-ps->origin[0])*57.2957795f;
            cmd->angles[0]=-ps->delta_angles[0];cmd->angles[1]=(int)(heading*65536.f/360.f)-ps->delta_angles[1];
            cmd->forwardmove=127;cmd->rightmove=cmd->upmove=0;cmd->buttons&=~1;
            if(ps->groundEntityNum==1023 || Psyz_Distance(ps->origin,r->start)>100){psyz_rj=-1;psyz_rj_last=now;return;}
            if(hypotf(ps->velocity[0],ps->velocity[1])<300)return;
            psyz_rj_time=now;psyz_rj_start_z=ps->origin[2];psyz_rj_phase=1;elapsed=0;
        }
        float yaw=r->yaw,pitch=r->pitch;
        int last_shot=r->shot_delay+(r->shot_count-1)*r->shot_interval;
        if(elapsed<last_shot+75) {
            cmd->angles[0]=(int)(pitch*65536.f/360.f)-ps->delta_angles[0];
            cmd->angles[1]=(int)(yaw*65536.f/360.f)-ps->delta_angles[1];
            float dx=r->landing[0]-ps->origin[0],dy=r->landing[1]-ps->origin[1],len=hypotf(dx,dy);
            if(len>1){float rad=yaw*.01745329252f;cmd->forwardmove=(signed char)(100*(dx*cosf(rad)+dy*sinf(rad))/len);cmd->rightmove=(signed char)(100*(dx*sinf(rad)-dy*cosf(rad))/len);}
            cmd->upmove=elapsed<75?127:0;
            int due=r->shot_delay+psyz_rj_shots*r->shot_interval;
            if(psyz_rj_shots<r->shot_count && elapsed>=due && ps->weaponTime<=0){cmd->buttons|=1;psyz_rj_shots++;}else cmd->buttons&=~1;
        }
        if(elapsed>=last_shot+75){
            float heading=atan2f(r->landing[1]-ps->origin[1],r->landing[0]-ps->origin[0])*57.2957795f;
            cmd->angles[0]=-ps->delta_angles[0];cmd->angles[1]=(int)(heading*65536.f/360.f)-ps->delta_angles[1];
            cmd->forwardmove=127;cmd->rightmove=0;cmd->upmove=0;cmd->buttons&=~1;
        }
        if(ps->groundEntityNum==1023)psyz_rj_ground=1;
        if(elapsed>250 && psyz_rj_ground && ps->groundEntityNum!=1023) {
            psyz_rj_landed_higher=ps->origin[2]>psyz_rj_start_z+8;
            psyz_rj_phase=2;psyz_rj_landed_at=now;
            fprintf(stderr,"PSYZ_RJ_LANDED t=%d sample=%d target=%d higher=%d pickup=0 awaiting_target=1\n",now,psyz_rj,psyz_rj_target,psyz_rj_landed_higher);
        }
        return;
    }
    /* Route strafe-jump only on a straight observed corridor.  Combat returned
       above, so this controller never starts while firing or after damage. */
    if(psyz_active_route<0 || (cmd->buttons&1)){psyz_strafe_phase=0;psyz_strafe_route=-1;return;}
    const PsyzLearnedRoute *r=Psyz_Route((size_t)psyz_active_route);int k=psyz_route_point;
    if(k+3>=r->count){psyz_strafe_phase=0;return;}
    float dx=r->points[k+3].p[0]-ps->origin[0],dy=r->points[k+3].p[1]-ps->origin[1];
    float length=hypotf(dx,dy);if(length<160 || fabsf(r->points[k+3].p[2]-ps->origin[2])>32)return;
    float heading=atan2f(dy,dx)*57.2957795f;
    for(int n=k;n<k+3;n++){
        float ex=r->points[n].p[0]-ps->origin[0],ey=r->points[n].p[1]-ps->origin[1];
        if(hypotf(ex,ey)>48 && fabsf(Psyz_Angle(atan2f(ey,ex)*57.2957795f-heading))>20){psyz_strafe_phase=0;return;}
    }
    if(cmd->forwardmove<70){psyz_strafe_phase=0;return;}
    float speed=hypotf(ps->velocity[0],ps->velocity[1]);
    if(psyz_strafe_route!=psyz_active_route){psyz_strafe_phase=0;psyz_strafe_route=psyz_active_route;}
    if(psyz_strafe_phase==0){
        if(ps->groundEntityNum!=1023 && speed<=100){
            float turn=Psyz_Angle(heading-ps->viewangles[1]);
            psyz_strafe_direction=fabsf(turn)>5?(turn>0?1:-1):(((psyz_active_route+k)&1)?1:-1);
            psyz_strafe_phase=1;psyz_strafe_since=now;psyz_strafe_start_speed=speed;psyz_strafe_first_peak=speed;
            psyz_strafe_begin=now;psyz_strafe_jumps=0;psyz_strafe_peak=speed;
            fprintf(stderr,"PSYZ_STRAFE_START t=%d route=%d point=%d speed=%.2f direction=%d combat=0\n",now,psyz_active_route,k,speed,psyz_strafe_direction);
        }else if(speed>=150){
            float vh=atan2f(ps->velocity[1],ps->velocity[0])*57.2957795f;
            psyz_strafe_direction=Psyz_Angle(heading-vh)>=0?1:-1;psyz_strafe_phase=5;psyz_strafe_since=now;
        }else return;
    }
    if(psyz_strafe_phase==1){
        int elapsed=now-psyz_strafe_since;
        if(ps->groundEntityNum==1023){
            psyz_strafe_phase=2;psyz_strafe_since=now;psyz_strafe_first_peak=speed;
            psyz_strafe_jumps=1;
            fprintf(stderr,"PSYZ_STRAFE_JUMP1 t=%d route=%d speed=%.2f prep_ms=%d\n",now,psyz_active_route,speed,elapsed);
        }else{
            /* Corpus median: 350 ms from <=80 UPS to takeoff and 36 degrees
               of observable ground yaw.  Begin wider, then close to the
               forward+strafe 45-degree wish direction without an aim snap. */
            float progress=elapsed<=100?0.f:(elapsed>=350?1.f:(elapsed-100)/250.f);
            float offset=70.f-25.f*progress;
            /* QL positive rightmove points yaw-90, so W+D wish direction
               is yaw-45, not yaw+45. Counter-rotate the view accordingly. */
            float target=heading+psyz_strafe_direction*offset;
            float yaw=Psyz_TurnToward(ps->viewangles[1],target,10.f);
            cmd->angles[1]=(int)(yaw*65536.f/360.f)-ps->delta_angles[1];
            cmd->forwardmove=127;cmd->rightmove=(signed char)(psyz_strafe_direction*127);
            cmd->upmove=(elapsed>=300 && speed>=350) || elapsed>=450?127:0;
            return;
        }
    }
    float velocity_heading=atan2f(ps->velocity[1],ps->velocity[0])*57.2957795f;
    if(psyz_strafe_phase==2 && speed>psyz_strafe_first_peak)psyz_strafe_first_peak=speed;
    if(psyz_strafe_phase==2 && ps->groundEntityNum!=1023){
        psyz_strafe_direction=-psyz_strafe_direction;psyz_strafe_phase=3;psyz_strafe_since=now;
    }else if(psyz_strafe_phase==3 && ps->groundEntityNum==1023){
        int ground_delay=now-psyz_strafe_since;psyz_strafe_phase=4;psyz_strafe_since=now;
        psyz_strafe_jumps=2;
        fprintf(stderr,"PSYZ_STRAFE_JUMP2 t=%d route=%d speed=%.2f first_peak=%.2f ground_delay_ms=%d\n",now,psyz_active_route,speed,psyz_strafe_first_peak,ground_delay);
    }else if(psyz_strafe_phase==4 && ps->groundEntityNum!=1023){
        psyz_strafe_direction=-psyz_strafe_direction;psyz_strafe_phase=6;
    }else if(psyz_strafe_phase==5 && ps->groundEntityNum!=1023){
        psyz_strafe_direction=-psyz_strafe_direction;psyz_strafe_phase=6;
    }else if(psyz_strafe_phase==6 && ps->groundEntityNum==1023){
        psyz_strafe_phase=5;
        psyz_strafe_jumps++;
    }
    int beat=psyz_strafe_direction;
    float yaw=Psyz_StrafeViewYaw(velocity_heading,beat,speed,dt);
    yaw=Psyz_TurnToward(ps->viewangles[1],yaw,10.f);
    cmd->angles[1]=(int)(yaw*65536.f/360.f)-ps->delta_angles[1];
    cmd->forwardmove=127;cmd->rightmove=(signed char)(beat*127);
    if(ps->groundEntityNum!=1023)cmd->upmove=127;
    else cmd->upmove=0;
    if(psyz_strafe_begin>0 && now-psyz_strafe_begin<=4000 && speed>psyz_strafe_peak)psyz_strafe_peak=speed;
    if(now-psyz_strafe_log>500){psyz_strafe_log=now;fprintf(stderr,"PSYZ_STRAFE t=%d route=%d phase=%d speed=%.2f desired_speed=%.2f ground=%d start_elapsed_ms=%d jump_count=%d peak4s=%.2f\n",now,psyz_active_route,psyz_strafe_phase,speed,r->speed,ps->groundEntityNum,psyz_strafe_begin>0?now-psyz_strafe_begin:-1,psyz_strafe_jumps,psyz_strafe_peak);}
}

static void (*psyz_real_touch)(gentity_t*,gentity_t*,trace_t*);
static void Psyz_PreAlphaTouch(gentity_t *item,gentity_t *other,trace_t *trace) {
    int before=item?item->r.contents:0;
    int weapons_before=other && other->client?other->client->ps.stats[STAT_WEAPONS]:0;
    int ammo_before=item && item->item && other && other->client && item->item->giTag>=0 && item->item->giTag<16?other->client->ps.ammo[item->item->giTag]:0;
    psyz_real_touch(item,other,trace);
    if((!Psyz_PreAlphaEnabled() && !Psyz_V2Enabled()) || !item || !other || !other->client)return;
    if(item->item && before && !item->r.contents){
        int now=other->client->pers.cmd.serverTime;
        fprintf(stderr,"PSYZ_CLOCK_PICKUP t=%d entity=%d class=%s picker=%d nextthink=%d source=engine_nextthink\n",now,item->s.number,item->item->classname,other->s.number,item->nextthink);
    }
    // Слот 0 может принадлежать человеку после смены карты. Не считаем его
    // подборы статистикой бота и не вмешиваемся в его управление.
    if(!Psyz_IsOurBot(other))return;
    int ammo_after=item->item && item->item->giTag>=0 && item->item->giTag<16?other->client->ps.ammo[item->item->giTag]:0;
    if(item->item && ((before && !item->r.contents) || weapons_before!=other->client->ps.stats[STAT_WEAPONS] || ammo_after>ammo_before)) {
        const char *c=item->item->classname;
        Psyz_V2Pickup(item,other,other->client->pers.cmd.serverTime);
        if(psyz_rj>=0 && item->s.number==psyz_rj_target && other->s.number==psyz_rj_actor)
            psyz_rj_target_picked_at=other->client->pers.cmd.serverTime;
        Psyz_OpeningPickup(item,other->client->pers.cmd.serverTime);
        Psyz_OpeningAnyPickup(item,other->client->pers.cmd.serverTime);
        if(!strncmp(c,"weapon_",7) || !strncmp(c,"item_health",11) || !strcmp(c,"item_armor_body") || !strcmp(c,"item_armor_combat")){psyz_last_pickup=item->s.number;psyz_last_pickup_time=other->client->pers.cmd.serverTime;}
        fprintf(stderr,"PSYZ_PICKUP t=%d entity=%d class=%s target=%d route=%d health=%d armor=%d\n",other->client->pers.cmd.serverTime,item->s.number,item->item->classname,psyz_goal_target,psyz_active_route,other->health,other->client->ps.stats[STAT_ARMOR]);
        if(item->s.number==psyz_goal_target){psyz_goal_target=-1;psyz_active_route=-1;}
    }
}
static void Psyz_InstallPickup(void) {
    static const unsigned char expected[]={0x41,0x57,0x41,0x56,0x41,0x55,0x41,0x54,0x55,0x53,0x48,0x89,0xf3};
    void *target=(char*)qagame+0x787c0;
    if(memcmp(target,expected,sizeof(expected))){fprintf(stderr,"PSYZ_PICKUP refused ABI\n");return;}
    int result=Hook(target,Psyz_PreAlphaTouch,(void*)&psyz_real_touch);
    if(!result)psyz_vm_hook_count++;
    fprintf(stderr,"PSYZ_PICKUP install=%d\n",result);
}
