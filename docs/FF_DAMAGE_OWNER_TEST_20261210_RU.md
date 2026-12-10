# FF damage/control overlay — owner pilot 2026-12-10

This versioned overlay is deployed only to BIG HvB `152.228.120.208:28031`.
It preserves the accepted native F01-C binary and its canonical bot identity.
Default/legacy server source is retained; this is not a fleet rollout.

Owner confirmed: bot score exactly 0, human score 7 through 10; human total
damage 30 through 50 percent above bot total (bot damage is the denominator).
Zero bot damage has no defined ratio and does not qualify. Engine time 4:00
through 6:00; one 0.625 decision per bound match. In the last 60 game seconds
the bot took no RA/Mega and the human took at least one. Real native pickup
telemetry is required; incomplete coverage is not zero pickups.

PlayerStats.damage_dealt is the common native source. Native PlayerStats.time
reset at match start was observed and cross-checked against a native kill
timestamp. Pickup log reads are bounded and off the game thread. Pauses,
stale data, changed connection/roster and missing observations fail closed.

After a short colored line and optional existing Visor cue, conditions are
checked again before the native client command `forfeit`. A bot leaves only
after a non-aborted native result. No human is kicked; a new match/connection
cancels stale cleanup. The old 35 percent / 15-frag kick path is absent here.

Native command/result was verified in a bounded empty-of-humans BvB probe:
bot LOSE=1, QUIT=0, ABORTED=false; opponent WIN=1. The native engine may write
score -999 for a forfeit. This probe did not fake a human or force the policy
conditions. Full human acceptance and client hearing remain pending.

Owner-only `!botcompare on/off` adds stock Xaero skill 5 for observer comparison;
it never adds a third active duelist or interrupts another human duel. BvB
does not bind the FF policy. The observer records the desired bot POV.

Name `^5Psy^6z0r` preserves clean Psyz0r; v2.0.8 is a separate clan/chat label.
Character audio delivery remains the separately installed optional runtime
plugin; no QC audio, game texture, demo, database, private config or key is
included in this source release. Custom Visor 4K/portrait work is still pending.

Validation: `python tests/test_ff_damage_overlay.py` (27 tests). Runtime/archive
proof and private rollback stay in the local server-operations workspace,
outside the public repository. Restore the pre-overlay role/plugin path and
restart only the idle test service; do not roll back a live match database.
