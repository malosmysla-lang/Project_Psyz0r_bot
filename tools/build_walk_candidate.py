"""Offline walk-rewrite build on the verified b667 movement native.

Worker freeze requires V2, walk-helper and canonical control-header SHA values.
Only a NEW checkout/out directory is written. The real training-enabled control
bridge is patched by exact semantic anchors; canonical control is never copied
over it. Native, trainer pin and identity-registry payload only; no deployment.
"""
from __future__ import annotations

import argparse
import ast
import base64
from datetime import datetime, timezone
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import sys

import build_movement_candidate as previous


CHECKOUT = Path(__file__).resolve().parents[1]
BASE_DIR = CHECKOUT / "out/movement-fix-20261210/build-r2"
REFERENCE = BASE_DIR / "source"
BASELINE = "b6679c0aa7c615901830bc1370e4b00123ef6d82e2f4294169c22f504349ee7a"
EXPECTED_MODULES = {
    "pracc_psyz_training.py": "5740c5e9f3b8b0cc3f366a774b0f7564c24cf0fbefdc11bb3b8fdd2deb1af4e9",
    "pracc_psyz_identity.py": "f471f7a20a3a774d42b2259a1e2216ccf1930dc89ba2977e7e6d5f5fab51fcfd",
}
WALK_NAME = "psyz_v2_walk.h"
sha, require, run = previous.sha, previous.require, previous.run


def read_json(path):
    raw = Path(path).read_bytes()
    return json.loads(raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"))


def verify_reference():
    proof = read_json(BASE_DIR / "BUILD_PROOF.json")
    binary = BASE_DIR / "minqlx_psyz_movement_candidate.so"
    require(proof["sha256"] == BASELINE and sha(binary) == BASELINE, "b667_native_baseline_changed")
    expected = proof["source_sha256"]
    found = {p.relative_to(REFERENCE).as_posix() for p in REFERENCE.rglob("*")
             if p.is_file() and p.suffix in (".c", ".h")}
    require(len(expected) == 54 and found == set(expected), "b667_54_source_file_set_changed")
    for name, value in expected.items():
        require(sha(REFERENCE / name) == value, "b667_source_changed:" + name)
    require(WALK_NAME not in expected, "walk_helper_already_in_reference")
    return expected


def once(text, old, new):
    require(text.count(old) == 1, "control_anchor_not_unique")
    return text.replace(old, new, 1)


def transplant_control(raw):
    """Apply ONLY entry capture/Begin, audit-source and two post-training Finals."""
    text = raw.decode("utf-8")
    newline = "\r\n" if "\r\n" in text else "\n"
    require(not (newline == "\r\n" and "\n" in text.replace("\r\n", "")), "mixed_control_newlines")
    text = text.replace("\r\n", "\n")
    require("Psyz_V2CommandBegin(ent);" not in text and "Psyz_V2CommandFinal(ent);" not in text,
            "control_hooks_already_installed")
    require("original_command" not in text, "control_capture_name_already_present")
    finisher = ("    /* Independent finisher never enables legacy route/aim overrides. Per-bot state also supports lab mirrors. */\n"
                "    Psyz_Finish087Command(ent);")
    entry = ("    usercmd_t original_command;\n"
             "    memset(&original_command,0,sizeof(original_command));\n"
             "    if(ent && ent->client)original_command=ent->client->pers.cmd;\n"
             "    Psyz_V2CommandBegin(ent);\n")
    text = once(text, finisher, entry + finisher)
    text = once(text, "        usercmd_t stock_command=*cmd;", "        usercmd_t stock_command=original_command;")
    pattern = re.compile(r"(?m)^([ \t]*)Psyz_TrainingCommand\(ent\);[ \t]*$")
    require(len(pattern.findall(text)) == 2, "real_training_bridge_must_have_two_calls")
    text, count = pattern.subn(lambda m: m[1] + "Psyz_TrainingCommand(ent);\n" +
                              m[1] + "Psyz_V2CommandFinal(ent);", text)
    require(count == 2 and text.count("Psyz_TrainingCommand(ent);") == 2 and
            text.count("Psyz_V2CommandFinal(ent);") == 2 and text.count("Psyz_V2CommandBegin(ent);") == 1,
            "training_or_command_hook_count_changed")
    require(text.index("original_command=ent->client->pers.cmd") < text.index("Psyz_V2CommandBegin(ent);") <
            text.index("Psyz_Finish087Command(ent);"), "entry_capture_order_invalid")
    require("Psyz_TrainingCommand(ent);\n        Psyz_V2CommandFinal(ent);\n        usercmd_t overlay_command=*cmd;\n        psyz_real_think(ent);" in text,
            "normal_final_must_follow_training_before_overlay_and_think")
    require("Psyz_TrainingCommand(ent);\n        Psyz_V2CommandFinal(ent);\n        psyz_real_think(ent); return;" in text,
            "guard_final_must_follow_training_before_think")
    return text.replace("\n", newline).encode("utf-8")


def verify_canonical_intent(path, expected_sha):
    require(sha(path) == expected_sha, "canonical_control_freeze_sha_mismatch")
    text = path.read_text(encoding="utf-8")
    require(text.count("Psyz_V2CommandBegin(ent);") == 1 and text.count("Psyz_V2CommandFinal(ent);") == 2,
            "canonical_begin_final_intent_not_frozen")
    require(text.index("original_command=ent->client->pers.cmd") < text.index("Psyz_V2CommandBegin(ent);") <
            text.index("Psyz_Finish087Command(ent);"), "canonical_capture_order_invalid")
    require("usercmd_t stock_command=original_command;" in text, "canonical_audit_source_not_pre_finish")


def runtime_modules(path):
    snapshot = read_json(path)
    require(snapshot.get("host") == "152.228.120.208" and snapshot.get("port") == 28031, "runtime_snapshot_wrong_room")
    require(len(snapshot.get("native", [])) == 1 and snapshot["native"][0].get("sha256") == BASELINE,
            "runtime_snapshot_not_b667")
    sources = snapshot.get("public_sources_base64", {})
    require(set(sources) == set(EXPECTED_MODULES), "runtime_snapshot_public_source_set")
    modules = {}
    for name, expected in EXPECTED_MODULES.items():
        data = base64.b64decode(sources[name], validate=True)
        require(hashlib.sha256(data).hexdigest() == expected, "runtime_module_baseline_changed:" + name)
        ast.parse(data.decode("utf-8"), feature_version=(3, 10))
        modules[name] = data
    return modules, snapshot.get("checked_utc")


def update_metadata(modules, new_sha):
    require(re.fullmatch(r"[0-9a-f]{64}", new_sha) and new_sha != BASELINE, "invalid_walk_candidate_sha")
    training = modules["pracc_psyz_training.py"].decode("utf-8")
    identity = modules["pracc_psyz_identity.py"].decode("utf-8")
    tree = ast.parse(training, feature_version=(3, 10))
    assignments = [n for n in tree.body if isinstance(n, ast.Assign) and any(
        isinstance(t, ast.Name) and t.id == "EXPECTED_NATIVE_SHA" for t in n.targets)]
    require(len(assignments) == 1 and ast.literal_eval(assignments[0].value) == BASELINE,
            "trainer_not_pinned_to_b667")
    node = assignments[0]
    require(node.lineno == node.end_lineno, "trainer_pin_assignment_multiline")
    line = training.splitlines(keepends=True)[node.lineno - 1]
    require(line.count(BASELINE) == 1, "trainer_pin_not_exact")
    training = training.replace(line, line.replace(BASELINE, new_sha, 1), 1)
    itree = ast.parse(identity, feature_version=(3, 10))
    assignments = [n for n in itree.body if isinstance(n, ast.Assign) and any(
        isinstance(t, ast.Name) and t.id == "BUILDS" for t in n.targets)]
    require(len(assignments) == 1, "identity_build_registry_missing")
    registry = ast.literal_eval(assignments[0].value)
    require(BASELINE in registry and new_sha not in registry, "identity_build_baseline_or_duplicate")
    family = registry[BASELINE]
    maps = [ast.literal_eval(n) for n in ast.walk(itree) if isinstance(n, ast.Dict) and all(
        isinstance(k, ast.Constant) and isinstance(v, ast.Constant) for k, v in zip(n.keys, n.values))]
    require(any(m.get(family) == "v2.0.8" for m in maps), "identity_family_display_not_v208")
    newline = "\r\n" if "\r\n" in identity else "\n"
    anchor = "BUILDS = {" + newline
    identity = once(identity, anchor, anchor + "    " + repr(new_sha) + ": " + repr(family) + "," + newline)
    updated = {"pracc_psyz_training.py": training.encode("utf-8"), "pracc_psyz_identity.py": identity.encode("utf-8")}
    for data in updated.values():
        ast.parse(data.decode("utf-8"), feature_version=(3, 10))
    return updated, family


def build(args):
    frozen = {"psyz_v2.h": args.expected_header_sha, WALK_NAME: args.expected_walk_sha,
              "psyz_control_lab.h": args.expected_control_sha}
    for name, value in frozen.items():
        require(re.fullmatch(r"[0-9a-f]{64}", value or ""), "all_three_worker_freeze_shas_required")
        require(sha(CHECKOUT / "adapter/native" / name) == value, "frozen_worker_source_changed:" + name)
    require(re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", args.label), "invalid_walk_build_label")
    verify_canonical_intent(CHECKOUT / "adapter/native/psyz_control_lab.h", args.expected_control_sha)
    reference = verify_reference()
    require(args.expected_header_sha != reference["psyz_v2.h"], "v2_rewrite_header_unchanged")
    compiler, sdk, pins = previous.pin_compiler_and_sdk()
    modules, snapshot_time = runtime_modules(args.runtime_before)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    out_root = (CHECKOUT / "out").resolve()
    output = args.output.resolve() if args.output else out_root / ("walk-candidate-" + stamp)
    require(output.is_relative_to(out_root) and output != out_root, "new_output_must_be_inside_checkout_out")
    output.mkdir(parents=True, exist_ok=False)
    source = output / "source"
    shutil.copytree(REFERENCE, source, symlinks=True)
    for name in ("psyz_v2.h", WALK_NAME):
        shutil.copy2(CHECKOUT / "adapter/native" / name, source / name)
        require(sha(source / name) == frozen[name], "copied_worker_header_sha_mismatch:" + name)
    control_before = (source / "psyz_control_lab.h").read_bytes()
    control_after = transplant_control(control_before)
    (source / "psyz_control_lab.h").write_bytes(control_after)
    actual = {p.relative_to(source).as_posix(): sha(p) for p in source.rglob("*")
              if p.is_file() and p.suffix in (".c", ".h")}
    changed = sorted(name for name, value in reference.items() if actual.get(name) != value)
    require(changed == ["psyz_control_lab.h", "psyz_v2.h"] and set(actual) - set(reference) == {WALK_NAME},
            "native_changes_outside_v2_walk_and_control_bridge")
    bridge_patch = "".join(difflib.unified_diff(control_before.decode("utf-8").splitlines(True),
        control_after.decode("utf-8").splitlines(True), fromfile="b667/psyz_control_lab.h", tofile="walk/psyz_control_lab.h"))
    (output / "CONTROL_BRIDGE.patch").write_text(bridge_patch, encoding="utf-8", newline="")
    sdk_copy = output / "python-sdk"
    shutil.copytree(sdk, sdk_copy, symlinks=True)
    require(sha(sdk_copy / "lib/libpython3.10.so.1.0") == previous.LIBPY_SHA and
            sha(sdk_copy / "include/pyconfig.h") == previous.PYCONFIG_SHA, "copied_sdk_changed")
    environment = os.environ.copy()
    environment["ZIG_GLOBAL_CACHE_DIR"] = str(output / "compiler-cache")
    environment["ZIG_LOCAL_CACHE_DIR"] = str(output / "compiler-cache-local")
    log = output / "BUILD.log"
    common = [compiler, "cc", "-target", "x86_64-linux-gnu.2.35", "-m64", "-fPIC", "-std=gnu11",
              "-O0", "-fno-sanitize=all", "-I" + str(sdk_copy / "include"), '-DMINQLX_VERSION="' + args.label + '"']
    objects = []
    for i, member in enumerate(previous.MEMBERS):
        target = output / (Path(member).stem + ".o")
        run(common + ["-c", source / member, "-o", target], source, environment, log)
        objects.append(target)
        print(json.dumps({"phase": "compiled", "unit": member, "count": i + 1, "total": len(previous.MEMBERS)}), flush=True)
    artifact = output / "minqlx_psyz_walk_candidate.so"
    run([compiler, "cc", "-target", "x86_64-linux-gnu.2.35", "-shared", "-fPIC", "-fno-sanitize=all", "-o", artifact,
         *objects, sdk_copy / "lib/libpython3.10.so.1.0", "-ldl", "-lm", "-pthread"], source, environment, log)
    raw = artifact.read_bytes()
    require(raw[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", raw, 16) == (3, 62), "walk_artifact_not_linux_x64_DSO")
    candidate_sha = sha(artifact)
    require(candidate_sha != BASELINE, "walk_native_unchanged")
    tests = previous.compile_linux_tests(output, source, compiler, environment, log) if not args.skip_linux_tests else []
    for name, value in frozen.items():
        require(sha(CHECKOUT / "adapter/native" / name) == value, "worker_changed_during_build:" + name)
    require(all(sha(source / name) == value for name, value in actual.items()), "candidate_sources_changed_during_build")
    verify_reference()
    updated, family = update_metadata(modules, candidate_sha)
    payload = output / "payload"
    (payload / "native").mkdir(parents=True)
    (payload / "plugins").mkdir()
    shutil.copy2(artifact, payload / "native/minqlx_psyz_f01b_transport.so")
    for name, value in updated.items():
        (payload / "plugins" / name).write_bytes(value)
    manifest = {"kind": "walk_candidate_not_deployed", "fixed_host": "152.228.120.208", "fixed_port": 28031,
        "baseline_native_sha256": BASELINE, "candidate_native_sha256": candidate_sha,
        "runtime_snapshot_checked_utc": snapshot_time, "snapshot_is_not_deployment_preflight": True,
        "runtime_display_version": "v2.0.8", "identity_family_reused": family,
        "files": {p.relative_to(payload).as_posix(): sha(p) for p in payload.rglob("*") if p.is_file()},
        "expected_before_plugins": EXPECTED_MODULES,
        "configuration_files_in_payload": False, "database_files_in_payload": False,
        "private_values_in_payload": False, "deployed": False,
        "branch_source_note": "Canonical checkout does not contain the whole accepted training bridge; build overlays narrow hooks onto the verified b667 runtime source, preserving both real TrainingCommand calls. Public proof must retain this distinction.",
        "deployment_guard": "Freshly verify b667, both exact metadata baselines and unchanged FF/voice/accuracy/private CFG; never overwrite full runtime from canonical checkout."}
    (output / "PAYLOAD_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    proof = {"status": "walk_candidate_built_not_deployed", "created_utc": datetime.now(timezone.utc).isoformat(),
        "artifact": str(artifact), "sha256": candidate_sha, "bytes": len(raw), "build_label": args.label,
        "baseline_native_sha256": BASELINE, "reference_source_sha256": reference, "source_sha256": actual,
        "worker_frozen_sha256": frozen, "native_existing_files_changed": changed, "native_new_headers": [WALK_NAME],
        "existing_reference_files_byte_identical": len(reference) - len(changed),
        "control_transplant": {"raw_capture_before_finish": True, "begin_before_finish": True,
            "final_after_each_real_training_call": 2, "stock_audit_uses_pre_finish_capture": True,
            "canonical_control_whole_file_copied": False},
        "toolchain": pins, "linux_regression_executables": tests, "linux_tests_executed": False,
        "runtime_display_version": "v2.0.8", "runtime_loader_verified": False, "engine_smoke_verified": False,
        "deployed": False, "network_used": False,
        "limits": ["Compilation is not Linux execution, engine acceptance or a successful owner duel.",
                   "DSO retains accepted -fno-sanitize=all; separate Linux tests retain their existing flags.",
                   "FF, voice, accuracy, private CFG and DB are outside this payload; fresh deployment must verify their preservation."]}
    (output / "BUILD_PROOF.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    return {"status": proof["status"], "output": str(output), "artifact": str(artifact), "sha256": candidate_sha,
            "existing_files_unchanged": proof["existing_reference_files_byte_identical"],
            "linux_tests_compiled": len(tests), "linux_tests_executed": False, "deployed": False}


def self_test():
    baseline = (REFERENCE / "psyz_control_lab.h").read_bytes()
    after = transplant_control(baseline)
    require(after.count(b"Psyz_TrainingCommand(ent);") == 2, "test_training_calls_lost")
    require(after.count(b"Psyz_V2CommandFinal(ent);") == 2 and after.count(b"Psyz_V2CommandBegin(ent);") == 1,
            "test_hook_counts")
    try:
        transplant_control(after)
    except RuntimeError:
        pass
    else:
        raise RuntimeError("test_double_transplant_not_rejected")
    modules, checked = runtime_modules(CHECKOUT / "out/walk-rewrite-20261212/RUNTIME_BEFORE.private.json")
    updated, family = update_metadata(modules, "1" * 64)
    require(BASELINE.encode() not in updated["pracc_psyz_training.py"] and
            BASELINE.encode() in updated["pracc_psyz_identity.py"], "test_pin_and_rollback_registry")
    for invalid in (BASELINE, "bad", "2" * 63):
        try:
            update_metadata(modules, invalid)
        except RuntimeError:
            pass
        else:
            raise RuntimeError("test_invalid_metadata_sha_not_rejected")
    return {"status": "walk_builder_self_test_passed", "cases": 7,
            "control_transplant_verified": True, "identity_family": family,
            "runtime_snapshot_checked_utc": checked, "compiler_executed": False, "network_used": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-header-sha", "--expected-v2-sha", dest="expected_header_sha")
    parser.add_argument("--expected-walk-sha")
    parser.add_argument("--expected-control-sha")
    parser.add_argument("--runtime-before", type=Path, default=CHECKOUT / "out/walk-rewrite-20261212/RUNTIME_BEFORE.private.json")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--label", default="Psyz0r-V2-walk-rewrite-20261212")
    parser.add_argument("--skip-linux-tests", action="store_true", help="Build DSO only; no Linux test PASS is claimed")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    try:
        result = self_test() if args.self_test else build(args)
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception as error:
        message = str(error)
        code = message if re.fullmatch(r"[A-Za-z0-9_:./-]+", message) else type(error).__name__
        print(json.dumps({"status": "failed_not_deployed", "error_code": code,
                          "network_used": False, "deployed": False}, sort_keys=True))
        return 1


if __name__ == "__main__":
    sys.exit(main())
