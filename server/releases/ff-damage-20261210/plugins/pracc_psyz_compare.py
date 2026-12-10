"""Owner-only same-room stock-Xaero comparison; never add a third active duelist."""
import re
import minqlx
from .pracc_psyz_identity import own_bot


def stock_xaero(p):
    info=minqlx.player_info(p.id)
    return (info is not None and int(info.steam_id)>>32==0x01400001 and info.steam_id==p.steam_id
            and p.stats.ping == 0 and re.sub(r'\^[0-9]', '', p.name).strip() == 'Xaero [skill 5]')


def is_human(p):
    return int(p.steam_id) > 0 and int(p.steam_id) >> 32 != 0x01400001


class pracc_psyz_compare(minqlx.Plugin):
    def __init__(self):
        super().__init__()
        self.active = self.get_cvar('net_port', str) == '28031'
        self.generation = 0
        self.mode = False
        self.finished = False
        self.add_command('botcompare', self.command, 5)
        self.add_command('psyz_compare_status', self.status, 5)
        self.add_hook('player_disconnect', self.disconnect)
        self.add_hook('game_end', self.ended)

    def ended(self, *_):
        self.finished = True

    def command(self, player, msg, channel):
        if not self.active:
            return
        option = msg[1].lower() if len(msg) > 1 else 'status'
        if option not in ('on', 'off'):
            channel.reply('^5!botcompare on^7 - Psyz0r vs stock Xaero skill 5; ^6off^7 - return to practice. Warmup only for human players.')
            return
        players = self.players()
        active_humans = [p for p in players if is_human(p) and p.team == 'free']
        if self.game.state == 'in_progress' and active_humans:
            channel.reply('^6Дождись конца дуэли. ^7Сравнение не прерывает игру человека.')
            return
        if self.game.state == 'countdown':
            channel.reply('^6Сейчас идёт отсчёт. Повтори после матча.')
            return
        if any(player is None or p.steam_id != player.steam_id for p in active_humans):
            channel.reply('^6В комнате играет другой человек. Сравнение отложено.')
            return
        own = [p for p in players if own_bot(p) and int(minqlx.player_info(p.id).steam_id)>>32==0x01400001 and p.stats.ping == 0]
        if len(own) != 1:
            channel.reply('^6Нужен один подтверждённый Psyz0r. Ничего не добавлено.')
            return
        self.generation += 1
        generation = self.generation
        if option == 'on':
            if self.mode:
                return
            extras = [p for p in players if p.team == 'free' and not is_human(p) and not own_bot(p)]
            if extras:
                channel.reply('^6Уже есть другой бот. Ничего не добавлено.')
                return
            if active_humans:
                player.put('spectator')
            self.mode = True
            self.finished = False
            self.msg('^5Psy^6z0r ^7vs ^5Xaero [skill 5]^7 — сравнение. ^6}:-> ^7Смотри от лица любого бота; FF здесь выключен.')
            minqlx.console_command('addbot Xaero 5 free 0 "^5Xaero ^7[skill 5]"')
            self.ready(generation)
        else:
            self.mode = False
            if self.game.state == 'in_progress':
                # Explicit owner stop of a BvB comparison is an aborted test,
                # never a fabricated human result.
                minqlx.console_command('abort')
            self.remove_stock(generation)

    @minqlx.delay(4)
    def ready(self, generation):
        if generation != self.generation or not self.mode or self.game.state != 'warmup':
            return
        active = [p for p in self.players() if p.team == 'free']
        if len(active) == 2 and any(own_bot(p) for p in active) and any(stock_xaero(p) for p in active) and not any(is_human(p) for p in active):
            minqlx.console_command('allready')

    @minqlx.delay(1)
    def remove_stock(self, generation):
        if (generation != self.generation or self.mode or self.game.state == 'countdown'
                or self.game.state == 'in_progress' and not self.finished):
            return
        for bot in self.players():
            if stock_xaero(bot):
                bot.kick('Owner ended stock Xaero comparison')
        self.msg('^5Сравнение завершено. ^7Psyz0r остаётся для тренировки ^6<3')

    def disconnect(self, player, *_):
        if is_human(player):
            self.stop_if_empty()

    @minqlx.delay(2)
    def stop_if_empty(self):
        if self.mode and not any(is_human(p) for p in self.players()):
            # Bounded observer session ends when its last human viewer leaves.
            self.generation += 1
            self.mode = False
            if self.game.state == 'in_progress':
                minqlx.console_command('abort')
            self.remove_stock(self.generation)

    def status(self, player, msg, channel):
        console = player is None or isinstance(player,getattr(minqlx,'RconDummyPlayer',()))
        if console and str(channel)=='console':
            self.logger.info('PSYZ_COMPARE active=%s mode=%s own_bots=%d stock_xaero=%d',self.active,self.mode,
                             sum(own_bot(p) for p in self.players()),sum(stock_xaero(p) for p in self.players()))
