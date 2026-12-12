"""Apply the reviewed room-only operator to a freshly pinned b667 walking base.

No credentials are embedded. The snapshot pins all existing engine identities,
the current unit/voice override and both public native-binding modules. All
deployment, empty-room, countdown, backup and rollback checks remain in the
SHA-pinned operator; only its explicit baseline constants are instantiated.
"""
import argparse
import ast
import base64
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import sys

import deploy_movement_candidate as reviewed

ROOT=Path(__file__).resolve().parents[1]
OPERATOR_SHA='c3c02b59ed191590c0f7123fd720dfa6e696b6fd69e0bea4b6b8eda31fa58ab3'
BASELINE='b6679c0aa7c615901830bc1370e4b00123ef6d82e2f4294169c22f504349ee7a'
HOST='152.228.120.208';PORT=28031
NAMES={'pracc_psyz_training.py','pracc_psyz_identity.py'}

def sha(b):return hashlib.sha256(b).hexdigest()

def prepare(snapshot):
    raw=Path(reviewed.__file__).read_bytes()
    if sha(raw)!=OPERATOR_SHA:raise ValueError('reviewed_operator_changed')
    if snapshot.get('host')!=HOST or snapshot.get('port')!=PORT or len(snapshot.get('native',[]))!=1:
        raise ValueError('snapshot_scope_invalid')
    native=snapshot['native'][0]
    if native.get('sha256')!=BASELINE:raise ValueError('snapshot_native_mismatch')
    release=Path(native['path']).as_posix().rsplit('/native/',1)[0]
    if not re.fullmatch(r'/opt/pracc-psyz/releases/movement-[A-Za-z0-9_-]+',release):
        raise ValueError('snapshot_release_not_owned')
    if snapshot.get('plugins')!=release+'/plugins' or set(snapshot.get('public_sources_base64',{}))!=NAMES:
        raise ValueError('snapshot_plugin_scope')
    dropins=snapshot.get('dropins_base64',{})
    dropin='/etc/systemd/system/pracc-psyz@28031.service.d/zz-owner-voice-base.conf'
    if set(dropins)!={dropin}:raise ValueError('snapshot_override_scope')
    others=[x for x in snapshot['engines'] if x['port']!=PORT]
    targets=[x for x in snapshot['engines'] if x['port']==PORT]
    if not 1<=len(others)<=63 or len(targets)!=1 or targets[0]['pid']!=snapshot['pid']:
        raise ValueError('snapshot_engine_scope')
    values={'BASELINE_SHA':BASELINE,'UNIT_SHA':sha(base64.b64decode(snapshot['unit_base64'],validate=True)),
            'DROPIN_SHA':sha(base64.b64decode(dropins[dropin],validate=True)),
            'PLUGIN_SHAS':{k:sha(base64.b64decode(v,validate=True)) for k,v in snapshot['public_sources_base64'].items()}}
    source=reviewed.REMOTE
    tree=ast.parse(source);edits=[]
    for node in tree.body:
        if not isinstance(node,ast.Assign) or len(node.targets)!=1 or not isinstance(node.targets[0],ast.Name):continue
        name=node.targets[0].id
        if name in values:edits.append((node.lineno,node.end_lineno,name+' = '+repr(values[name])))
        elif name=='OLD_RELEASE':edits.append((node.lineno,node.end_lineno,'OLD_RELEASE = RELEASE_ROOT / '+repr(release.rsplit('/',1)[1])))
    if len(edits)!=5:raise ValueError('reviewed_constant_layout_changed')
    lines=source.splitlines(keepends=True)
    for first,last,replacement in sorted(edits,reverse=True):lines[first-1:last]=[replacement+'\n']
    source=''.join(lines)
    needle="len(others(records)) == 23 and others(records) == PAYLOAD['otherEngines']"
    if source.count(needle)!=1:raise ValueError('reviewed_engine_guard_changed')
    source=source.replace(needle,"len(others(records)) == "+str(len(others))+" and others(records) == PAYLOAD['otherEngines']",1)
    ast.parse(source,feature_version=(3,10))
    return source,{'otherEngines':others,'targetPid':snapshot['pid']}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    m=p.add_mutually_exclusive_group(required=True);m.add_argument('--preflight',action='store_true');m.add_argument('--deploy',action='store_true');m.add_argument('--self-test',action='store_true')
    p.add_argument('--snapshot',type=Path,default=ROOT/'out/walk-rewrite-20261212/RUNTIME_BEFORE.private.json')
    p.add_argument('--artifact',type=Path);p.add_argument('--expected-sha');a=p.parse_args()
    try:
        snapshot=json.loads(a.snapshot.read_text(encoding='utf-8-sig'));source,payload=prepare(snapshot)
        if a.self_test:
            for key,wrong in [('host','127.0.0.1'),('port',28032)]:
                bad=dict(snapshot);bad[key]=wrong
                try:prepare(bad)
                except ValueError:pass
                else:raise ValueError('self_test_missing_scope_guard')
            result=reviewed.self_test();result.update(baseline_instantiation_checked=True,snapshot_scope_rejections=2);print(json.dumps(result));return 0
        payload['mode']='deploy' if a.deploy else 'preflight'
        if a.deploy:
            if a.artifact is None or not re.fullmatch(r'[0-9a-f]{64}',a.expected_sha or ''):raise ValueError('candidate_arguments_invalid')
            raw=a.artifact.read_bytes()
            if len(raw)<64 or len(raw)>16*1024*1024 or raw[:6]!=b'\x7fELF\x02\x01' or struct.unpack_from('<HH',raw,16)!=(3,62) or sha(raw)!=a.expected_sha or a.expected_sha==BASELINE:
                raise ValueError('candidate_identity_invalid')
            payload.update(expectedSha=a.expected_sha,artifactBase64=base64.b64encode(raw).decode())
        finish="\ntry:\n result, internal = preflight() if PAYLOAD['mode']=='preflight' else (deploy(),None)\nexcept Exception as error:\n result={'status':'failed','host':HOST,'port':PORT,'readOnly':PAYLOAD['mode']=='preflight','errorCode':str(error) if isinstance(error,GuardError) else type(error).__name__.lower(),'privateValuesExported':False}\nprint(json.dumps(result,sort_keys=True))\n"
        program='PAYLOAD = '+repr(payload)+'\n'+reviewed.common_source()+'\n'+source+finish
        command=['ssh','-F','C:/Users/user/.ssh/pracc_new_vps.conf','-T','-o','BatchMode=yes','-o','ConnectTimeout=8','-o','StrictHostKeyChecking=yes','root@'+HOST,'python3','-']
        r=subprocess.run(command,input=program,capture_output=True,text=True,encoding='utf-8',timeout=420 if a.deploy else 90)
        result=json.loads(r.stdout) if not r.returncode else {'status':'ssh_failed_or_indeterminate','sshReturnCode':r.returncode,'host':HOST,'port':PORT}
        print(json.dumps(result,sort_keys=True));return 0 if result.get('status') in ('preflight_passed','deployed_verified') else 1
    except Exception as error:
        code=str(error) if isinstance(error,ValueError) and re.fullmatch(r'[a-z0-9_]+',str(error)) else type(error).__name__.lower()
        print(json.dumps({'status':'local_failed','errorCode':code,'host':HOST,'port':PORT}));return 1

if __name__=='__main__':sys.exit(main())
