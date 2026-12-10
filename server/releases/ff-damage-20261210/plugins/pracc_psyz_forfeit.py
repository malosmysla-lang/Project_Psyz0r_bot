"""One-roll damage/control FF on isolated HvB28031; native result before bot leave."""
import json
from pathlib import Path
import random
import time

import minqlx
from .psyz_ff_policy import Snapshot, OneRoll, eligibility, PROBABILITY
from .psyz_ff_pickups import NativeCursor
from .pracc_psyz_identity import own_bot

REVISION = '20261210-ff-damage-1'
FF_LINES = ('^6Ну ты машина ^5};-L', '^6Ну нахуй... ^5}:-<', '^6Пид**с)) ^5;D')


def human(p):
    sid = int(p.steam_id)
    return sid > 0 and sid >> 32 != 0x01400001


def confirmed_bot(p):
    # This deployed Player.ip omits bot addresses. Verify the fresh native
    # client identity (reserved synthetic bot prefix), zero ping AND own name.
    info = minqlx.player_info(p.id)
    return (info is not None and int(info.steam_id) >> 32 == 0x01400001
            and info.steam_id == p.steam_id and own_bot(p) and p.stats.ping == 0)


class pracc_psyz_forfeit(minqlx.Plugin):
    def __init__(self):
        super().__init__()
        self.active = self.get_cvar('net_port', str) == '28031'
        self.set_cvar_once('qlx_psyzForfeitEnabled', '1')
        self.set_cvar_once('qlx_psyzFFNativeProbe', '0')
        self.cursor = NativeCursor(Path(self.get_cvar('fs_homepath')) / 'console.log')
        self.epoch = 0
        self.start_serial = 0
        self.phase = self._phase()
        self.guid = None
        self.roster = None
        self.base_damage = None
        self.roll = OneRoll()
        self.pending = False
        self.attempted = False
        self.result = None
        self.clock_verified = False
        self.clock_sample = None
        self.last_reason = 'waiting_for_match'
        self.last_snapshot = None
        self.connections = {p.id: 1 for p in self.players()}
        self.add_hook('set_configstring', self.on_configstring)
        self.add_hook('stats', self.on_stats)
        self.add_hook('player_disconnect', self.on_disconnect)
        self.add_hook('player_connect', self.on_connect)
        self.add_hook('unload', self.on_unload)
        self.add_command('psyz_ff_status', self.status, 5)
        self.add_command('psyz_ff_native_probe', self.native_probe, 5)
        self.poll()

    def _phase(self):
        return minqlx.parse_variables(minqlx.get_configstring(0)).get('g_gameState')

    def _pair(self):
        if not self.active or not self.game or self.game.type_short != 'duel' or self._phase() != 'IN_PROGRESS':
            return None
        active = [p for p in self.players() if p.team == 'free']
        bots = [p for p in active if confirmed_bot(p)]
        humans = [p for p in active if human(p)]
        if len(active) != 2 or len(bots) != 1 or len(humans) != 1:
            return None
        return bots[0], humans[0]

    @staticmethod
    def _roster(pair):
        return tuple((p.id, p.steam_id) for p in pair)

    def _reset(self, reason):
        self.epoch += 1
        self.guid = self.roster = self.base_damage = None
        self.roll = OneRoll()
        self.pending = self.attempted = self.clock_verified = False
        self.last_snapshot = None
        self.last_reason = reason
        self.cursor.reset()

    def on_configstring(self, index, value):
        if index == 0:
            phase = minqlx.parse_variables(value).get('g_gameState')
            if phase != self.phase:
                if phase in ('COUNT_DOWN', 'IN_PROGRESS'):
                    self.start_serial += 1
                self._reset('native_phase_changed')
                self.phase = phase

    def on_disconnect(self, player, *_):
        if self.roster and (player.id, player.steam_id) in self.roster:
            self._reset('participant_disconnected')
        if human(player):
            self.recover_when_empty()

    def on_connect(self, player):
        self.connections[player.id] = self.connections.get(player.id, 0) + 1

    @minqlx.delay(2)
    def recover_when_empty(self):
        if not self.active or any(human(p) for p in self.players()) or self._phase() in ('COUNT_DOWN', 'IN_PROGRESS'):
            return
        presence = self.plugins.get('psyz_presence')
        if presence:
            presence.ensure(presence.generation)

    def on_unload(self, plugin):
        if plugin is self or str(plugin) == self.__class__.__name__:
            self.active = False
            self.cursor.close()

    def on_stats(self, packet):
        if isinstance(packet, dict) and packet.get('TYPE') in ('MATCH_STARTED', 'PLAYER_KILL', 'MATCH_REPORT'):
            self.consume(packet, self.epoch)

    @minqlx.next_frame
    def consume(self, packet, epoch):
        data = packet.get('DATA')
        if not isinstance(data, dict):
            return
        guid = data.get('MATCH_GUID')
        if packet['TYPE'] == 'MATCH_REPORT':
            if guid == self.guid:
                self._reset('native_match_completed')
            if self.result and guid == self.result['guid']:
                self.result['aborted'] = data.get('ABORTED')
                self.result['native_report_received'] = True
                self.logger.info('PSYZ_FF_RESULT %s', json.dumps(self.result, sort_keys=True))
                if data.get('ABORTED') is False:
                    self.leave_after_result(self.result['bot'], guid)
            return
        if packet['TYPE'] == 'PLAYER_KILL' and data.get('WARMUP') is False:
            self.observe_clock(data)
        if epoch != self.epoch or self._pair() is None:
            return
        if packet['TYPE'] == 'MATCH_STARTED':
            if self.guid is None and isinstance(guid, str) and guid:
                pair = self._pair()
                self.guid, self.roster = guid, self._roster(pair)
                self.base_damage = tuple(p.stats.damage_dealt for p in pair)
                self.last_reason = 'match_bound_waiting_for_clock'
            return
        if guid != self.guid or data.get('WARMUP') is not False:
            return
        self.clock_verified = self.observe_clock(data)

    def observe_clock(self, data):
        seconds = data.get('TIME')
        bots = [p for p in self.players() if confirmed_bot(p)]
        if type(seconds) is int and len(bots) == 1:
            elapsed = bots[0].stats.time
            if type(elapsed) is int:
                delta = elapsed - seconds * 1000
                self.clock_sample = {'native_seconds':seconds,'player_stats_time_ms':elapsed,'delta_ms':delta,'passed':abs(delta)<=1500}
                return abs(delta) <= 1500
        return False

    def snapshot(self):
        if self.get_cvar('qlx_psyzForfeitEnabled') != '1' or self.get_cvar('bot_minplayers') != '0':
            return None, 'disabled_or_autofill'
        if self.get_cvar('sv_paused') != '0':
            self.clock_verified = False
            self.cursor.reset()
            return None, 'paused_rebuild_clock_and_coverage'
        if self.get_cvar('g_allowForfeit') != '1':
            return None, 'paused_or_native_ff_disabled'
        pair = self._pair()
        if pair is None or self.guid is None or self._roster(pair) != self.roster:
            return None, 'no_bound_pair'
        clock = self.cursor.snapshot()
        if not self.clock_verified or clock['status'] != 'live' or time.monotonic() - clock['updated_wall'] > 2:
            return None, 'clock_unverified_or_stale'
        if clock['coverage_since'] is None:
            return None, 'missing_native_clock'
        now = clock['latest_ms']
        bot, opponent = pair
        elapsed = bot.stats.time
        if type(elapsed) is not int or elapsed < 0:
            return None, 'invalid_native_elapsed'
        # Native PlayerStats.time resets at match start (observed live). Item
        # ages use differences of the trusted native raw clock, not wall time.
        start = now - elapsed
        totals = tuple(p.stats.damage_dealt for p in pair)
        if any(type(x) is not int or x < baseline for x, baseline in zip(totals, self.base_damage)):
            return None, 'damage_counter_reset'
        bot_picks = tuple(t-start for t,slot,item in clock['pickups'] if slot == bot.id and start <= t <= now)
        human_picks = tuple(t-start for t,slot,item in clock['pickups'] if slot == opponent.id and start <= t <= now)
        state = Snapshot(elapsed, bot.score, opponent.score, totals[0]-self.base_damage[0],
                         totals[1]-self.base_damage[1], bot_picks, human_picks,
                         max(0, clock['coverage_since']-start))
        return state, eligibility(state)

    @minqlx.delay(1)
    def poll(self):
        if not self.active:
            return
        try:
            state, reason = self.snapshot()
            self.last_reason = reason
            self.last_snapshot = state
            if reason == 'eligible' and not self.pending and not self.attempted:
                first = not self.roll.checked
                selected = self.roll.decide(random.random)
                if first:
                    self.logger.info('PSYZ_FF_ROLL selected=%s probability=0.625 value=%.9f', selected, self.roll.value)
                if selected:
                    self.pending = True
                    pair = self._pair()
                    chat = self.plugins.get('psyz_chat')
                    if chat:
                        chat.say(random.choice(FF_LINES), pair[1], force=True, topic='forfeit')
                    voice = self.plugins.get('pracc_psyz_character_voice')
                    if voice:
                        voice.before_forfeit()
                    self.execute(self.epoch, self.guid, self.roster)
        except Exception:
            self.last_reason = 'sensor_error'
            minqlx.log_exception()
        self.poll()

    @minqlx.delay(1.05)
    def execute(self, epoch, guid, roster):
        if epoch != self.epoch or guid != self.guid or roster != self.roster or not self.pending:
            return
        self.pending = False
        state, reason = self.snapshot()
        if reason != 'eligible' or self.attempted:
            self.last_reason = 'cancelled_before_native_ff:' + reason
            return
        pair = self._pair()
        self.attempted = True
        self.result = {'guid': guid, 'bot': tuple(roster[0]), 'native_report_received': False,
                       'start_serial':self.start_serial,
                       'bot_connection': self.connections.get(pair[0].id),
                       'policy': REVISION, 'elapsed_ms': state.elapsed_ms,
                       'bot_damage': state.bot_damage, 'human_damage': state.human_damage,
                       'bot_score': state.bot_score, 'human_score': state.human_score}
        self.logger.info('PSYZ_FF_NATIVE_REQUEST %s', json.dumps(self.result, sort_keys=True))
        # A requested command is not a recorded result. Never kick as fallback.
        minqlx.client_command(pair[0].id, 'forfeit')
        self.last_reason = 'native_forfeit_requested_waiting_for_report'

    @minqlx.delay(.25)
    def leave_after_result(self, identity, guid):
        if (not self.active or self._phase() == 'COUNT_DOWN'
                or not self.result or self.result['guid'] != guid
                or not self.result.get('native_report_received') or self.result.get('aborted') is not False
                or self.result.get('start_serial') != self.start_serial
                or self.result.get('bot_left_after_result')
                or self.connections.get(identity[0]) != self.result.get('bot_connection')):
            return
        for bot in self.players():
            if (bot.id, bot.steam_id) == tuple(identity) and confirmed_bot(bot):
                bot.kick('Psyz0r completed native forfeit')
                self.result['bot_left_after_result'] = True
                self.logger.info('PSYZ_FF_LEFT guid=%s result_received=true', guid)
                return

    @staticmethod
    def _console(player, channel):
        return (player is None or isinstance(player, getattr(minqlx, 'RconDummyPlayer', ()))) and str(channel) == 'console'

    def native_probe(self, player, msg, channel):
        if not self._console(player, channel) or self.get_cvar('qlx_psyzFFNativeProbe') != '1':
            return
        players = self.players()
        bots = [p for p in players if p.team == 'free' and int(p.steam_id) >> 32 == 0x01400001
                and minqlx.player_info(p.id).steam_id == p.steam_id and p.stats.ping == 0]
        own = [p for p in bots if own_bot(p)]
        if (any(human(p) for p in players) or len(bots) != 2 or len(own) != 1 or self._phase() != 'IN_PROGRESS'):
            self.logger.info('PSYZ_FF_PROBE refused: require empty-of-humans losing-Psyz0r BvB duel')
            return
        if len(msg) == 2 and msg[1] == 'prepare':
            minqlx.client_command(own[0].id,'kill')
            self.logger.info('PSYZ_FF_PROBE bounded_bot_only_selfkill=true')
            return
        if own[0].score >= next(p.score for p in bots if p.id != own[0].id):
            self.logger.info('PSYZ_FF_PROBE refused: Psyz0r is not losing')
            return
        self.set_cvar('qlx_psyzFFNativeProbe', '0')
        minqlx.client_command(own[0].id, 'forfeit')
        self.logger.info('PSYZ_FF_PROBE requested_native_only=true')

    def status(self, player, msg, channel):
        if not self._console(player, channel):
            return
        roster = []
        for p in self.players():
            stats = p.stats
            roster.append({'slot':p.id,'own_bot':own_bot(p),'native_bot':confirmed_bot(p),'ping':stats.ping,
                           'damage_dealt':stats.damage_dealt,'native_time':stats.time,'score':p.score,'team':p.team})
        clock = self.cursor.snapshot()
        state = self.last_snapshot
        self.logger.info('PSYZ_FF_STATUS %s',json.dumps({'revision':REVISION,'active':self.active,'phase':self._phase(),
            'guid_bound':bool(self.guid),'clock_verified':self.clock_verified,'clock_source':'native PlayerStats.time',
            'clock_latest_ms':clock['latest_ms'],'coverage_since':clock['coverage_since'],'cursor_status':clock['status'],
            'native_clock_sample':self.clock_sample,
            'roster':roster,'roll_checked':self.roll.checked,'roll_selected':self.roll.selected,'pending':self.pending,
            'attempted':self.attempted,'result':self.result,'reason':self.last_reason,
            'snapshot':state.__dict__ if state else None,'probability':PROBABILITY},sort_keys=True))
