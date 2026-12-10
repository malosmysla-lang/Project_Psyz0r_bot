"""Resolve exact observed PLAYER_KILL packet participants without DB joins.

Installed minqlx dispatches all raw packets to stats, but its derived death/kill
branches accept PLAYER_DEATH only. The actual engine/recorder uses PLAYER_KILL.
Humans resolve by native SteamID. Native bots have zero upstream SteamID, so
their exact event name is matched ONLY among validated synthetic bot slots;
ambiguous/missing participants fail closed. No human nickname matching occurs.
"""
import re


def _clean_name(value):
    return re.sub(r"\^[0-9]", "", value)


def _participant(node, players):
    if not isinstance(node, dict) or type(node.get("BOT")) is not bool:
        return None
    raw_sid = node.get("STEAM_ID")
    if type(raw_sid) not in (str, int) or isinstance(raw_sid, bool):
        return None
    try:
        sid = int(raw_sid)
    except (ValueError, TypeError):
        return None
    if sid < 0 or (node["BOT"] and sid != 0) or (not node["BOT"] and sid <= 0):
        return None
    name = node.get("NAME")
    if node["BOT"] and (not isinstance(name, str) or not name or len(name) > 256):
        return None
    candidates = []
    for player in players:
        try:
            actual_sid, actual_name = player.steam_id, player.name
        except Exception:
            # Native Player getters can invalidate after a roster snapshot.
            # Only this live getter boundary catches arbitrary runtime errors.
            continue
        if type(actual_sid) is not int or actual_sid <= 0:
            continue
        is_bot = actual_sid >> 32 == 0x01400001
        if node["BOT"]:
            if (is_bot and isinstance(actual_name, str)
                    and _clean_name(actual_name) == _clean_name(name)):
                candidates.append(player)
        elif not is_bot and actual_sid == sid:
            candidates.append(player)
    return candidates[0] if len(candidates) == 1 else None


def resolve_native_kill(packet, players, allow_warmup=False):
    if not isinstance(packet, dict) or packet.get("TYPE") != "PLAYER_KILL":
        return None
    data = packet.get("DATA")
    if not isinstance(data, dict):
        return None
    # Existing callers keep strict in-match behavior. Achievement chat may
    # explicitly accept a real warmup kill, with phase checked by its caller.
    if type(data.get("WARMUP")) is not bool or (data["WARMUP"] and allow_warmup is not True):
        return None
    if any(data.get(flag) is not False for flag in ("SUICIDE", "TEAMKILL")):
        return None
    players = tuple(players)
    victim = _participant(data.get("VICTIM"), players)
    killer = _participant(data.get("KILLER"), players)
    if victim is None or killer is None:
        return None
    try:
        victim_slot, killer_slot = victim.id, killer.id
    except Exception:
        return None  # The same narrow live-getter boundary, not packet parsing.
    if victim_slot == killer_slot:
        return None
    return victim, killer, data


def resolve_native_medal(packet, players, allow_warmup=False):
    """Resolve the actual STAT_AddPlayerMedalStat schema; no victim inference.

    The native publisher has no BOT field: its bot branch emits STEAM_ID "0".
    Positive human IDs are never resolved by name. Existing kill callers and
    their default strict warmup behavior are unaffected.
    """
    if not isinstance(packet, dict) or packet.get("TYPE") != "PLAYER_MEDAL":
        return None
    data = packet.get("DATA")
    if not isinstance(data, dict):
        return None
    if type(data.get("WARMUP")) is not bool or (data["WARMUP"] and allow_warmup is not True):
        return None
    if (type(data.get("TIME")) is not int or data["TIME"] < 0
            or type(data.get("TOTAL")) is not int or data["TOTAL"] < 1
            or not isinstance(data.get("MATCH_GUID"), str)
            or not data["MATCH_GUID"].strip() or len(data["MATCH_GUID"]) > 128
            or not isinstance(data.get("MEDAL"), str)
            or data["MEDAL"] not in ("MIDAIR", "COMBOKILL", "HEADSHOT")
            or not isinstance(data.get("NAME"), str)
            or not data["NAME"] or len(data["NAME"]) > 256):
        return None
    sid = data.get("STEAM_ID")
    if (not isinstance(sid, str) or not sid.isascii() or not sid.isdecimal()
            or len(sid) > 20):
        return None
    actor = _participant({"BOT": int(sid) == 0, "STEAM_ID": sid,
                          "NAME": data["NAME"]}, tuple(players))
    return (actor, data) if actor is not None else None
