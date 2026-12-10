"""Deterministic coaching offer and own-spawn labels; no combat/hidden sensors."""
import math

class OfferTracker:
    def __init__(self):
        self.guid = None
        self.bot_streak = 0
        self.offered = False
        self.seen = set()

    def start(self, guid):
        if not isinstance(guid, str) or not guid.strip() or len(guid) > 128:
            return False
        if guid == self.guid:
            return False  # Repeated MATCH_STARTED must not rearm the offer.
        self.__init__()
        self.guid = guid
        return True

    def kill(self, guid, key, bot_killed, bot_score, human_score):
        if self.guid is None or guid != self.guid or key in self.seen:
            return False
        if type(bot_killed) is not bool or any(type(v) is not int for v in (bot_score, human_score)):
            return False
        if len(self.seen) >= 4096:
            return False
        self.seen.add(key)
        if not bot_killed:
            self.bot_streak = 0
            return False
        self.bot_streak += 1
        # 10:0 was an example, not a strict threshold. Latest owner examples
        # include 5:0/7:0/8:0 and repeated spawn pressure. Use a >=5 lead and
        # >=2 consecutive bot frags, not a permanent ban after any earlier
        # human frag. The offer remains once per match.
        if (not self.offered and bot_score >= 5 and bot_score-human_score >= 5
                and self.bot_streak >= 2):
            self.offered = True
            return True
        return False

# Actual info_player_deathmatch origins from the installed stock bloodrun BSP.
# Owners' paired suggestions do not claim that the human already stands there.
SPAWNS = (
    ((1232., -1312., 280.), 1, 'Рокет, джампад', 'шарды в арке'),
    ((-640., -848., 408.), 2, 'ГЛ, плато с двумя аптечками', 'верхний телепорт или красная'),
    ((-192., -848., 408.), 2, 'ГЛ, плато с двумя аптечками', 'верхний телепорт или красная'),
    ((240., -1136., 272.), 3, 'Рокет, нижний выход', 'рейл'),
    ((1120., 224., 88.), 4, 'Шафт, джампад', 'арка на шардах, ближе к Меге'),
    ((864., -800., 88.), 5, 'у нижнего Yellow', None),
    ((352., 480., 440.), 6, 'у Plasma', None),
    ((496., -720., 440.), 7, 'верхняя площадка у пяти шардов', None),
    ((96., -40., 24.), 8, 'нижняя арка у трёх шардов, северная точка', None),
    ((96., -408., 24.), 9, 'нижняя арка у трёх шардов, южная точка', None),
)

def spawn_label(position):
    try:
        p = tuple(float(v) for v in position)
    except (TypeError, ValueError):
        return None
    if len(p) != 3 or not all(math.isfinite(v) for v in p):
        return None
    distances = sorted((sum((a-b)**2 for a,b in zip(p,row[0])),i,row) for i,row in enumerate(SPAWNS))
    distance, _, row = distances[0]
    if distance > 96**2:
        return None  # Never manufacture a known respawn from an arbitrary spot.
    return {'zone':row[1], 'name':row[2], 'suggestion':row[3], 'distance':math.sqrt(distance)}
