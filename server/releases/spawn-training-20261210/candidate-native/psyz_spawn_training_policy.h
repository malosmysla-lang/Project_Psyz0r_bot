#ifndef PSYZ_SPAWN_TRAINING_POLICY_H
#define PSYZ_SPAWN_TRAINING_POLICY_H
#include <limits.h>

/* Round nearest integer, ties upward; positive hits remain >= 1.
   Use int64 arithmetic so even an engine diagnostic INT_MAX cannot overflow. */
static int Psyz_TrainingScaledDamage(int damage) {
    if (damage <= 0) return damage;
    long long value = ((long long)damage * 85 + 50) / 100;
    return value < 1 ? 1 : (value > INT_MAX ? INT_MAX : (int)value);
}
typedef struct {
    int alive, hold_until, attack_until, last_time, epoch;
} PsyzTrainingState;

static void Psyz_TrainingStateReset(PsyzTrainingState *s) {
    s->alive=0; s->hold_until=0; s->attack_until=0; s->last_time=-1; s->epoch=0;
}
/* Real server command time, not an independent match countdown. */
static int Psyz_TrainingHold(PsyzTrainingState *s, int now, int alive, int epoch) {
    if(now < 0 || epoch < 1) { Psyz_TrainingStateReset(s); return 0; }
    if(s->epoch != epoch || (s->last_time >= 0 && now < s->last_time)) {
        Psyz_TrainingStateReset(s); s->epoch=epoch;
    }
    s->last_time=now;
    if(!alive) { s->alive=0; s->hold_until=0; s->attack_until=0; return 0; }
    if(!s->alive) {
        s->alive=1;
        s->hold_until=now <= INT_MAX-1250 ? now+1250 : INT_MAX;
    }
    return now < s->hold_until;
}
#endif
