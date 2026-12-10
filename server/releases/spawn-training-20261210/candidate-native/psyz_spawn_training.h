#ifndef PSYZ_SPAWN_TRAINING_H
#define PSYZ_SPAWN_TRAINING_H
#include "psyz_spawn_training_policy.h"

static PsyzTrainingState psyz_training_states[64];
static int psyz_training_damage_ready,psyz_training_command_ready;
static int psyz_training_damage_log=-1;

static void Psyz_TrainingVmReset(void) {
    for(int i=0;i<64;i++)Psyz_TrainingStateReset(&psyz_training_states[i]);
    psyz_training_damage_ready=psyz_training_command_ready=0;
    psyz_training_damage_log=-1;
    if(Cvar_Set2)Cvar_Set2("qlx_psyzSpawnTrainingNativeVersion","0",qtrue);
}
static int Psyz_TrainingRequested(const gentity_t *bot) {
    cvar_t *test=Cvar_FindVar("qlx_psyzTestInstance"),*port=Cvar_FindVar("net_port");
    cvar_t *mode=Cvar_FindVar("qlx_psyzSpawnTraining"),*slot=Cvar_FindVar("qlx_psyzTrainingSlot");
    cvar_t *map=Cvar_FindVar("mapname"),*epoch=Cvar_FindVar("qlx_psyzTrainingEpoch");
    cvar_t *control=Cvar_FindVar("qlx_psyzControlMode");
    cvar_t *owner=Cvar_FindVar("qlx_psyzTrainingOwner");
    if(!psyz_training_damage_ready || !psyz_training_command_ready || !test || test->integer!=1 ||
       !port || port->integer!=28031 || !control || control->integer!=3 || !mode || mode->integer!=1 || !slot ||
       !map || strcmp(map->string,"bloodrun") || !epoch || epoch->integer<1 || !owner ||
       !Psyz_IsOurBot(bot) || bot->s.number<0 || bot->s.number>=64 ||
       bot->s.number!=slot->integer || bot->client->sess.sessionTeam!=TEAM_FREE)return 0;
    /* No effect in BvB or human duels. Revalidate the actual active roster. */
    char *end=NULL;unsigned long long sid=strtoull(owner->string,&end,10);
    if(!sid || !end || *end)return 0;
    int humans=0,bots=0,bound=0;
    for(int i=0;g_entities && i<64;i++) {
        const gentity_t *p=&g_entities[i];
        if(!p->inuse || !p->client || p->client->pers.connected!=CON_CONNECTED || p->client->sess.sessionTeam!=TEAM_FREE)continue;
        if(p->r.svFlags&8)bots++;else {humans++;if(p->client->pers.steamId==sid)bound++;}
    }
    return humans==1 && bots==1 && bound==1;
}
static int Psyz_TrainingDamage(gentity_t *target,gentity_t *attacker,int damage) {
    if(!target || !attacker || target==attacker || !target->client || target->health<=0 ||
       (target->r.svFlags&8) || target->client->pers.connected!=CON_CONNECTED ||
       target->client->sess.sessionTeam!=TEAM_FREE || !Psyz_TrainingRequested(attacker))return damage;
    int scaled=Psyz_TrainingScaledDamage(damage),now=attacker->client->pers.cmd.serverTime;
    if(damage>0 && (psyz_training_damage_log<0 || now<psyz_training_damage_log || now-psyz_training_damage_log>=1000)) {
        psyz_training_damage_log=now;
        fprintf(stderr,"PSYZ_TRAINING_DAMAGE slot=%d target=%d t=%d input=%d scaled=%d percent=85 source=G_Damage\n",attacker->s.number,target->s.number,now,damage,scaled);
    }
    return scaled;
}
static void Psyz_TrainingIncoming(gentity_t *target,gentity_t *attacker,int damage) {
    if(damage<=0 || !Psyz_TrainingRequested(target) || !attacker || !attacker->client ||
       (attacker->r.svFlags&8) || target==attacker)return;
    int now=target->client->pers.cmd.serverTime;
    psyz_training_states[target->s.number].attack_until=now<=INT_MAX-750?now+750:INT_MAX;
}
/* Apply AFTER all stock/overlay command choices and BEFORE real ClientThink.
   Zero combat movement, not view angles or aim; ordinary navigation stays stock.
   Normal mode never writes usercmd, velocity, health, armor or damage. */
static void Psyz_TrainingCommand(gentity_t *bot) {
    if(!bot || bot->s.number<0 || bot->s.number>=64 || !bot->client)return;
    PsyzTrainingState *s=&psyz_training_states[bot->s.number];
    if(!Psyz_TrainingRequested(bot)) { Psyz_TrainingStateReset(s); return; }
    usercmd_t *cmd=&bot->client->pers.cmd;int now=cmd->serverTime;
    cvar_t *epoch=Cvar_FindVar("qlx_psyzTrainingEpoch");
    int was_alive=s->alive;
    int held=Psyz_TrainingHold(s,now,bot->health>0,epoch->integer);
    if(bot->health<=0) {
        /* A click (attack), never +forward. Respect engine respawn eligibility;
           never edit a human's inputs or forcibly rewrite respawnTime. */
        cmd->buttons|=1;cmd->forwardmove=cmd->rightmove=cmd->upmove=0;return;
    }
    if(!was_alive)fprintf(stderr,"PSYZ_TRAINING_SPAWN slot=%d t=%d hold_ms=1250 pos=%.2f,%.2f,%.2f source=own_playerstate\n",bot->s.number,now,bot->client->ps.origin[0],bot->client->ps.origin[1],bot->client->ps.origin[2]);
    if(cmd->buttons&1)s->attack_until=now<=INT_MAX-750?now+750:INT_MAX;
    if(held || now<s->attack_until) {
        cmd->forwardmove=cmd->rightmove=cmd->upmove=0;
        /* Preserve physical knockback. No teleport/velocity lock: this stops
           voluntary dodging while rockets still push the model normally. */
        if(held)cmd->buttons&=~1;
    }
}
#endif
