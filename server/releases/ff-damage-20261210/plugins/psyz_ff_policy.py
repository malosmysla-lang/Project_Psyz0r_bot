"""Owner-confirmed FF boundaries; no game API, random loop or side effects."""
from dataclasses import dataclass

PROBABILITY = 0.625
WINDOW_START_MS = 240000
WINDOW_END_MS = 360000
CONTROL_WINDOW_MS = 60000


@dataclass(frozen=True)
class Snapshot:
    elapsed_ms: int
    bot_score: int
    human_score: int
    bot_damage: int
    human_damage: int
    bot_major_ms: tuple
    human_major_ms: tuple
    coverage_since_ms: int


def eligibility(s):
    values = (s.elapsed_ms, s.bot_score, s.human_score, s.bot_damage, s.human_damage, s.coverage_since_ms)
    if any(type(x) is not int for x in values):
        return 'invalid_sensor'
    if not WINDOW_START_MS <= s.elapsed_ms <= WINDOW_END_MS:
        return 'outside_window'
    if s.bot_score != 0 or not 7 <= s.human_score <= 10:
        return 'score_outside_range'
    if s.bot_damage <= 0 or s.human_damage < 0:
        return 'undefined_damage_ratio'
    # Exact inclusive 30..50% advantage relative to bot damage. No float edge.
    if not 130 * s.bot_damage <= 100 * s.human_damage <= 150 * s.bot_damage:
        return 'damage_outside_range'
    if s.coverage_since_ms < 0 or s.elapsed_ms - s.coverage_since_ms < CONTROL_WINDOW_MS:
        return 'incomplete_pickup_coverage'
    cutoff = s.elapsed_ms - CONTROL_WINDOW_MS
    for stamps in (s.bot_major_ms, s.human_major_ms):
        if any(type(t) is not int or t < 0 or t > s.elapsed_ms for t in stamps):
            return 'invalid_pickup_time'
    if any(t >= cutoff for t in s.bot_major_ms):
        return 'bot_has_major_control'
    if not any(t >= cutoff for t in s.human_major_ms):
        return 'human_has_no_recent_major'
    return 'eligible'


class OneRoll:
    def __init__(self):
        self.checked = False
        self.selected = False
        self.value = None

    def decide(self, draw):
        if not self.checked:
            value = draw()
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not 0 <= value < 1:
                raise ValueError('random draw must be in [0,1)')
            self.value = float(value)
            self.selected = value < PROBABILITY
            self.checked = True
        return self.selected
