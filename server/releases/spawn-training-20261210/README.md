# Spawn-training pilot — 10 December 2026

Source-only release overlay for the already installed F01-C test instance 28031.
Display remains v2.0.8; v2.1.1 requires owner gameplay acceptance. This is bounded
coaching, not a learned new combat model. See RECEIPT.json and the owner report.

overlay contains the six deployed replacements and the unchanged native-kill
Python helper required for standalone tests. Stock/private CFG and other live
plugins are prerequisites and intentionally excluded. Do not copy this release
over unrelated public rooms or run it as a new default installation.

The two new headers are in candidate-native. transport-bridge.patch is relative
to repository e0c6c908. It also preserves the pre-existing live gauntlet sensor
bridge missing from that Git header; this sensor was not invented in this stage.
To rebuild, apply the patch in a separate source copy and place both new headers
beside psyz_control_lab.h. Keep the complete accepted F01-C transport/minqlx
source and its licenses. New compiler: official Zig 0.13.0, GNU11, -O0 -fPIC
-target x86_64-linux-gnu.2.35 -fno-sanitize=all for the DSO; CPython 3.10.12
headers configured from the actual Linux runtime and matching libpython. Old
Docker build receipts do not certify this new compiler. Full local build inputs
and hashes are retained privately in the deployment stage.

Run the four test_*.py scripts independently. The native harness uses mock
engine structs and can run outside the engine with a C11 compiler:
`cc -std=gnu11 tests/training_native_tests.c -o /tmp/training-native -lm`.
It does not replace the real engine smoke/readiness and owner gameplay checks.

No assets, game/upstream archives, binaries, private CFG, raw logs, demos,
database or secrets are published. Retained audio clips are not relicensed here.
