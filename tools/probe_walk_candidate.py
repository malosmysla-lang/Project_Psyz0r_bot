"""Paired real-engine walking evidence on a private loopback instance only.

No live service/config/DB writes. --self-test uses fixtures and starts nothing.
The operator never prints raw engine output or base64; private captures go to a
new directory under this checkout's out/. A coverage gap is never a passed fix.
"""
import argparse
import ast
import base64
import collections
import datetime
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
HOST = '152.228.120.208'
BASELINE_SHA = 'b6679c0aa7c615901830bc1370e4b00123ef6d82e2f4294169c22f504349ee7a'


def metrics(samples, fixture_elapsed):
    """Use measured positions, never command magnitude or claimed velocity."""
    points = [s for s in samples if s.get('alive') and s.get('fixture_done') and
              s['elapsed_s'] >= fixture_elapsed and len(s.get('position', [])) == 3]
    if not points:
        return {'valid_samples': 0, 'coverage': 'no_post_fixture_position_samples'}
    origin = [170.0, -136.0, 48.125]
    death = next((s['elapsed_s'] for s in samples if s.get('fixture_done') and
                  s['elapsed_s'] >= fixture_elapsed and not s.get('alive')), None)
    escape = next((p['elapsed_s'] - fixture_elapsed for p in points
                   if (death is None or p['elapsed_s'] < death) and math.dist(p['position'], origin) > 32), None)
    anchor = points[0]
    stationary = []
    path = 0.0
    discontinuities = 0
    for prior, point in zip(points, points[1:]):
        distance = math.dist(prior['position'], point['position'])
        if 0 < point['elapsed_s'] - prior['elapsed_s'] <= .2 and distance <= 128:
            path += distance
        else:
            discontinuities += 1
        if math.dist(anchor['position'], point['position']) > 32 or point['elapsed_s'] - prior['elapsed_s'] > .2:
            span = prior['elapsed_s'] - anchor['elapsed_s']
            if span >= 1.8:
                stationary.append({'start_s': anchor['elapsed_s'], 'duration_s': round(span, 3),
                                   'near_fixture': math.dist(anchor['position'], origin) <= 64})
            anchor = point
    span = points[-1]['elapsed_s'] - anchor['elapsed_s']
    if span >= 1.8:
        stationary.append({'start_s': anchor['elapsed_s'], 'duration_s': round(span, 3),
                           'near_fixture': math.dist(anchor['position'], origin) <= 64})
    blocked = [s for s in stationary if s['near_fixture'] and s['start_s'] <= fixture_elapsed + 6]
    return {'valid_samples': len(points), 'observation_seconds': round(points[-1]['elapsed_s'] - fixture_elapsed, 3),
            'physical_path_units_excluding_large_discontinuities': round(path, 3),
            'net_displacement_units': round(math.dist(points[0]['position'], points[-1]['position']), 3),
            'fixture_escape_seconds': round(escape, 3) if escape is not None else None,
            'fixture_escape_within_6s': escape is not None and escape <= 6,
            'first_death_after_fixture_s': round(death - fixture_elapsed, 3) if death is not None else None,
            'longest_stationary_window_seconds': max((s['duration_s'] for s in stationary), default=0),
            'longest_fixture_stationary_window_seconds': max((s['duration_s'] for s in blocked), default=0),
            'stationary_windows_over_1_8s': stationary, 'large_discontinuities_or_sampling_gaps': discontinuities}


PLUGIN = r'''import json, os, re, time
from pathlib import Path
import minqlx

class walkprobe(minqlx.Plugin):
    def __init__(self):
        super().__init__()
        self.started = time.monotonic()
        self.last = -1.0
        self.seeded = False
        self.map_seen = False
        self.match_started = False
        self.home = Path(self.get_cvar('fs_homepath'))
        self.safe = (self.get_cvar('net_ip') == '127.0.0.1' and self.get_cvar('net_port') == '28031'
                     and self.get_cvar('net_strict') == '1' and '/psyz-walk-probe-' in str(self.home))
        if not self.safe:
            raise RuntimeError('walk probe refuses non-private engine')
        self.file = self.home / 'samples.private.jsonl'
        fd = os.open(self.file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        self.stream = os.fdopen(fd, 'w', buffering=1)
        self.add_hook('frame', self.frame)
        self.add_hook('game_start', self.game_started)
        self.add_hook('unload', self.unload)
        physics = {key: self.get_cvar(key) for key in ('g_gravity', 'g_speed', 'timescale', 'sv_fps',
                   'pmove_AirControl', 'pmove_RampJump', 'pmove_CrouchSlide')}
        (self.home / 'physics.json').write_text(json.dumps(physics), encoding='utf-8')
        minqlx.console_print('PRIVATE_WALK_PROBE_READY')

    def game_started(self, *args):
        self.match_started = True
        minqlx.console_print('PRIVATE_WALK_MATCH_STARTED')

    def unload(self, *args):
        if not self.stream.closed:
            self.stream.close()

    def frame(self):
        now = time.monotonic() - self.started
        if now - self.last < .05:
            return
        self.last = now
        if not self.map_seen and self.game and self.game.map == 'bloodrun':
            self.map_seen = True
            minqlx.console_print('PRIVATE_WALK_MAP_READY')
        people = list(self.players())
        if not people:
            return
        if len(people) != 1:
            minqlx.console_print('PRIVATE_WALK_PROBE_ABORT unexpected_roster')
            return
        player = people[0]
        name = re.sub(r'\^[0-9]', '', player.name).lower()
        if name not in ('psyz0r', 'psyz0r_bot'):
            minqlx.console_print('PRIVATE_WALK_PROBE_ABORT unexpected_identity')
            return
        if not self.seeded and now >= 15 and self.get_cvar('qlx_walkProbeRosterVerified') == '1':
            before = player.state
            if before is None or not before.is_alive or before.health <= 0:
                return
            self.seeded = True  # Never repeat a partially failed fixture.
            try:
                player.health = 180
                player.armor = 189
                player.weapons(reset=True, g=True, mg=True, sg=True, rl=True, lg=True, rg=True, pg=True)
                player.ammo(reset=True, mg=100, sg=10, rl=20, lg=100, rg=10, pg=100)
                player.weapon(7)
                player.velocity(reset=True)
                player.position(x=170.0, y=-136.0, z=48.125)
                (self.home / 'fixture.json').write_text(json.dumps({'elapsed_s': now, 'writes': 1,
                    'position': [170.0, -136.0, 48.125], 'health': 180, 'armor': 189,
                    'forced_goal': False, 'continuous_forcing': False}), encoding='utf-8')
                minqlx.console_print('PRIVATE_WALK_FIXTURE_ONCE elapsed_s=%.3f' % now)
            except Exception:
                minqlx.console_print('PRIVATE_WALK_PROBE_ABORT fixture_api_failed')
                return
        state = player.state
        if state is None:
            return
        row = {'elapsed_s': round(now, 6), 'position': list(state.position), 'velocity': list(state.velocity),
               'health': state.health, 'armor': state.armor, 'weapon': state.weapon,
               'alive': bool(state.is_alive and state.health > 0), 'fixture_done': self.seeded,
               'game_state': self.game.state if self.game else None, 'game_start_event_seen': self.match_started,
               'angles': None, 'ground_entity': None, 'source': 'minqlx_PlayerState_API',
               'angle_source': 'native_WALK_or_NAV_trace_only; not in this PlayerState API'}
        self.stream.write(json.dumps(row, separators=(',', ':')) + '\n')
'''


REMOTE = r'''import base64, datetime, hashlib, json, os, pty, re, resource, select, signal, socket, stat, subprocess, sys, time, tty
from pathlib import Path
B=json.load(sys.stdin)
BASELINE='b6679c0aa7c615901830bc1370e4b00123ef6d82e2f4294169c22f504349ee7a'
def require(value, code):
    if not value: raise RuntimeError(code)
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def engines():
    rows=[]
    for proc in Path('/proc').iterdir():
        if not proc.name.isdigit(): continue
        try:
            if (proc/'comm').read_text().strip()!='qzeroded.x64': continue
            data=(proc/'cmdline').read_bytes(); tail=(proc/'stat').read_text().rsplit(')',1)[1].split()
            rows.append({'pid':int(proc.name),'start_ticks':int(tail[19]),'exe':os.readlink(proc/'exe'),
                         'argv_sha256':hashlib.sha256(data).hexdigest()})
        except FileNotFoundError: raise RuntimeError('engine_snapshot_raced')
    return sorted(rows,key=lambda x:x['pid'])
require(os.geteuid()==0,'root_required')
live=Path('/var/lib/pracc-psyz/28031');pid=int((live/'server.pid').read_text());proc=Path('/proc')/str(pid)
before=engines(); require(any(r['pid']==pid for r in before),'live_pid_missing')
argv0=(proc/'cmdline').read_bytes().split(b'\0')
def arg(key):
    require(argv0.count(key.encode())==1,'live_argument_not_unique')
    return argv0[argv0.index(key.encode())+1].decode()
base=Path(arg('fs_basepath')); require(arg('fs_homepath')==str(live) and arg('net_port')=='28031','live_target_identity')
executable=Path(os.readlink(proc/'exe')); require(executable.name=='qzeroded.x64','unexpected_engine')
mapped={line.split(None,5)[5] for line in (proc/'maps').read_text().splitlines()
        if len(line.split(None,5))==6 and line.split(None,5)[5].endswith('/minqlx_psyz_f01b_transport.so')}
require(len(mapped)==1 and sha(Path(next(iter(mapped))))==BASELINE,'live_baseline_sha_changed')
environment={k.decode():v.decode() for s in (proc/'environ').read_bytes().split(b'\0') if s and b'=' in s for k,v in [s.split(b'=',1)]}
status=(proc/'status').read_text();uid=int(re.search(r'^Uid:\s+(\d+)',status,re.M)[1]);gid=int(re.search(r'^Gid:\s+(\d+)',status,re.M)[1])
require(uid!=0,'engine_account_must_not_be_root')
profile=live/'baseq3/zzz_psyz_profile.pk3'; require(profile.is_file() and not profile.is_symlink(),'live_profile_missing_or_symlink')
profile_sha=sha(profile); require(profile.stat().st_size<=5*1024*1024,'profile_outside_copy_budget')
duration=B['duration'];require(isinstance(duration,int) and 90<=duration<=150,'duration_outside_bounds')
root=Path('/var/tmp')/('psyz-walk-probe-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
root.mkdir(mode=0o700);os.chown(root,uid,gid)
result={'host':'152.228.120.208','port':28031,'readOnlyLive':True,'publicRoomsRestarted':[],
        'privateLoopback':True,'durationEach':duration,'liveEngineCount':len(before),'profileSha256':profile_sha,
        'fixture':'one initial state at >=15s, no forced goal, then unmodified engine physics','runs':{}}
private={};children=[]
def verify_live(): require(engines()==before and int((live/'server.pid').read_text())==pid,'live_engine_identities_changed')
def limits():
    os.nice(19);resource.setrlimit(resource.RLIMIT_CPU,(60,60));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_AS,(1536*1024*1024,1536*1024*1024))
    os.setgroups([]);os.setgid(gid);os.setuid(uid)
def stop_owned(child,home):
    if child.poll() is None:
        # An unreaped Popen child cannot have its PID reused. Its newly owned
        # session/PGID and immutable original argv identify our group even if
        # it is exiting and /proc/PID/exe disappears between reads.
        require(os.getpgid(child.pid)==child.pid and child.args[0]==str(executable), 'probe_child_identity_before_teardown')
        require(str(home) in child.args and '127.0.0.1' in child.args,'probe_home_before_teardown')
        os.killpg(child.pid,signal.SIGTERM)
        try: child.wait(timeout=4)
        except subprocess.TimeoutExpired:
            os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=5)
    return child.returncode
try:
 for name in ('baseline','candidate'):
    verify_live()
    home=root/name;home.mkdir(mode=0o700);os.chown(home,uid,gid)
    gamehome=home/'baseq3';gamehome.mkdir(mode=0o700);os.chown(gamehome,uid,gid)
    target=gamehome/profile.name;target.write_bytes(profile.read_bytes());target.chmod(0o600);os.chown(target,uid,gid)
    require(sha(target)==profile_sha,'profile_copy_mismatch')
    native=home/'minqlx_psyz_f01b_transport.so';data=base64.b64decode(B['native'][name]['bytes'],validate=True)
    require(hashlib.sha256(data).hexdigest()==B['native'][name]['sha256'],'payload_native_sha_mismatch')
    require(data[:6]==b'\x7fELF\x02\x01' and struct_unpack(data)==(3,62),'payload_native_elf_invalid')
    native.write_bytes(data);native.chmod(0o600);os.chown(native,uid,gid)
    plugins=home/'plugins';plugins.mkdir(mode=0o700);os.chown(plugins,uid,gid)
    for filename,content in [('__init__.py',b''),('walkprobe.py',base64.b64decode(B['plugin'],validate=True))]:
        path=plugins/filename;path.write_bytes(content);path.chmod(0o600);os.chown(path,uid,gid)
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as guard: guard.bind(('127.0.0.1',28031))
    with socket.socket(socket.AF_INET,socket.SOCK_STREAM) as reserve:
        reserve.bind(('127.0.0.1',0));stats_port=reserve.getsockname()[1]
    env=os.environ.copy()
    for key in ('LD_LIBRARY_PATH','PYTHONHOME','PYTHONPATH'):
        if key in environment: env[key]=environment[key]
    env.update(HOME=str(home),XDG_CONFIG_HOME=str(home/'config'),XDG_CACHE_HOME=str(home/'cache'),LD_PRELOAD=str(native),
               PSYZ_CONTROL_LAB='1',PSYZ_STOCK_GOAL_OBSERVER='1')
    values={'fs_basepath':str(base),'fs_homepath':str(home),'net_ip':'127.0.0.1','net_strict':'1','net_port':'28031',
            'sv_master':'0','sv_hostname':'private-walk-probe','com_hunkMegs':'192','g_gravity':'800','g_speed':'320','timescale':'1',
            'zmq_stats_enable':'1','zmq_stats_ip':'127.0.0.1','zmq_stats_port':str(stats_port),
            'qlx_database':'none','qlx_plugins':'walkprobe','qlx_pluginsPath':str(plugins),
            'qlx_psyzTestInstance':'1','qlx_psyzControlMode':'3','qlx_psyzV2':'1','qlx_psyzPreAlpha':'0',
            'qlx_psyzFinish087':'1','qlx_psyzV2Lab':'0','qlx_psyzV2JumpMask':'31','qlx_psyzV2Strafe':'1','qlx_psyzV2Spin':'1',
            'qlx_psyzV2WalkTrace':'1','qlx_psyzSpawnTraining':'0','qlx_psyzForfeitEnabled':'0','bot_enable':'1','bot_minplayers':'0',
            'qlx_psyzV2JumpProbe':'0','qlx_psyzV2MoveProbe':'0','qlx_psyzV2SpinProbe':'0','qlx_psyzV2CombatProbe':'0',
            'qlx_psyzMovementReplay':'0','qlx_psyzMovementProbe':'0','qlx_walkProbeRosterVerified':'0'}
    command=[str(executable)]
    for key,value in values.items(): command+=['+set',key,value]
    command+=['+map','bloodrun','duel']
    master,slave=pty.openpty();tty.setraw(slave)
    child=subprocess.Popen(command,cwd=base,env=env,stdin=slave,stdout=slave,stderr=subprocess.STDOUT,
                           start_new_session=True,preexec_fn=limits)
    children.append((child,home));os.close(slave);started=time.monotonic();parts=[];byte_count=0;added=False;roster_confirmed=False
    probe_start=None;status_sent=False
    try:
        while time.monotonic()-started<duration+45:
            if child.poll() is not None: break
            ready,unused,unused2=select.select([master],[],[],.1)
            if ready:
                try: chunk=os.read(master,65536)
                except OSError: break
                if not chunk: break
                byte_count+=len(chunk)
                require(byte_count<=16*1024*1024,'private_probe_trace_budget_exceeded')
                parts.append(chunk)
            text=b''.join(parts).decode('utf-8','replace')
            if 'PRIVATE_WALK_PROBE_ABORT' in text or 'Traceback (most recent call last)' in text: raise RuntimeError('private_probe_runtime_error')
            if 'PRIVATE_WALK_PROBE_READY' in text and 'PRIVATE_WALK_MAP_READY' in text and not added:
                os.write(master,b'addbot Psyz0r 5 free 0 Psyz0r_bot\n');added=True;probe_start=time.monotonic()
            if added and not status_sent and time.monotonic()-probe_start>=2:
                os.write(master,b'status\n');status_sent=True
            if status_sent and not roster_confirmed:
                # The engine's fixed address column confirms the sole client is
                # a bot; a synthetic nonzero Steam ID is accepted.
                rows=[line for line in text.splitlines() if re.match(r'^\s*\d+\s+-?\d+\s+0\s+.*Psyz0r_bot\s+',re.sub(r'\^[0-9]','',line))]
                valid=[line for line in rows if re.search(r'\sbot\s+\d+\s+\d+\s+\d+\s*$',line,re.I)]
                if valid:
                    os.write(master,b'set qlx_walkProbeRosterVerified 1\n');roster_confirmed=True
            if probe_start is not None and time.monotonic()-probe_start>=duration: break
            if probe_start is None and time.monotonic()-started>=40: raise RuntimeError('private_engine_startup_timeout')
        natural_exit=child.poll()
        measurement_seconds=time.monotonic()-probe_start if probe_start is not None else 0
    finally:
        try:exit_code=stop_owned(child,home)
        finally:
            os.close(master)
            raw=b''.join(parts);(home/'stdout.private.log').write_bytes(raw);(home/'stdout.private.log').chmod(0o600)
            private[name+'.stdout.private.log']=base64.b64encode(raw).decode()
            if (home/'samples.private.jsonl').is_file():
                private[name+'.samples.private.jsonl']=base64.b64encode((home/'samples.private.jsonl').read_bytes()).decode()
    verify_live()
    raw=b''.join(parts);(home/'stdout.private.log').write_bytes(raw);(home/'stdout.private.log').chmod(0o600)
    text=raw.decode('utf-8','replace')
    samples=(home/'samples.private.jsonl').read_bytes() if (home/'samples.private.jsonl').is_file() else b''
    fixture=json.loads((home/'fixture.json').read_text()) if (home/'fixture.json').is_file() else None
    physics=json.loads((home/'physics.json').read_text()) if (home/'physics.json').is_file() else None
    fixture_line=text.find('PRIVATE_WALK_FIXTURE_ONCE')
    after_fixture=text[fixture_line:] if fixture_line>=0 else ''
    item128_after_fixture=bool(re.search(r'PSYZ_V2_TARGET[^\n]*\bentity=128\s+class=item_armor_shard(?:\s|$)',after_fixture))
    result['runs'][name]={'native_sha256':sha(native),'exit_code':exit_code,'natural_exit_code':natural_exit,
        'wall_seconds':round(time.monotonic()-started,3),'bot_native_roster_confirmed':roster_confirmed,
        'measurement_seconds':round(measurement_seconds,3),'actual_game_start_event':'PRIVATE_WALK_MATCH_STARTED' in text,
        'native_control_installed':'PSYZ_CONTROL install=0' in text,'python_frame_plugin_ready':'PRIVATE_WALK_PROBE_READY' in text,
        'fixture':fixture,'physics_observed':physics,'native_walk_trace_rows':len(re.findall(r'PSYZ_V2_WALK\s',text)),
        'shard128_target_transition_after_fixture':item128_after_fixture,
        'private_readonly_live':True,'angles_api_available':False}
    private[name+'.stdout.private.log']=base64.b64encode(raw).decode()
    private[name+'.samples.private.jsonl']=base64.b64encode(samples).decode()
 verify_live();result['all_live_engine_identities_unchanged']=True
except Exception as error:
 result['status']='private_probe_failed';result['error_code']=str(error) if re.fullmatch(r'[a-z0-9_]+',str(error)) else type(error).__name__.lower()
 for child,home in children:
    try:stop_owned(child,home)
    except Exception:result['teardown_indeterminate']=True
 try:verify_live();result['all_live_engine_identities_unchanged']=True
 except Exception:result['all_live_engine_identities_unchanged']=False
result.setdefault('status','private_pair_completed')
result['remote_private_root']=str(root)
proof=root/'PROOF.private.json';proof.write_text(json.dumps(result,indent=2));proof.chmod(0o600)
print(json.dumps({'safe':result,'private_files_base64':private}))
'''
# Added separately to keep the remote template readable and Python 3.10-safe.
REMOTE = REMOTE.replace('B=json.load(sys.stdin)',
    "import struct\ndef struct_unpack(data): return struct.unpack_from('<HH',data,16)\nB=json.load(sys.stdin)", 1)


def classify_pair(report, samples):
    for name in ('baseline', 'candidate'):
        row = report.get('runs', {}).get(name, {})
        fixture = row.get('fixture')
        row['physical_metrics'] = metrics(samples.get(name, []), fixture['elapsed_s']) if fixture else {'coverage': 'fixture_not_applied'}
        frames = samples.get(name, [])
        row['sample_time_span_seconds'] = round(frames[-1]['elapsed_s'] - frames[0]['elapsed_s'], 3) if frames else 0
        row['observed_game_states'] = dict(collections.Counter(s.get('game_state', 'unknown') for s in samples.get(name, [])))
        row['actual_match_tested'] = bool(row.get('actual_game_start_event') and row['observed_game_states'].get('in_progress'))
    baseline = report.get('runs', {}).get('baseline', {})
    candidate = report.get('runs', {}).get('candidate', {})
    bm, cm = baseline.get('physical_metrics', {}), candidate.get('physical_metrics', {})
    covered = bm.get('longest_fixture_stationary_window_seconds', 0) >= 8 and baseline.get('shard128_target_transition_after_fixture', False)
    report['baseline_expected_stall_reproduced'] = covered
    report['candidate_physical_escape_within_6s'] = cm.get('fixture_escape_within_6s', False)
    report['paired_physics_equal'] = baseline.get('physics_observed') is not None and baseline.get('physics_observed') == candidate.get('physics_observed')
    ready = all(row.get('bot_native_roster_confirmed') and row.get('native_control_installed') and
                row.get('python_frame_plugin_ready') and (row.get('fixture') or {}).get('writes') == 1 and
                row.get('physical_metrics', {}).get('valid_samples', 0) >= 200 and
                row.get('measurement_seconds', 0) >= report.get('durationEach', 110) - 1 and
                row.get('sample_time_span_seconds', 0) >= report.get('durationEach', 110) - 3 and
                row.get('natural_exit_code') is None
                for row in (baseline, candidate))
    ready = ready and candidate.get('native_walk_trace_rows', 0) > 0
    if report.get('status') == 'private_probe_failed' or not ready:
        report['comparison'] = 'incomplete_real_engine_evidence'
    elif not covered:
        report['comparison'] = 'coverage_gap_baseline_stall_not_reproduced'
    elif not cm.get('fixture_escape_within_6s'):
        report['comparison'] = 'candidate_failed_physical_escape_budget'
    elif cm.get('longest_stationary_window_seconds', 0) >= 8:
        report['comparison'] = 'candidate_has_long_stationary_regression'
    elif not report.get('paired_physics_equal') or not report.get('all_live_engine_identities_unchanged'):
        report['comparison'] = 'profile_or_live_identity_guard_failed'
    else:
        report['comparison'] = 'paired_blocked_case_physical_escape_observed'
    report['scope_limit'] = 'No forced item goal or unverified ABI; a coverage gap is not a passed walking fix. No full combat/route acceptance.'
    report['actual_match_coverage'] = ('both_progressed_in_real_match' if all(r.get('actual_match_tested') for r in (baseline, candidate))
                                       else 'not_established_navigation_probe_only; no second bot or allready was issued')
    return report


def self_test():
    rows = [{'elapsed_s': 15 + i * .05, 'position': [170, -136, 48.125], 'alive': True,
             'fixture_done': True, 'velocity': [320, 0, 0]} for i in range(2201)]
    m = metrics(rows, 15)
    assert m['longest_fixture_stationary_window_seconds'] >= 10 and not m['fixture_escape_within_6s']
    moving = [{**r, 'position': [170 + i * 4, -136, 48.125]} for i, r in enumerate(rows)]
    assert metrics(moving, 15)['fixture_escape_within_6s']
    report = {'status': 'private_pair_completed', 'all_live_engine_identities_unchanged': True, 'durationEach': 110,
              'runs': {name: {'fixture': {'elapsed_s': 15, 'writes': 1}, 'physics_observed': {'g_speed': '320'},
                              'bot_native_roster_confirmed': True, 'native_control_installed': True,
                              'python_frame_plugin_ready': True,
                              'measurement_seconds': 110, 'natural_exit_code': None, 'native_walk_trace_rows': 500,
                              'shard128_target_transition_after_fixture': True} for name in ('baseline', 'candidate')}}
    assert classify_pair(report, {'baseline': moving, 'candidate': moving})['comparison'] == 'coverage_gap_baseline_stall_not_reproduced'
    assert classify_pair(report, {'baseline': rows, 'candidate': moving})['comparison'] == 'paired_blocked_case_physical_escape_observed'
    assert classify_pair(report, {'baseline': rows, 'candidate': rows})['comparison'] == 'candidate_failed_physical_escape_budget'
    assert classify_pair(report, {'baseline': rows, 'candidate': moving[:201]})['comparison'] == 'incomplete_real_engine_evidence'
    respawn = [dict(r) for r in rows]
    respawn[10]['alive'] = False
    for r in respawn[11:]:r['position'] = [500, 500, 48.125]
    assert not metrics(respawn, 15)['fixture_escape_within_6s']
    ast.parse(PLUGIN, feature_version=(3, 10));ast.parse(REMOTE, feature_version=(3, 10))
    return {'status': 'self_test_passed', 'network_used': False, 'processes_started': False,
            'cases': ['velocity_is_not_progress', 'actual_position_escape', 'coverage_gap_is_not_pass',
                      'paired_failure_and_success', 'short_telemetry_is_not_full_probe',
                      'death_respawn_is_not_escape', 'remote_and_plugin_python310_syntax']}


def elf(path, expected):
    data = path.read_bytes()
    if (not 64 <= len(data) <= 16 * 1024 * 1024 or data[:6] != b'\x7fELF\x02\x01' or
            struct.unpack_from('<HH', data, 16) != (3, 62) or hashlib.sha256(data).hexdigest() != expected):
        raise ValueError('artifact_elf_or_hash_invalid')
    return {'bytes': base64.b64encode(data).decode('ascii'), 'sha256': expected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path)
    parser.add_argument('--expected-sha')
    parser.add_argument('--baseline', type=Path, default=ROOT / 'out/movement-fix-20261210/build-r2/minqlx_psyz_movement_candidate.so')
    parser.add_argument('--duration', type=int, default=110)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args()
    try:
        if args.self_test:
            print(json.dumps(self_test(), sort_keys=True));return 0
        if args.artifact is None or args.expected_sha is None or args.output is None:
            raise ValueError('artifact_expected_sha_and_new_output_required')
        expected = args.expected_sha.lower()
        if not re.fullmatch(r'[0-9a-f]{64}', expected) or expected == BASELINE_SHA or not 90 <= args.duration <= 150:
            raise ValueError('candidate_hash_or_duration_invalid')
        output = args.output.resolve()
        if not output.is_relative_to((ROOT / 'out').resolve()) or output.exists():
            raise ValueError('new_output_below_checkout_out_required')
        payload = {'duration': args.duration, 'native': {'baseline': elf(args.baseline.resolve(strict=True), BASELINE_SHA),
                    'candidate': elf(args.artifact.resolve(strict=True), expected)},
                   'plugin': base64.b64encode(PLUGIN.encode()).decode('ascii')}
        output.mkdir(parents=True)
        encoded = base64.b64encode(REMOTE.encode()).decode('ascii')
        remote_command = "python3 -c 'exec(__import__(\"base64\").b64decode(\"" + encoded + "\"))'"
        command = ['ssh', '-F', str(Path.home() / '.ssh/pracc_new_vps.conf'), '-T', '-o', 'BatchMode=yes',
                   '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectTimeout=8', '-o', 'IPQoS=none', 'root@' + HOST, remote_command]
        run = subprocess.run(command, input=json.dumps(payload), text=True, encoding='utf-8', capture_output=True,
                             timeout=2 * (args.duration + 50) + 60)
        if run.returncode:
            (output / 'transport-failure.private.log').write_text(run.stdout + run.stderr, encoding='utf-8')
            raise RuntimeError('private_probe_transport_failed_or_indeterminate')
        transport = json.loads(run.stdout);report = transport['safe'];samples = {}
        allowed = {name + suffix for name in ('baseline', 'candidate') for suffix in
                   ('.stdout.private.log', '.samples.private.jsonl')}
        for name, encoded in transport.get('private_files_base64', {}).items():
            if name not in allowed: raise ValueError('unexpected_private_capture_name')
            data = base64.b64decode(encoded, validate=True);(output / name).write_bytes(data)
            if name.endswith('.samples.private.jsonl'):
                samples[name.split('.')[0]] = [json.loads(line) for line in data.decode().splitlines() if line]
        report = classify_pair(report, samples)
        (output / 'PROBE_PROOF_SANITIZED.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(report, sort_keys=True))
        return 0 if report.get('comparison') == 'paired_blocked_case_physical_escape_observed' else 1
    except Exception as error:
        code = str(error) if re.fullmatch(r'[a-z0-9_]+', str(error)) else type(error).__name__.lower()
        print(json.dumps({'status': 'private_probe_failed_or_indeterminate', 'error_code': code,
                          'live_services_changed_by_operator': False}, sort_keys=True));return 1


if __name__ == '__main__':
    sys.exit(main())
