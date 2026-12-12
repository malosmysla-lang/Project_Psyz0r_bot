"""Conservative offline Red/jump review, not a causal self-damage detector.

Snapshot HP loss cannot identify an attacker. Optional verified_damage_events
must be independent records with time_ms, segment, game_state_number,
attacker_client, victim_client, weapon_id, source_verified=True and source.
Only matching own RL/PG records can turn a temporal candidate into a confirmed
owner-criterion chain. This tool neither creates nor validates such records.
"""
import argparse
from collections import Counter, deque
import gzip
import json
import math
from pathlib import Path

WEAPONS = {5: 'rocket_launcher', 8: 'plasma_gun', 7: 'railgun'}
CONTEXT = ('segment', 'game_state_number', 'client')


def active(row):
    return row.get('pm_type') == 0 and (row.get('health') or 0) > 0


def continuous(a, b):
    return (active(a) and active(b) and all(a.get(k) == b.get(k) for k in CONTEXT)
            and 0 < b['time_ms'] - a['time_ms'] <= 100
            and math.dist(a['position'], b['position']) <= 256)


def percentile(values, q):
    if not values:
        return None
    ordered = sorted(values)
    return round(ordered[int((len(ordered) - 1) * q)], 3)


def wrapped_delta(a, b):
    return (b - a + 180) % 360 - 180


def summarize_movement(rows):
    """Observed takeoffs, not asserted bunnyhop cause or physical mouse input."""
    speeds, yaw_rates, pitch_rates, takeoffs, chains = [], [], [], [], []
    previous, landed, flight_start, current_chain = None, None, None, []
    active_samples = continuous_samples = 0

    def finish_chain():
        nonlocal current_chain, landed, flight_start
        if len(current_chain) >= 2:
            chains.append(current_chain)
        current_chain, landed, flight_start = [], None, None

    for row in rows:
        if active(row):
            active_samples += 1
            speeds.append(math.hypot(*row['velocity'][:2]))
        linked = previous is not None and continuous(previous, row)
        if linked:
            continuous_samples += 1
            dt = (row['time_ms'] - previous['time_ms']) / 1000
            yaw_rates.append(abs(wrapped_delta(previous['viewangles'][1], row['viewangles'][1])) / dt)
            pitch_rates.append(abs(wrapped_delta(previous['viewangles'][0], row['viewangles'][0])) / dt)
            air_before = previous.get('ground_entity') == 1023
            air_now = row.get('ground_entity') == 1023
            # A hop-compatible link needs a landing from the preceding eligible
            # launch, not merely the last landing after any intervening ledge fall.
            if flight_start is not None and row['time_ms'] - flight_start > 1500:
                finish_chain()
            if air_before and not air_now:
                if flight_start is not None:
                    landed, flight_start = row['time_ms'], None
                else:
                    finish_chain()
            if not air_before and not air_now and landed is not None and row['time_ms'] - landed > 200:
                finish_chain()
            if not air_before and air_now and row['velocity'][2] <= 100:
                finish_chain()
            elif not air_before and air_now:
                event = dict(time_ms=row['time_ms'], client=row['client'],
                             segment=row.get('segment'), game_state_number=row.get('game_state_number'),
                             speed_xy=round(math.hypot(*row['velocity'][:2]), 3),
                             velocity_z=round(row['velocity'][2], 3),
                             recorded_upmove=row.get('upmove'), cause_verified=False)
                takeoffs.append(event)
                if landed is not None and current_chain and 0 <= row['time_ms'] - landed <= 200:
                    current_chain.append(event)
                else:
                    finish_chain()
                    current_chain = [event]
                landed, flight_start = None, row['time_ms']
        else:
            finish_chain()
        previous = row
    finish_chain()
    return dict(active_samples=active_samples, continuous_sample_pairs=continuous_samples,
                speed_xy_p50=percentile(speeds, .5), speed_xy_p95=percentile(speeds, .95),
                speed_xy_p99=percentile(speeds, .99),
                yaw_rate_abs_deg_s_p50=percentile(yaw_rates, .5),
                yaw_rate_abs_deg_s_p95=percentile(yaw_rates, .95),
                pitch_rate_abs_deg_s_p50=percentile(pitch_rates, .5),
                pitch_rate_abs_deg_s_p95=percentile(pitch_rates, .95),
                jump_compatible_takeoffs=takeoffs,
                rapid_retakeoff_chains=[dict(start_ms=c[0]['time_ms'], end_ms=c[-1]['time_ms'],
                                             takeoff_count=len(c), takeoffs=c,
                                             jump_cause_verified=False) for c in chains],
                raw_mouse_or_physical_keys_available=False,
                hop_chain_heuristic=dict(max_eligible_flight_ms=1500, max_grounded_retakeoff_ms=200,
                                         min_takeoff_vertical_velocity_exclusive=100),
                note='Snapshot-sampled ground/air transitions; pads or damage can also launch a player. '
                     'Chains require each observed intervening flight <=1500ms, no low-Vz ledge fall, '
                     'and retakeoff <=200ms after its own landing; these are heuristics, not proof of bunnyhops. '
                     'Missing landing samples can hide hops. Rates are camera angles, not mouse deltas.')


def _clock(metadata, row):
    if not metadata:
        return None
    gs = metadata.get('gameStates', [])
    index = row.get('game_state_number', 0) - 1
    matches = gs[index].get('matches', []) if 0 <= index < len(gs) else []
    match = next((m for m in matches if m['startTime'] <= row['time_ms'] <= m['endTime']), None)
    return row['time_ms'] - match['startTime'] if match else None


def _verified_events(events, row, run_start):
    matches = []
    for event in events:
        if (event.get('source_verified') is not True or not event.get('source') or
                event.get('attacker_client') != row['client'] or
                event.get('victim_client') != row['client'] or
                event.get('weapon_id') not in (5, 8) or
                any(event.get(k) != row.get(k) for k in ('segment', 'game_state_number'))):
            continue
        delta = row['time_ms'] - event['time_ms']
        if 0 <= delta <= 4500 and event['time_ms'] - run_start >= 500:
            matches.append(dict(time_ms=event['time_ms'], delta_to_red_ms=delta,
                                weapon_ids=[event['weapon_id']],
                                damage_position=event.get('position'),
                                height_gain_damage_to_red=(row['position'][2] - event['position'][2]
                                                           if event.get('position') is not None else None),
                                ascent_to_red_observed=(row['position'][2] - event['position'][2] > 8
                                                        if event.get('position') is not None else None),
                                self_damage_causality_verified=True,
                                evidence_kind='independently_verified_self_damage'))
    return matches


def analyze_rows(rows, metadata=None, verified_damage_events=None):
    """Classify each observed own Red once; retain all candidate timing evidence.

    Ordinary overstack decay (only <=1 HP/armor point per component) is excluded.
    This can miss very small plasma self-damage and is not proof of no attempt.
    """
    rows = list(rows)
    verified_damage_events = verified_damage_events or []
    history, results = deque(), []
    previous, run_start = None, None
    for row in rows:
        if previous is None or not continuous(previous, row):
            history.clear()
            run_start = row['time_ms']
        history.append(row)
        while history and row['time_ms'] - history[0]['time_ms'] > 5000:
            history.popleft()
        if active(row) and any(p.get('kind') == 'red' for p in row.get('observed_pov_pickups', [])):
            points, candidates, nonboost, rails = list(history), [], [], []
            shots = [r for r in points if r.get('weapon_id') in WEAPONS and
                     any(e.get('kind') == 'weapon_fired' for e in r.get('events', []))]
            for a, b in zip(points, points[1:]):
                delta = row['time_ms'] - b['time_ms']
                if not 0 <= delta <= 4500 or b['time_ms'] - run_start < 500:
                    continue
                if any(r.get(k) is None for r in (a, b) for k in ('health', 'armor')):
                    continue
                hp_loss, armor_loss = a['health'] - b['health'], a['armor'] - b['armor']
                if hp_loss <= 1 and armor_loss <= 1:
                    continue
                linked_shots = [s for s in shots if 0 <= b['time_ms'] - s['time_ms'] <= 300]
                if not linked_shots:
                    continue
                impulse = any(y['velocity'][2] > 200 and y['velocity'][2] - x['velocity'][2] > 80
                              for x, y in zip(points, points[1:])
                              if abs(y['time_ms'] - b['time_ms']) <= 150)
                weapons = sorted({s['weapon_id'] for s in linked_shots})
                item = dict(time_ms=b['time_ms'], delta_to_red_ms=delta,
                            hp_loss=hp_loss, armor_loss=armor_loss,
                            damage_position=list(b['position']),
                            shot_position=list(max(linked_shots, key=lambda s: s['time_ms'])['position']),
                            red_position=list(row['position']),
                            height_gain_damage_to_red=round(row['position'][2] - b['position'][2], 3),
                            ascent_to_red_observed=row['position'][2] - b['position'][2] > 8,
                            weapon_ids=[w for w in weapons if w in (5, 8)],
                            shot_times_ms=sorted({s['time_ms'] for s in linked_shots}),
                            upward_impulse_observed=impulse,
                            self_damage_causality_verified=False,
                            evidence_kind='shot_stack_loss_impulse_candidate' if impulse else 'shot_stack_loss_only')
                if item['weapon_ids']:
                    (candidates if impulse else nonboost).append(item)
                if 7 in weapons:
                    rails.append(dict(time_ms=b['time_ms'], delta_to_red_ms=delta,
                                      weapon_id=7, self_damage_causality_verified=False))
            verified = _verified_events(verified_damage_events, row, run_start)
            strict_verified = [c for c in verified if 2000 <= c['delta_to_red_ms'] <= 4000]
            strict_candidates = [c for c in candidates if 2000 <= c['delta_to_red_ms'] <= 4000]
            fast = ([c for c in verified if 0 <= c['delta_to_red_ms'] < 2000] or
                    [c for c in candidates if 0 <= c['delta_to_red_ms'] < 2000])
            late = ([c for c in verified if c['delta_to_red_ms'] > 4000] or
                    [c for c in candidates if c['delta_to_red_ms'] > 4000])
            if strict_verified:
                classification, selected = 'confirmed_self_damage_red_2_4s', strict_verified
            elif strict_candidates:
                classification, selected = 'unverified_boost_red_2_4s', strict_candidates
            elif fast:
                classification, selected = 'faster_than_2s_chain', fast
            elif late:
                classification, selected = 'later_than_4s_chain', late
            else:
                classification, selected = 'no_qualifying_jump_chain', []
            representative = min(selected, key=lambda c: c['delta_to_red_ms']) if selected else {}
            results.append(dict(red_time_ms=row['time_ms'], match_elapsed_ms=_clock(metadata, row),
                                red_position=list(row['position']),
                                representative_damage_time_ms=representative.get('time_ms'),
                                damage_position=representative.get('damage_position'),
                                shot_position=representative.get('shot_position'),
                                height_gain_damage_to_red=representative.get('height_gain_damage_to_red'),
                                ascent_to_red_observed=representative.get('ascent_to_red_observed'),
                                client=row['client'], segment=row.get('segment'),
                                game_state_number=row.get('game_state_number'),
                                classification=classification,
                                self_damage_causality_verified=bool(selected) and all(
                                    c['self_damage_causality_verified'] for c in selected),
                                strict_owner_criterion_satisfied=bool(strict_verified),
                                selected_damage_times_ms=sorted({c['time_ms'] for c in selected}),
                                selected_weapon_ids=sorted({w for c in selected for w in c['weapon_ids']}),
                                selected_delays_ms=sorted({c['delta_to_red_ms'] for c in selected}),
                                candidates=candidates, independently_verified_damage=verified,
                                nonboost_stack_loss_candidates=nonboost,
                                rail_correlations_not_rocket_jumps=rails))
        previous = row
    return dict(schema_version=1, criterion=dict(min_delay_ms=2000, max_delay_ms=4000,
                                                inclusive=True, allowed_weapon_ids=[5, 8]),
                observed_own_red_count=len(results),
                classification_counts=dict(Counter(r['classification'] for r in results)),
                red_chains=results, movement=summarize_movement(rows),
                limits=['Snapshot stack loss does not identify attacker or projectile owner.',
                        'Shot correlation and launch impulse are candidates, not verified self-damage.',
                        'Only independently verified own damage can satisfy the strict causal criterion.',
                        'No candidate means no qualifying evidence, not proof no jump was attempted.',
                        'Only continuous alive normal-PM POV spans, with 500ms initial guard, are eligible.',
                        'A Red is counted once; multiple plasma shots do not create multiple successful Reds.'])


def load_rows(path):
    opener = gzip.open if path.suffix.lower() == '.gz' else open
    with opener(path, 'rt', encoding='utf-8-sig') as source:
        return [json.loads(line) for line in source if line.strip()]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshots', type=Path)
    parser.add_argument('--metadata', type=Path)
    parser.add_argument('--verified-damage-events', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new output path; existing outputs are preserved')
    if args.output.resolve() in {p.resolve() for p in
                                 (args.snapshots, args.metadata, args.verified_damage_events) if p}:
        parser.error('Output must not replace an input')
    metadata = json.loads(args.metadata.read_text(encoding='utf-8-sig')) if args.metadata else None
    events = json.loads(args.verified_damage_events.read_text(encoding='utf-8-sig')) if args.verified_damage_events else []
    result = analyze_rows(load_rows(args.snapshots), metadata, events)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as target:
        json.dump(result, target, indent=2)
    print(json.dumps({k: result[k] for k in ('observed_own_red_count', 'classification_counts')}))


if __name__ == '__main__':
    main()
