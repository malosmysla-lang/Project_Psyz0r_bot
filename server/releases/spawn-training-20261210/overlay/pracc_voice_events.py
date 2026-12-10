"""One voice-cue dispatcher for human chat, actual match start and explicit bot events.

Sending playSound is transport evidence, never proof that a client has/heard an asset.
GG is deliberately unconfigured until a verified clip is supplied and delivered.
"""
import re
import time
import math

import minqlx


_PATH = re.compile(r"sound/(?:[\w-]+/)*[\w-]+\.(?:ogg|wav)", re.ASCII | re.I)
_COLORS = re.compile(r"\^[0-9]")


def is_human(player):
    try:
        sid = int(player.steam_id)
        return sid > 0 and sid >> 32 != 0x01400001
    except (AttributeError, TypeError, ValueError):
        return False


def classify_cue(text):
    """Whole courtesy messages only; advertising containing 'gg' is not a cue."""
    plain = " ".join(_COLORS.sub("", str(text)).strip().lower().split()).rstrip(".!")
    if plain in ("gg", "good game"):
        return "gg"
    if plain in ("gl", "hf", "glhf", "gl hf", "gl&hf", "good luck have fun", "good luck & have fun", "good luck and have fun"):
        return "glhf"
    return None


class pracc_voice_events(minqlx.Plugin):
    # The room intentionally sets qlx_database=none; use its existing local
    # Redis only for read-only sound preferences, preserving listener opt-out.
    database = minqlx.database.Redis
    def __init__(self):
        super().__init__()
        self.set_cvar_once("qlx_praccVoiceEnabled", "1")
        self.set_cvar_once("qlx_praccVoiceCooldown", "3")
        self.set_cvar_once("qlx_praccDuelStartSound", "sound/praccroom/glhf.ogg")
        self.set_cvar_once("qlx_praccGoodGameSound", "")
        self.seen = {}
        self.last_sent = {}
        self.chat_serial = 0
        self.pending_chat_glhf = None
        self._active = True
        self.audio_busy_until = 0.0
        self.native_start_busy_until = 0.0
        self.add_hook("chat", self.on_chat)
        self.add_hook("new_game", self.on_new_game)
        self.add_hook("unload", self.on_unload)
        self.add_hook("set_configstring", self.on_configstring, priority=minqlx.PRI_LOWEST)

    def on_unload(self, plugin):
        if plugin is self or str(plugin) == self.__class__.__name__:
            self._active = False
            self.pending_chat_glhf = None

    def on_new_game(self, *_):
        self.seen.clear()
        self.last_sent.clear()
        # An already dispatched client sound continues across native new_game;
        # preserve the short busy window so start voice cannot overlap it.
        # A native new_game can follow CS0 within the same restart boundary.
        # Keep its short Fight reservation while the engine is in progress.
        if not self.game or self.game.state != "in_progress":
            self.native_start_busy_until = 0.0
            if not self.game or self.game.state != "countdown":
                self.pending_chat_glhf = None

    def on_configstring(self, index, value):
        if index != 0:
            return
        old = minqlx.parse_variables(minqlx.get_configstring(0)).get("g_gameState")
        new = minqlx.parse_variables(value).get("g_gameState")
        if new == "PRE_GAME":
            self.pending_chat_glhf = None
        if old == "COUNT_DOWN" and new == "IN_PROGRESS":
            # Synchronous with the real native start, even without an armed
            # personal-F3 intro, and before any next-frame audio callback.
            self.reserve_native_start_audio(0.75)

    def reserve_native_start_audio(self, seconds):
        self.native_start_busy_until = max(self.native_start_busy_until, time.monotonic() + min(5.0, max(0.0, seconds)))

    def reserve_command_audio(self, seconds):
        self.audio_busy_until = max(self.audio_busy_until, time.monotonic() + min(8.0, max(0.0, seconds)))

    def output_audio_remaining(self):
        """Remaining time of already dispatched project audio, not game state."""
        return min(8.0, max(0.0, self.audio_busy_until - time.monotonic()))

    def native_audio_busy(self):
        intro = self.plugins.get("pracc_duel_intro")
        pending = getattr(intro, "start_audio_pending", None)
        return bool((self.game and self.game.state == "countdown")
                    or time.monotonic() < max(self.audio_busy_until, self.native_start_busy_until)
                    or (callable(pending) and pending()))

    def _cue_duration(self, cue):
        key = "qlx_praccDuelStartSoundDuration" if cue == "glhf" else "qlx_praccGoodGameSoundDuration"
        try:
            duration = self.get_cvar(key, float)
            if duration is not None and math.isfinite(duration) and 0.1 <= duration <= 8:
                return duration
        except (ValueError, TypeError):
            pass
        return 2.2

    def emit_cue(self, cue, event_key, priority=False):
        result = {"status": "disabled", "requested_to": 0, "client_playback_verified": False}
        if not self.get_cvar("qlx_praccVoiceEnabled", bool):
            return result
        if cue not in ("gg", "glhf"):
            result["status"] = "unknown_cue"
            return result
        key = (cue, event_key)
        if key in self.seen:
            result["status"] = "duplicate"
            return result
        if self.game and self.game.state == "countdown":
            result["status"] = "native_countdown_suppressed"
            return result
        if not priority and self.native_audio_busy():
            result["status"] = "native_audio_busy"
            return result
        cvar = "qlx_praccDuelStartSound" if cue == "glhf" else "qlx_praccGoodGameSound"
        path = self.get_cvar(cvar) or ""
        if not path:
            result["status"] = "not_configured"
            return result
        if not _PATH.fullmatch(path):
            result["status"] = "invalid_path"
            return result
        now = time.monotonic()
        cooldown = max(0.0, self.get_cvar("qlx_praccVoiceCooldown", float) or 0.0)
        # This clock only rate-limits chat audio; it never schedules a match/countdown.
        if not priority and now - self.last_sent.get(cue, float("-inf")) < cooldown:
            result["status"] = "cooldown"
            return result
        for listener in self.players():
            if not is_human(listener):
                continue
            try:
                # Do not bypass a listener's personal opt-out if Redis is unavailable.
                if not self.db.get_flag(listener, "essentials:sounds_enabled", default=True):
                    continue
                if self.play_sound(path, listener):
                    result["requested_to"] += 1
            except Exception:
                minqlx.log_exception()
        if not result["requested_to"]:
            result["status"] = "no_listeners"
            return result
        self.seen[key] = None
        while len(self.seen) > 1024:
            self.seen.pop(next(iter(self.seen)))
        self.last_sent[cue] = now
        self.audio_busy_until = max(self.audio_busy_until, now + self._cue_duration(cue))
        result["status"] = "sent"
        return result

    def on_chat(self, player, text, channel):
        if not is_human(player) or str(channel) not in ("chat", "team_chat"):
            return
        cue = classify_cue(text)
        if cue not in ("gg", "glhf"):
            return
        self.chat_serial += 1
        event_key = ("human_chat", self.chat_serial)
        now = time.monotonic()
        cooldown = max(0.0, self.get_cvar("qlx_praccVoiceCooldown", float) or 0.0)
        glhf_cooldown = now - self.last_sent.get("glhf", float("-inf")) < cooldown
        if cue == "glhf" and (self.native_audio_busy() or glhf_cooldown):
            # Keep one courtesy request, not one per keypress; never interrupt Fight
            # or the already scheduled start cue. Timers here are audio-only.
            if self.pending_chat_glhf is None:
                token = object()
                self.pending_chat_glhf = token
                minqlx.delay(1.0)(self._deliver_deferred_glhf)(token, event_key, 20)
            return
        self.emit_cue(cue, event_key)

    def _deliver_deferred_glhf(self, token, event_key, attempts):
        if not self._active or self.pending_chat_glhf is not token:
            return
        if self.native_audio_busy():
            if attempts > 1:
                minqlx.delay(1.0)(self._deliver_deferred_glhf)(token, event_key, attempts - 1)
            else:
                self.pending_chat_glhf = None
                self.logger.info("pracc_voice_events deferred_glhf status=expired")
            return
        result = self.emit_cue("glhf", event_key)
        if result.get("status") in ("cooldown", "native_audio_busy", "native_countdown_suppressed") and attempts > 1:
            minqlx.delay(1.0)(self._deliver_deferred_glhf)(token, event_key, attempts - 1)
            return
        self.pending_chat_glhf = None
        self.logger.info("pracc_voice_events deferred_glhf status=%s requested_to=%s", result.get("status"), result.get("requested_to"))
        return result

    def bot_line(self, text, event_key, cue=None, advertisement=False):
        """Call explicitly at the bot's real text emission; self.msg has no chat hook.

        A caller may label an actual opening/final courtesy event with cue='glhf'/'gg'.
        Pass a stable event_key so retries of that event cannot play it twice.
        Advertising must pass advertisement=True and is always silent.
        """
        if advertisement:
            return {"status": "advertisement_skipped", "requested_to": 0,
                    "client_playback_verified": False}
        cue = cue or classify_cue(text)
        if cue not in ("gg", "glhf"):
            return {"status": "no_cue", "requested_to": 0, "client_playback_verified": False}
        if (cue == "glhf" and self.game and self.game.type_short == "duel"
                and self.plugins.get("pracc_duel_intro")):
            # Opening text stays under the existing bot policy. Its sound is
            # emitted ONCE by the real native Duel-start route after Fight!.
            return {"status": "routed_to_native_duel_start", "requested_to": 0,
                    "client_playback_verified": False}
        return self.emit_cue(cue, ("bot", event_key))
