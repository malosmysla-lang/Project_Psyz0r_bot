"""Deploy only the movement ELF to the current HvB 28031 spawn-training release.

No credentials or raw console/configuration contents are exported. The old unit,
runner, voice game base and training behaviour remain unchanged. No deployment
is performed by importing this module or by --self-test.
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

HOST = '152.228.120.208'
PORT = 28031
BASELINE_SHA = '7707f4684ae5fa9b34e3cb7a4e4cabc90f2267ac2d12be5943a0da07932b7d6e'
HELPERS_SHA = '969d9a08ce6f3f3190c0c415647e4615cec1f7ef28d88f834505fdb972fc45e4'
ROOT = Path(__file__).resolve().parents[1]


def common_source():
    path = Path(__file__).with_name('deploy_f01c_training.py')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != HELPERS_SHA:
        raise ValueError('reviewed_helper_source_changed')
    outer = ast.parse(raw)
    value = next(node.value.value for node in outer.body if isinstance(node, ast.Assign)
                 and any(isinstance(t, ast.Name) and t.id == 'REMOTE_SOURCE' for t in node.targets))
    tree = ast.parse(value)
    names = {'GuardError', 'require', 'utc', 'sha', 'run', 'regular', 'unit_state', 'engines',
             'public_engines', 'others', 'verify_others', 'log_tail', 'clean_colors', 'cvar_value',
             'query', 'parse_roster', 'configuration_files', 'private_file', 'atomic_file',
             'sqlite_backup', 'tree_entries'}
    nodes = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom)) or
             isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in names]
    text = '\n\n'.join(ast.get_source_segment(value, node) for node in nodes)
    if text.count("name == 'Psyz0r_bot'") != 2:
        raise ValueError('reviewed_roster_alias_anchor_changed')
    return text.replace("name == 'Psyz0r_bot'", "name in ('Psyz0r', 'Psyz0r_bot')")


REMOTE = r'''
import ast, struct
PORT = 28031
HOST = '152.228.120.208'
UNIT = 'pracc-psyz@28031.service'
UNIT_PATH = Path('/etc/systemd/system') / UNIT
DROPIN = Path('/etc/systemd/system/pracc-psyz@28031.service.d/zz-owner-voice-base.conf')
HOME_PATH = Path('/var/lib/pracc-psyz/28031')
ROLE = HOME_PATH / 'baseq3/role-hvb.cfg'
RELEASE_ROOT = Path('/opt/pracc-psyz/releases')
OLD_RELEASE = RELEASE_ROOT / 'spawn-training-20261210T061918Z'
GAME_BASE = Path('/opt/pracc-psyz/audio-overlays/visor-base-20261210T033023Z/28031/game')
NATIVE_REL = Path('native/minqlx_psyz_f01b_transport.so')
BASELINE_SHA = '7707f4684ae5fa9b34e3cb7a4e4cabc90f2267ac2d12be5943a0da07932b7d6e'
UNIT_SHA = '989ce2b863b10893ac3c53e752062663cea599fb538435e270bcf4dac2324bf7'
DROPIN_SHA = 'b111bd4a9b18caea241bb95aa90ef567808eefb9bab1e142f85fea1466157af1'
PLUGIN_SHAS = {
    'pracc_psyz_training.py': 'fbfe9b213bee1f5878cd595fe9449af7f6e53d243c7f461cd654695a74685835',
    'pracc_psyz_identity.py': '3bbaed8e001ffe8eecf7248675ea54a6524086f32c7a04da99b4d265a72de216',
}
FLAG_EXPECTED = {
    'qlx_psyzTestInstance': 1, 'qlx_psyzV2': 1, 'qlx_psyzV2Lab': 0,
    'qlx_psyzControlMode': 3, 'qlx_psyzFinish087': 1, 'qlx_psyzPreAlpha': 0,
    'qlx_psyzV2JumpMask': 31, 'qlx_psyzV2Strafe': 1, 'qlx_psyzV2Spin': 1,
    'qlx_psyzV2JumpProbe': 0, 'qlx_psyzV2MoveProbe': 0,
    'qlx_psyzV2SpinProbe': 0, 'qlx_psyzV2CombatProbe': 0,
    'qlx_psyzMovementReplay': 0, 'qlx_psyzMovementProbe': 0,
    'qlx_psyzSpawnTraining': 0, 'bot_minplayers': 0,
}

def flags(timeout=10):
    names = list(FLAG_EXPECTED) + ['qlx_psyzForfeitEnabled']
    text = query(names, lambda t: all(cvar_value(t, n) is not None for n in names), timeout=timeout)
    values = {}
    for name in names:
        value = cvar_value(text, name)
        require(value is not None and re.fullmatch(r'\d+', value), 'runtime_flag_missing_or_nonnumeric')
        values[name] = int(value)
        require(values[name] == FLAG_EXPECTED[name] if name in FLAG_EXPECTED else values[name] in (0, 1),
                'runtime_flag_outside_fixed_profile')
    return values

def roster(timeout=6):
    text = query(['status', 'qlx_psyzV2'], lambda t: cvar_value(t, 'qlx_psyzV2') is not None, timeout=timeout)
    return parse_roster(text)

def require_empty_room():
    result = roster()
    require(result['humans'] == 0 and result['bots'] == 1 and result['psyzBots'] == 1,
            'human_present_or_unexpected_bot_no_restart')
    return result

def plugin_path(release, timeout=6):
    text = query(['qlx_pluginsPath'], lambda t: cvar_value(t, 'qlx_pluginsPath') is not None, timeout=timeout)
    require(cvar_value(text, 'qlx_pluginsPath') == str(release / 'plugins'), 'runtime_plugins_path_mismatch')

def marker_json(text, marker):
    for line in reversed(text.splitlines()):
        if marker in line:
            prefix = line.split(marker, 1)[0]
            if re.search(r'(?:^|[\s\[])INFO(?:[:\]\s])', prefix) is None:
                continue
            try:
                value, unused = json.JSONDecoder().raw_decode(line.split(marker, 1)[1].lstrip())
            except (ValueError, TypeError):
                continue
            if isinstance(value, dict):
                return value
    raise GuardError('plugin_status_json_missing')

def plugin_command_socket():
    path = HOME_PATH / 'console.sock'
    info = path.lstat()
    require(stat.S_ISSOCK(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600 and
            info.st_uid == pwd.getpwnam('pracc-msk').pw_uid, 'console_socket_owner_or_mode')
    return str(path)

def plugin_status_query(timeout=6):
    # These are minqlx commands, not native engine identifiers. Keep this tiny
    # allowlist separate; generic query() continues to reject spaces and '!'.
    commands = ('qlx !psyz_training_status', 'qlx !pracc_psyz_identity_status')
    require(0 < timeout <= 6, 'plugin_status_timeout_invalid')
    deadline = time.monotonic() + timeout
    def remaining():
        value = deadline - time.monotonic()
        require(value > 0, 'plugin_status_query_timeout')
        return min(3, value)
    logs = []
    for path in (HOME_PATH / 'console.log', HOME_PATH / 'minqlx.log'):
        info = regular(path)
        logs.append((path, info.st_ino, info.st_size))
    with socket.socket(socket.AF_UNIX) as channel:
        channel.settimeout(remaining()); channel.connect(plugin_command_socket())
        channel.settimeout(remaining()); channel.sendall(('\n'.join(commands) + '\n').encode('ascii'))
        channel.settimeout(remaining())
        require(b'written to test console' in channel.recv(4096), 'plugin_status_write_not_acknowledged')
    while time.monotonic() < deadline:
        chunks = []
        for path, inode, offset in logs:
            info = regular(path)
            require(info.st_ino == inode and info.st_size >= offset, 'plugin_status_log_rotated_or_truncated')
            with path.open('rb') as stream:
                stream.seek(offset); data = stream.read(2 * 1024 * 1024 + 1)
            require(len(data) <= 2 * 1024 * 1024, 'plugin_status_log_overflow')
            chunks.append(data.decode('utf-8', 'replace').replace('\r', ''))
        text = '\n'.join(chunks)
        try:
            marker_json(text, 'PSYZ_TRAINING_STATUS ')
            marker_json(text, 'PSYZ_IDENTITY ')
        except GuardError:
            time.sleep(min(.1, max(0, deadline - time.monotonic())))
            continue
        return text
    raise GuardError('plugin_status_query_timeout')

def plugin_status(expected_sha, timeout=6):
    text = plugin_status_query(timeout)
    training = marker_json(text, 'PSYZ_TRAINING_STATUS ')
    identity_data = marker_json(text, 'PSYZ_IDENTITY ')
    require(training.get('native_sha256') == expected_sha and training.get('native_ready') is True
            and training.get('mode') is False, 'training_native_not_ready_or_mode_enabled')
    require(identity_data.get('native_sha256') == expected_sha and identity_data.get('version') == 'v2.0.8'
            and identity_data.get('native_build') == 'F01-C+SpawnTraining-pilot', 'display_identity_changed')
    return {'nativeReady': True, 'trainingMode': False, 'displayVersion': 'v2.0.8',
            'nativeBuild': 'F01-C+SpawnTraining-pilot'}

def identity(release, expected_sha, since_ticks=0):
    state = unit_state()
    require(state.get('ActiveState') == 'active' and state.get('SubState') == 'running', 'target_not_running')
    require(state.get('FragmentPath') == str(UNIT_PATH) and state.get('DropInPaths', '').split() == [str(DROPIN)],
            'unexpected_unit_or_override_set')
    wrapper = int(state.get('MainPID', '0'))
    records = engines()
    target = [r for r in records if r['port'] == PORT]
    require(wrapper > 1 and len(target) == 1, 'target_wrapper_or_engine_missing')
    row = target[0]
    require(row['ppid'] == wrapper and row['startTicks'] >= since_ticks and
            state.get('ControlGroup') in row['cgroups'], 'target_parent_cgroup_or_starttime')
    require(row['exe'] == '/opt/praccroom-msk/game/qzeroded.x64' and
            row['paths'].get('fs_homepath') == str(HOME_PATH) and
            row['paths'].get('fs_basepath') == str(GAME_BASE), 'voice_game_base_or_engine_changed')
    require(int((HOME_PATH / 'server.pid').read_text().strip()) == row['pid'], 'pid_file_not_corroborated')
    native = release / NATIVE_REL
    regular(native)
    require(native.resolve() == native and sha(native) == expected_sha, 'native_disk_identity_mismatch')
    mapped = False
    for line in (Path('/proc') / str(row['pid']) / 'maps').read_text().splitlines():
        fields = line.split(None, 5)
        if len(fields) == 6 and fields[5] == str(native):
            require(int(fields[4]) == native.stat().st_ino, 'mapped_native_inode_mismatch')
            mapped = True
    require(mapped, 'expected_native_not_mapped')
    return state, row, records

def role_binding(raw, old, new):
    pattern = re.compile(rb'(?m)^([ \t]*set(?:a|s)?[ \t]+qlx_pluginsPath[ \t]+")' +
                         re.escape(str(old / 'plugins').encode()) + rb'("[ \t]*(?://[^\r\n]*)?\r?$)')
    body, count = pattern.subn(lambda m: m.group(1) + str(new / 'plugins').encode() + m.group(2), raw)
    require(count == 1, 'role_plugins_binding_not_unique')
    return body

def preload_binding(raw, old, new):
    needle = b'--preload ' + str(old / NATIVE_REL).encode()
    require(raw.count(needle) == 1, 'preload_binding_not_unique')
    return raw.replace(needle, b'--preload ' + str(new / NATIVE_REL).encode(), 1)

def patch_plugins(sources, expected_sha):
    result = {}
    for name, old_sha in PLUGIN_SHAS.items():
        raw = sources[name]
        require(hashlib.sha256(raw).hexdigest() == old_sha, 'baseline_public_plugin_hash_mismatch')
        text = raw.decode('utf-8')
        if name == 'pracc_psyz_training.py':
            needle = "EXPECTED_NATIVE_SHA = '" + BASELINE_SHA + "'"
            require(text.count(needle) == 1, 'training_pin_anchor_not_unique')
            text = text.replace(needle, "EXPECTED_NATIVE_SHA = '" + expected_sha + "'", 1)
        else:
            needle = "    '" + BASELINE_SHA + "': 'F01-C+SpawnTraining-pilot',"
            require(text.count(needle) == 1 and expected_sha not in text, 'identity_pin_anchor_not_unique')
            text = text.replace(needle, "    '" + expected_sha + "': 'F01-C+SpawnTraining-pilot',\n" + needle, 1)
        ast.parse(text, feature_version=(3, 10))
        result[name] = text.encode('utf-8')
    return result

def preflight():
    require(os.geteuid() == 0 and HOST in run(['/usr/sbin/ip', '-4', '-o', 'addr', 'show']), 'fixed_root_host_required')
    require(OLD_RELEASE.resolve() == OLD_RELEASE and (OLD_RELEASE / 'plugins').resolve() == OLD_RELEASE / 'plugins',
            'baseline_release_or_plugins_symlink')
    for path in (UNIT_PATH, DROPIN, ROLE):
        regular(path)
    require(sha(UNIT_PATH) == UNIT_SHA and sha(DROPIN) == DROPIN_SHA, 'baseline_authority_hash_changed')
    unit_raw, dropin_raw = UNIT_PATH.read_bytes(), DROPIN.read_bytes()
    require(b'--base ' + str(GAME_BASE).encode() in dropin_raw and b'--port 28031' in dropin_raw,
            'voice_base_or_target_port_not_fixed')
    require(preload_binding(dropin_raw, OLD_RELEASE, OLD_RELEASE) == dropin_raw, 'baseline_preload_invalid')
    config = configuration_files()
    role_raw = config['role-hvb.cfg'][0]
    require(role_binding(role_raw, OLD_RELEASE, OLD_RELEASE) == role_raw, 'baseline_role_binding_invalid')
    sources = {}
    for name, expected in PLUGIN_SHAS.items():
        path = OLD_RELEASE / 'plugins' / name
        regular(path)
        require(sha(path) == expected, 'baseline_plugin_changed')
        sources[name] = path.read_bytes()
    state, target, records = identity(OLD_RELEASE, BASELINE_SHA)
    require(len(others(records)) == 23 and others(records) == PAYLOAD['otherEngines'], 'other_23_engines_changed_since_snapshot')
    require(target['pid'] == PAYLOAD['targetPid'], 'target_engine_changed_since_snapshot')
    current_flags = flags()
    plugin_path(OLD_RELEASE)
    training = plugin_status(BASELINE_SHA)
    current_roster = roster()
    require(engines() == records, 'engine_identity_changed_during_preflight')
    before = {'unitRaw': unit_raw, 'unitInfo': UNIT_PATH.stat(), 'dropinRaw': dropin_raw,
              'dropinInfo': DROPIN.stat(), 'roleRaw': role_raw, 'roleInfo': ROLE.stat(),
              'config': config, 'sources': sources, 'state': state, 'engines': records, 'flags': current_flags}
    return {'status': 'preflight_passed', 'host': HOST, 'port': PORT, 'readOnly': True,
            'nativeSha256': BASELINE_SHA, 'roster': current_roster,
            'emptyHumanTarget': current_roster['humans'] == 0, 'plugins': training,
            'engineIdentities': public_engines(records), 'privateValuesExported': False}, before

def authority_unchanged(before, role_raw, dropin_raw):
    regular(UNIT_PATH); regular(DROPIN)
    require(UNIT_PATH.read_bytes() == before['unitRaw'], 'base_unit_changed')
    require(DROPIN.read_bytes() == dropin_raw, 'voice_override_changed')
    require(unit_state().get('DropInPaths', '').split() == [str(DROPIN)], 'override_set_changed')
    config = configuration_files()
    require(set(config) == set(before['config']), 'home_config_graph_changed')
    for name, (old_raw, old_info) in before['config'].items():
        raw, info = config[name]
        require(raw == (role_raw if name == 'role-hvb.cfg' else old_raw), 'home_configuration_changed')
        require((info.st_uid, info.st_gid, info.st_mode) == (old_info.st_uid, old_info.st_gid, old_info.st_mode),
                'home_configuration_metadata_changed')
        if name != 'role-hvb.cfg':
            require(info.st_ino == old_info.st_ino, 'private_configuration_replaced')
    require(sha(OLD_RELEASE / NATIVE_REL) == BASELINE_SHA, 'baseline_native_changed')
    for name, expected in PLUGIN_SHAS.items():
        require(sha(OLD_RELEASE / 'plugins' / name) == expected, 'baseline_plugins_changed')

def capture_backup(before, backup):
    backup.mkdir(mode=0o700)
    private_file(backup / 'base-unit.service', before['unitRaw'])
    private_file(backup / 'voice-override.conf', before['dropinRaw'])
    private_file(backup / 'role-hvb.cfg', before['roleRaw'])
    private_file(backup / 'native.so', (OLD_RELEASE / NATIVE_REL).read_bytes())
    require(sha(backup / 'native.so') == BASELINE_SHA, 'backup_native_hash_mismatch')
    for name, raw in before['sources'].items():
        private_file(backup / 'plugins' / name, raw)
    for name, (raw, info) in before['config'].items():
        private_file(backup / 'configs' / name, raw)
    return sqlite_backup(backup)

def clone_release(new_release, artifact, expected_sha, plugins):
    require(new_release.parent == RELEASE_ROOT and not new_release.exists() and not new_release.is_symlink(),
            'candidate_release_already_exists')
    entries = tree_entries(OLD_RELEASE)
    for path in entries:
        require(stat.S_ISREG(path.lstat().st_mode) or stat.S_ISDIR(path.lstat().st_mode) or
                stat.S_ISLNK(path.lstat().st_mode), 'special_file_in_release')
    size = sum(p.lstat().st_size for p in entries if stat.S_ISREG(p.lstat().st_mode))
    require(size <= 512 * 1024 * 1024 and shutil.disk_usage(RELEASE_ROOT).free >= size + 64 * 1024 * 1024,
            'bounded_release_copy_disk_guard')
    shutil.copytree(OLD_RELEASE, new_release, symlinks=True, copy_function=shutil.copy2)
    for old in [OLD_RELEASE] + entries:
        new = new_release / old.relative_to(OLD_RELEASE)
        info = old.lstat(); os.lchown(new, info.st_uid, info.st_gid)
        if stat.S_ISLNK(info.st_mode):
            require(new.is_symlink() and os.readlink(new) == os.readlink(old), 'copied_symlink_changed')
        elif stat.S_ISREG(info.st_mode):
            require(sha(new) == sha(old), 'copied_release_file_changed')
    replacements = {NATIVE_REL: artifact}
    replacements.update({Path('plugins') / name: raw for name, raw in plugins.items()})
    for relative, raw in replacements.items():
        path = new_release / relative
        require(path.resolve() == path, 'replacement_path_contains_symlink')
        atomic_file(path, raw, regular(path))
        require(sha(path) == hashlib.sha256(raw).hexdigest(), 'candidate_replacement_hash_mismatch')
    require(sha(new_release / NATIVE_REL) == expected_sha and sha(OLD_RELEASE / NATIVE_REL) == BASELINE_SHA,
            'candidate_or_baseline_native_mismatch')

def announce(number):
    require(isinstance(number, int) and 1 <= number <= 10, 'countdown_number_invalid')
    path = HOME_PATH / 'console.sock'; info = path.lstat()
    require(stat.S_ISSOCK(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600 and
            info.st_uid == pwd.getpwnam('pracc-msk').pw_uid, 'console_socket_owner_or_mode')
    message = 'say "^3Psyz0r movement update in %d...^7"\n' % number
    with socket.socket(socket.AF_UNIX) as channel:
        channel.settimeout(3); channel.connect(str(path)); channel.sendall(message.encode('ascii'))
        require(b'written to test console' in channel.recv(4096), 'countdown_not_acknowledged')

def countdown(before):
    for number in range(10, 0, -1):
        require_empty_room()
        identity(OLD_RELEASE, BASELINE_SHA)
        verify_others(others(before['engines']))
        announce(number)
        time.sleep(1)
    require_empty_room()

def database_intact(inode):
    database = HOME_PATH / 'stats/events.sqlite3'
    require(database.stat().st_ino == inode, 'database_inode_replaced')
    with sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=5) as db:
        db.execute('PRAGMA query_only=ON')
        require(db.execute('PRAGMA quick_check').fetchone()[0] == 'ok', 'database_integrity_after_restart')

def readiness(release, expected_sha, offset, ticks, before):
    deadline = time.monotonic() + 45
    last = 'not_ready'
    def remaining(maximum):
        value = deadline - time.monotonic()
        require(value > 0, 'readiness_deadline')
        return min(maximum, value)
    while time.monotonic() < deadline:
        verify_others(others(before['engines']))
        try:
            state, target, records = identity(release, expected_sha, ticks)
            text = log_tail(offset, maximum=8 * 1024 * 1024)
            require('Traceback (most recent call last)' not in text and 'Error: Bot' not in text and
                    re.search(r'PSYZ_[^\n]*(?:refused|install=-\d+)', text) is None, 'startup_runtime_error')
            require(re.search(r'PSYZ_CONTROL install=0(?:\s|$)', text) is not None and
                    'PSYZ_COMMAND_AUDIT' in text and 'PSYZ_BUILD version=' in text, 'startup_markers_not_ready')
            require(flags(timeout=remaining(10)) == before['flags'], 'runtime_flags_changed')
            plugin_path(release, timeout=remaining(6))
            status = plugin_status(expected_sha, timeout=remaining(6))
            current = roster(timeout=remaining(6))
            require(current['bots'] == 1 and current['psyzBots'] == 1, 'one_alias_bot_not_confirmed')
            verify_others(others(before['engines']))
            return {'engine': public_engines([target])[0], 'nativeSha256': expected_sha,
                    'nativeMapped': True, 'roster': current, 'plugins': status, 'runtimeFlagsUnchanged': True}
        except GuardError as error:
            last = str(error)
            if last in ('startup_runtime_error', 'other_engine_identity_changed'):
                raise
        except OSError:
            last = 'startup_files_not_ready'
        time.sleep(.5)
    raise GuardError('readiness_deadline_' + last)

def restore_authority(before):
    # Unconditional after an attempted stop: os.replace may have succeeded even
    # if its directory fsync raised before any "switched" flag could be set.
    errors = []
    for path, body, info in ((ROLE, before['roleRaw'], before['roleInfo']),
                             (DROPIN, before['dropinRaw'], before['dropinInfo'])):
        try:
            atomic_file(path, body, info)
        except Exception:
            errors.append('restore_failed')
    try:
        run(['/usr/bin/systemctl', 'daemon-reload'])
    except Exception:
        errors.append('reload_failed')
    require(not errors, 'authority_rollback_not_verified')

def deploy():
    expected_sha = PAYLOAD.get('expectedSha', '')
    require(re.fullmatch(r'[0-9a-f]{64}', expected_sha) is not None and expected_sha != BASELINE_SHA,
            'candidate_hash_missing_invalid_or_unchanged')
    artifact = base64.b64decode(PAYLOAD.get('artifactBase64', ''), validate=True)
    require(64 <= len(artifact) <= 16 * 1024 * 1024 and artifact[:6] == b'\x7fELF\x02\x01' and
            struct.unpack_from('<HH', artifact, 16) == (3, 62) and
            hashlib.sha256(artifact).hexdigest() == expected_sha, 'candidate_elf_or_hash_invalid')
    fd = os.open('/run/lock/pracc-psyz-movement-28031.lock', os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        os.close(fd); raise GuardError('another_movement_deployment_active')
    before = backup = None
    stopped = False
    result = {'status': 'not_started', 'host': HOST, 'port': PORT, 'readOnly': False, 'privateValuesExported': False}
    try:
        checked, before = preflight()
        require_empty_room()
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
        backup = Path('/root') / ('pracc-movement-28031-' + stamp + '-' + expected_sha[:12])
        result['backup'] = str(backup)
        database_inode = capture_backup(before, backup)
        new = RELEASE_ROOT / ('movement-' + stamp + '-' + expected_sha[:12] + '-hvb28031')
        result['newRelease'] = str(new)
        plugins = patch_plugins(before['sources'], expected_sha)
        clone_release(new, artifact, expected_sha, plugins)
        new_role = role_binding(before['roleRaw'], OLD_RELEASE, new)
        new_dropin = preload_binding(before['dropinRaw'], OLD_RELEASE, new)
        private_file(backup / 'review/role-hvb.cfg', new_role)
        private_file(backup / 'review/zz-owner-voice-base.conf', new_dropin)
        # Verify the effective candidate unit including its sole existing override
        # as a flattened service, without installing either authority file.
        verify_unit = backup / 'verify' / UNIT
        private_file(verify_unit, before['unitRaw'] + b'\n' + new_dropin)
        run(['/usr/bin/systemd-analyze', 'verify', str(verify_unit)], timeout=25)
        authority_unchanged(before, before['roleRaw'], before['dropinRaw'])
        countdown(before)
        authority_unchanged(before, before['roleRaw'], before['dropinRaw'])
        identity(OLD_RELEASE, BASELINE_SHA)
        require(flags() == before['flags'], 'flags_changed_before_stop')
        require_empty_room()
        require(engines() == before['engines'], 'engine_snapshot_changed_before_stop')
        stopped = True
        run(['/usr/bin/systemctl', 'stop', UNIT], timeout=35)
        require(not [r for r in engines() if r['port'] == PORT], 'target_survived_stop')
        verify_others(others(before['engines']))
        atomic_file(ROLE, new_role, before['roleInfo'])
        atomic_file(DROPIN, new_dropin, before['dropinInfo'])
        run(['/usr/bin/systemctl', 'daemon-reload'])
        offset = (HOME_PATH / 'console.log').stat().st_size
        ticks = int(float(Path('/proc/uptime').read_text().split()[0]) * os.sysconf('SC_CLK_TCK'))
        run(['/usr/bin/systemctl', 'start', UNIT], timeout=25)
        ready = readiness(new, expected_sha, offset, ticks, before)
        authority_unchanged(before, new_role, new_dropin)
        database_intact(database_inode)
        verify_others(others(before['engines']))
        result.update(status='deployed_verified', nativeSha256=expected_sha, previousNativeSha256=BASELINE_SHA,
                      readiness=ready, other23EnginesUnchanged=True, baseUnitAndVoiceBaseUnchanged=True,
                      databaseInodePreserved=True, databaseRestored=False, restartedUnits=[UNIT],
                      changedAuthorityFiles=[str(ROLE), str(DROPIN)], changedReleaseFiles=[str(NATIVE_REL)] +
                      ['plugins/' + name for name in PLUGIN_SHAS])
    except Exception as error:
        code = str(error) if isinstance(error, GuardError) else 'deploy_' + type(error).__name__.lower()
        result.update(status='failed_before_restart' if not stopped else 'deployment_failed', errorCode=code)
        if stopped and before is not None:
            try:
                run(['/usr/bin/systemctl', 'stop', UNIT], timeout=35)
                restore_authority(before)
                offset = (HOME_PATH / 'console.log').stat().st_size
                ticks = int(float(Path('/proc/uptime').read_text().split()[0]) * os.sysconf('SC_CLK_TCK'))
                run(['/usr/bin/systemctl', 'start', UNIT], timeout=25)
                ready = readiness(OLD_RELEASE, BASELINE_SHA, offset, ticks, before)
                authority_unchanged(before, before['roleRaw'], before['dropinRaw'])
                database_intact(database_inode)
                result.update(status='rolled_back_verified', rollback=ready, databaseRestored=False,
                              other23EnginesUnchanged=True, restartedUnits=[UNIT])
            except Exception as failure:
                result.update(status='rollback_failed_or_indeterminate', rollbackErrorCode=str(failure)
                              if isinstance(failure, GuardError) else type(failure).__name__.lower(), databaseRestored=False)
        if before is not None:
            try:
                result['other23EnginesUnchanged'] = others(engines()) == others(before['engines'])
            except Exception:
                result['other23EnginesUnchanged'] = False
    finally:
        if backup is not None and backup.exists():
            try:
                private_file(backup / 'sanitized-receipt.json', json.dumps(result, sort_keys=True).encode())
            except Exception:
                result['receiptPersisted'] = False
        fcntl.flock(fd, fcntl.LOCK_UN); os.close(fd)
    result['finishedUtc'] = utc()
    return result
'''


def snapshot_payload(path):
    value = json.loads(path.read_text(encoding='utf-8-sig'))
    if (value.get('host') != HOST or value.get('port') != PORT or len(value.get('native', [])) != 1 or
            value['native'][0].get('sha256') != BASELINE_SHA):
        raise ValueError('baseline_snapshot_identity_invalid')
    others = [row for row in value['engines'] if row['port'] != PORT]
    if len(others) != 23:
        raise ValueError('snapshot_other_engine_count_invalid')
    return {'otherEngines': others, 'targetPid': value['pid']}


def remote_program(payload):
    finish = '''
try:
    if PAYLOAD['mode'] == 'preflight':
        result, internal = preflight()
    else:
        result = deploy()
except Exception as error:
    result = {'status':'failed','host':HOST,'port':PORT,'readOnly':PAYLOAD['mode']=='preflight',
              'errorCode':str(error) if isinstance(error,GuardError) else type(error).__name__.lower(),
              'privateValuesExported':False}
print(json.dumps(result, sort_keys=True))
'''
    return 'PAYLOAD = ' + repr(payload) + '\n' + common_source() + '\n' + REMOTE + finish


def self_test():
    import tempfile
    import time
    import types
    # Unix-only imports belong to the remote operator, not Windows fixtures.
    namespace = {'Path': Path, 'ast': ast, 'hashlib': hashlib, 'json': json,
                 're': re, 'struct': struct, 'base64': base64}
    for source in (common_source(), REMOTE):
        tree = ast.parse(source)
        tree.body = [node for node in tree.body if not isinstance(node, (ast.Import, ast.ImportFrom))]
        exec(compile(tree, '<local-operator-fixture>', 'exec'), namespace)
    passed = []
    parse = namespace['parse_roster']
    prefix = 'map: bloodrun\nnum score ping name lastmsg address qport rate steamid\n---\n'
    for name in ('Psyz0r', 'Psyz0r_bot'):
        assert parse(prefix + '0 0 0 ' + name + ' 0 bot 0 25000 900000001\n')['psyzBots'] == 1
    assert parse(prefix + '0 0 0 Psyz0r 0 192.0.2.1:1234 0 25000 7\n')['humans'] == 1
    passed.append('synthetic_bot_and_alias_human_guards')
    old, new = namespace['OLD_RELEASE'], Path('/opt/pracc-psyz/releases/movement-test')
    role = ('set qlx_pluginsPath "' + str(old / 'plugins') + '"\nset private_setting "sentinel"\n').encode()
    patched = namespace['role_binding'](role, old, new)
    assert patched.replace(str(new).encode(), str(old).encode()) == role
    dropin = ('[Service]\nExecStart=\nExecStart=python runner --base VOICE --port 28031 --preload ' +
              str(old / namespace['NATIVE_REL']) + '\n').encode()
    patched_dropin = namespace['preload_binding'](dropin, old, new)
    assert patched_dropin.replace(str(new).encode(), str(old).encode()) == dropin
    assert b'--base VOICE' in patched_dropin
    passed.append('only_role_and_preload_bindings_change')
    for function, raw in ((namespace['role_binding'], role + role), (namespace['preload_binding'], dropin + dropin)):
        try:
            function(raw, old, new)
        except namespace['GuardError']:
            pass
        else:
            raise AssertionError('duplicate_authority_binding_accepted')
    passed.append('ambiguous_bindings_refused')
    snapshot = json.loads((ROOT / 'out/movement-fix-20261210/RUNTIME_BEFORE.private.json').read_text(encoding='utf-8-sig'))
    sources = {name: base64.b64decode(raw) for name, raw in snapshot['public_sources_base64'].items()}
    patched_plugins = namespace['patch_plugins'](sources, 'f' * 64)
    training = patched_plugins['pracc_psyz_training.py'].decode()
    identity_source = patched_plugins['pracc_psyz_identity.py'].decode()
    assert "EXPECTED_NATIVE_SHA = '" + 'f' * 64 + "'" in training
    assert "'" + 'f' * 64 + "': 'F01-C+SpawnTraining-pilot'" in identity_source
    assert "'F01-C+SpawnTraining-pilot': 'v2.0.8'" in identity_source
    changed = dict(sources)
    changed['pracc_psyz_training.py'] += b'\n# changed\n'
    try:
        namespace['patch_plugins'](changed, 'f' * 64)
    except namespace['GuardError']:
        pass
    else:
        raise AssertionError('unreviewed_public_plugin_accepted')
    passed.append('public_plugins_hash_pinned_only_native_identity_added')
    # Only newly appended INFO markers count, including when logger.info goes
    # exclusively to minqlx.log. No real socket, SSH or credentials are used.
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory)
        console = home / 'console.log'
        minqlx_log = home / 'minqlx.log'
        stale = '[INFO] PSYZ_TRAINING_STATUS {"mode": true}\n[INFO] PSYZ_IDENTITY {}\n'
        console.write_text(stale, encoding='utf-8')
        minqlx_log.write_text(stale, encoding='utf-8')
        wire = []
        class FakeSocket:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def settimeout(self, value): assert 0 < value <= 3
            def connect(self, path): assert path == 'fixture-console.sock'
            def sendall(self, data):
                wire.append(data)
                training = {'native_sha256': 'f' * 64, 'native_ready': True, 'mode': False}
                identity_data = {'native_sha256': 'f' * 64, 'version': 'v2.0.8',
                                 'native_build': 'F01-C+SpawnTraining-pilot'}
                with minqlx_log.open('a', encoding='utf-8') as stream:
                    stream.write('(12:00:00) [pracc_psyz_training.status] INFO: PSYZ_TRAINING_STATUS ' + json.dumps(training) + '\n')
                    stream.write('(12:00:00) [pracc_psyz_identity.status] INFO: PSYZ_IDENTITY ' + json.dumps(identity_data) + '\n')
            def recv(self, count): return b'written to test console; execution not verified\n'
        namespace.update(HOME_PATH=home, time=time,
                         socket=types.SimpleNamespace(AF_UNIX=1, socket=lambda *args: FakeSocket()),
                         regular=lambda path: path.stat(), plugin_command_socket=lambda: 'fixture-console.sock')
        assert namespace['plugin_status']('f' * 64)['nativeReady'] is True
        assert wire == [b'qlx !psyz_training_status\nqlx !pracc_psyz_identity_status\n']
    passed.append('fixed_qlx_status_commands_fresh_minqlx_info_markers')
    for line in ('PSYZ_TRAINING_STATUS {}', '[DEBUG] PSYZ_TRAINING_STATUS {}',
                 'qlx !psyz_training_status'):
        try:
            namespace['marker_json'](line, 'PSYZ_TRAINING_STATUS ')
        except namespace['GuardError']:
            pass
        else:
            raise AssertionError('non_info_marker_accepted')
    try:
        namespace['query'](['qlx !psyz_training_status'], lambda text: True)
    except namespace['GuardError'] as error:
        assert str(error) == 'query_not_allowlisted'
    else:
        raise AssertionError('generic_query_allowlist_widened')
    passed.append('non_info_markers_rejected_generic_query_remains_restricted')
    calls = []
    namespace['atomic_file'] = lambda path, body, info: calls.append(('atomic', path, body))
    namespace['run'] = lambda argv, **kwargs: calls.append(('run', argv))
    before = {'roleRaw': b'old-role', 'roleInfo': None, 'dropinRaw': b'old-dropin', 'dropinInfo': None}
    namespace['restore_authority'](before)
    assert calls == [('atomic', namespace['ROLE'], b'old-role'), ('atomic', namespace['DROPIN'], b'old-dropin'),
                     ('run', ['/usr/bin/systemctl', 'daemon-reload'])]
    passed.append('rollback_restores_both_authorities_unconditionally')
    def failing_atomic(path, body, info):
        calls.append(('atomic', path, body))
        if path == namespace['ROLE']:
            raise OSError('simulated post-replace fsync failure')
    calls.clear()
    namespace['atomic_file'] = failing_atomic
    try:
        namespace['restore_authority'](before)
    except namespace['GuardError']:
        pass
    else:
        raise AssertionError('failed_rollback_was_reported_verified')
    assert len(calls) == 3 and calls[1][1] == namespace['DROPIN'] and calls[2][0] == 'run'
    passed.append('partial_atomic_failure_still_restores_other_binding_and_reload')
    namespace['require_empty_room'] = lambda: (_ for _ in ()).throw(namespace['GuardError']('human_present'))
    namespace['announce'] = lambda number: calls.append(('announce', number))
    calls.clear()
    try:
        namespace['countdown']({'engines': []})
    except namespace['GuardError']:
        pass
    else:
        raise AssertionError('countdown_ignored_human')
    assert not calls
    passed.append('countdown_human_aborts_before_message_or_restart')
    seen = []
    def mid_countdown_human():
        seen.append(True)
        if len(seen) == 2:
            raise namespace['GuardError']('human_joined')
    namespace['require_empty_room'] = mid_countdown_human
    namespace['identity'] = lambda *args: None
    namespace['verify_others'] = lambda *args: None
    namespace['time'] = type('Clock', (), {'sleep': staticmethod(lambda seconds: None)})
    try:
        namespace['countdown']({'engines': []})
    except namespace['GuardError']:
        pass
    else:
        raise AssertionError('human_mid_countdown_was_ignored')
    assert calls == [('announce', 10)]
    passed.append('human_joining_during_countdown_aborts_without_restart')
    ast.parse(common_source() + '\n' + REMOTE, feature_version=(3, 10))
    passed.append('python310_syntax')
    return {'status': 'self_test_passed', 'networkUsed': False, 'testsPassed': len(passed), 'cases': passed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--preflight', action='store_true')
    group.add_argument('--deploy', action='store_true')
    group.add_argument('--self-test', action='store_true')
    parser.add_argument('--artifact', type=Path)
    parser.add_argument('--expected-sha')
    parser.add_argument('--snapshot', type=Path, default=ROOT / 'out/movement-fix-20261210/RUNTIME_BEFORE.private.json')
    args = parser.parse_args()
    try:
        if args.self_test:
            print(json.dumps(self_test(), sort_keys=True)); return 0
        payload = snapshot_payload(args.snapshot)
        payload['mode'] = 'deploy' if args.deploy else 'preflight'
        if args.deploy:
            if args.artifact is None or args.expected_sha is None:
                raise ValueError('artifact_and_expected_sha_required')
            expected = args.expected_sha.lower()
            if not re.fullmatch(r'[0-9a-f]{64}', expected) or expected == BASELINE_SHA:
                raise ValueError('candidate_hash_invalid_or_unchanged')
            path = args.artifact.resolve(strict=True)
            if not path.is_file() or path.stat().st_size > 16 * 1024 * 1024:
                raise ValueError('candidate_file_size_or_type_invalid')
            artifact = path.read_bytes()
            if (len(artifact) < 64 or artifact[:6] != b'\x7fELF\x02\x01' or
                    struct.unpack_from('<HH', artifact, 16) != (3, 62) or
                    hashlib.sha256(artifact).hexdigest() != expected):
                raise ValueError('candidate_elf_or_hash_invalid')
            payload.update(expectedSha=expected, artifactBase64=base64.b64encode(artifact).decode('ascii'))
        program = remote_program(payload)
        command = ['ssh', '-T', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=8', '-o',
                   'StrictHostKeyChecking=yes', '-o', 'IPQoS=none', 'root@' + HOST, 'python3 -']
        process = subprocess.run(command, input=program, text=True, encoding='utf-8', capture_output=True,
                                 timeout=420 if args.deploy else 90)
        if process.returncode:
            result = {'status': 'ssh_failed_or_indeterminate', 'host': HOST, 'port': PORT,
                      'sshReturnCode': process.returncode, 'privateValuesExported': False}
        else:
            result = json.loads(process.stdout)
            if not isinstance(result, dict) or result.get('host') != HOST or result.get('port') != PORT:
                raise ValueError('remote_receipt_schema_invalid')
        print(json.dumps(result, sort_keys=True))
        return 0 if result.get('status') in ('preflight_passed', 'deployed_verified') else 1
    except Exception as error:
        code = str(error) if isinstance(error, ValueError) and re.fullmatch(r'[a-z0-9_]+', str(error)) else type(error).__name__.lower()
        print(json.dumps({'status': 'local_failed_or_indeterminate', 'host': HOST, 'port': PORT,
                          'errorCode': code, 'privateValuesExported': False}, sort_keys=True))
        return 1


if __name__ == '__main__':
    sys.exit(main())
