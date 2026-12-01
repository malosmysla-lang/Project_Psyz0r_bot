#ifndef PSYZ_TRANSPORT_PORTS_H
#define PSYZ_TRANSPORT_PORTS_H
/* Transport aliases preserve the original training versus LAB safety split. */
static int Psyz_TrainingPort(int port){
    return port==27961 || port==28031 || port==28032;
}
static int Psyz_LabPort(int port){
    return port==27962 || port==28030;
}
#endif
