"""Display an audited build tag without breaking native exact-name matching."""
import hashlib
import json
import pathlib
import re

import minqlx

BOT_NAME = '^5Psy^6z0r'
BOT_NAMES = {'psyz0r', 'psyz0r_bot', 'pzyz0r-bot', 'pzyz0r_bot'}
BUILDS = {
    '7707f4684ae5fa9b34e3cb7a4e4cabc90f2267ac2d12be5943a0da07932b7d6e': 'F01-C+SpawnTraining-pilot',
    '67abd5f54ba0b64409cb3f364c0823dc99b836a926c7925a422d1f4781784a6f': 'F01-C',
    '0442a778bc41ecdb7a5621f89d27e63be7dc6661388fc79a830cd28b48fdd1cf': 'F01-B',
}


def clean(value):
    return re.sub(r'\^[0-9]', '', str(value)).strip()


def own_bot(player):
    try:
        sid = int(player.steam_id)
        return (sid == 0 or (sid & 0xFFFFFFFF00000000) == 0x0140000100000000) and clean(player.name).lower() in BOT_NAMES
    except (AttributeError, TypeError, ValueError):
        return False


def mapped_build():
    paths = set()
    for line in pathlib.Path('/proc/self/maps').read_text().splitlines():
        path = line.split()[-1]
        if path.startswith('/') and path.endswith('/minqlx_psyz_f01b_transport.so'):
            paths.add(path)
    if len(paths) != 1:
        return None, None
    digest = hashlib.sha256(pathlib.Path(paths.pop()).read_bytes()).hexdigest()
    return BUILDS.get(digest), digest


class pracc_psyz_identity(minqlx.Plugin):
    def __init__(self):
        super().__init__()
        self.active = True
        self.native_build, self.digest = mapped_build()
        self.version = {'F01-C': 'v2.0.8', 'F01-B': 'F01-B', 'F01-C+SpawnTraining-pilot': 'v2.0.8'}.get(self.native_build)
        self.add_command('pracc_psyz_identity_status', self.status, 5)
        if self.get_cvar('net_port', str) != '28031' or not self.version:
            self.logger.warning('psyz identity: unsupported room or unrecognized mapped build; preserving identity')
            return
        self.set_cvar('qlx_psyzDisplayVersion', self.version)
        self.add_hook('map', self.refresh)
        self.add_hook('new_game', self.refresh)
        self.add_hook('player_loaded', self.refresh)
        self.add_hook('player_spawn', self.refresh)
        self.add_hook('set_configstring', self.on_configstring, priority=minqlx.PRI_LOWEST)
        self.add_hook('unload', self.unload)
        self.refresh()

    def unload(self, plugin):
        if plugin is self or str(plugin) == self.__class__.__name__:
            self.active = False

    @minqlx.delay(1)
    def refresh(self, *_):
        if not self.active or not self.version:
            return
        for player in self.players():
            if not own_bot(player):
                continue
            # The native controller compares pers.netname to canonical names.
            # Keep that canonical name; clan is an existing QL scoreboard field.
            if re.sub(r'(?:\^7)+$', '', player.name) != BOT_NAME:
                player.name = BOT_NAME
            tag = '^7(' + self.version + ')'
            if player.clan != tag:
                player.clan = tag

    def on_configstring(self, index, value):
        if not self.active or not self.version or not 529 <= index < 593:
            return
        try:
            player = self.player(index - 529)
            if player is None or not own_bot(player):
                return
            fields = minqlx.parse_variables(value, ordered=True)
            tag = '^7(' + self.version + ')'
            if fields.get('cn') == tag and fields.get('xcn') == tag and fields.get('model') == 'visor' and fields.get('hmodel') == 'visor':
                return
            fields['cn'] = fields['xcn'] = tag
            fields['model'] = fields['hmodel'] = 'visor'
            return ''.join('\\{}\\{}'.format(key, val) for key, val in fields.items())
        except (minqlx.NonexistentPlayerError, ValueError):
            return

    def status(self, player, msg, channel):
        console = player is None or isinstance(player, getattr(minqlx, 'RconDummyPlayer', ()))
        if not console or str(channel) != 'console':
            return
        rows = [{'slot': p.id, 'name': p.name, 'clan': p.clan,
                 'client_config': minqlx.parse_variables(minqlx.get_configstring(529 + p.id))}
                for p in self.players() if own_bot(p)]
        self.logger.info('PSYZ_IDENTITY %s', json.dumps({'version': self.version, 'native_build': self.native_build, 'native_sha256': self.digest, 'bots': rows}, ensure_ascii=True))
