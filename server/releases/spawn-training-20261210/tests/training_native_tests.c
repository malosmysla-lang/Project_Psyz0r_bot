#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
enum {TEAM_FREE,TEAM_RED,TEAM_BLUE,TEAM_SPECTATOR};
enum {CON_DISCONNECTED,CON_CONNECTING,CON_CONNECTED};
typedef struct {int serverTime,buttons;signed char forwardmove,rightmove,upmove;} usercmd_t;
typedef struct {int integer;const char *string;} cvar_t;
typedef struct {struct {usercmd_t cmd;int connected;uint64_t steamId;} pers;struct {int sessionTeam;} sess;struct {float velocity[3],origin[3];} ps;} client_t;
typedef struct {int inuse,health,own;struct {int number;} s;struct {int svFlags;} r;client_t *client;} gentity_t;
static gentity_t entities[64],*g_entities=entities;static client_t clients[64];
static cvar_t test={1,"1"},port={28031,"28031"},mode={1,"1"},slot={0,"0"},map={0,"bloodrun"},epoch={1,"1"},control={3,"3"},owner={0,"76561198000000001"};
static cvar_t *Cvar_FindVar(const char *n) {
 if(!strcmp(n,"qlx_psyzTestInstance"))return &test;if(!strcmp(n,"net_port"))return &port;
 if(!strcmp(n,"qlx_psyzSpawnTraining"))return &mode;if(!strcmp(n,"qlx_psyzTrainingSlot"))return &slot;
 if(!strcmp(n,"mapname"))return &map;if(!strcmp(n,"qlx_psyzTrainingEpoch"))return &epoch;
 if(!strcmp(n,"qlx_psyzControlMode"))return &control;if(!strcmp(n,"qlx_psyzTrainingOwner"))return &owner;return NULL;
}
static int Psyz_IsOurBot(const gentity_t *p){return p && p->inuse && p->client && p->own && (p->r.svFlags&8);}
static void Set2(const char *a,const char *b,int c){(void)a;(void)b;(void)c;}
static void (*Cvar_Set2)(const char*,const char*,int)=Set2;
#define qtrue 1
#include "../candidate-native/psyz_spawn_training.h"
static int assertions;
#define CHECK(x) do{assertions++;if(!(x)){fprintf(stderr,"FAILED line=%d: %s\n",__LINE__,#x);exit(1);}}while(0)
static void setup(void) {
 memset(entities,0,sizeof(entities));memset(clients,0,sizeof(clients));Psyz_TrainingVmReset();
 for(int i=0;i<64;i++){entities[i].s.number=i;entities[i].client=&clients[i];}
 for(int i=0;i<2;i++){entities[i].inuse=1;entities[i].health=100;clients[i].pers.connected=CON_CONNECTED;clients[i].sess.sessionTeam=TEAM_FREE;clients[i].pers.cmd.serverTime=1000;}
 entities[0].own=1;entities[0].r.svFlags=8;clients[1].pers.steamId=76561198000000001ULL;
 test.integer=1;port.integer=28031;mode.integer=1;slot.integer=0;map.string="bloodrun";epoch.integer=1;control.integer=3;owner.string="76561198000000001";
 psyz_training_damage_ready=psyz_training_command_ready=1;
}
int main(void) {
 CHECK(Psyz_TrainingScaledDamage(100)==85);CHECK(Psyz_TrainingScaledDamage(80)==68);
 CHECK(Psyz_TrainingScaledDamage(7)==6);CHECK(Psyz_TrainingScaledDamage(1)==1);
 CHECK(Psyz_TrainingScaledDamage(0)==0);CHECK(Psyz_TrainingScaledDamage(-5)==-5);
 CHECK(Psyz_TrainingScaledDamage(INT_MAX)==1825361100);
 setup();CHECK(Psyz_TrainingRequested(&entities[0]));CHECK(Psyz_TrainingDamage(&entities[1],&entities[0],100)==85);
 CHECK(Psyz_TrainingDamage(&entities[0],&entities[1],100)==100);CHECK(Psyz_TrainingDamage(&entities[0],&entities[0],100)==100);
 CHECK(Psyz_TrainingDamage(&entities[1],NULL,100)==100);CHECK(Psyz_TrainingDamage(NULL,&entities[0],100)==100);
 mode.integer=0;CHECK(Psyz_TrainingDamage(&entities[1],&entities[0],100)==100);mode.integer=1;
 owner.string="76561197961758498";CHECK(!Psyz_TrainingRequested(&entities[0]));owner.string="bad";CHECK(!Psyz_TrainingRequested(&entities[0]));owner.string="76561198000000001";
 for(int p=0;p<65536;p++){port.integer=p;CHECK(Psyz_TrainingRequested(&entities[0])==(p==28031));}port.integer=28031;
 map.string="bloodrunintel";CHECK(!Psyz_TrainingRequested(&entities[0]));map.string="bloodrun";
 test.integer=0;CHECK(!Psyz_TrainingRequested(&entities[0]));test.integer=1;
 control.integer=2;CHECK(!Psyz_TrainingRequested(&entities[0]));control.integer=3;
 slot.integer=1;CHECK(!Psyz_TrainingRequested(&entities[0]));slot.integer=0;
 epoch.integer=0;CHECK(!Psyz_TrainingRequested(&entities[0]));epoch.integer=1;
 psyz_training_damage_ready=0;CHECK(!Psyz_TrainingRequested(&entities[0]));psyz_training_damage_ready=1;
 clients[1].sess.sessionTeam=TEAM_SPECTATOR;CHECK(!Psyz_TrainingRequested(&entities[0]));clients[1].sess.sessionTeam=TEAM_FREE;
 entities[1].r.svFlags=8;CHECK(!Psyz_TrainingRequested(&entities[0]));entities[1].r.svFlags=0;
 entities[2].inuse=1;clients[2].pers.connected=CON_CONNECTED;clients[2].sess.sessionTeam=TEAM_FREE;CHECK(!Psyz_TrainingRequested(&entities[0]));entities[2].inuse=0;
 entities[0].own=0;CHECK(!Psyz_TrainingRequested(&entities[0]));entities[0].own=1;
 /* One bounded hold per life, no timer extension every command. */
 setup();usercmd_t *cmd=&clients[0].pers.cmd;cmd->buttons=1;cmd->forwardmove=127;cmd->rightmove=127;cmd->upmove=127;clients[0].ps.velocity[0]=300;Psyz_TrainingCommand(&entities[0]);
 CHECK(cmd->forwardmove==0 && cmd->rightmove==0 && cmd->upmove==0 && !(cmd->buttons&1));CHECK(clients[0].ps.velocity[0]==300);CHECK(psyz_training_states[0].hold_until==2250);
 cmd->serverTime=2249;Psyz_TrainingCommand(&entities[0]);CHECK(psyz_training_states[0].hold_until==2250);
 cmd->serverTime=2250;cmd->buttons=0;cmd->forwardmove=127;cmd->rightmove=55;cmd->upmove=0;Psyz_TrainingCommand(&entities[0]);CHECK(cmd->forwardmove==127 && cmd->rightmove==55);
 cmd->buttons=1;Psyz_TrainingCommand(&entities[0]);CHECK(cmd->buttons&1);CHECK(cmd->rightmove==0 && cmd->forwardmove==0);
 entities[0].health=0;cmd->buttons=0;cmd->forwardmove=127;cmd->serverTime=3000;Psyz_TrainingCommand(&entities[0]);CHECK(cmd->buttons&1);CHECK(cmd->forwardmove==0);CHECK(!psyz_training_states[0].alive);
 entities[0].health=100;cmd->serverTime=3100;Psyz_TrainingCommand(&entities[0]);CHECK(psyz_training_states[0].hold_until==4350);
 mode.integer=0;cmd->forwardmove=127;cmd->rightmove=90;cmd->buttons=1;clients[0].ps.velocity[0]=200;Psyz_TrainingCommand(&entities[0]);CHECK(cmd->forwardmove==127 && cmd->rightmove==90 && cmd->buttons==1 && clients[0].ps.velocity[0]==200);
 CHECK(entities[0].health==100 && entities[1].health==100);
 PsyzTrainingState s={0};CHECK(Psyz_TrainingHold(&s,1000,1,1));CHECK(!Psyz_TrainingHold(&s,2250,1,1));CHECK(Psyz_TrainingHold(&s,100,1,1));CHECK(Psyz_TrainingHold(&s,200,1,2));CHECK(!Psyz_TrainingHold(&s,201,0,2));CHECK(Psyz_TrainingHold(&s,300,1,2));
 printf("{\"assertions_passed\":%d,\"port_matrix\":65536,\"damage_percent\":85,\"hold_ms\":1250}\n",assertions);return 0;
}
