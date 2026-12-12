/* Locomotion ownership and physical progress only; no geometry guesses or
   opponent observations. Stock AAS remains the ordinary translation owner. */
#ifndef PSYZ_V2_WALK_H
#define PSYZ_V2_WALK_H
enum {
    PSYZ_WALK_STOCK, PSYZ_WALK_NAV, PSYZ_WALK_RJ_APPROACH,
    PSYZ_WALK_RJ_EXECUTE, PSYZ_WALK_TP, PSYZ_WALK_LAB,
    PSYZ_WALK_TRAINING, PSYZ_WALK_HANDBACK, PSYZ_WALK_INACTIVE
};
typedef struct {
    int mode,mode_since,recovery_until,recovery_count,log_at;
    int clock_log_at,clock_started,clock_events;
    const char *reason;
    int watch_active,watch_since,watch_last,hold_ms,commanded_motion;
    float watch_origin[3];
    int raw_valid,raw_time,raw[5],raw_angles[2],previous_motion;
} PsyzV2WalkState;
static const char *Psyz_V2WalkModeName(int mode){
    static const char *names[]={"stock","nav","rj_approach","rj_execute","tp","lab","training","handback","inactive"};
    return mode>=0 && mode<9?names[mode]:"unknown";
}
static void Psyz_V2WalkMode(PsyzV2WalkState *s,int mode,int now,const char *reason){
    if(s->mode!=mode)s->mode_since=now;
    s->mode=mode;s->reason=reason;
}
static void Psyz_V2WalkWatchReset(PsyzV2WalkState *s){
    s->watch_active=s->hold_ms=s->commanded_motion=0;
}
/* 0 progress/legitimate stop, 1 stalled translation, 2 exhausted cover hold.
   Target swaps do not reset this episode. Holds share one finite 4s budget. */
static int Psyz_V2WalkWatch(PsyzV2WalkState *s,int now,const float *p,int expected,int hold,int commanded){
    if(!expected){Psyz_V2WalkWatchReset(s);return 0;}
    float moved=0;for(int k=0;k<3;k++){float d=p[k]-s->watch_origin[k];moved+=d*d;}
    if(!s->watch_active || now<s->watch_last || now-s->watch_last>500 || moved>32*32){
        s->watch_active=1;s->watch_since=s->watch_last=now;s->hold_ms=0;s->commanded_motion=commanded;
        for(int k=0;k<3;k++)s->watch_origin[k]=p[k];
        return 0;
    }
    int dt=now-s->watch_last;s->watch_last=now;
    if(commanded)s->commanded_motion=1;
    if(hold && s->hold_ms<4000){
        int pause=dt;if(pause>4000-s->hold_ms)pause=4000-s->hold_ms;
        s->hold_ms+=pause;s->watch_since+=pause;
    }
    if(now-s->watch_since<1800)return 0;
    /* A live cover/wait hold is a handoff, not proof of an obstacle ban,
       even if the actor made one movement request earlier in this episode. */
    return hold?2:1;
}
#endif
