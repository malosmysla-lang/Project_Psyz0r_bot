"""Rare original Visor cues for one isolated Psyz0r-v-human duel.

No second match clock. Overtime requires a real native stat beyond regulation;
headshot/combo require exact native causes/medals, never ordinary rail kills.
Sending playSound is transport evidence, not proof of client hearing.
"""
from collections import OrderedDict
import json
import random
import time

import minqlx
if __package__:
    # minqlx loads plugins as a package; the plugin folder is not a top-level
    # Python import root on this deployed runtime.
    from .pracc_native_kill import resolve_native_kill, resolve_native_medal
    from .pracc_psyz_identity import own_bot
else:
    from pracc_native_kill import resolve_native_kill, resolve_native_medal
    from pracc_psyz_identity import own_bot

REVISION = '20261210-visor-pilot-1'
CLIPS = {
    'forfeit': ('whatever', 0.870),
    'overtime': ('comeon', 1.292),
    'headshot': ('tooeasy', 1.269),
    'combo': ('tooeasy', 1.269),
    'tilt': ('alwayslucky', 1.882),
}


def human(player):
    try:
        sid = int(player.steam_id)
        return sid > 0 and sid >> 32 != 0x01400001
    except (AttributeError, TypeError, ValueError):
        return False


class pracc_psyz_character_voice(minqlx.Plugin):
    # The room intentionally sets qlx_database=none; use its existing local
    # Redis only for read-only sound preferences, preserving listener opt-out.
    database = minqlx.database.Redis
    def __init__(self):
        super().__init__()
        self.active = self.get_cvar('net_port', str) == '28031'
        self.set_cvar_once('qlx_psyzCharacterVoiceEnabled', '1')
        self.epoch = 0
        self.context = self._context()
        self.phase = self._phase()
        self.guid = None
        self.time_limit = None
        self.sent = 0
        self.last_sent = float('-inf')
        self.once = set()
        self.seen = OrderedDict()
        self.reasons = {}
        self.add_hook('stats', self.on_stats)
        self.add_hook('set_configstring', self.on_configstring)
        self.add_hook('new_game', self.on_new_game)
        self.add_hook('player_disconnect', self.on_disconnect)
        self.add_hook('unload', self.on_unload)
        self.add_command('psyz_voice_status', self.status, 5)

    def _phase(self):
        return minqlx.parse_variables(minqlx.get_configstring(0)).get('g_gameState')

    def _context(self):
        return (self.game.map, self.game.factory) if self.game else None

    def _reset(self, phase=None):
        self.epoch += 1
        self.context = self._context()
        self.phase = self._phase() if phase is None else phase
        self.guid = None
        self.time_limit = None
        self.sent = 0
        self.once.clear()
        self.seen.clear()
        # A map/restart must not bypass the real audio cooldown.

    def on_configstring(self, index, value):
        if index != 0:
            return
        phase = minqlx.parse_variables(value).get('g_gameState')
        if phase != self.phase:
            self._reset(phase)

    def on_new_game(self, *_):
        if self.context != self._context() or self.phase != self._phase():
            self._reset()

    def on_disconnect(self, player, *_):
        # A changed active pair invalidates queued events. Spectators do not.
        if player is not None and getattr(player, 'team', 'spectator') in ('free', 'red', 'blue'):
            self._reset()

    def on_unload(self, plugin):
        if plugin is self or str(plugin) == self.__class__.__name__:
            self.active = False
            self.epoch += 1

    def _pair(self):
        if not self.game or self.game.type_short != 'duel' or self._phase() != 'IN_PROGRESS':
            return None
        active = [p for p in self.players() if getattr(p, 'team', 'spectator') == 'free']
        bots = [p for p in active if own_bot(p)]
        humans = [p for p in active if human(p)]
        if len(active) != 2 or len(bots) != 1 or len(humans) != 1:
            return None
        return bots[0], humans[0]

    def on_stats(self, packet):
        if not self.active or not isinstance(packet, dict):
            return
        if packet.get('TYPE') not in ('MATCH_STARTED', 'PLAYER_KILL', 'PLAYER_MEDAL'):
            return
        self._consume(packet, self.epoch)

    @minqlx.next_frame
    def _consume(self, packet, epoch):
        if epoch != self.epoch or self._pair() is None:
            return
        data = packet.get('DATA')
        if not isinstance(data, dict):
            return
        guid = data.get('MATCH_GUID')
        if not isinstance(guid, str) or not guid.strip() or len(guid) > 128:
            return
        kind = packet['TYPE']
        if kind == 'MATCH_STARTED':
            if self.guid is None:
                self.guid = guid
                limit = data.get('TIME_LIMIT')
                if type(limit) is int and 0 < limit <= 120:
                    self.time_limit = limit
            return
        # Do not bind a delayed old-match kill to a fresh native match.
        if self.guid != guid or data.get('WARMUP') is not False:
            return
        pair = self._pair()
        bot, opponent = pair
        if kind == 'PLAYER_KILL':
            resolved = resolve_native_kill(packet, self.players())
            if not resolved:
                return
            victim, killer, kill = resolved
            if {victim.id, killer.id} != {bot.id, opponent.id}:
                return
            if killer.id == bot.id and kill.get('MOD') == 'RAILGUN_HEADSHOT':
                self.emit_event('headshot', ('kill', guid, data.get('TIME'), killer.id, victim.id, 'RAILGUN_HEADSHOT'))
            elif victim.id == bot.id and kill.get('MOD') == 'RAILGUN_HEADSHOT':
                self.emit_event('tilt', ('headshot_received', guid, data.get('TIME'), killer.id, victim.id))
            # TIME is the native game's seconds (verified against stored events).
            # This is reactive to an actual event, not an independently run timer.
            seconds = data.get('TIME')
            if (self.time_limit and type(seconds) is int and seconds > self.time_limit * 60
                    and abs(bot.score - opponent.score) <= 1):
                self.emit_event('overtime', ('overtime', guid))
        elif kind == 'PLAYER_MEDAL':
            resolved = resolve_native_medal(packet, self.players())
            if resolved and resolved[0].id == bot.id and data['MEDAL'] == 'COMBOKILL':
                self.emit_event('combo', ('medal', guid, data['TIME'], data['TOTAL'], bot.id))
            elif resolved and resolved[0].id == opponent.id and data['MEDAL'] == 'COMBOKILL':
                self.emit_event('tilt', ('combo_received', guid, data['TIME'], data['TOTAL'], opponent.id))

    def emit_event(self, event, key):
        """Explicit FF callback is invoked only by the actual bot-leave branch."""
        reason = self._emit(event, key)
        self.reasons[reason] = self.reasons.get(reason, 0) + 1
        self.logger.info('PSYZ_CHARACTER_VOICE event=%s status=%s count=%d client_verified=false', event, reason, self.sent)
        return reason

    def _emit(self, event, key):
        if not self.active or not self.get_cvar('qlx_psyzCharacterVoiceEnabled', bool):
            return 'disabled'
        pair = self._pair()
        if event not in CLIPS or pair is None or self.guid is None:
            return 'no_verified_context'
        identity = (event, key)
        if identity in self.seen or event in self.once:
            return 'duplicate'
        self.seen[identity] = True
        while len(self.seen) > 512:
            self.seen.popitem(last=False)
        if self.sent >= 2:
            return 'match_limit'
        now = time.monotonic()
        if now - self.last_sent < 120:
            return 'cooldown'
        voice = self.plugins.get('pracc_voice_events')
        if voice is None or voice.native_audio_busy():
            return 'project_audio_busy'
        # Special medals are occasional. FF and the first verified overtime
        # event already occur rarely and need no repeated random selection.
        if event in ('headshot', 'combo', 'tilt') and random.random() >= .35:
            return 'rare_roll_skipped'
        cue, duration = CLIPS[event]
        path = 'sound/praccroom/psyz_visor/' + cue + '.ogg'
        delivered = 0
        for listener in self.players():
            if not human(listener):
                continue
            try:
                if self.db.get_flag(listener, 'essentials:sounds_enabled', default=True) and self.play_sound(path, listener):
                    delivered += 1
            except Exception:
                minqlx.log_exception()
        if not delivered:
            return 'no_listeners'
        voice.reserve_command_audio(duration + .15)
        self.sent += 1
        self.last_sent = now
        if event in ('forfeit', 'overtime'):
            self.once.add(event)
        return 'sent'

    def before_forfeit(self):
        pair = self._pair()
        if pair:
            return self.emit_event('forfeit', ('actual_forfeit', self.guid, pair[0].id))
        return 'no_verified_context'

    def status(self, player, msg, channel):
        console = player is None or isinstance(player, getattr(minqlx, 'RconDummyPlayer', ()))
        if console and str(channel) == 'console':
            self.logger.info('PSYZ_CHARACTER_STATUS %s', json.dumps({'revision': REVISION, 'active': self.active,
                'workshop_id': '3853704118', 'workshop_items': list(self.game.workshop_items),
                'max_per_match': 2, 'cooldown_seconds': 120, 'sent': self.sent,
                'reasons': self.reasons, 'guid_bound': self.guid is not None,
                'client_hearing_verified': False}, sort_keys=True))
