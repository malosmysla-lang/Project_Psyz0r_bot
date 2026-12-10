"""Opt-in coaching on HvB28031; verified native execution, default off."""
import hashlib
import json
from pathlib import Path
import minqlx
from .pracc_psyz_identity import own_bot
from .pracc_native_kill import resolve_native_kill
from .psyz_training_policy import OfferTracker, spawn_label

REVISION = '20261210-spawn-training-pilot-1'
EXPECTED_NATIVE_SHA = '7707f4684ae5fa9b34e3cb7a4e4cabc90f2267ac2d12be5943a0da07932b7d6e'
NATIVE_REVISION = '20261210.1'

def human(p):
    info = minqlx.player_info(p.id)
    sid = int(p.steam_id)
    return bool(info and info.steam_id == sid and sid > 0 and sid >> 32 != 0x01400001)

def bot(p):
    info = minqlx.player_info(p.id)
    sid = int(p.steam_id)
    return bool(info and info.steam_id == sid and sid >> 32 == 0x01400001
                and p.stats.ping == 0 and own_bot(p))

def mapped_native_sha():
    paths = {line.split()[-1] for line in Path('/proc/self/maps').read_text().splitlines()
             if line.split()[-1].endswith('/minqlx_psyz_f01b_transport.so')}
    return hashlib.sha256(Path(paths.pop()).read_bytes()).hexdigest() if len(paths) == 1 else None

class pracc_psyz_training(minqlx.Plugin):
    def __init__(self):
        super().__init__()
        self.active = self.get_cvar('net_port', str) == '28031'
        self.native_sha = mapped_native_sha()
        self.mode = False
        self.owner = None
        self.bot_identity = None
        self.restore_ff = None
        self.epoch = 0
        self.offers = OfferTracker()
        self.bound_pair = None
        self.last_spawn = {}
        if not self.active:
            return
        self.set_cvar('qlx_psyzSpawnTraining', '0')
        self.set_cvar('qlx_psyzTrainingSlot', '-1')
        self.set_cvar('qlx_psyzTrainingOwner', '0')
        self.set_cvar_once('qlx_psyzTrainingEpoch', '0')
        self.add_command(('traning', 'traning_mode', 'training'), self.command)
        self.add_command('psyz_training_status', self.status, 5)
        self.add_hook('player_spawn', self.spawn)
        self.add_hook('player_disconnect', self.disconnect)
        self.add_hook('team_switch', self.team_switch)
        self.add_hook('stats', self.stats)
        self.add_hook('game_end', self.ended)
        self.add_hook('map', self.map_changed)
        self.add_hook('unload', self.unload)

    def _pair(self):
        if not self.active or not self.game or self.game.type_short != 'duel' or self.game.map != 'bloodrun':
            return None
        active = [p for p in self.players() if p.team == 'free']
        bs = [p for p in active if bot(p)]
        hs = [p for p in active if human(p)]
        return (bs[0], hs[0]) if len(active) == 2 and len(bs) == 1 and len(hs) == 1 else None

    def _native_ready(self):
        return (self.native_sha == EXPECTED_NATIVE_SHA
                and self.get_cvar('qlx_psyzSpawnTrainingNativeVersion') == NATIVE_REVISION)

    @staticmethod
    def _ident(p):
        return p.id, p.steam_id

    def command(self, player, msg, channel):
        if not player or not human(player):
            return
        option = msg[1].lower() if len(msg) > 1 else ('off' if self.mode else 'on')
        if option not in ('on', 'off', 'status'):
            player.tell('^5!training on^7 — тренировка респаунов; ^6!training off^7 — обычный режим.')
            return
        if option == 'status':
            player.tell('^5Тренировка респаунов: ^6' + ('включена' if self.mode else 'выключена'))
            return
        if option == 'off':
            if self.mode and self.owner == self._ident(player):
                self.disable('player_requested', announce=True)
            return
        pair = self._pair()
        if pair is None or self._ident(pair[1]) != self._ident(player):
            player.tell('^6Режим доступен только участнику дуэли с Psyz0r на Blood Run.')
            return
        if self.game.state == 'countdown':
            player.tell('^6Сейчас отсчёт. Повтори после старта.')
            return
        if not self._native_ready():
            player.tell('^6Нативная часть тренировки ещё не готова. Настройки не изменены.')
            return
        if self.mode:
            return
        self.epoch = max(self.epoch, int(self.get_cvar('qlx_psyzTrainingEpoch') or 0)) + 1
        if self.epoch >= 2000000000:
            self.epoch = 1
        self.owner, self.bot_identity = self._ident(player), self._ident(pair[0])
        self.restore_ff = self.get_cvar('qlx_psyzForfeitEnabled')
        self.set_cvar('qlx_psyzTrainingSlot', str(pair[0].id))
        self.set_cvar('qlx_psyzTrainingOwner', str(player.steam_id))
        self.set_cvar('qlx_psyzTrainingEpoch', str(self.epoch))
        self.set_cvar('qlx_psyzForfeitEnabled', '0')
        self.set_cvar('qlx_psyzSpawnTraining', '1')
        self.mode = True
        self.msg('^5Psy^6z0r^7: тренируем респауны ^5<3 ^7Мой урон −15%, без боевого доджа; после появления жду 1,25 с. ^6!training off^7 — обратно.')
        self.describe(pair[0], initial=True)
        self.audit('enabled')

    def disable(self, reason, announce=False):
        was = self.mode
        self.mode = False
        self.set_cvar('qlx_psyzSpawnTraining', '0')
        self.set_cvar('qlx_psyzTrainingSlot', '-1')
        self.set_cvar('qlx_psyzTrainingOwner', '0')
        if was and self.restore_ff is not None and self.get_cvar('qlx_psyzForfeitEnabled') == '0':
            self.set_cvar('qlx_psyzForfeitEnabled', self.restore_ff)
        self.owner = self.bot_identity = self.restore_ff = None
        self.last_spawn.clear()
        if was:
            self.audit('disabled:' + reason)
            if announce:
                self.msg('^5Psy^6z0r^7: обычный режим. Полный урон, движение без учебных ограничений, без подсказок ^6}:->')

    def _valid_mode_pair(self):
        pair = self._pair()
        if not self.mode or pair is None:
            return None
        if self._ident(pair[0]) != self.bot_identity or self._ident(pair[1]) != self.owner or not self._native_ready():
            return None
        return pair

    @minqlx.next_frame
    def spawn(self, player):
        if not self.mode or not bot(player):
            return
        pair = self._valid_mode_pair()
        if pair is None:
            self.disable('pair_changed')
            return
        self.describe(pair[0], initial=False)

    def describe(self, player, initial=False):
        label = spawn_label(player.position())
        if label:
            text = '^5Зона ' + str(label['zone']) + ' ^6(' + label['name'] + ')^7.'
            if label['suggestion']:
                text += ' Для тренировки попробуй: ^5' + label['suggestion'] + '^7.'
        else:
            # At enable the live bot may be between any two spawn points.
            text = '^7Сейчас я между отмеченными респаунами.' if initial else '^7Появился в ещё не подписанной точке.'
        self.msg('^5Psy^6z0r^7: ' + text + ' Жду ^61,25 с^7, затем двигаюсь.')
        self.audit('position_hint', zone=None if label is None else label['zone'])

    def disconnect(self, player, *_):
        if self.mode and self._ident(player) in (self.owner, self.bot_identity):
            self.disable('participant_disconnected')

    def team_switch(self, player, *_):
        if self.mode and self._valid_mode_pair() is None:
            self.disable('team_changed')

    def ended(self, *_):
        if self.mode:
            self.disable('match_ended')
        self.bound_pair = None

    def map_changed(self, *_):
        if self.mode:
            self.disable('map_changed')
        self.offers = OfferTracker()
        self.bound_pair = None

    def unload(self, plugin):
        if plugin is self or str(plugin) == self.__class__.__name__:
            self.disable('unload')
            self.active = False

    @minqlx.next_frame
    def stats(self, packet):
        if not self.active or not isinstance(packet, dict):
            return
        kind, data = packet.get('TYPE'), packet.get('DATA')
        if kind not in ('MATCH_STARTED', 'PLAYER_KILL') or not isinstance(data, dict):
            return
        pair = self._pair()
        if pair is None or self.game.state != 'in_progress':
            return
        identity = tuple(self._ident(p) for p in pair)
        guid = data.get('MATCH_GUID')
        if kind == 'MATCH_STARTED':
            if self.offers.start(guid):
                self.bound_pair = identity
            return
        if self.mode or self.bound_pair != identity or guid != self.offers.guid:
            return
        resolved = resolve_native_kill(packet, self.players())
        if resolved is None:
            return
        victim, killer, kill = resolved
        if {victim.id, killer.id} != {pair[0].id, pair[1].id} or type(data.get('TIME')) is not int:
            return
        key = (guid, data['TIME'], victim.id, killer.id, kill.get('MOD'), pair[0].score, pair[1].score)
        if self.offers.kill(guid, key, killer.id == pair[0].id, pair[0].score, pair[1].score):
            self.msg('^5Psy^6z0r^7: тяжело выбраться с респауна? Давай потренируем ^5<3 ^6!traning^7 / ^6!training^7 — подсказки моих позиций, пауза после респа и мой урон −15%. ^5praccroom.ru/bot/^7 — подробности.')
            self.audit('offer', bot_score=pair[0].score, human_score=pair[1].score)

    def audit(self, event, **fields):
        record = {'revision':REVISION, 'event':event, 'mode':self.mode, 'epoch':self.epoch, **fields}
        self.logger.info('PSYZ_TRAINING %s', json.dumps(record, sort_keys=True))

    def status(self, player, msg, channel):
        console = player is None or isinstance(player, getattr(minqlx, 'RconDummyPlayer', ()))
        if console and str(channel) == 'console':
            self.logger.info('PSYZ_TRAINING_STATUS %s', json.dumps({'revision':REVISION, 'active':self.active,
                'native_sha256':self.native_sha, 'native_ready':self._native_ready(), 'mode':self.mode,
                'damage_percent':85, 'hold_ms':1250, 'version_acceptance':'v2.1.1 pending owner test'}, sort_keys=True))
