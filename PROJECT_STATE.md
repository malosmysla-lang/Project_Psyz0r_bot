# Current task — first supplied owner video; one of three games

One supplied1440x900/~60FPS video is matched to the completed12.12 14:51:01MSK
BloodRun duel, owner17/bot7, Red12:1, Mega8:7.24522 snapshot all ownerPOV;
botPOV0. Original MP4 and demo hashes are unchanged. Service rejected the1.24GB
original due to512MiB limit; overview proxy and short high-resolution clips were
reviewed with explicitly bounded visual sampling, without audio analysis.

Three hop windows and two own RL/Red references are documented. Do not equate
the2.5s damage-to-Red interval to flight: first landing preceded pickup by1.7s.
Do not fit combat-contaminated495UPS or a global pitch sine as human movement.
Landing/action times are snapshot brackets, not exact physical key timings.

No controller fitting or deployment occurred. Two further games in this series
remain; the first two are fitting material, third is held out. Current normal
navigation still bypasses LAB-only custom strafe. User footage is excluded from
Git. [Report](docs/OWNER_VIDEO_FIRST_GAME_20261212_RU.md),
[receipt](docs/training/OWNER_VIDEO_FIRST_GAME_20261212.json).

# Historical task — offline hop/RJ/Plasma review; runtime unchanged

Owner reports that bunnyhop is still absent. The reason is verified in code:
ordinary walking returns to stock AAS before custom-strafe; the latter is
restricted to explicit empty-LAB probes. This task does not enable it or deploy
another runtime. New source is an offline analysis tool only.

Reanalyzed2313 unique Red windows from259 demos/17maps, including a fresh full
owner/Psyz0r duel12.12 11:59:30MSK (8:7, ownerRed13/botRed3). All24523 fresh
snapshots belong to owner, botPOV0. BloodRun owner references include3 fast
PG ascents; fresh game has4 fast RL ascents, all under2s. Preserve these apart
from the2–4s band. Shot+damage+impulse does not prove self-damage ownership;
causally confirmed success count remains unknown, not zero actual successes.

Offline tool16/16 and full Python204/204 pass. Next owner records3 games with
HUD and optional synchronized video; games1–2 for fitting, game3 held out.
No mouse-device input can be recovered from arrows alone. No claim of learned
controller or accepted2.0. [Report](docs/RED_CHAINS_AND_HOPS_20261212_RU.md),
[receipt](docs/training/RED_CHAINS_20261212.json).

# Current runtime — walking rewrite12.12 on BIG28031

Owner rejected b667 walking for jerking/stalls. A replacement walking candidate
was installed12.12 at11:44 MSK. Mapped native:
`bb72e64b9219d546cb2d1e66f7cb90fc024af7c746f3bfd0f204ede947d3ea7f`.
Training ready/off, displayv2.0.8, one bot and external A2S are verified.
Only28031 restarted;23 other engines, DB and higher-priority FF/combat/training
policy remain preserved. A new private rollback snapshot exists.

Normal locomotion and pitch/yaw now belong to stock AAS. V2 handles goal leases,
pickup completion, bounded physical progress recovery, accepted RJ/TP and a3s
navigation handback. Experimental banked strafe/automatic Spin no longer replace
ordinary walking; their implementations remain for explicit empty-LAB probes.
No aim/Elo or physics adjustment was applied. Forced flat pitch was removed
from ordinary movement; human-like camera acceptance is not claimed.

CTest19/19, Python188/188, Linux7/7 passed. Real paired110s warmup/navigation
trials completed; candidate moved and escaped, but the original baseline10s
stall did not reproduce, so exact blocked-case comparison is a documented gap.
Installed60s trace:14732u physical path, longest within32u1.4s, no recovery,
normal pitch−16.34..67.51 degrees. This is not a full human-duel verdict.
[Report](docs/WALK_REWRITE_20261212_RU.md), [receipt](docs/training/WALK_REWRITE_20261212.json).

The checkout still needs the verified full runtime overlay to build: canonical
control lacks the whole training bridge. Use build_walk_candidate.py only; it
preserves both real TrainingCommand calls and records the actual source hashes.
Next: owner tests normal walking/stalls first, then pitch/strafe/RJ acceptance.
Historical weekly and b667 records follow.

# Historical12.12 weekly review and earlier test-room readiness

At09:24–09:26 MSK, BIG28031 is ready with mapped Dec10 nativeb6679c0a…,
one Psyz0r, training off/native ready and displayv2.0.8. It had stopped through
sv_idleExit120; only this availability setting is now0 after new private backup.
Gameplay/physics remain g_speed320/g_gravity800, Duel10/0;21 other running
engines and the live DB are preserved. Other BOT rooms28030/28032 remain stopped.

The [weekly review](docs/WEEK_REVIEW_20261212_RU.md) covers7–12 December through
09:13 MSK: nine owner games, eight complete (bot3W/5L), one quit, nine matching
owner POV demos. No owner match after the Dec10 movement-fix installation is
present. Red45:74/Mega86:40 summarize the older recordings, not acceptance of
the current patch. Separate265 complete BvB rounds are not model training.
All293 raw server match records are retained;13 uncertain-start records are
explicitly outside verified-calendar totals.

[Strict parameters](docs/STRICT_PARAMETERS_20261212_RU.md) distinguish code,
requirements, disabled profiles and current flag/source verification. Behavior
code, aim, FF and site were not changed during this audit. Actual mouse/strafe/RJ
owner acceptance of the movement patch is still pending. Historical records follow.

# Dec10 movement installation record — BIG28031

Installed10.12 at22:16 MSK. Native SHA
`b6679c0aa7c615901830bc1370e4b00123ef6d82e2f4294169c22f504349ee7a`
is mapped in the actual game process. Training ready/mode off, displayv2.0.8,
one bot and an external A2S reply are verified. Only28031 restarted;23 other
engines, live DB, privateCFG, runner/voice base and FF policy are preserved.
Backup exists; role/drop-in changed only plugin/native path bindings.

Scope: strafe continuity/time-limited yaw, fixed burst side, V2 air-angle
boundary320, complete3-axis CmdScale preservation and bounded grounded RG hop
suppression during combat. Good360/RJ/TP priority remains; aim is unchanged.
MSVC19/19, Python188/188, Linux7/7 and isolated engine startup passed. Real
owner-duel acceptance remains pending; no all-map human-like movement is claimed.

This checkout contains the movement header delta, not the complete Dec10 native
training source. Build only through the verified overlay builder; do not deploy
the older canonical control/live-combat files over the current runtime.
[Patch](docs/MOVEMENT_FIX_20261210_RU.md), [receipt](docs/training/MOVEMENT_FIX_20261210.json).

# Historical Dec10 match review — saved server snapshots

This checkout's native source is still the earlier F01-C baseline. Separate
Dec10 server-agent evidence records display family v2.0.8 and the training
overlay native SHA7707f4684ae5fa9b34e3cb7a4e4cabc90f2267ac2d12be5943a0da07932b7d6e
on BIG28031. Do not deploy this older checkout over that release wholesale.
The saved live snapshot is dated Dec10 14:39 MSK; new SSH attempts timed out
during banner exchange, so present online status and training state are unknown.

Completed here: [all available match evidence and movement review](docs/BOT_MATCH_REVIEW_20261210_RU.md),
65 demo records (53 with intermission, 12 unconfirmed), saved 11 owner server
games (7 complete, 4 quits), and a local complete HTML table. Pools overlap.
The Dec10 training-mode implementation intentionally suppresses voluntary combat
movement without changing aim accuracy; its live on/off client test is pending.

The offline extractor now exports verified protocol91 movement components with
DLL SHA+ABI+size checks. Owner demo unchanged, 24,540 snapshots read to completion,
188 Python tests passed. No bot POV was confirmed in the 65-demo review; no raw
bot commands, OS keys or mouse deltas are claimed from the owner's POV. No
qualified clean two-jump reference was selected by the existing strict filter.

Next: explicit training status/on/off in a client, comparable clean owner/bot
movement evidence, then Red control and retaining a late lead. Accuracy targets
and gameplay changes were not applied during this evidence stage. The following
F01-C installation record remains historical.

# Historical runtime — F01C-test-20261201 / BIG HvB28031

Installed 01.12.2026 at 12:26 UTC on `152.228.120.208:28031`. Native SHA:
`67abd5f54ba0b64409cb3f364c0823dc99b836a926c7925a422d1f4781784a6f`.
Mapped ELF, exact fresh F01-C build marker, native install/command execution,
one Psyz0r, unchanged runtime flags and an external A2S reply are verified.
Only `pracc-psyz@28031.service` restarted; 23 other engines, private/home
configuration and the live database are preserved. Fresh rollback backup and
SQLite integrity check exist; no DB rollback was performed.

Scope: existing F01-C movement/Red goal ownership, bounded retry/recovery,
incoming-damage handling before takeoff, actual-time TP view turning and correct
goal-stack cleanup. Training/LAB separation and strongest stock baseline remain.
MSVC CTest 19/19 and eight Linux groups passed. Full machine-readable validation,
backup and build identity: [receipt](docs/training/F01C_RELEASE_20261201.json).

**Pending:** three real owner duels, timestamped feedback, micro fixes and
targeted rechecks. This is a test candidate; accepted 2.0, general RJ reliability,
plasma jump, hearing/projectile sensors, AIM/CONTROL/new FF and Elo are not claimed.
Existing home version labels were preserved; use native SHA and exact build
marker to attribute this candidate. No trained model is connected.

Working tree: Psyz0r-pracc-bot-v2, common Git history from b706081. Older roots,
unique source material and demos remain preserved until checked consolidation.
Read [owner-test protocol](docs/F01C_OWNER_TEST_20261201_RU.md) and
[consolidated experience](docs/PROJECT_CONSOLIDATION_20261201_RU.md).
The FIN BOT27961/27962 services were retired during the separate migration;
the following records describe their historical dates, not current endpoints.

# Historical runtime - V2.0.0-red_rj_instruction / F01-B-r1 / 19.11.2026

Training 78.17.47.29:27961 uses native SHA
4aaa449ade70b6b245c5f58de2adebef1678410307afc9a329aa1e40b8f378ac.
V2=1, RJ mask31, strafe=1, spin=1; legacy PreAlpha/replay and all lab probes=0.
Five owner-demo RJ presets, actual teleport exit to Red, circle/strafe/360 and
LG/SG acknowledgement followed by real ammo expenditure passed controlled LAB.
Four RJ results retain their r9 SHA; unchanged executor functions were checked
before r11 deployment. Natural single-point decay no longer invents combat.
Public rooms preserved; LAB restored to empty stock. Real owner duel and the
remaining V2 backlog, including plasma and trained adaptation, remain pending.
[Execution](docs/V2_F01B_EXECUTION_RU.md) / [receipt](docs/training/V2_F01B_RELEASE.json).

# Current runtime — V2.0.0-red_rj_instruction / F01-A / 19.11.2026

Training 78.17.47.29:27961 updated after fresh empty-room checks and verified local
rollback. Loaded native SHA 0a3eca6a5eae427ff8e29b8c200fb74f71d2953dc60a64b643eb8b5b69c1f637.
Engine build marker/hook, live version, Psyz0r and external Steam A2S confirmed.
Eight Linux test groups passed; Python179/179. Public FIN rooms and LAB unchanged.
PreAlpha=0, movement replay/probe=0, independent finisher=1. New movement and
learned adaptation are NOT active. See docs/V2_DEPLOYMENT_20261119_RU.md.

# Source stage before deployment — 19.11.2026

Isolated branch `codex/psyz0r-v2-red-rj`, base `1b52d27`. Current item F01,
substage A: correct target-pickup acceptance and evidence preparation. Native
regression scenarios and demo audit tests pass locally: 19 CTest + 174 Python.
Previous runtime/experimental gates were not changed; no new native deployment.

Red evidence: 267 selected demos, 265 validated dm_91 exports and two preserved
unsupported protocols. Observed target-player pickups: nekitz0r 803, AGENT 321,
PsyRoZ 9. Initial detector: 321 rocket and five plasma candidate sequences;
these are not verified self-damage or accepted robot execution. The candidate
bank retains original exemplar coordinates, not invented averaged movements.

All-map Xaero intake: 142 preserved demos exported; 130 suitable scoreboards
(75 completed, 55 incomplete/forfeit). Additional filename-only candidates are
retained separately. Never merge training data into human server rankings.

See docs/V2_0_0_RED_RJ_INSTRUCTION_RU.md and docs/Q3_LEARNING_V2_RU.md. Later
fixes, high-ground control, forced eligible combos/revenge, early probabilistic
FF and a trained opponent model are pending; they are not enabled by this stage.

# Runtime verification — 2026-10-25 (historical)

One actual SG switch confirmed, LG branch still requires match coverage. Lab returned to empty stock standby; fix temporary Python-loader errors before full evaluation. Zero of the new 1000 acceptance matches completed.

# Demo-learning stage — 2026-10-25

74 timestamp-aligned marked windows prepared; automatic accepted positive examples remain zero because annotation subject and human POV are not interchangeable. Three new plus seven existing tests pass. See docs/Q3_LEARNING_AUDIT_RU.md.

# Current stage — 2026-10-25

0.9.0-rc2 is deployed to training only, with nine passing test groups. No accepted Alpha or measured strength claim. See docs/ALPHA_101_ACCEPTANCE_RU.md for all ten open/passed boundaries.

# 2026-10-24 — 1.0.0 target, baseline reconciliation

The server/site stage is separate from bot combat. New owner requirements and contradictions: docs/owner_20261024/. Current inspected training runtime is 0.8.7 with PreAlpha=0 and several movement/combat features disabled; it has not been relabelled 1.0.0. Demos were inventoried read-only; detailed movement analysis and acceptance stages remain open.

# 2026-10-21 — 0.8.7 / overnight isolated lab

See docs/PREALPHA_087_NIGHT_RU.md. Independent per-bot direct-hit finisher added; legacy prealpha movement remains disabled. Test 27961 and private 27962 receive the verified native binary; primary 27960 is preserved. Night lab rotates enhanced Xaero/Psy, reverse seats, Psy mirror, and module-off stock control. Persistent queue, watchdog, 10s player snapshots and 60s JSON/CSV report timer added. Earlier 246 game_end events include 123 setup forfeits: 123 genuine completed matches remain after filtering. No autonomous model learning is claimed. Steam startup recovery on 27961 uses a new isolated HOME cache; fs_homepath/configs remain separate and unchanged in location. Site is frozen for this bot stage.

> Тестовая версия 0.7.8 / 19.10.2026: [разбор двух новых демок и исправления](docs/PREALPHA_0_7_8_RU.md), [Mind Map v8 — 273 правила](docs/mindmap_v8/index.html), [обновлённая аналитика](Аналитика разработки бота/index.html). Установлена на 27961 с резервной копией; combo/arrival остаются LOCAL. Старые статусы ниже относятся к своим этапам.

Серверная копия исходников, Git-дельты и evidence (две свежие дуэли + demo0000 + снимки/логи) сверена по SHA-256: /home/qlserver/psyz0r-bot/research-releases/078-20261019T183508Z-b8325fb. Квитанция: docs/training/RELEASE_078_BACKUP.json.

> Офлайн-этап 0.7.7 / 19.10.2026: [тактический разбор 500 демок](docs/TACTICAL_RESEARCH_077_RU.md), [Mind Map v7: 262 правила](docs/mindmap_v7/index.html), [локальная аналитика](Аналитика разработки бота/index.html). Новые combo/arrival политики проверены локально; работающий сервер остаётся на 0.7.6.

# 2026-10-19 — Prealpha 0.7.6 и аналитика Tabler

Подключены исправления близких застреваний и раннего ухода к RA, обновлены чат и редкий guarded-forfeit. 15/15 C++, 111/111 Python, 3/3 Linux. Smoke 65с: 10 подборов, RA1, 2 шага дебюта, 2 восстановления; LG не проверен огнём. Тест27961 обновлён, основной PID415921 сохранён. Mind Map v6:252 правила, все прежние ID сохранены; локальная Tabler-панель. Свежий разбор500 топовых и265 локальных демок. Подробности: docs/PREALPHA_0_7_6_RU.md.

# 2026-10-19 — восстановление локального проекта

Восстановлены Git-история и серверные исходники 0.7.5; сохранён отдельный снимок 5138 серверных файлов. Восстановлены оригинальные демки и инструменты анализа; профессиональный корпус восстановлен: 900/900, всего с демками владельца 1164 уникальных оригинала. Debug CTest 14/14, Python 105/105, контрольный UDT-разбор завершён. Игровой деплой не выполнялся. Ограничения восстановления и утраченные черновики: docs/RECOVERY_20261019_RU.md.

# 2026-10-19 — Mind Map v5 и LG от ног

Обновлены все графические разделы: 233 правила, сохранены 198 прежних ID; PNG 4K/100 dpi, сводка 4096×2048, полный SVG, OPML, HTML, JSON и SHA-манифест. Добавлены новые требования мести/сильного профиля, результаты 0.7.4, визуальная логика LG и отложенная WEB-панель. Проверки: полнота ID/OPML/SVG/листов, границы карточек, UTF-8, визуальный просмотр. Это выпуск документации, без нового игрового деплоя. См. docs/mindmap_v5/README.md, docs/LG_FOOTWORK_REVIEW_20261019_RU.md и docs/LOGIC_UPDATE_POLICY_RU.md.

# 2026-10-19 — требования владельца и месть перчаткой

Добавлен docs/OWNER_REQUIREMENTS_20261019_RU.md и ссылки в 15 рабочих MD. Зафиксированы сильный тестовый профиль, накопленный урон 50/100/150 без обязательного убийства, ответ в чат, добивание low HP и комбо против MG-респауна. Прежние ветки сохранены через сводку и ссылки на реестры. Это этап документации: код и сервер не изменялись, игровое исполнение новых правил не заявляется.

# 2026-10-19 - Prealpha 0.7.4 ZTN evidence and bounded resource policy

500 additional unique requested-player ZTN demos downloaded and parsed; 924 total opening windows and 129 qualified start-jump episodes audited. 48 candidate opening orders are in the native bank; static targets are valid, global optimality is unproven. Added red cooldown/reset fixes, a 1.5s stationary-route watchdog, corrected W+strafe yaw geometry, 350-UPS startup gate and initial recover/anchor/cycle resource weights. These policies do not implement complete hiding or eliminate every stall. MSVC Debug/Release14/14 and Python105/105 passed. Final 80s Xaero-5 smoke: 25 actual pickups, one major, two opening steps, one recovery; last non-reset score 1:2. Test27961 only; main PID395898 unchanged. Agent100 quota is unmet: archive has72 matching duel records, only26 new Agent demos were available. See docs/PREALPHA_0_7_4_RU.md and docs/training/PREALPHA_074_DEPLOYMENT.json.

# 2026-10-12 - Prealpha 0.7.1 Psyz0r chat connected

The isolated 27961 now runs a full Python-enabled minqlx build containing the same C++ bot hooks and loads `psyz_chat`. The plugin reuses the deployed Xaero phrasing style without its bot lifecycle: GL/HF/GG, start/end, kill reactions, limited retorts and sparse periodic chat. Stock `bot_nochat=1` remains to suppress QL spam. Per-damage gauntlet and corpse-shot sensors remain absent. Main27960 stayed PID227498. See docs/PREALPHA_0_7_1_CHAT_RU.md.

# 2026-10-12 - Prealpha 0.7.0 route strafe start

Movement corpus now has a reproducible start-jump audit: 99 non-firing two-jump starts across 100 Blood Run demos. Retail route movement performs a bounded circle-jump setup from low speed, releases jump during first flight, requests the second jump on landing, and logs each phase. Combat and damage suppress startup. Debug/Release14/14 and Python101/101 passed. Linux NOPY `976b374c...323f` is active only on 27961; smoke observed sustained phases at 320-322 UPS with no error tokens. The stopped-start live branch still needs owner playtest. See docs/PREALPHA_0_7_0_RU.md.

# 2026-10-12 - Server Xaero communication lines deployed

Only the main server's minqlx dialogue plugin changed: delayed private join greetings, one colored GL & HF per eligible bot duel, and friendly post-match lines. No Psyz0r AI, skill, combat or project source changes. The empty server restarted; active PID 226792; plugin loaded and Practice bot ready. Focused syntax/mock tests passed; owner gameplay check remains. Weapon accuracy and blowout lines wait for agreed thresholds. Full catalog: docs/server/XAERO_COMMUNICATIONS_2026-10-12_RU.md.

# 2026-10-12 - Prealpha 0.6.9 item clocks and openings deployed

Owner demo analyzed: bot4-10, red0/mega8/yellow12, LG82/346, one confirmed higher RJ. Found 3s timing horizon and 30s goal hold; connected engine item-clock registry and travel-aware major lookahead/preemption. Fixed Red Armor display versus Heavy Armor botlib query (cold-start goal area1429). Openings latch start, wait for registry, require main-gun candidate and cancel on emergency rather than mere rival stack advantage. Audit36 candidates/100 destinations valid, 32 eligible, 39 demo-covered legs and61 AAS fallbacks. Live: two full LG-Mega-RG orders; final build full Red-RG with actual red pickup at+9.1s. Engine clocks verified armor25s/Mega35s. Debug/Release14/14, Python99/99. Final SHA a29bf4da62c096c2c24bea072ee690ac86c9d900f647c0caca9c3b4502711eda. Only27961 changed. Aim calibration and other opening variants remain. See docs/PREALPHA_0_6_9_RU.md.

# 2026-10-12 - LG-first duel weapon profile

Owner weapon hierarchy applied to retail profile 0.6.7-lg1: LG240 in working horizontal range, RL170 main alternative, RG260 beyond LG range; secondary guns reduced. Adjacent integer fuzzy nodes prevent a broad transition across the medium range. Profile loaded on isolated27961 after backup; native unchanged. Local Behavior aligned with LG-first, far RG/RL and conditional safe shotgun finish. Rail-hit-to-push rule preserved as pending event integration, not claimed live. See docs/WEAPON_PRIORITY_LG1_RU.md.

# 2026-10-12 - Prealpha 0.6.7 loadout preparation deployed

Connected ammunition reserves, missing-weapon preparation and optional forward-push gate; armor damage extends grounded combat, aim targets interpolate across windows. Debug/Release 14/14 and Python99/99. Two isolated 40s duel trials (including map reload): 20 pickups, 11 preparation gates, 3 grounded-jump blocks, 8 aim-profile records, no detected ERROR/load failures. Test27961 Blood Run Duel verified; main PID unchanged. See docs/PREALPHA_0_6_7_RU.md and docs/ADDON_RUNTIME_STATUS_RU.md. Full behavior integration remains incomplete.

# 2026-10-12 - Duel Pracc Room technical-restart warnings deployed

The main server's restart plugin now sends red warnings at 15, 10, 5 and 1 minutes before its six-hour deadline and preserves the existing wait-for-duel safe point. Threshold, duplicate and missed-window tests passed. Per owner request, the empty server was restarted to load the change; systemd is active at PID 223006 and UDP 27960 is listening. Deployed plugin SHA-256: `b79aac73eb2d54472cdb63a349f80d63fc9a44485352db61fae43c4d342080f8`. Live warning delivery awaits the first scheduled countdown. See docs/server/DUEL_PRACC_ROOM_STATUS_2026-10-12_RU.md.

# 2026-10-12 - Xaero command update active after scheduled restart

Main server is active after the regular six-hour restart following the on-disk bot/plugin and Welcome update (PID 218143); room_bot load appears in logs without an import traceback. No manual restart was issued. Owner can now test `!goduel` and `!leaveme`; runtime command success remains unverified. A bot skill-5 spawn failure was logged on bloodrunintel. See docs/server/DUEL_PRACC_ROOM_STATUS_2026-10-12_RU.md.

# 2026-10-12 - Xaero end-of-duel praise proposal

End-of-duel behavior now requires a positive player compliment every completed bot duel; occasional rail/LG/rocket praise only with reliable accuracy and enough samples; finish with GG/GG WP, or a sad-bot line for a blowout. Numeric thresholds need owner approval. Documentation only; code and server unchanged. See docs/server/XAERO_JOIN_GREETING_OPTIONS_2026-10-12_RU.md.

# 2026-10-12 - Xaero duel-start greeting copy

Five duel-start text options added to the Xaero copy proposal: blue (`^4`) opening, white (`^7`) ampersand, blue closing, with abbreviated and full-word lines. Behavior is specified for one message only after an accepted bot duel starts; human-vs-human matches excluded. Text proposal only; code and server unchanged. See docs/server/XAERO_JOIN_GREETING_OPTIONS_2026-10-12_RU.md.

# 2026-10-12 - Prealpha 0.6.6 deployed on isolated 27961

Own Psyz0r weapon profile, nearby missing trinity pickup override, grounded combat and approved all-weapon aim target inputs connected. Actual accuracy calibration remains incomplete. Debug/Release 14/14; live smoke 33 pickup records, 11 aim profile records, no ERROR strings. Trial opponent removed. See docs/PREALPHA_0_6_6_RU.md.

# 2026-10-12 - Xaero join greeting copy proposal

Seven proposed Xaero join greetings are documented in English with Russian meanings. Proposed behavior: one randomized line per human join, no repeats until the set is exhausted, avoid duplicate load/map/match triggers and stagger after server Welcome. This is text only; bot code and the server were not changed. See docs/server/XAERO_JOIN_GREETING_OPTIONS_2026-10-12_RU.md.

# 2026-10-12 - Grenade zoning safety policy

C++ one-grenade permission module for Mega from GL platform and upper TP to red. Requires fresh confirmed enemy position, verified fastest approach excluding fast closure, safe demonstrated trajectory and zoning purpose; unknown safety denies. Local only, not wired to game. Debug/Release14/14. Demo-shot candidates mined separately, not asserted tactical proofs. See docs/GRENADE_ZONING_RU.md.

# 2026-10-12 - Owner approved all-weapon accuracy ranges

Authoritative config/accuracy_targets_all.json approved. MG39[37,43], SG30[23,40], GL6[2,9], RL34[28,40], LG36[32,40], RG49[40,58], PG12[10,15]. Runtime calibration incomplete; execution flag remains false. Grenade spam policy awaits owner rules. Existing live angular-error settings unchanged.

# 2026-10-12 - All-weapon accuracy proposal, both players

Computed equal player-match arithmetic means and p25-p75 across both sides, with minimum-shot filters. Seven weapons have usable samples; others remain unknown. Proposed all-weapon profile saved disabled/unapproved; existing approved PG/LG profile unchanged. No runtime edits. See docs/ALL_WEAPON_ACCURACY_RU.md.

# 2026-10-12 - Prealpha 0.6.5 deployed to isolated 27961

Grounded combat hold, nearby-item/loadout diagnostics, empty RL/LG/RG pickup priority and approved LG/PG aim-error calibration installed after backup. Debug/Release 13/13; Python99/99; native SHA7c8f96c5f4c156431337ec80611835691b6d8808781350027914bf4ad0cbe017. Full situational weapon policy, red under human pressure and respawn routing remain incomplete. See docs/PREALPHA_0_6_5_RU.md and smoke report.

# 2026-10-12 - First combat patch prepared offline

Approved accuracy targets: PG 10-16% base12; LG 33-41% base37. Added combat hold between shots, grounded jump suppression, nearby-item diagnostics, empty-trinity weapon priority and gated smooth LG/PG angular error (not calibrated match percentages). Debug/Release 13/13; Python99/99; Linux NOPY compiled. Not deployed; full weapon selection and red/spawn followups remain. See docs/COMBAT_PATCH_01_RU.md.

# 2026-10-12 - Three-demo playtest comparison

Preserved and parsed Psyz0r, Xaero and dammit recordings; exported all 100 corpus match-stat files (99 with player stats). Confirmed Psyz0r zero red, 5 Mega, shotgun 50.8% damage; server interval has 9 RL pickups, first +31.025s. Marked 7 deaths <=5s after respawn against dammit. Found firing-button-only gate for route strafe, not a full combat gate. Analysis only, no runtime changes. See docs/PLAYTEST_COMPARISON_20261012_RU.md.

# 2026-10-12 - Prealpha 0.6.4 deployed to isolated 27961

Backed up isolated native/config; installed SHA-verified 0.6.4, enabled both navigation switches. Blood Run Duel, 10min, unlimited frags, 120s overtime; only Psyz0r (stock Sarge skill5 base plus custom native overlay), no Xaero. Warmup smoke: 10 actual pickups; red at 38775ms, 2300ms after failed demo route fell back to AAS at 36475ms. One recovery, no RJ in smoke, integration errors see report. Main service unchanged. See docs/training/PREALPHA_0_6_4_SMOKE.json. New PJ/RJ candidates are not enabled actions.

# 2026-10-12 - Red boost analysis, five-second pickup window

Audited 1,416 red pickup events with 8s context and <=5s damage-to-pickup window: 700 candidate approaches, 729 rocket and 97 plasma coincidences (not unique proven self-damage jumps). Added continuity/teleport exclusions, source SHA provenance and four regression tests; Python 99/99. See docs/RED_BOOST_ANALYSIS_RU.md. No new PJ actions enabled.

# 2026-10-12 - Duel Pracc Room Xaero control commands

Server plugin and Welcome config updated on disk after timestamped backups. `!goduel` arms one practice duel for exactly one human, rejects a running match, and uses the existing one-duel lifecycle; `!leaveme` aliases the existing level-5 bot-removal command. Syntax plus 3 focused mocked cases passed. Main service PID is unchanged; commands are not yet active in the running process and no live gameplay test or restart was performed. See docs/server/DUEL_PRACC_ROOM_STATUS_2026-10-12_RU.md.

# 2026-10-12 - Duel Pracc Room square-glyph follow-up

Read-only server check after a second screenshot: ASCII-only mappool entries and mapguard formatting with standard Quake color escapes; no square exists in the stored `qcdm1` entry. The same glyph appears in separate plugin messages, but its source remains unlocalized. No server changes, runtime actions, or restart. Next diagnostic requires comparing the exact server-emitted message with client rendering and owner authorization for any live test. See docs/server/DUEL_PRACC_ROOM_STATUS_2026-10-12_RU.md.

# 2026-10-12 - Duel Pracc Room audit snapshot

Separate server-only audit snapshot is provisional. Main Quake Live service was active and enabled at inspection; no live changes or restarts were made. The infographic reports 6/18 implemented-or-confirmed, 7/18 partial, and 5/18 not started, based on equal item counts only. The welcome-square source, recent complete match reports, and full prior chat remain unresolved. This audit does not change or represent Psyz0r bot implementation readiness. See docs/server/DUEL_PRACC_ROOM_STATUS_2026-10-12.svg and docs/server/DUEL_PRACC_ROOM_STATUS_2026-10-12_RU.md.

# 2026-10-12 - Prealpha 0.6.4 offline navigation recovery

Separate bounded navigation watchdog and red-route switches; late item registry retry. Audited 1,415 red pickups, added 24 grounded approaches, cut and re-parsed 10 real clips (4 confirmed owner RJ + 6 longjump candidates). MSVC Debug/Release 13/13 each; Python 95/95; Linux NOPY built offline. NOT deployed or live verified. See docs/PREALPHA_0_6_4_RU.md.


# 2026-10-11 - Prealpha 0.6.3 repeated-map trials

Fixed NOPY VM-hook trampoline slot exhaustion across qagame reloads by recycling only successful custom VM hooks. Added guarded isolated trial runner and SHA-checked reports. Final series: 3 Duel + 2 RJ probes, 33 real pickups, 17 strafe command observations, 2 successful RJ, zero integration errors. One full rocket/yellow/Mega opening preserved from preceding 0.6.2 trial; other post-exhaustion trials rejected. MSVC Debug/Release 12/12 CTest; Python 93/93; Linux NOPY built. Experimental RJ sample 1 remains manual-only; probe reset to 0. See docs/PREALPHA_0_6_3_RU.md.


# 2026-10-11 - Prealpha 0.6.2 focused block hardening

Scope frozen to item navigation/selection, strafejump, rocketjump and existing openings. Failed demo approach now retries the same item with stock AAS before abandoning it. Real QL test: railgun collected 2225 ms after fallback; 16 actual pickups, 16 strafe command observations, no RJ in this run. Corrected pickup audits to exclude hook-install diagnostics. MSVC Debug 12/12 and Python 92/92 passed; Linux NOPY built. Status and remaining tests: docs/FOCUSED_BLOCK_STATUS_RU.md. These blocks are NOT fully complete.


# 2026-10-11 - Prealpha 0.6.1 opening overlay

36 observed Blood Run opening orders connected to the native test-only goal selector. Real match phase with VM-reload handling; actual pickup advancement, recovery/death/unavailable/timeout fallback. MSVC Debug 12/12 CTest; Python 92/92; Linux NOPY build. First live order picked yellow and Mega, then aborted unavailable third goal. All 36 variants are not live verified. See docs/PREALPHA_0_6_1_RU.md.



2026-10-11 opening audit: first 30 seconds anchored to UDT match starts; first weapon/three strategic pickups, continuity and missing-start flags. No runtime policy change. See docs/OPENINGS_RU.md. Four focused tests passed.
Prealpha follow-up: normalized native header whitespace; no executable behavior changed.

# 2026-10-11 - Prealpha 0.6: live Blood Run navigation

Native test-only QL adapter now executes item selection, observed demo approaches, bounded strafe jumps and one live-validated rocketjump. 257 approach windows / 22 destinations and 16 owner RJ observations are in the generated bank; only RJ sample 0 is autonomous-enabled after 3 live probe successes. Stock AAS and combat remain. Includes actual Touch_Item pickup evidence, target-stack synchronization, failed-route cooldown, binary pins and isolated 27961-only gating. Main 27960 untouched. See docs/PREALPHA_0_6_RU.md and docs/training/PREALPHA_0_6_VALIDATION.json. Validation: MSVC Debug 12/12 CTest, Python 84/84; Linux NOPY build and real QL observations. Full Mind map and full C++ Behavior integration are NOT complete.

# 11.10.2026 ? ?????? ???? ????????? ? Behavior

???????? verified ExactOpponentStack ? ?????????? ?????/?????/????? ? TTL; ??????? ?????????? ????? ?????? ?? ??????????????, ????? ???????? ? ?????? ????????????? ????. ??????????? ?????? ??????? ???????. MSVC Debug11/11 CTest ??????. docs/EXACT_STACK_IMPLEMENTATION_RU.md. Live HP/armor sensor ? ?????? item timer registry ??? ???????????; ??????? ?? ??????????.

# 11.10.2026 ? ?????? ??????? ???? ????????? ? ???? ?????????

???????? ??????? ?????????? ?????? item timers ? HP/armor ?????????, ??????? ??? ?????????. ??????? ?????? ???????? ????? ???????; ?????? ??????? ????????? ???????????. docs/EXACT_TIMERS_AND_STACK_RU.md ?????? ????????????, ?????, ??????? ??????? ? ??????? ?? ????????/???. ??? ???????? ?????? ???????, ?? ??? ???????????? ???????. SPEC ????????; ???/?????? ?? ??????????.

# 11.10.2026 ? ?????? ??? ?????????? ??????? ???? QL

???????? opt-in read-only native observer ???????0x2c920, ???????????? ???????????27961/mode3, fingerprint ? ???????????? SHA256-???????? ????????????. ???????? ??????? ???????????????? ????????; layout ?? ???????????, ?????????? ?????????. MSVC Debug10/10 ????? CTest ?5 Python-?????? ??????; ??????????? ???????? ?? ????????? checkout. docs/STOCK_GOAL_OBSERVER_RU.md. ???????? Linux ABI/goal identity/pickup ??? ?? ????????????, ???? ? ??????? ?? ??????????.

# 11.10.2026 ? ????????????????? ????? ? ???????? ????? ? AAS

??????? 297 ?????? QL ?? SHA256, ????????? 146 botfiles ? 79 ????????? workshop-??????. ??????? ???????? ?????? Q3/BrainWorks; ???????? ????????? ?? ??????????? ????????? ????????????????. tools/associate_demo_aas.py ?????? 17927 ???????? ?? 125 Blood Run ? AAS:841 ??????????? ???????,590 ??????????? ?????????????? ???????????????????.2392/2392 ?????? ???????? ?????????? ???????.21 Python-???? ?????? (8 ?????). docs/BOT_REUSE_AND_BLOODRUN_PLAN_RU.md ???????? ?????? ???????, ???12 ?????? Mind map, ??????? ????????????????? ? ????????? ??????? goal?mover?pickup ??????. ?????? ?? ????????? ? ??????????; C++ ? ??????? ?? ??????????.

# Аудит систем ботов — 2026-10-10

- В `docs/BOT_SYSTEMS_AUDIT_2026-10-10_RU.md` сопоставлены штатные данные/частично исследованный бинарный AI Quake Live, открытая Q3-родственная botlib архитектура, все семь Workshop PK3-наборов и отдельно ZZZ.
- Ясно разделены декларативные профили персонажей и исполняемая логика движка; собрана таблица функций/наблюдений, которые подтверждены, доступны только в Q3-источнике или пока остаются гипотезой для retail QL.
- Сводная оценка: изученность источников около 70%; пригодность демо/данных для ручной настройки около 35%; готовность полной игровой реализации около 25%. Оценки ориентировочные, критерии приведены в отчёте.
- Следующий кандидат на обсуждение — read-only наблюдение за штатной целью/командой/подбором без перехвата решений. Никакой кодирующий или игровой этап этим не разрешён.
- Изменялись только `README.md`, `CHANGELOG.md`, `PROJECT_STATE.md`, `docs/LOGIC_RECONCILIATION_RU.md` и новый документ аудита. Сборки, тесты, игровые серверы и конфигурации не запускались/не менялись.

# 10.10.2026 — локальная копия штатных файлов QL

Рядом с аналогами сохранён QL_Stock_2026-10-10:297 файлов (146 botfiles,149 AAS,2 бинарника),157061688 байт. CRC/SHA256 проверены. Состав и ограничения — docs/STOCK_BOT_RESEARCH_RU.md. Чужие файлы вне Git; основной сервер не изменён.

# 10.10.2026 — разбор штатного бота и AAS Blood Run

Декомпилирована функция выбора предметной цели qagame (0x2c920), сопоставлена с Q3. Прочитан штатный bloodrun.aas:2393 области/2723 перехода; добавлен tools/read_stock_aas.py с проверками структуры. docs/STOCK_BOT_RESEARCH_RU.md. Бинарники/псевдокод/граф локально в ignored out. Запись целей и игровое подключение не выполнены; основной сервер не изменён.

# 10.10.2026 — база100 демок Blood Run

По команде владельца с demos.quakelive.ru скачаны100 уникальных Duel dm91:191181814 байт,100 фактически bloodrun,2223271 снимок и14840 окон подходов. Введена проверка следования наблюдателя через pm_flags, свободная камера исключена. Старый пакет170 файлов проинвентаризирован;25 стандартных Blood Run разобраны,3087 дополнительных подходов; bloodrun_duel отделён. Архив9207 сохранён отдельно после отказа sanity-check HP и заменён.35 Python-тестов прошли. Реестры/SHA/инструменты в Git; сырые демки/сжатые траектории локально, вне Git. docs/BLOODRUN_CORPUS_RU.md. Это база наблюдений, не подключённое игровое обучение.

# 10.10.2026 — навигационный проход по новой команде владельца

Тест27961 снова запущен по прямой команде изучать карту. Режим3 записывает собственное движение штатного AAS-бота без подмены команд. Первый снимок:370 состояний/73.8с,212 пространственных ячеек/262 перехода; экспериментальный граф и поиск кандидатов, не проверенная live-навигация.5 тестов анализатора прошли. docs/NAVIGATION_EXPLORATION_RU.md. Приоритет — карта и пути, RJ отложены. Основной27960 не изменялся.

# 10.10.2026 — подход к ресурсам и подтверждение подбора

Добавлен ResourceApproach в C++ core: Approach/AwaitPickup/Complete/Replan, проверка собственного события, этажности, контекста и таймаута. Из ZTN извлечено11 наблюдаемых подходов к подборам; физика/геометрия не проверены, исполнение отключено. Документ docs/RESOURCE_APPROACH_MODULE_RU.md. MSVC Debug9/9 групп, Python20 тестов прошли. Сервер не запускался. Live-сенсор/связка маршрута с native остаются следующим этапом.

# 10.10.2026 — тестовый сервер остановлен по команде владельца

Контрольная лаборатория27961 завершена через quit после проверки PID/home/порта. Отсутствие процесса и UDP27961 подтверждено; основной27960 и quakelive.service работают. Лог сохранён на сервере и локально out/control_lab/stopped_control_lab.log. Обратная связь владельца: нет осмысленного ориентирования, выбора оружия и сбора ресурсов. Проверка базовых команд остаётся действительной, но не является готовностью игрового бота. Приоритет локальной разработки — карта/маршрут, оружие и подборы; не запускать новый игровой тест без команды владельца.

# 10.10.2026 — реальное управление на тестовом сервере

Новый отдельный этап по команде владельца: собран native ClientThink_real hook на изолированной копии minqlx NOPY. В игре подтверждены остановка, forward, command angles и обычный jump/landing: 50 отсчётов, docs/CONTROL_LAB_RESULT_RU.md. Координаты/скорости не подменялись. Тест27961 запущен в лабораторном режиме2, основной27960 не изменён. Прежний статус «нет никакого исполнителя» уточнён: базовый путь доказан, общий адаптер/attack/weapon/RJ ещё не готовы. Рокетджамп по демке не заявляется.

# 10.10.2026 — анализ учебной демки ZTN

Сохранена отдельная неизменённая копия демки; добавлены tools/audit_rocketjumps.py, 9 тестов и docs/training/ZTN_solo_01_rocketjumps_RU.md с JSON. 25 меток: 15 кандидатов с повышением, 1 с подбором рейлгана без повышения, 13 неудачных, 2 выстрела исключены, 1 метка без выстрела. Числа относятся к кинематическому анализу, не игровому исполнению. Параметры окон/допусков и ограничения HP явно описаны. Сервер и игровая логика не изменялись.

# Дополнение адаптации10.10.2026 — текст обработан

Создан docs/OPPONENT_ADAPTATION_SPEC_RU.md, исходник сохранён вlogic_archiveсSHA256. Уточненысовокупностьпризнаков/3окна/удержание/уверенность, читаемые привычки противслабого, борьба противсильного, подготовленнаяконтратака100/100и70–110как оценка, позиционная«Крыса», равныеразменыбеззапретафрагов, взглядпозадаче/сюрпризы. Полныйконтрольредокотдельно отобычногострогого; прежниеpressure_escape/tilt/forfeitнеудалены.

Подробностиподстройкивынесеныизспецификациисложностиводинтекст, исходные153IDсохраненыбезповторов. Описаны12QA-ADAPTсценариев/полядиагностики/параметрыбеззначений/нужныедемки. Онине реализованы и не запускались. Вконцевложенияестькомандалокальнойреализациипристаромрежиметолько-текст; задануточняющийвопрос, ответожидается. Код/config/tests/сервернеизменены. GitHuboriginотсутствует.

# Дополнение сложности10.10.2026 — только текст

Создан docs/DIFFICULTY_ADAPTATION_SPEC_RU.md: пять предварительных профилей, адаптация внутри каждого без открытия запрещённых действий, отдельные параметры семи оружий, границы качества движения/решений/контроля. L3:1–2возможныхspawntrap-эпизода, длина серии до2–3отдельно,0допустимо; частота4–5ещё не утверждена. Низкая сложность не технические сбои. Старт3/между картами±1ссогласием сохранены.

Обновлены ссылки и пробелыC13/F07–F09/I01/L01–L12 без дублирования153пунктов. Описаны11QA-сценариев, включая5×4типа соперника; код/конфиги/тесты не менялись и не запускались. Блокер usercmd, sports parser и L11Relaxed не исправлены этим текстом. Сервер не использовался. GitHub origin отсутствует.

# Текстовый аудит10.10.2026 —153 исходных пункта сверены

В docs сохранены исходная PNG A–L, два полученных задания с SHA256/датами, рабочая текстовая схема LOGIC_MAP_RU.md, LOGIC_RECONCILIATION_RU.md, таблица REQUIREMENTS_TRACEABILITY_RU.md (153 исходныхID +11 новых требований; НЕ153 реализованных функций), GAME_BASICS_SPEC_RU.md, GUIDE_AUDIT_2026-10-10_RU.md. Пять руководств прочитаны, включая обе части тайминга. В ходе работы получена папка bot logic (by nekitz0r): полныйguide153/SVG/OPML/PNGv3/PPTX/HTML/архив переписки. Неизменённая копия помещена вdocs/logic_archive/owner_package_2026-10-10, SHA256 проверены;153ID guide совпали сOPML.

Центральная цель обновлена текстом: подстройка внутри1–5, читаемые ошибки и интересные дуэли без искусственной выдачи/спасения/отказа добивать. Отмечены неподключённые counterpush/«Крыса», неполная оценка силы, чрезмерное отключение сбора Relaxed, неутверждённые числа/частоты, временные pressure exits. C1давление/контратака,C2строгий/тотальный контроль,C3честные ошибки/tilt-forfeit иC4привилегии/no-WH перечислены с предложениями без изменения кода.

Блокер: абстрактный GameInterface без retail usercmd реализации, углов/ground и арбитража stockAI; собственное состояние читается исторически подтверждённым probe. P1кандидат — серверный бот, не подключённый клиент. Сейчас только текст, SSH/сборка/игровые тесты не запускались. Test27961 остаётся остановленным по последней подтверждённой проверке09.10. Кодирование/развёртывание требуют команды. Дополнительные пробелы: взаимныеsports repliesK02/K03 отсутствуют; L11не учитывает намеренныйRelaxed отдельным флагом. GitHub origin отсутствует; этап сохраняется локальным коммитом.

# Тест завершён, изолированный экземпляр остановлен — 2026-10-09

Владелец вышел и сообщил о неудовлетворительной игре: нет чата/RJ, слабый сбор предметов/движение, преимущественно перчатка; после 20+ фрагов использовал рейл/шафт. Подробный фактологический отчёт: docs/PLAYTEST_FEEDBACK_2026-10-09_RU.md. Это тест штатного профиля, не новой C++-логики. Подтверждены bot_nochat=1 и только read-only probe plugin, command_sent=false. Логи не содержат структурированной истории Kill/Item; отзыв не подменён измерениями.

Архив console/final console/последнего probe/manifest сохранён на сервере и локально out/playtests/20261009T195453Z, SHA256 копий проверены; сырые логи в Git не включены. По окончании просмотра остановлен только test PID129743, UDP27961 больше не слушает. Основной quakelive.service active, UDP27960 работает. Следующий приоритет — доказанный исполнитель команд и полноценная телеметрия, затем подключение чата/модулей; новых игровых исправлений в этом этапе нет. GitHub origin отсутствует.

# Серверная проверка после перезапуска — 2026-10-09

По отдельной команде владельца разработка приостановлена, проверен доступ по SSH. Последний код 0.5.0, commit bc68587, загружен в отдельный /home/qlserver/psyz0r-bot/releases/bc68587; SHA256 архива 7e6b710b2bd098ea3632fc2e599712ded87c3fde1aca6c32650538df2346bb5e. GCC/C++17: все 6 тестовых программ собраны и прошли. Python: 42 теста, 5 пропущены, остальные прошли; пропуски не считаются проверенными функциями.

Изолированный экземпляр на UDP27961 продолжает работать: bloodrun/FFA, Psyz0r_bot slot0, connection_state=4, свежий probe с own_state_verified=true, command_sent=false. Бот уже присутствует, повторный addbot не отправлялся. Основной quakelive.service active, его конфигурация и штатный бот в этом этапе не изменялись. Подключение: connect 78.17.9.235:27961.

Это проверка профиля и чтения собственного состояния. Live экземпляр использует штатную логику профиля; загруженный C++ core остаётся автономной сборкой без retail usercmd executor. Новый мувмент, состояния поведения, адаптация и событийный чат в игру не подключены. Нельзя считать их проверенными этим матчем. После сообщения владельца об окончании теста остановить только изолированный экземпляр; главный сервер оставить. GitHub origin отсутствует, публикации не было.

# Текущий этап0.5 — 2026-10-09

Подробная добавка движения сохранена в docs/MOVEMENT_REQUIREMENTS_RU.md; русский гайд и аудит — docs/MOVEMENT_LEARNING_GUIDE_RU.md. Изучены доступные тексты injx/Yakumo и Markdown-копии; Delta FAQ robots-blocked, полный текст не заявляется изученным. Работа локальная, тестовый/основной сервер не изменялись. Предыдущее указание убрать тестового бота после сообщения владельца об окончании просмотра сохраняется; такого сообщения пока нет.

В общем C++ core добавлены MovementController (movement.hpp/.cpp + movement.ini) и RoutePredictor (route_prediction.hpp/.cpp + route_prediction.ini). Существующий sandbox передаёт Decision в движение, пишет movement proposals и game_command_sent=false. Контроллер требует verified собственного state/view/geometry/corridor, ограничивает время/поворот, учитывает тихий/быстрый отход, завершение waypoint и replan при ошибках/пропусках/неподтверждённом прыжке. Single/half beat — только локальная схема с externally measured Classic параметрами, не успешная распрыжка QL. Рокет/plasma/circle полноценные манёвры пока отсутствуют. RoutePredictor — ограниченная история только воспринимаемых зон, ≥3 повторения, timing tolerance, TTL/decay; не скрытое слежение и не автоматический перехват.

Расширен существующий tools/extract_movement.py: game-state эпоха, собственные stats/ammo и события выстрела. tools/demo_learning.py экспортирует чат, выделяет окна по #bot/sidecar, не пересекает death/POV/teleport/gap, отмечает остановки с role=null и неизвестные показатели. Реальная bloodrun dm_91:24551 snapshots,489 WeaponFired,один чат совпал по времени с финальным POV snapshot; #bot отсутствует, размеченных эпизодов0,кандидат остановки1. Исходный SHA сохранился. out/demo_learning/bloodrun/episodes.json. Физика в этом запуске заявлена, не измерена; net HP delta не является доказанным selfdamage.

Проверки этапа: MSVC/CMake,6/6 CTest,42/42 Python tests, реальный одно-демковый экспорт. Главный следующий блокер — native usercmd и измеренный результат; затем одиночная размеченная bloodrun пробежка/один RJ с известной физикой. Исполнительные difficulty profiles/проценты точности не включались. GitHub origin отсутствует.

# Предыдущий этап 0.4 — 2026-10-09

По последнему указанию владельца проверен тестовый экземпляр для одного игрового просмотра: процесс активен, status — Psyz0r_bot slot0, bloodrun/FFA27961, probe обновляется, основной service active. Бот пока оставлен для игры; убрать/остановить только изолированный тест после сообщения владельца об окончании. Нового развёртывания/рестарта не было. В docs/MODULES_MOVEMENT_NOTES_RU.md сохранено понимание разделения движения/стрельбы/оружия/контроля/триксов/поведения/чата. Детальная новая добавка по мувменту ещё не получена. Этот этап — документация и проверка состояния, не новые игровые механики.

Новые требования движения/стрельбы/оружия/макроигры сохранены в docs/NEW_REQUIREMENTS_RU.md; раздел 14 и все старые/новые условия объединены в docs/BOT_LOGIC_GUIDE_RU.md с аудитом статусов и границ. Разработка снова локальная, сервер в этом этапе не менялся. pressure_retreat принят как смысловое название pressure_escape без второго автомата.

Реализованы DifficultySession и config/difficulty.json: старт3, оценка полноценной дуэли, предложение±1 в диапазоне1–5, исключение forfeit/намеренного тильта/недостатка данных, явное согласие, применение только на следующей карте. Однократный вопрос встроен в существующий ChatPolicy и cooldown; при leaving вопроса нет, автозапуска/кика нет. Уровень текущего матча фиксирован. Профили исполнения предварительные, execution_enabled=false, accuracy/error=null до согласования. Сохранение уровней между рестартами процесса ещё отсутствует.

C++: прежнее автоматическое назначение FullControl при отставании заменено однократным шансом .15 против сильного в нормальном состоянии; lead_tilt_probability теперь .12 по новому ориентиру владельца. ItemMemory сохраняет подтверждённый точный таймер отдельно от наблюдаемого прогноза при включённой привилегии. Live-получение таймеров/управление/сенсоры не добавлены. Подробные новые модули и таблица ухода описаны как план, не готовы физически.

Проверки: MSVC/CMake, 4/4 CTest, 35/35 Python tests; tools/replay_difficulty.py пишет синтетическую демонстрацию в out/difficulty_trace.jsonl без команд игре. Следующий обязательный барьер — native usercmd исполнение + реальные сенсоры, затем размеченная одиночная пробежка и проверка маршрута/RJ. GitHub origin по-прежнему отсутствует.

# Предыдущий этап 0.3 — 2026-10-09

Сводный отчёт по всем требованиям и готовности сохранён в docs/STATUS_REPORT.md. Исправлена устаревшая запись README о неразвёрнутом пробнике. Текущая граница: чтение собственного состояния подтверждено в QL, политика поведения/чат проверены локально, исполнитель команд нашего ядра ещё отсутствует. Этот этап меняет только документацию; повторные игровые тесты не проводились.

Последняя проверка: выполнен map_restart на тестовом порту 27961; бот остался подключён в slot 0, собственное состояние подтверждено. Основная служба active. Тест всё ещё bloodrun/FFA на штатном AI; управление C++ ядром не заявляется.

Владелец подтвердил подключение и видимость бота. Последующий серверный status содержит только бота; активное присутствие человека ещё не подтверждено серверным снимком. Профиль/собственное состояние работают, управление C++ решениями остаётся следующим обязательным этапом.

Последняя команда владельца разрешила серверные работы: отдельный bloodrun/FFA экземпляр запущен на 78.17.9.235:27961, home /home/qlserver/psyz0r-bot/test-8469e5f. Загружен профиль Psyz0r_bot; player_info подтвердил активный slot 0, probe получает собственное состояние. В игре пока штатный AI с профилем, не наш C++ контроллер. Четыре C++ тестовые программы прошли GCC. Основной сервер и файлы штатного бота сохранены. Детали/остановка в docs/SERVER_STAGE.md. Предыдущее локальное ограничение ниже относится к завершённому этапу до новой команды.

Проверки: MSVC/CMake сборка, 4/4 CTest группы и 23/23 Python tests прошли; журнал C++ реально воспроизведён существующим ChatPolicy, только офлайн.

Работа локальная; сервер не изменялся в этом этапе. Новые реакции/pressure_escape реализованы в ядре и покрыты сценариями, чат подключён к журналу решений офлайн. Live usercmd, LOS/навигация, damage/corpse sensors и транспорт в minqlx не реализованы. Подробности и запуск: docs/EVENT_REACTIONS.md, docs/PRESSURE_ESCAPE.md.

Демки: извлечено по 24551 snapshot из bloodrun/sinister против PsyRoZ, POV nekitz0r. Match-aligned подходы: bloodrun 4 mega/2 red/18 yellow, sinister 6/7/21, всего 58. Совпали с playerStats. Суммы оригиналов сохранены; sinister PS ring потерял восемь событий неизвестного типа. Артефакты out/demo/*_movement.jsonl, *_routes.json/.csv. Следующий приоритет — ручная проверка маршрутов к Меге/арморам и map geometry, не копирование координат без навигации.

Нужно далее: согласовать окончание условий выхода pressure_escape; проверить собственные сенсоры/управление на отдельном сервере после команды владельца; добавить карты/безопасные маршруты и реакцию на отклонённую команду выстрела; определить команды жизненного цикла, сохранив штатного бота. GitHub публикация пока отсутствует, локальный Git сохраняет этап.



﻿# Состояние — 9 октября 2026

Актуальная новая папка рядом с исходной: C:/Users/user/Desktop/Quake SERVER/Project_Psyz0r_bot. Исходная PsyZ0r-bot и её вложенный проект не изменялись. Официальное имя Psyz0r_bot.

## Подтверждено локально

Последнее ограничение владельца: разработка локально, дальнейшая выгрузка и игровые тесты только по отдельной команде. До уточнения по предыдущему разрешению создан изолированный экземпляр /home/qlserver/psyz0r-bot/test-home (порт 27961, собственный профиль с namespaced includes и read-only probe). Теперь он остановлен; папка сохранена. Основная служба не перезапускалась, room_bot.py и server.cfg сверены с исходными SHA-256. Read-only плагин загрузился в тестовом экземпляре, но своего игрового состояния бота и исполнения usercmd ещё не подтвердили. Следующие изменения не загружать автоматически.

Инструкция запуска владельца проверена: run_server_x64.sh — vanilla, run_server_x64_minqlx.sh — с расширением; server.cfg содержит bot_enable=1. quakelive.service уже active, второй экземпляр не запускался. Правильный каталог и ручной запуск остановленного экземпляра записаны в docs/SERVER_STAGE.md.

MIT выбрана владельцем и добавлена в LICENSE. SSH к quake-admin работает. Версия b915d36 размещена отдельно на сервере в /home/qlserver/psyz0r-bot/releases/b915d36-20261009T150921Z; GCC сборка, две C++ группы и 11 тестов чата прошли, четыре Windows-oriented теста на Linux пропущены. Активная служба/конфиг не менялись: текущий bot state показывает human_count=1. RCON status пока без ответа; исполнение игровых команд не проверено. Подробности docs/SERVER_STAGE.md. Отсутствие ответа RCON не считается доказательством отсутствия игроков.

Подготовлена открытая разработка: локальный Git main, CHANGELOG, CONTRIBUTING, AGENTS и GitHub Actions Windows/MSVC + Python. Публикация не выполнена: origin отсутствует, целевой репозиторий и лицензия собственного кода запрошены. Чужие исходники, ресурсы, бинарники и демки исключены из Git; источники и версии сохраняются в references/manifest.json.

Актуальное обновление: реализована автономная политика трёх стилей, накопления урона/наблюдений, предметных целей, давления, расслабления, обоих тильтов и ответных corpse/gauntlet. Сдача: пробная вероятность 0.10, дефицит >=5, own score <=0, серия смертей >=3, длительность 0 до конца матча. Один выбор вероятности за матч; случайные фраги не отменяют состояние. Все действующие настройки core.ini; детали docs/BEHAVIOR_IMPLEMENTATION.md. Две группы CTest и Python-тесты прошли. Серверное исполнение всё ещё отсутствует. Ранние пункты ниже описывают предыдущий этап.

С разрешения пользователя установлены Visual Studio Build Tools 2022 17.14.41, MSVC 19.44.35229, CMake и Windows SDK 10.0.26100.0. После завершения SDK C++17 ядро, sandbox и behavior_tests успешно собраны без предупреждений. CTest проверяет десять условий; восемь Python-тестов чата прошли. Журнал out/build.log.

Пороги sandbox читаются из config/core.ini: проверено, что повышение порога пуша до 95 меняет решение сценария на hold. JSONL журнал проверен, game_command_sent=false. config/behavior.json сохраняет план будущих механик, пока не исполняется.

UDT исходники скачаны в references/uberdemotools; четыре референса скопированы из существующих материалов. URL/commits в references/manifest.json. QuakeLiveInterface повторно скачать не удалось. Чужой код не включён в C++ ядро; licenses сохранены, перед заимствованием нужен отдельный разбор.

tools/extract_one_demo.py проверен на одном dm_91: aerowalk, keFir 20 : @gZ@r 0, один gamestate. Статистика совпала с предыдущим экспортом; SHA-256 оригинала неизменен. Raw mouse/keys не подтверждены.

## Игровой этап открыт

Обязательный прототип с управлением QL ещё не готов. Нет подтверждённого чтения состояния и исполнения пяти действий на отдельном тестовом сервере. Найден retail x86-клиент Quake Live; найденный сервер quake-admin не использован. Запрошен выбор отдельного тестового окружения, ответа пока нет.

WinQLX32: player_state чтение есть, углы взгляда отсутствуют в изученном PlayerState, send_usercmd не найден. SV_ClientThink_ptr только typedef. В Q3 BOTLIB_USER_COMMAND реально вызывает SV_ClientThink, но перенос в retail QL не доказан. Анализ кода и конкретные ограничения в docs/CONTROL_AUDIT.md.

adapter/psyz_state_probe.py — не развёрнутый read-only пробник minqlx выбранного слота, проверен только синтаксис. game_interface.hpp — контракт без исполнителя. Не считать эти файлы рабочим игровым адаптером.

## Продолжение

Получить выбор отдельного тестового сервера. Проверить бинарник/ABI и путь команд штатного серверного бота. Если он недоступен, отдельно исследовать подключённый клиент; не смешивать способы. Испытания: стоящий контроль, движение, взгляд, прыжок, оружие, выстрел — с измерением состояния и остановкой между шагами.

После подтверждения управления расширять накопление стиля, таймеры, счёт, расслабление, оба тильта, corpse/gauntlet и антициклический чат по SPEC.md. Сборка и запуск — README.md. Полный построчный анализ сторонних проектов не заявлен.


## 10.10.2026 — дополнение офлайн-проработки

Контракт docs/OFFLINE_DECISION_CONTRACT_RU.md дополняет основы игры и аудит пяти источников: 24 правила и 16 запланированных сценариев. Это документация, не работающий навык. Следующий программный приоритет — подтвердить исполнение команд и измеримый результат, затем фактические правила и один маршрут/RJ; кодирование и серверные испытания отдельно. Чужие незавершённые изменения сохранены. Локальная публикация только: remote не настроен.


## 10.10.2026 — локальное кодирование предикта разрешено и начато

CombatPredictor включён в ядро: прогноз по видимым отсчётам и математическое упреждение. Проверено MSVC x64 Debug, 7/7 CTest. Это вычислительный модуль, не рабочая стрельба в Quake Live; нет geometry/splash/skill aim и live wiring. Далее геометрическая проверка и контроллер прицела/выстрела, затем связь с RoutePredictor. Точность и серверный этап отдельно согласуются. Подробности docs/COMBAT_PREDICTION_RU.md. GitHub remote отсутствует.


## 10.10.2026 — готовые локальные сборки

Debug и Release сохранены в out/msvc-x64; обе конфигурации прошли 7/7 CTest. Release стенд выдал 3 офлайн-записи, отправки игровых команд нет. Журналы out/offline-build, отчёт docs/OFFLINE_BUILD_2026-10-10_RU.md. Это сборки ядра/стендов, не серверный плагин. Следующим остаётся геометрия/контроллер прицела и подтверждение игрового исполнения. Владелец поручил гибернацию после сохранения.


## 10.10.2026 — геометрический фильтр и подготовка доставки

check_shot_path проверяет conservative SolidBox, радиус и дистанцию; unknown/stale блокируются. MSVC Debug/Release: 8/8 CTest. Это локальная геометрия, не BSP/live trace и не автопушка. VS Code открыт. GitHub malosmysla-lang доступен, репозитория пока не видно; SSH quake-admin в стандартной настройке отсутствует. Требуются URL/создание репозитория и путь к SSH профилю; сервер не менялся.


## 10.10.2026 — публикация GitHub подтверждена

Origin: https://github.com/malosmysla-lang/Project_Psyz0r_bot.git. Push main успешен; удалённый SHA fbd4abb071fd187220bc73ce2f65e7a3bd895b53 подтверждён перед записью этого отчёта. main отслеживает origin/main. Рабочие незакоммиченные материалы сохранены локально. Для сервера ещё нужен действующий SSH-профиль/доступ; загрузка не выполнена.


## 10.10.2026 — локально, GitHub и серверный release

Три места хранения подтверждены: локальный проект; origin GitHub; сервер releases/7c76f18 (архив SHA256 совпал). Linux GCC 11.4: 8/8 C++ программ прошли и sandbox выполнен, Python не запускался. SSH ключ доступен через агент, отсутствие key-файла не блокирует доступ. Основная quakelive.service active, настройки не менялись. Дальше только разработка бота: контроллер наведения и выстрела; live executor остаётся неподтверждённым.


## 10.10.2026 — общий снимок проекта

Собраны ранее незакоммиченные собственные документы и схемы. Текстовые ограничения прежних этапов — история; текущая команда владельца разрешает локальное кодирование, сборки и доставку версий. Runtime каждого модуля по-прежнему оценивается отдельно. Три копии сверяются по HEAD и контрольным суммам, правила docs/SYNC_POLICY_RU.md. Работа только над ботом, серверная служба не изменяется.


## 10.10.2026 — расширены основы дуэли

Исследование docs/DUEL_FOUNDATIONS_RESEARCH_RU.md готово. Подтверждены источники классических ориентиров; runtime использует только проверенные правила конкретного режима. Интервалы respawn→damage/death — кандидаты, а не автоматически spawntrap. Позиция атакующего и причинность spawn проверяются отдельно. Следующий блок основ — DuelContext/макрозадачи; в этом этапе код не добавлен.


## 2026-10-19 - Analytics site title

Set the dashboard header, sidebar brand, browser title and footer to the owner-approved name: Pracc Room Server. Regenerated the standalone HTML. Validation: node tests/analytics_static_checks.cjs passed. Bot runtime unchanged.


## 2026-10-19 - Seamless fixed analytics backdrop

Moved the decorative gradients to a single fixed viewport layer with no repeat. Page content scrolls over the stationary background; no scroll listeners or continuous animation are needed. Disabled the decorative layer for printing and regenerated the standalone HTML. Static dashboard and standalone-script checks passed.

## 19.10.2026 — Пре-альфа 0.7.9: разбор 200 демок и навигация

Заново извлечены 200 уникальных сохранённых оригиналов вне top500: 200/200, 127 итоговых 1v1-записей, 22 разных победителя/лидера damage, 96 доступных выбранных POV, 37 стартов (18 полных 4с). Общие таблицы победителя и лидера урона раздельные. Новые точности не объявляются достигнутой точностью бота.

Native: motion-watch при stock-командах без item-цели; одинаковое короткое ожидание на одном уровне; поля команд/цели/брони/pmtype в логах; intermission исключён из управления и восстановления. Финальный runtime только 27961, backup+SHA, основной PID 415921 сохранён. Профиль Xaero 5, чат и aim-настройки не заменялись. Первый 5-минутный матч до финального intermission-guard: 4:9 против Xaero 5, RA3/Mega3/YA2 против RA0/Mega4/YA11. Победа и устойчивый контроль не подтверждены. Финальная сборка: 30с разминки, 5 подборов, pmtype-диагностика, fatal нет.

Проверки: 17 CTest, 138 Python, 5 Linux-групп; отдельные offline/portable HTML и математика mindmap. Реальная Android/браузерная визуальная проверка недоступна. Полный отчёт docs/PREALPHA_0_7_9_RU.md.

## 19.10.2026 — Сайт и сбор матчей

Pracc Room Server BOT, два неоновых акцента, более крупный текст, фиксированный фон без стыков, анимированные графики/гистограммы/круговые диаграммы. 284 правила / 15 веток, DOM+SVG mindmap с переносом узлов, масштабом, поиском и сохранением раскладки. Сравнение текущего этапа с 0.7.6/0.7.7/0.7.8; офлайн-этап отмечен явно.

Начальный реестр: 7 матчей Psyz0r и отдельно 59 архивных Xaero. Неизвестные версии/skill/оружейные значения не выдумываются. Автообучения нет; измерение прогресса требует сопоставимых матчей одной версии/native SHA.

Read-only ZMQ-сборщик установлен отдельным user-unit на сервере, без перезапуска QL. Включён qlserver linger для фонового сборщика. Public JSON отделён от приватного буфера; Steam ID не публикуются. Реальная первая новая завершённая дуэль ещё ожидается. Локальный watcher и публикация подготовлены; итоговые квитанции добавляются отдельно. Документы: docs/MATCH_TELEMETRY_RU.md и docs/WEB_ANALYTICS_079_RU.md. Автономный HTML/ZIP собраны для телефона и пересылки; APK не требуется.
## 2026-10-19 — тестовая серия владельца
Следующие изменения выбираются по сложности и эпизодам из новых матчей. Первый кандидат — пропуск близкого нужного оружия при восстановлении. Во время серии сервер не перезапускается. Основа Xaero 5 подтверждена исходником подготовки профиля; отличие от штатного бота сохраняется из-за наших надстроек. План: docs/NEXT_ITERATION_PRIORITY_RU.md.


## 2026-10-19 — черновая анимация силуэта
Локальный SVG-спортсмен слева от H1: прыжок, ракета к release, вспышка и затухание контура 1300мс. Цикл 12с, reduced-motion, неподвижный фон без повторений. Силуэт ожидает референс владельца; публикация финального визуала после подгонки. Проверены JS syntax и analytics_static_checks; браузерная анимация визуально ещё не проверена. Runtime бота не менялся.


## 2026-10-19 — детальный персонаж и механический глаз
Черновой силуэт заменён детальным спрайтом Doom Marine; одноразовый прыжок и ракета после reload, 20 положений дуги, четыре позы, затухание рамки 1300мс и непрерывный дым после приземления. Угловая иконка — механический SVG-глаз. Пересобраны автономный HTML и ZIP; JS и dashboard checks прошли. Браузерное воспроизведение не проверено: UI поверхности недоступны. Подробности docs/HEADER_MASCOT_RU.md. Игровой runtime не менялся.


## 2026-10-19 — 30 кадров, дым и орб
Новый атлас содержит 30 поз; Canvas показывает фрагменты с индивидуальными границами без искажения пропорций. Добавлены отдача и отдельные рассеивающиеся частицы следа ракеты. Угловая иконка заменена детальным механическим орбом. Пересобраны HTML/ZIP, проверки скриптов и упаковки пройдены. Просмотр PNG выполнен; воспроизведение в браузере здесь не проверено. Игровой runtime не менялся. См. docs/HEADER_MASCOT_RU.md.


## 2026-10-19 — меню, взрыв и запуск персонажа по кнопке
Орб увеличен с 40 до 80px. Боковое меню регулируется мышью и стрелками в диапазоне 240–390px с сохранением ширины; на телефоне ручка скрыта. Заголовок выровнен с персонажем и опущен. Подсветка охватывает строки таблиц. Взрыв дополнен ударным кольцом, 18 осколками и 18 частицами дыма. Персонаж ждёт 1с после загрузки и запускается по клику/Enter/пробел; повтор доступен после завершения сцены. 30 поз прыжка ускорены с 2.4 до 2.0с; скорость ракеты и дыма сохранена. JS syntax и static dashboard/portable checks пройдены. Браузерная визуальная проверка в окружении недоступна. Runtime бота не менялся.


## 2026-10-19 — финальная правка глаза и проверка эффектов
Убраны видимая подпись и hover-подсказка персонажа; доступное имя кнопки сохранено. Механические веки орба проходят 12 положений за 420мс с паузой 6–8с, останавливаются в скрытой вкладке и при reduced-motion. Runtime-проверка сцены подтвердила запуск только по клику, все 30 поз, одну ракету, рассеивающиеся частицы, 18 осколков, удаление ракеты и готовность к повтору. Проверки автономной упаковки пройдены; визуальный просмотр в браузере недоступен. Пересобраны HTML и ZIP. Игровой runtime не менялся.


## 2026-10-20 — плотный шлейф и многослойный взрыв
Усилены факел и ореол ракеты, след заполнен 49 сохраняющимися сегментами с более долгим рассеиванием. Взрыв: 36 остывающих металлических осколков с падением, 8 отдельных огненных всплесков, 28 тяжёлых дымовых частиц и ударное кольцо. Добавлен мягкий блик глаза без изменения текущего дизайна. Runtime-check, JS syntax и проверки автономной упаковки прошли; визуальное воспроизведение в браузере не проверено. Скорость ракеты/прыжка сохранена. Runtime сервера не менялся.


## 2026-10-20 — собственный VPS и финальная струя ракеты
Скрытая полная область клика сохранена, видимая рамка и hover-подсветка персонажа удалены. Факел укорочен 85→44px, колебания уменьшены, добавлено синее ядро, свет смещён на 22px к соплу. Сайт и read-only live API размещены на http://78.17.9.235 с автозапуском и резервным архивом; внешний HTTP200 и API schema1/66 матчей проверены. На IP/домене данные берутся напрямую с VPS каждые30с. Публичный DNS 50515051.com пока NXDOMAIN; локальная запись hosts не означает регистрацию. VPN443 и игровые PID сохранены. Подробности docs/VPS_ANALYTICS_RU.md. Проверки JS/runtime/offline пройдены, браузерное воспроизведение здесь не проверено.


## 2026-10-20 — публичный коннект в шапке
Справа в шапке крупно добавлен connect 78.17.9.235:27961, кнопка копирования с HTTPS Clipboard API и HTTP fallback. Копирование включает всю команду для консоли QL. Статус описывает включённый сбор статистики без ложного заявления об автоматическом обучении. Адрес загрузки демок пока не выбран и не выдумывается. Новая вводная владельца: реализовать программный конвейер обучения; сейчас только сбор данных и ручные обновления правил, автоматическое обучение остаётся отдельной незавершённой задачей. Статические/runtime проверки пройдены; публичная VPS-страница проверена на наличие коннекта. Backup обновлён. Игровые PID429089/426895 сохранены.


## 2026-10-20 — вступительный прыжок при каждом reload
По уточнению владельца восстановлен автоматический одиночный прыжок/выстрел через 1с после загрузки спрайта на каждой новой странице. После вступления повтор по клику. Таймерного цикла нет; флаг не сохраняется между reload. Скрытая вкладка откладывает старт до возвращения; reduced-motion сохраняет неподвижный режим. Runtime-test проверил паузу, один автоматический выстрел, отсутствие самоповтора и повтор по клику. HTML/ZIP пересобраны, static checks пройдены. VPS release20261020-autojump, SHA c22b4868ff50021b9c4fcd85b218389acf6c17ec1d5ba06f5506a6a2795438ec; backup обновлён, игровые процессы не перезапускались.


## 2026-10-20 — ещё ×1.2 к скорости прыжка
Длительность прыжка 2000→1667мс, все 30 поз сохранены. Таймеры полёта, дыма, взрыва и моргания не изменены. Автовступление и повтор по клику сохранены; runtime/static проверки прошли. VPS release20261020-jump-speed, SHA81c828bb026037e0e19474caac5b24a89b1f8e7eff6941cab122dc168e07b4b4, backup обновлён. Игровой runtime не менялся.


## 2026-10-20 — клик по глазу и перезагрузка по бренду
Иконка глаза стала отдельной кнопкой моргания, текст бренда — отдельной ссылкой с reload. Исключены вложенные интерактивные элементы. Веки получили выпуклую светотень, блики, фаску и тень кромки. Автоморгание6–8с сохранено, повторные клики не накладывают сцены. Eye-actions test проверил 12 положений, расписание, защиту от наложения и раздельный reload; mascot/static checks прошли. VPS release20261020-eye-click, SHA61e6e64c392e4e1623da838a4f626f7394aad19010af1caa39e57368ce3cb79f, backup обновлён. Визуальное воспроизведение здесь не проверено, игровые процессы не менялись.


## 2026-10-20 — единый hover-коннект
Команда и копирование объединены в одну кнопку. Connect выровнен по центру; при hover/focus IP скрывается и на том же месте появляется Скопировать Connect. Копируется текст code, а не hover-подпись. HTML/ZIP обновлены, static checks пройдены. VPS release20261020-copy-hover, SHA21d1218943769a71927041aa6f1ab4726d982702dad529e1027689ec54d929ff, backup обновлён; игровой runtime не менялся.


## 2026-10-20 — первая боевая итерация 0.8.0
Разделены бот/сайт. Тренировочный конфиг основан на публичных настройках основного, изоляция сохранена; ProQ/Bot синие, room/Server белые. Psyz_presence возвращает одного Psyz0r на каждой загрузке ZTN. Native0.8.0 подключает подтверждённые LG/RG попадания к combo-policy, ограничивает невыгодный forward и разрешает близкую нужную пушку при восстановлении. Скрытый точный стек из выбора целей убран; combo использует оценку по своему урону. Skill/aim/profile не повышались. Свежие демки4:20 и0:12 сохранены; второй матч — намеренная отдача ресурсов. Из200 файлов1514 окон и808 многопушечных кандидатов, не доказанных цепочек урона. Windows17/17, Linux5групп, Python143/143. 90с smoke: 1brake,0combo-switch, fatalfalse. Комбо загружено, но успешное выполнение ещё не подтверждено. Подробности docs/PREALPHA_0_8_0_RU.md и полное ТЗ docs/OWNER_TASK_20261020_RU.md. Сайт — следующий независимый этап, без перезапуска игровой службы во время тестов.


## 2026-10-20 checkpoint
Live test remains 0.8.0; 0.8.1 compiled but NOT deployed while human testing. Known 0.8.0 map-reload hook exhaustion; pending fix and real map-transition verification documented in docs/PREALPHA_0_8_1_PENDING_RU.md. Website 0.8.0 published on VPS and Sites v14. Primary PID 429089 unchanged.

## 20.10.2026 — классические иконки и проверка тестового сервера

См. docs/OWNER_UPDATE_20261020_CLASSIC_AND_PRESSURE.md. VPS-атлас обновлён, SHA-256 проверен, игровые PID сохранены. Сервер 0.8.5 на базе Xaero; экспериментальные дебюты/replay выключены. Новое разрешение на будущий респаун записано, реализация не заявляется готовой.


## 20.10.2026 — 0.8.6

Исправлен loose-профиль, перекрывавший PK3: фактическая загрузка xaero_w.c подтверждена. Чат расширен, условный forfeit 35%, отдельный закрытый стенд 27962 запущен. 22 проверки плагинов прошли. Ограничения и исправление прежних выводов: docs/PREALPHA_086_RU.md.


## 20.10.2026 — сайт и серверы 0.8.6

VPS-сайт r6: шапка, веко, онлайн-индикатор и публичные выгрузки исправлены. Тест 27961 проверен через console socket; 27962 bot-only стенд активен. Подробности: docs/SITE_AND_SERVER_086_RU.md.

