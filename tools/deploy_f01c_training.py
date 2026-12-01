"""Bounded F01-C operator for the existing BIG HvB 28031 only.

No credentials are read or printed. OpenSSH uses the owner's existing agent.
Preflight sends read-only console queries; deploy requires an empty-human room,
a pinned native baseline, a new private backup, and a verified local ELF.
Receipts contain allowlisted metadata, never raw console/config/SSH output.
"""
from __future__ import annotations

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


HOST = "152.228.120.208"
PORT = 28031
BASELINE_SHA = "0442a778bc41ecdb7a5621f89d27e63be7dc6661388fc79a830cd28b48fdd1cf"

# Python 3.10-compatible source, delivered over SSH stdin, not installed remotely.
REMOTE_SOURCE = r'''
import base64, datetime, hashlib, json, os, pwd, re, socket, sqlite3, stat
import subprocess, time, fcntl, shutil, tempfile
from pathlib import Path

PORT = 28031
HOST = '152.228.120.208'
UNIT = 'pracc-psyz@28031.service'
UNIT_PATH = Path('/etc/systemd/system') / UNIT
HOME_PATH = Path('/var/lib/pracc-psyz/28031')
RELEASE_ROOT = Path('/opt/pracc-psyz/releases')
OLD_RELEASE = RELEASE_ROOT / 'FIN-F01B-20261119T122034Z-transport-0442a778bc41-bvb-12a1bc67d1ce-assetview2-initstats3-hvb28031'
NATIVE_REL = Path('native/minqlx_psyz_f01b_transport.so')
BASELINE_SHA = '0442a778bc41ecdb7a5621f89d27e63be7dc6661388fc79a830cd28b48fdd1cf'
FLAG_EXPECTED = {
    'qlx_psyzTestInstance': 1, 'qlx_psyzV2': 1, 'qlx_psyzV2Lab': 0,
    'qlx_psyzControlMode': 3, 'qlx_psyzFinish087': 1, 'qlx_psyzPreAlpha': 0,
    'qlx_psyzV2JumpMask': 31, 'qlx_psyzV2Strafe': 1, 'qlx_psyzV2Spin': 1,
    'qlx_psyzV2JumpProbe': 0, 'qlx_psyzV2MoveProbe': 0,
    'qlx_psyzV2SpinProbe': 0, 'qlx_psyzV2CombatProbe': 0,
    'qlx_psyzMovementReplay': 0, 'qlx_psyzMovementProbe': 0,
    'qlx_psyzForfeitEnabled': 1, 'bot_minplayers': 0,
}

class GuardError(Exception):
    pass

def require(condition, code):
    if not condition:
        raise GuardError(code)

def utc():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def run(argv, timeout=20):
    result = subprocess.run(argv, capture_output=True, timeout=timeout)
    require(result.returncode == 0, 'operator_command_failed')
    return result.stdout.decode('utf-8', 'replace')

def regular(path):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1, 'regular_single_link_required')
    return info

def unit_state():
    text = run(['/usr/bin/systemctl', 'show', UNIT,
        '--property=MainPID,ActiveState,SubState,ControlGroup,UnitFileState,FragmentPath,DropInPaths'])
    return dict(line.split('=', 1) for line in text.splitlines() if '=' in line)

def engines():
    records = []
    for path in Path('/proc').iterdir():
        if not path.name.isdigit():
            continue
        try:
            comm = (path / 'comm').read_text().strip()
        except (FileNotFoundError, ProcessLookupError):
            continue
        if comm != 'qzeroded.x64':
            continue
        try:
            tail = (path / 'stat').read_text().rsplit(')', 1)[1].split()
            raw_argv = (path / 'cmdline').read_bytes()
            argv = raw_argv.decode('utf-8', 'replace').split('\0')
            public = {}
            for i in range(len(argv) - 2):
                if argv[i] == '+set' and argv[i + 1] in ('net_port', 'fs_homepath', 'fs_basepath'):
                    public[argv[i + 1]] = argv[i + 2]
            records.append({
                'pid': int(path.name), 'ppid': int(tail[1]), 'startTicks': int(tail[19]),
                'port': int(public.get('net_port', '-1')), 'exe': os.readlink(path / 'exe'),
                'paths': public, 'argvDigestInternal': hashlib.sha256(raw_argv).hexdigest(),
                'cgroups': [s.split(':', 2)[2] for s in (path / 'cgroup').read_text().splitlines()],
            })
        except (OSError, ValueError, IndexError):
            raise GuardError('engine_snapshot_raced')
    require(len({r['port'] for r in records}) == len(records), 'duplicate_engine_port')
    return sorted(records, key=lambda row: (row['port'], row['pid']))

def public_engines(records):
    return [{k: row[k] for k in ('port', 'pid', 'ppid', 'startTicks', 'exe')} for row in records]

def others(records):
    return [r for r in records if r['port'] != PORT]

def verify_others(expected):
    require(others(engines()) == expected, 'other_engine_identity_changed')

def identity(release, expected_sha, since_ticks=0):
    state = unit_state()
    require(state.get('ActiveState') == 'active' and state.get('SubState') == 'running', 'target_not_running')
    require(state.get('FragmentPath') == str(UNIT_PATH), 'unexpected_unit_fragment')
    wrapper = int(state.get('MainPID', '0'))
    require(wrapper > 1, 'wrapper_pid_missing')
    records = engines()
    target = [r for r in records if r['port'] == PORT]
    require(len(target) == 1, 'exactly_one_target_engine_required')
    row = target[0]
    require(row['ppid'] == wrapper and row['startTicks'] >= since_ticks, 'engine_parent_or_starttime')
    require(row['exe'] == '/opt/praccroom-msk/game/qzeroded.x64', 'unexpected_engine_executable')
    require(state.get('ControlGroup') in row['cgroups'], 'engine_cgroup_mismatch')
    require(row['paths'].get('fs_homepath') == str(HOME_PATH) and
        row['paths'].get('fs_basepath') == str(release / 'game'), 'engine_path_mismatch')
    require(int((HOME_PATH / 'server.pid').read_text().strip()) == row['pid'], 'pid_file_not_corroborated')
    native = release / NATIVE_REL
    regular(native)
    require(sha(native) == expected_sha, 'native_disk_sha_mismatch')
    mapped = []
    for line in (Path('/proc') / str(row['pid']) / 'maps').read_text().splitlines():
        fields = line.split(None, 5)
        if len(fields) == 6 and fields[5] == str(native):
            require(int(fields[4]) == native.stat().st_ino, 'mapped_native_inode_mismatch')
            mapped.append(fields[5])
    require(mapped, 'expected_native_not_mapped')
    return state, row, records

def log_tail(offset, maximum=2 * 1024 * 1024):
    path = HOME_PATH / 'console.log'
    require(path.stat().st_size >= offset, 'console_log_truncated')
    with path.open('rb') as stream:
        stream.seek(offset)
        data = stream.read(maximum + 1)
    require(len(data) <= maximum, 'console_response_overflow')
    return data.decode('utf-8', 'replace').replace('\r', '')

def clean_colors(value):
    return re.sub(r'\^[0-9]', '', value)

def cvar_value(text, name):
    matches = re.findall(r'"?' + re.escape(name) + r'"?\s+is:\s*"([^"\n]*)"', text)
    return clean_colors(matches[-1]).strip() if matches else None

def query(commands, complete, timeout=6):
    require(all(re.fullmatch(r'[A-Za-z0-9_]+', c) for c in commands), 'query_not_allowlisted')
    sockpath = HOME_PATH / 'console.sock'
    info = sockpath.lstat()
    require(stat.S_ISSOCK(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600 and
        info.st_uid == pwd.getpwnam('pracc-msk').pw_uid, 'console_socket_owner_or_mode')
    log = HOME_PATH / 'console.log'
    inode = log.stat().st_ino
    offset = log.stat().st_size
    with socket.socket(socket.AF_UNIX) as channel:
        channel.settimeout(3)
        channel.connect(str(sockpath))
        channel.sendall(('\n'.join(commands) + '\n').encode('ascii'))
        require(b'written to test console' in channel.recv(4096), 'console_write_not_acknowledged')
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        require(log.stat().st_ino == inode, 'console_log_replaced')
        text = log_tail(offset)
        if complete(text):
            return text
        time.sleep(0.1)
    raise GuardError('console_query_timeout')

def parse_roster(text):
    lines = clean_colors(text).splitlines()
    maps = [i for i, line in enumerate(lines) if re.match(r'^\s*map:\s*bloodrun\s*$', line)]
    require(maps, 'status_map_not_confirmed')
    start = maps[-1]
    header = None
    header_at = None
    for i in range(start + 1, len(lines)):
        fields = lines[i].lower().split()
        if fields[:3] == ['num', 'score', 'ping'] and all(k in fields for k in ('name', 'address', 'steamid')):
            header, header_at = fields, i
            break
    require(header is not None and header.index('name') == 3, 'status_header_not_supported')
    after_name = header[4:]
    require('address' in after_name and 'steamid' in after_name, 'status_tail_not_supported')
    rows = []
    for line in lines[header_at + 1:]:
        if not re.match(r'^\s*\d+\s+-?\d+\s+', line):
            continue
        tokens = line.split()
        require(len(tokens) >= len(header), 'unparsed_status_client')
        require(re.fullmatch(r'\d+', tokens[0]) and re.fullmatch(r'-?\d+', tokens[1]), 'status_prefix_invalid')
        require(tokens[2].isdigit() or tokens[2] in ('CNCT', 'ZMBI'), 'status_ping_invalid')
        tail = dict(zip(after_name, tokens[-len(after_name):]))
        require(re.fullmatch(r'\d+', tail['steamid']) is not None, 'status_identity_invalid')
        name = ' '.join(tokens[3:-len(after_name)])
        require(name, 'status_name_missing')
        # Native status owns the address column. Retail bots may have synthetic
        # nonzero Steam IDs; a human name containing "bot" is never sufficient.
        bot = tail['address'].lower() == 'bot' and tokens[2] == '0'
        rows.append({'slot': int(tokens[0]), 'bot': bot, 'ours': bot and name == 'Psyz0r_bot',
            'diagnostic': {'addressIsBot': tail['address'].lower() == 'bot',
                'steamIdIsZero': tail['steamid'] == '0', 'pingIsZero': tokens[2] == '0',
                'pingFieldClass': 'numeric' if tokens[2].isdigit() else tokens[2],
                'nameMatchesExpectedPsyz': name == 'Psyz0r_bot'}})
    require(len({r['slot'] for r in rows}) == len(rows), 'duplicate_status_slot')
    return {'clients': len(rows), 'humans': sum(not r['bot'] for r in rows),
        'bots': sum(r['bot'] for r in rows), 'psyzBots': sum(r['ours'] for r in rows),
        'map': 'bloodrun', 'source': 'current_unix_console_status_from_new_log_offset',
        'diagnosticTailFields': after_name, 'classificationDiagnostics': [r['diagnostic'] for r in rows]}

def roster(timeout=6):
    text = query(['status', 'qlx_psyzV2'], lambda t: cvar_value(t, 'qlx_psyzV2') is not None, timeout=timeout)
    return parse_roster(text)

def flags(timeout=10):
    names = list(FLAG_EXPECTED)
    text = query(names, lambda t: all(cvar_value(t, n) is not None for n in names), timeout=timeout)
    result = {}
    for name, expected in FLAG_EXPECTED.items():
        value = cvar_value(text, name)
        require(value is not None and re.fullmatch(r'\d+', value), 'runtime_flag_missing_or_nonnumeric')
        result[name] = int(value)
        require(result[name] == expected, 'runtime_flag_outside_fixed_profile')
    return result

def configuration_files():
    root = HOME_PATH / 'baseq3'
    pending = ['psyz_test.cfg']
    result = {}
    total = 0
    while pending:
        name = pending.pop()
        require(re.fullmatch(r'[A-Za-z0-9_.-]+\.cfg', name) is not None, 'config_include_outside_fixed_home')
        if name in result:
            continue
        path = root / name
        info = regular(path)
        require(info.st_size <= 1024 * 1024, 'config_size_outside_guard')
        raw = path.read_bytes()
        total += len(raw)
        require(total <= 2 * 1024 * 1024, 'config_graph_too_large')
        result[name] = (raw, info)
        text = raw.decode('utf-8')
        for match in re.finditer(r'(?m)^\s*exec\s+(?:"([^"\n]+)"|([^\s/]+))', text):
            pending.append(match.group(1) or match.group(2))
    require({'psyz_test.cfg', 'fin-f01b-runtime.private.cfg', 'accuracy_runtime.cfg',
        'role-hvb.cfg', 'room-access.private.cfg'} <= set(result), 'fixed_config_chain_missing')
    return result

def dropin_files(state):
    result = {}
    for name in state.get('DropInPaths', '').split():
        path = Path(name)
        require(path.is_absolute() and path.suffix == '.conf' and
            any(str(path).startswith(prefix) for prefix in
                ('/etc/systemd/system/', '/run/systemd/system/', '/usr/lib/systemd/system/', '/lib/systemd/system/')),
            'dropin_outside_systemd_scope')
        info = regular(path)
        raw = path.read_bytes()
        require(str(OLD_RELEASE).encode() not in raw and b'ExecStart' not in raw and
            b'WorkingDirectory' not in raw, 'dropin_overrides_release')
        result[name] = (raw, info)
    return result

def preflight():
    require(os.geteuid() == 0, 'root_required')
    require(socket.gethostname() and HOST in run(['/usr/sbin/ip', '-4', '-o', 'addr', 'show']), 'fixed_host_address_missing')
    require(OLD_RELEASE.resolve() == OLD_RELEASE and OLD_RELEASE.is_dir(), 'baseline_release_not_regular_directory')
    regular(UNIT_PATH)
    unit_raw = UNIT_PATH.read_bytes()
    require(str(OLD_RELEASE).encode() in unit_raw and b'--port 28031' in unit_raw and
        str(HOME_PATH).encode() in unit_raw, 'unit_outside_fixed_release')
    state, target, all_engines = identity(OLD_RELEASE, BASELINE_SHA)
    config = configuration_files()
    dropins = dropin_files(state)
    current_flags = flags()
    live_roster = roster()
    require(engines() == all_engines, 'engine_identity_changed_during_preflight')
    return {'checkedUtc': utc(), 'host': HOST, 'port': PORT, 'unit': UNIT,
        'readOnly': True, 'status': 'preflight_passed', 'nativeSha256': BASELINE_SHA,
        'release': str(OLD_RELEASE), 'nativeMapped': True, 'runtimeFlags': current_flags,
        'roster': live_roster, 'emptyHumanTarget': live_roster['humans'] == 0,
        'engineIdentities': public_engines(all_engines), 'unitState': {
            k: state.get(k) for k in ('MainPID', 'ActiveState', 'SubState', 'UnitFileState')},
        'configFilesCount': len(config), 'privateValuesExported': False}, {
            'unitRaw': unit_raw, 'unitInfo': UNIT_PATH.stat(), 'state': state,
            'config': config, 'dropins': dropins, 'engines': all_engines, 'flags': current_flags,
            'target': target}

def unchanged_files(before):
    require(UNIT_PATH.read_bytes() == before['unitRaw'], 'unit_changed_since_preflight')
    current = configuration_files()
    require(set(current) == set(before['config']), 'config_graph_changed')
    for name, (raw, info) in before['config'].items():
        body, now = current[name]
        require(body == raw and (now.st_ino, now.st_uid, now.st_gid, now.st_mode) ==
            (info.st_ino, info.st_uid, info.st_gid, info.st_mode), 'home_configuration_changed')
    current_dropins = dropin_files(unit_state())
    require(set(current_dropins) == set(before['dropins']), 'unit_dropin_set_changed')
    for name, (raw, info) in before['dropins'].items():
        body, now = current_dropins[name]
        require(body == raw and (now.st_ino, now.st_uid, now.st_gid, now.st_mode) ==
            (info.st_ino, info.st_uid, info.st_gid, info.st_mode), 'unit_dropin_changed')

def private_file(path, body):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        stream.write(body)
        stream.flush()
        os.fsync(stream.fileno())

def atomic_file(path, body, info):
    fd, temporary = tempfile.mkstemp(prefix='.psyz-f01c-', dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(body)
            os.fchmod(stream.fileno(), stat.S_IMODE(info.st_mode))
            os.fchown(stream.fileno(), info.st_uid, info.st_gid)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

def sqlite_backup(backup):
    database = HOME_PATH / 'stats/events.sqlite3'
    info = regular(database)
    target = backup / 'events.sqlite3'
    private_file(target, b'')
    deadline = time.monotonic() + 25
    def progress(status, remaining, total):
        require(time.monotonic() <= deadline, 'sqlite_backup_deadline')
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=5) as source:
        source.execute('PRAGMA query_only=ON')
        require(source.execute('PRAGMA quick_check').fetchone()[0] == 'ok', 'source_database_integrity')
        with sqlite3.connect(target, timeout=5) as destination:
            source.backup(destination, pages=128, progress=progress, sleep=0.02)
            require(destination.execute('PRAGMA quick_check').fetchone()[0] == 'ok', 'backup_database_integrity')
    require(database.stat().st_ino == info.st_ino, 'database_replaced_during_backup')
    os.chmod(target, 0o600)
    return info.st_ino

def capture_backup(before, backup):
    backup.mkdir(mode=0o700)
    private_file(backup / 'unit.service', before['unitRaw'])
    for name, (raw, info) in before['dropins'].items():
        private_file(backup / 'dropins' / name.lstrip('/'), raw)
    for name, (raw, info) in before['config'].items():
        private_file(backup / 'configs' / name, raw)
    original = OLD_RELEASE / NATIVE_REL
    private_file(backup / 'native.so', original.read_bytes())
    require(sha(backup / 'native.so') == BASELINE_SHA, 'native_backup_sha_mismatch')
    database_inode = sqlite_backup(backup)
    private_file(backup / 'metadata.json', json.dumps({
        'createdUtc': utc(), 'host': HOST, 'port': PORT, 'oldRelease': str(OLD_RELEASE),
        'nativeSha256': BASELINE_SHA, 'databaseQuickCheck': True,
        'unitMode': stat.S_IMODE(before['unitInfo'].st_mode),
        'unitUid': before['unitInfo'].st_uid, 'unitGid': before['unitInfo'].st_gid,
        'configurationMetadata': {name: {'mode': stat.S_IMODE(info.st_mode),
            'uid': info.st_uid, 'gid': info.st_gid} for name, (raw, info) in before['config'].items()},
        'dropinMetadata': {name: {'mode': stat.S_IMODE(info.st_mode),
            'uid': info.st_uid, 'gid': info.st_gid} for name, (raw, info) in before['dropins'].items()},
        'privateValuesExported': False, 'databaseRestorationIsNotAutomatic': True,
    }, sort_keys=True).encode())
    return database_inode

def tree_entries(root):
    entries = []
    for directory, dirs, files in os.walk(root, followlinks=False):
        for name in dirs + files:
            entries.append(Path(directory) / name)
    require(len(entries) <= 10000, 'release_tree_outside_bounded_copy')
    return entries

def clone_release(new_release, artifact, expected_sha):
    require(new_release.parent == RELEASE_ROOT and not new_release.exists() and
        not new_release.is_symlink(), 'new_release_destination_exists')
    entries = tree_entries(OLD_RELEASE)
    copy_bytes = sum(p.lstat().st_size for p in entries if stat.S_ISREG(p.lstat().st_mode))
    require(copy_bytes <= 512 * 1024 * 1024 and
        shutil.disk_usage(RELEASE_ROOT).free >= copy_bytes + 64 * 1024 * 1024, 'release_copy_disk_guard')
    shutil.copytree(OLD_RELEASE, new_release, symlinks=True, copy_function=shutil.copy2)
    for old_path in [OLD_RELEASE] + entries:
        relative = old_path.relative_to(OLD_RELEASE)
        new_path = new_release / relative
        info = old_path.lstat()
        os.lchown(new_path, info.st_uid, info.st_gid)
        if stat.S_ISLNK(info.st_mode):
            require(new_path.is_symlink() and os.readlink(new_path) == os.readlink(old_path), 'release_symlink_changed')
        elif stat.S_ISREG(info.st_mode):
            require(sha(new_path) == sha(old_path), 'release_copy_bytes_changed')
        elif not stat.S_ISDIR(info.st_mode):
            raise GuardError('special_file_in_release')
    new_native = new_release / NATIVE_REL
    info = regular(new_native)
    atomic_file(new_native, artifact, info)
    require(sha(new_native) == expected_sha and sha(OLD_RELEASE / NATIVE_REL) == BASELINE_SHA,
        'new_native_or_old_baseline_mismatch')

def readiness(release, expected_sha, offset, since_ticks, protected, expected_flags):
    end = time.monotonic() + 45
    last_code = 'readiness_deadline'
    build_label = 'V2.0.0-red_rj_instruction' if expected_sha == BASELINE_SHA else 'F01C-test-20261201'
    stage = 'F01-B' if expected_sha == BASELINE_SHA else 'F01-C'
    build_marker = 'PSYZ_BUILD version=' + build_label + ' stage=' + stage + ' revision=1'
    while time.monotonic() < end:
        verify_others(protected)
        try:
            state, target, records = identity(release, expected_sha, since_ticks)
            text = log_tail(offset, maximum=8 * 1024 * 1024)
            require('Traceback (most recent call last)' not in text and 'Error: Bot' not in text and
                re.search(r'PSYZ_[^\n]*(?:refused|install=-\d+)', text) is None, 'startup_runtime_error')
            require(re.search(r'PSYZ_CONTROL install=0(?:\s|$)', text) is not None and 'PSYZ_COMMAND_AUDIT' in text and
                re.search(re.escape(build_marker) + r'(?:\s|$)', text) is not None,
                'startup_native_markers_missing')
            current_flags = flags(timeout=min(10, max(0.1, end - time.monotonic())))
            require(current_flags == expected_flags, 'runtime_flags_changed')
            live_roster = roster(timeout=min(6, max(0.1, end - time.monotonic())))
            require(live_roster['bots'] == 1 and live_roster['psyzBots'] == 1, 'one_psyz_bot_not_confirmed')
            verify_others(protected)
            return {'engine': public_engines([target])[0], 'nativeMapped': True,
                'nativeSha256': expected_sha, 'runtimeFlags': current_flags, 'roster': live_roster,
                'installMarker': True, 'commandAuditMarker': True, 'buildMarker': True,
                'buildLabel': build_label, 'stage': stage}
        except GuardError as error:
            last_code = str(error)
            if last_code in ('startup_runtime_error', 'other_engine_identity_changed'):
                raise
        except OSError:
            last_code = 'startup_files_not_ready'
        time.sleep(0.5)
    raise GuardError('readiness_deadline_' + last_code)

def assert_home_unchanged(before, database_inode):
    current = configuration_files()
    require(set(current) == set(before['config']), 'home_config_set_changed_after_start')
    for name, (body, info) in before['config'].items():
        raw, now = current[name]
        require(raw == body and (now.st_ino, now.st_uid, now.st_gid, now.st_mode) ==
            (info.st_ino, info.st_uid, info.st_gid, info.st_mode), 'home_config_replaced_after_start')
    require((HOME_PATH / 'stats/events.sqlite3').stat().st_ino == database_inode, 'database_inode_replaced')
    with sqlite3.connect((HOME_PATH / 'stats/events.sqlite3').as_uri() + '?mode=ro', uri=True, timeout=5) as db:
        db.execute('PRAGMA query_only=ON')
        require(db.execute('PRAGMA quick_check').fetchone()[0] == 'ok', 'live_database_integrity_after_start')

def deploy():
    require('expectedSha' in PAYLOAD and 'artifactBase64' in PAYLOAD, 'artifact_required')
    expected_sha = PAYLOAD['expectedSha']
    require(re.fullmatch(r'[0-9a-f]{64}', expected_sha) is not None and expected_sha != BASELINE_SHA,
        'candidate_sha_invalid_or_unchanged')
    artifact = base64.b64decode(PAYLOAD['artifactBase64'], validate=True)
    require(64 <= len(artifact) <= 16 * 1024 * 1024 and
        artifact[:6] == b'\x7fELF\x02\x01' and hashlib.sha256(artifact).hexdigest() == expected_sha,
        'remote_artifact_validation_failed')
    lock_fd = os.open('/run/lock/pracc-psyz-f01c-28031.lock',
        os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(lock_fd)
        raise GuardError('another_28031_deployment_active')
    backup = None
    before = None
    stopped = False
    switched = False
    protected = None
    database_inode = None
    receipt = {'checkedUtc': utc(), 'host': HOST, 'port': PORT, 'unit': UNIT,
        'readOnly': False, 'status': 'not_started', 'privateValuesExported': False}
    try:
        initial, before = preflight()
        require(initial['emptyHumanTarget'], 'human_present_no_deployment')
        require(initial['roster']['bots'] == 1 and initial['roster']['psyzBots'] == 1,
            'baseline_one_psyz_bot_required')
        protected = others(before['engines'])
        timestamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = Path('/root') / ('pracc-f01c-28031-' + timestamp + '-' + expected_sha[:12])
        receipt['backup'] = str(backup)
        database_inode = capture_backup(before, backup)
        new_release = RELEASE_ROOT / ('F01C-' + timestamp + '-' + expected_sha[:12] + '-hvb28031')
        receipt['newRelease'] = str(new_release)
        clone_release(new_release, artifact, expected_sha)
        new_unit = before['unitRaw'].replace(str(OLD_RELEASE).encode(), str(new_release).encode())
        require(new_unit != before['unitRaw'] and str(OLD_RELEASE).encode() not in new_unit,
            'unit_release_replacement_failed')
        candidate_unit = backup / 'review' / UNIT
        private_file(candidate_unit, new_unit)
        run(['/usr/bin/systemd-analyze', 'verify', str(candidate_unit)], timeout=25)
        unchanged_files(before)
        identity(OLD_RELEASE, BASELINE_SHA)
        final_roster = roster()
        require(final_roster['humans'] == 0 and final_roster['bots'] == 1 and final_roster['psyzBots'] == 1,
            'final_roster_not_empty_human')
        require(engines() == before['engines'], 'engine_snapshot_changed_before_stop')
        # No configuration/password/DB changes precede this second real roster check.
        stopped = True
        run(['/usr/bin/systemctl', 'stop', UNIT], timeout=35)
        require(not [r for r in engines() if r['port'] == PORT], 'target_engine_survived_stop')
        verify_others(protected)
        atomic_file(UNIT_PATH, new_unit, before['unitInfo'])
        switched = True
        run(['/usr/bin/systemctl', 'daemon-reload'])
        offset = (HOME_PATH / 'console.log').stat().st_size
        ticks = int(float(Path('/proc/uptime').read_text().split()[0]) * os.sysconf('SC_CLK_TCK'))
        run(['/usr/bin/systemctl', 'start', UNIT], timeout=25)
        checked = readiness(new_release, expected_sha, offset, ticks, protected, before['flags'])
        assert_home_unchanged(before, database_inode)
        verify_others(protected)
        receipt.update(status='deployed_verified', previousNativeSha256=BASELINE_SHA,
            nativeSha256=expected_sha, buildLabel='F01C-test-20261201', stage='F01-C',
            readiness=checked, otherEnginesUnchanged=True,
            homeConfigurationsUnchanged=True, databaseInodePreserved=True,
            databaseBackupQuickCheck=True, databaseRestored=False,
            engineIdentities=public_engines(engines()), restartedUnits=[UNIT])
    except Exception as error:
        code = str(error) if isinstance(error, GuardError) else 'deploy_' + type(error).__name__.lower()
        receipt.update(status='failed_before_restart' if not stopped else 'deployment_failed', errorCode=code)
        if stopped and before is not None:
            try:
                run(['/usr/bin/systemctl', 'stop', UNIT], timeout=35)
                # Restore unconditionally: an interrupted atomic replace may
                # have committed before its final directory fsync reported an error.
                atomic_file(UNIT_PATH, before['unitRaw'], before['unitInfo'])
                run(['/usr/bin/systemctl', 'daemon-reload'])
                offset = (HOME_PATH / 'console.log').stat().st_size
                ticks = int(float(Path('/proc/uptime').read_text().split()[0]) * os.sysconf('SC_CLK_TCK'))
                run(['/usr/bin/systemctl', 'start', UNIT], timeout=25)
                checked = readiness(OLD_RELEASE, BASELINE_SHA, offset, ticks, protected, before['flags'])
                assert_home_unchanged(before, database_inode)
                receipt.update(status='rolled_back_verified', rollback=checked,
                    databaseRestored=False, homeConfigurationsUnchanged=True,
                    databaseInodePreserved=True, restartedUnits=[UNIT])
            except Exception as rollback_error:
                rollback_code = str(rollback_error) if isinstance(rollback_error, GuardError) else type(rollback_error).__name__.lower()
                receipt.update(status='rollback_failed_or_indeterminate', rollbackErrorCode=rollback_code,
                    databaseRestored=False)
        if protected is not None:
            try:
                receipt['otherEnginesUnchanged'] = others(engines()) == protected
            except Exception:
                receipt['otherEnginesUnchanged'] = False
    finally:
        if backup is not None and backup.exists():
            try:
                private_file(backup / 'sanitized-receipt.json', json.dumps(receipt, sort_keys=True).encode())
            except Exception:
                receipt['receiptPersisted'] = False
        fcntl.flock(lock_fd, fcntl.LOCK_UN)
        os.close(lock_fd)
    receipt['finishedUtc'] = utc()
    return receipt

try:
    if PAYLOAD['mode'] == 'preflight':
        receipt, internal = preflight()
    else:
        receipt = deploy()
except Exception as error:
    code = str(error) if isinstance(error, GuardError) else 'remote_' + type(error).__name__.lower()
    receipt = {'checkedUtc': utc(), 'host': HOST, 'port': PORT, 'unit': UNIT,
        'status': 'failed', 'readOnly': PAYLOAD['mode'] == 'preflight',
        'errorCode': code, 'privateValuesExported': False}
print(json.dumps(receipt, sort_keys=True))
'''


def self_test() -> dict:
    """Exercise native-status classification locally, without SSH or player data."""
    tree = ast.parse(REMOTE_SOURCE)
    names = {"GuardError", "require", "clean_colors", "cvar_value", "parse_roster"}
    selected = [node for node in tree.body
                if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in names]
    namespace = {"re": re}
    exec(compile(ast.Module(body=selected, type_ignores=[]), "<roster-regression>", "exec"), namespace)
    parse = namespace["parse_roster"]
    guard_error = namespace["GuardError"]
    prefix = "map: bloodrun\nnum score ping name lastmsg address qport rate steamid\n---\n"
    cases = [
        ("zero_id_bot", "0 1 0 ^5Psyz0r_bot 0 bot 0 25000 0", (0, 1, 1)),
        ("synthetic_id_bot", "0 1 0 ^5Psyz0r_bot 0 bot 0 25000 900000001", (0, 1, 1)),
        ("human_zero_ping", "0 1 0 Psyz0r_bot 0 192.0.2.1:27960 10 25000 7", (1, 0, 0)),
        ("unknown_address", "0 1 0 Psyz0r_bot 0 unknown 0 25000 0", (1, 0, 0)),
        ("human_bot_name", "0 1 0 bot 0 192.0.2.2:27960 10 25000 0", (1, 0, 0)),
        ("address_bot_nonzero_ping", "0 1 5 Psyz0r_bot 0 bot 0 25000 0", (1, 0, 0)),
        ("mixed_scene", "0 1 0 Psyz0r_bot 0 bot 0 25000 900000001\n1 0 0 human bot 0 192.0.2.3:27960 10 25000 8", (1, 1, 1)),
        ("empty_scene", "", (0, 0, 0)),
    ]
    passed = []
    for label, rows, expected in cases:
        result = parse(prefix + rows + '\n"qlx_psyzV2" is:"1^7"\n')
        assert tuple(result[key] for key in ("humans", "bots", "psyzBots")) == expected, label
        assert all(not any(key in diagnostic for key in ("name", "steamid", "address", "slot"))
                   for diagnostic in result["classificationDiagnostics"]), label
        encoded_result = json.dumps(result)
        assert all(value not in encoded_result for value in ("900000001", "192.0.2.", "Psyz0r_bot")), label
        passed.append(label)
    for label, text in [
        ("malformed_row", prefix + "0 1 0 broken\n"),
        ("duplicate_slot", prefix + "0 1 0 Psyz0r_bot 0 bot 0 25000 0\n0 0 0 human 0 unknown 0 25000 0\n"),
        ("wrong_map", prefix.replace("bloodrun", "other")),
        ("missing_address_column", prefix.replace("address", "unrecognized")),
    ]:
        try:
            parse(text)
        except guard_error:
            passed.append(label)
        else:
            raise AssertionError(label)
    compile(REMOTE_SOURCE, "<remote-deployment>", "exec")
    return {"status": "self_test_passed", "networkUsed": False,
            "testsPassed": len(passed), "cases": passed}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preflight", action="store_true")
    mode.add_argument("--deploy", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    parser.add_argument("--artifact", type=Path)
    parser.add_argument("--expected-sha")
    args = parser.parse_args()
    try:
        if args.self_test:
            print(json.dumps(self_test(), sort_keys=True))
            return 0
        payload = {"mode": "deploy" if args.deploy else "preflight"}
        if args.deploy or args.artifact is not None or args.expected_sha is not None:
            if args.artifact is None or args.expected_sha is None:
                raise ValueError("artifact_and_expected_sha_required")
            expected = args.expected_sha.lower()
            if not re.fullmatch(r"[0-9a-f]{64}", expected):
                raise ValueError("expected_sha_invalid")
            artifact = args.artifact.resolve(strict=True)
            if not artifact.is_file() or artifact.stat().st_size > 16 * 1024 * 1024:
                raise ValueError("artifact_size_or_type_invalid")
            data = artifact.read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError("local_artifact_sha_mismatch")
            if (len(data) < 64 or data[:6] != b"\x7fELF\x02\x01" or
                    struct.unpack_from("<HH", data, 16) != (3, 62)):
                raise ValueError("linux_x86_64_shared_elf_required")
            payload.update(expectedSha=expected, artifactBase64=base64.b64encode(data).decode("ascii"))
        program = "PAYLOAD = " + repr(payload) + "\n" + REMOTE_SOURCE
        ssh = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8",
               "-o", "StrictHostKeyChecking=yes", "root@" + HOST, "python3 -"]
        process = subprocess.run(ssh, input=program, text=True, encoding="utf-8",
                                 capture_output=True, timeout=420 if args.deploy else 60)
        if process.returncode:
            result = {"status": "ssh_failed_or_indeterminate", "host": HOST, "port": PORT,
                      "sshReturnCode": process.returncode, "privateValuesExported": False}
        else:
            result = json.loads(process.stdout)
            if not isinstance(result, dict) or result.get("host") != HOST or result.get("port") != PORT:
                raise ValueError("remote_receipt_schema_invalid")
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get("status") in ("preflight_passed", "deployed_verified") else 1
    except Exception as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r"[a-z0-9_]+", str(error)) else type(error).__name__.lower()
        print(json.dumps({"status": "local_failed_or_indeterminate", "host": HOST, "port": PORT,
                          "errorCode": code, "privateValuesExported": False}, sort_keys=True))
        return 1


if __name__ == "__main__":
    sys.exit(main())
