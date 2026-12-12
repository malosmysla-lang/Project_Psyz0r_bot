"""Acceptance boundaries and false-positive guards for offline Red review."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from review_red_chains import analyze_rows, summarize_movement


def sample(t, **changes):
    row = dict(time_ms=t, segment=1, game_state_number=1, client=0,
               position=[0, 0, 0], velocity=[320, 0, 0], viewangles=[0, 0, 0],
               pm_type=0, health=100, armor=100, ground_entity=1022,
               weapon_id=5, events=[], observed_pov_pickups=[], upmove=0)
    row.update(changes)
    return row


def fixture(delay=2500, weapon=5):
    rows = [sample(t) for t in range(0, 1000, 25)]
    rows += [sample(1000, health=95, armor=90, velocity=[320, 0, 350],
                    ground_entity=1023, weapon_id=weapon, events=[{'kind': 'weapon_fired'}])]
    rows += [sample(t, health=95, armor=90, weapon_id=weapon) for t in range(1025, 1000 + delay, 25)]
    rows += [sample(1000 + delay, health=95, armor=190, weapon_id=weapon,
                    observed_pov_pickups=[{'kind': 'red'}])]
    return rows


class RedChainTests(unittest.TestCase):
    def test_inclusive_damage_to_red_boundary(self):
        for delay, expected in ((1999, 'faster_than_2s_chain'), (2000, 'unverified_boost_red_2_4s'),
                                (4000, 'unverified_boost_red_2_4s'), (4001, 'later_than_4s_chain')):
            with self.subTest(delay=delay):
                result = analyze_rows(fixture(delay))
                self.assertEqual(result['red_chains'][0]['classification'], expected)
                self.assertFalse(result['red_chains'][0]['self_damage_causality_verified'])

    def test_decay_and_launch_without_stack_loss_not_self_damage(self):
        for loss in (0, 1):
            rows = fixture()
            for row in rows:
                if row['time_ms'] >= 1000:
                    row['health'], row['armor'] = 100 - loss, 100 - loss
            self.assertEqual(analyze_rows(rows)['red_chains'][0]['classification'], 'no_qualifying_jump_chain')

    def test_stack_loss_without_impulse_remains_weaker_evidence(self):
        rows = fixture()
        rows[40]['velocity'][2] = 0
        result = analyze_rows(rows)['red_chains'][0]
        self.assertEqual(result['classification'], 'no_qualifying_jump_chain')
        self.assertEqual(len(result['nonboost_stack_loss_candidates']), 1)

    def test_plasma_burst_is_one_red_not_multiple_successes(self):
        rows = fixture(2500, 8)
        rows[39]['weapon_id'] = 8
        rows[39]['events'] = [{'kind': 'weapon_fired'}]
        rows[41].update(health=90, armor=80, velocity=[320, 0, 450],
                        weapon_id=8, events=[{'kind': 'weapon_fired'}])
        result = analyze_rows(rows)
        self.assertEqual(result['observed_own_red_count'], 1)
        self.assertEqual(result['classification_counts'], {'unverified_boost_red_2_4s': 1})
        self.assertEqual(result['red_chains'][0]['selected_weapon_ids'], [8])
        self.assertEqual(len(result['red_chains'][0]['candidates']), 2)

    def test_downward_red_approach_is_not_described_as_ascent(self):
        rows = fixture(2500, 8)
        for row in rows:
            if row['time_ms'] >= 1000:
                row['position'][2] = 100
        rows[-1]['position'][2] = 0
        result = analyze_rows(rows)['red_chains'][0]
        self.assertEqual(result['classification'], 'unverified_boost_red_2_4s')
        self.assertEqual(result['height_gain_damage_to_red'], -100)
        self.assertFalse(result['ascent_to_red_observed'])
        self.assertEqual(result['shot_position'], [0, 0, 100])
        self.assertEqual(result['damage_position'], [0, 0, 100])
        self.assertEqual(result['red_position'], [0, 0, 0])

    def test_gap_death_pov_and_teleport_break_old_damage_chain(self):
        for mutation in ('gap', 'death', 'pov', 'teleport', 'gamestate'):
            rows = fixture()
            if mutation == 'gap':
                rows = [r for r in rows if not 1500 <= r['time_ms'] <= 1700]
            elif mutation == 'death':
                rows[60]['health'] = 0
            elif mutation == 'pov':
                rows[60]['client'] = 1
            elif mutation == 'gamestate':
                rows[60]['game_state_number'] = 2
            else:
                rows[60]['position'][0] = 1000
            with self.subTest(mutation=mutation):
                self.assertEqual(analyze_rows(rows)['red_chains'][0]['classification'], 'no_qualifying_jump_chain')

    def test_respawn_initial_guard(self):
        rows = [r for r in fixture() if r['time_ms'] >= 750]
        self.assertEqual(analyze_rows(rows)['red_chains'][0]['classification'], 'no_qualifying_jump_chain')

    def test_verified_damage_requires_own_actor_weapon_and_context(self):
        event = dict(time_ms=1000, segment=1, game_state_number=1, attacker_client=0,
                     victim_client=0, weapon_id=5, source_verified=True, source='independent_test_fixture')
        for changes, expected in (({}, True), ({'attacker_client': 1}, False),
                                  ({'victim_client': 1}, False), ({'weapon_id': 7}, False),
                                  ({'source_verified': False}, False), ({'segment': 2}, False),
                                  ({'source': ''}, False)):
            with self.subTest(changes=changes):
                value = dict(event, **changes)
                result = analyze_rows(fixture(), verified_damage_events=[value])['red_chains'][0]
                self.assertEqual(result['self_damage_causality_verified'], expected)
                self.assertEqual(result['classification'].startswith('confirmed_'), expected)

    def test_rail_is_not_renamed_rocket(self):
        result = analyze_rows(fixture(2500, 7))['red_chains'][0]
        self.assertEqual(result['classification'], 'no_qualifying_jump_chain')
        self.assertEqual(result['selected_weapon_ids'], [])
        self.assertEqual(len(result['rail_correlations_not_rocket_jumps']), 1)

    def test_verified_fast_chain_is_causal_but_does_not_pass_strict_window(self):
        event = dict(time_ms=1000, segment=1, game_state_number=1, attacker_client=0,
                     victim_client=0, weapon_id=5, source_verified=True, source='independent_test_fixture')
        result = analyze_rows(fixture(1000), verified_damage_events=[event])['red_chains'][0]
        self.assertEqual(result['classification'], 'faster_than_2s_chain')
        self.assertTrue(result['self_damage_causality_verified'])
        self.assertFalse(result['strict_owner_criterion_satisfied'])

    def test_red_pickup_duplicate_ring_entries_count_once(self):
        rows = fixture()
        rows[-1]['observed_pov_pickups'].append({'kind': 'red'})
        self.assertEqual(analyze_rows(rows)['observed_own_red_count'], 1)

    def test_camera_angle_wrap_and_post_pmove_retakeoff(self):
        rows = [sample(0, viewangles=[359, 179, 0]),
                sample(25, ground_entity=1023, velocity=[350, 0, 270], upmove=127,
                       viewangles=[1, -179, 0]),
                sample(50, ground_entity=1023, velocity=[350, 0, -100]),
                sample(75), sample(100, ground_entity=1023, velocity=[390, 0, 270], upmove=127)]
        # Both grounded snapshots have upmove0, as with post-Pmove demo samples.
        result = summarize_movement(rows)
        self.assertEqual(len(result['jump_compatible_takeoffs']), 2)
        self.assertEqual(result['rapid_retakeoff_chains'][0]['takeoff_count'], 2)
        self.assertFalse(result['rapid_retakeoff_chains'][0]['jump_cause_verified'])
        tiny = summarize_movement(rows[:2])
        self.assertEqual(tiny['pitch_rate_abs_deg_s_p95'], 80)
        self.assertEqual(tiny['yaw_rate_abs_deg_s_p95'], 80)

    def test_chain_not_inferred_across_long_landing_or_pov_change(self):
        rows = [sample(0), sample(25, ground_entity=1023, velocity=[320, 0, 270]), sample(50)]
        rows += [sample(t) for t in range(75, 300, 25)]
        rows += [sample(300, ground_entity=1023, velocity=[320, 0, 270])]
        self.assertEqual(summarize_movement(rows)['rapid_retakeoff_chains'], [])
        rows[4]['client'] = 1
        self.assertEqual(summarize_movement(rows)['rapid_retakeoff_chains'], [])

    def test_match_clock_and_no_mutation(self):
        rows = fixture()
        before = copy.deepcopy(rows)
        meta = {'gameStates': [{'matches': [{'startTime': 500, 'endTime': 5000}]}]}
        result = analyze_rows(rows, meta)
        self.assertEqual(result['red_chains'][0]['match_elapsed_ms'], 3000)
        self.assertEqual(rows, before)

    def test_old_takeoff_not_joined_after_walking_off_ledge_and_landing(self):
        rows = [sample(t) for t in range(0, 7026, 25)]
        rows[1].update(ground_entity=1023, velocity=[320, 0, 270])
        rows[2].update(ground_entity=1023, velocity=[320, 0, -100])
        # A long walk, then a low-Vz ledge fall and landing immediately before
        # the fresh jump must not resurrect the old takeoff from seven seconds ago.
        rows[-3].update(ground_entity=1023, velocity=[320, 0, -100])
        rows[-1].update(ground_entity=1023, velocity=[320, 0, 270])
        result = summarize_movement(rows)
        self.assertEqual(len(result['jump_compatible_takeoffs']), 2)
        self.assertEqual(result['rapid_retakeoff_chains'], [])

    def test_long_airflight_does_not_link_next_jump_to_prior_takeoff(self):
        rows = [sample(0), sample(25, ground_entity=1023, velocity=[320, 0, 270])]
        rows += [sample(t, ground_entity=1023, velocity=[320, 0, -100]) for t in range(50, 1650, 25)]
        rows += [sample(1650), sample(1675, ground_entity=1023, velocity=[320, 0, 270])]
        result = summarize_movement(rows)
        self.assertEqual(len(result['jump_compatible_takeoffs']), 2)
        self.assertEqual(result['rapid_retakeoff_chains'], [])


if __name__ == '__main__':
    unittest.main()
