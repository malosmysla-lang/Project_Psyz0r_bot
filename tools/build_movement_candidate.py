"""Cross-build a movement-only candidate from the verified December 10 native.

Creates a NEW directory below this checkout's out/ and never deploys anything.
The explicit --expected-header-sha is the worker-freeze token. The 54-file
reference manifest, portable compiler archive/executable, Python library and
pyconfig are checked before compiling. No network or private CFG is used.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zipfile


CHECKOUT = Path(__file__).resolve().parents[1]
STAGE = CHECKOUT.parent / "SERVER_WORK_20261210/bot-spawn-training"
BASELINE = "7707f4684ae5fa9b34e3cb7a4e4cabc90f2267ac2d12be5943a0da07932b7d6e"
REFERENCE = STAGE / "build-candidate/source"
REFERENCE_BINARY = STAGE / "build-candidate/minqlx_psyz_f01c_training.so"
ZIG_ARCHIVE_SHA = "d859994725ef9402381e557c60bb57497215682e355204d754ee3df75ee3c158"
LIBPY_SHA = "d7bc028c6a98ac8c17edeada13609ea36db324d7f49c26b6ca93994e8c830453"
PYCONFIG_SHA = "c74d1dc74f7ee71b951b0c6ddc6df40f798a6e40af86d8e4706c2dd30bbf0fa2"
PYCONFIG_LF_SHA = "302834a013871a3a2960456a40de7856acb17767acdd0ef7519dd924ceaf195b"
MEMBERS = ("HDE/hde64.c", "dllmain.c", "commands.c", "python_embed.c", "python_dispatchers.c",
           "simple_hook.c", "hooks.c", "misc.c", "maps_parser.c", "trampoline.c", "patches.c")
TESTS = ("finish087_tests", "finish087_bridge_tests", "prealpha_native_tests",
         "nav_recovery_tests", "lg_style_tests", "combo_policy_tests", "item_arrival_tests")


def sha(path: Path) -> str:
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(data)
    return result.hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def require(condition, code):
    if not condition:
        raise RuntimeError(code)


def pin_compiler_and_sdk():
    compiler = STAGE / "tools/zig-windows-x86_64-0.13.0/zig.exe"
    archive = STAGE / "tools/zig-windows-x86_64-0.13.0.zip"
    require(sha(archive) == ZIG_ARCHIVE_SHA, "portable_compiler_archive_changed")
    with zipfile.ZipFile(archive) as package:
        result = hashlib.sha256()
        with package.open("zig-windows-x86_64-0.13.0/zig.exe") as stream:
            for data in iter(lambda: stream.read(1024 * 1024), b""):
                result.update(data)
    require(sha(compiler) == result.hexdigest(), "compiler_exe_not_from_pinned_archive")
    sdk = STAGE / "python-sdk"
    require(sha(sdk / "lib/libpython3.10.so.1.0") == LIBPY_SHA, "python310_library_changed")
    require(sha(sdk / "include/pyconfig.h") == PYCONFIG_SHA, "linux_python_config_changed")
    require(hashlib.sha256((sdk / "include/pyconfig.h").read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            == PYCONFIG_LF_SHA, "linux_python_config_semantics_changed")
    require((sdk / "include/Python.h").is_file(), "python_headers_missing")
    return compiler, sdk, {"version": "0.13.0", "archive_sha256": ZIG_ARCHIVE_SHA,
        "exe_sha256": result.hexdigest(), "library_sha256": LIBPY_SHA,
        "pyconfig_sha256": PYCONFIG_SHA,
        "pyconfig_normalized_lf_sha256": PYCONFIG_LF_SHA,
        "tool_library_tree_fully_rehashed": False,
        "python_runtime": "Linux CPython 3.10.12; shared release ABI; pointer/long=8; wchar=4"}


def verify_reference():
    proof = read(STAGE / "build-candidate/BUILD_PROOF.json")
    require(proof["sha256"] == BASELINE and sha(REFERENCE_BINARY) == BASELINE, "reference_native_changed")
    expected = proof["source_sha256"]
    actual_paths = {p.relative_to(REFERENCE).as_posix() for p in REFERENCE.rglob("*")
                    if p.is_file() and p.suffix in (".c", ".h")}
    require(len(expected) == 54 and actual_paths == set(expected), "reference_54_file_set_changed")
    for relative, expected_sha in expected.items():
        require(sha(REFERENCE / relative) == expected_sha, "reference_source_changed:" + relative)
    return expected


def metadata_updates(training_raw: bytes, identity_raw: bytes, new_sha: str):
    """Change only the trainer SHA constant and one identity registry entry.

    Existing identity family/display v2.0.8 is reused. These metadata updates are
    required for the exact-native trainer guard to keep working with a new ELF.
    All existing old SHA registrations remain available for rollback.
    """
    require(re.fullmatch(r"[0-9a-f]{64}", new_sha) and new_sha != BASELINE, "invalid_new_native_sha")
    training = training_raw.decode("utf-8")
    identity = identity_raw.decode("utf-8")
    ttree = ast.parse(training, feature_version=(3, 10))
    assigns = [node for node in ttree.body if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == "EXPECTED_NATIVE_SHA" for t in node.targets)]
    require(len(assigns) == 1 and ast.literal_eval(assigns[0].value) == BASELINE, "trainer_baseline_pin_not_exact")
    line = training.splitlines(keepends=True)[assigns[0].lineno - 1]
    require(line.count(BASELINE) == 1 and assigns[0].end_lineno == assigns[0].lineno,
            "trainer_pin_assignment_not_simple")
    training_after = training.replace(line, line.replace(BASELINE, new_sha, 1), 1)
    itree = ast.parse(identity, feature_version=(3, 10))
    registries = [node for node in itree.body if isinstance(node, ast.Assign)
                  and any(isinstance(t, ast.Name) and t.id == "BUILDS" for t in node.targets)]
    require(len(registries) == 1, "identity_registry_missing")
    builds = ast.literal_eval(registries[0].value)
    require(BASELINE in builds and new_sha not in builds, "identity_registry_baseline_or_duplicate")
    family = builds[BASELINE]
    display_maps = [ast.literal_eval(node) for node in ast.walk(itree) if isinstance(node, ast.Dict)
                    and all(isinstance(k, ast.Constant) and isinstance(v, ast.Constant)
                            for k, v in zip(node.keys, node.values))]
    require(any(value.get(family) == "v2.0.8" for value in display_maps), "display_version_mapping_not_v208")
    newline = "\r\n" if "\r\n" in identity else "\n"
    anchor = "BUILDS = {" + newline
    require(identity.count(anchor) == 1, "identity_registry_anchor_not_exact")
    identity_after = identity.replace(anchor, anchor + "    " + repr(new_sha) + ": " + repr(family) + "," + newline, 1)
    ast.parse(training_after, feature_version=(3, 10))
    ast.parse(identity_after, feature_version=(3, 10))
    return training_after.encode("utf-8"), identity_after.encode("utf-8"), family


def make_payload(output: Path, artifact: Path, candidate_sha: str):
    accepted = read(STAGE / "OVERLAY_SHA256.json")
    require(accepted["native_sha256"] == BASELINE, "accepted_overlay_native_mismatch")
    names = ("pracc_psyz_training.py", "pracc_psyz_identity.py")
    original = {}
    for name in names:
        path = STAGE / "overlay" / name
        require(sha(path) == accepted["files"][name], "accepted_plugin_snapshot_changed:" + name)
        original[name] = path.read_bytes()
    training, identity, family = metadata_updates(original[names[0]], original[names[1]], candidate_sha)
    payload = output / "payload"
    (payload / "native").mkdir(parents=True)
    (payload / "plugins").mkdir()
    native_name = "native/minqlx_psyz_f01b_transport.so"
    shutil.copy2(artifact, payload / native_name)
    (payload / "plugins" / names[0]).write_bytes(training)
    (payload / "plugins" / names[1]).write_bytes(identity)
    manifest = {"kind": "movement_candidate_not_deployed", "fixed_host": "152.228.120.208", "fixed_port": 28031,
        "baseline_native_sha256": BASELINE, "candidate_native_sha256": candidate_sha,
        "runtime_display_version": "v2.0.8", "identity_family_reused": family,
        "files": {p.relative_to(payload).as_posix(): sha(p) for p in payload.rglob("*") if p.is_file()},
        "expected_before_plugins": {name: hashlib.sha256(original[name]).hexdigest() for name in names},
        "expected_unchanged_overlay_files": {name: value for name, value in accepted["files"].items() if name not in names},
        "configuration_files_in_payload": False, "database_files_in_payload": False,
        "private_values_in_payload": False, "deployed": False,
        "deployment_guard": "Fresh remote baseline must match; clone current release/plugins; only native plus these two metadata files may differ. Never replace private CFG or whole plugin tree from this snapshot."}
    (output / "PAYLOAD_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def run(command, cwd: Path, environment, log: Path, timeout=180):
    process = subprocess.run([str(x) for x in command], cwd=cwd, env=environment,
                             capture_output=True, text=True, timeout=timeout,
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0)
    with log.open("a", encoding="utf-8") as stream:
        stream.write("ARGV " + json.dumps([str(x) for x in command]) + "\n" + process.stdout + process.stderr + "\n")
    require(process.returncode == 0, "compiler_failed_see_local_BUILD_log")


def compile_linux_tests(output, source, compiler, environment, log):
    tests = output / "tests"
    tests.mkdir()
    include = output / "adapter/native"
    shutil.copytree(source, include)
    rows = []
    for name in TESTS:
        original = CHECKOUT / "tests" / (name + ".cpp")
        copied = tests / original.name
        shutil.copy2(original, copied)
        executable = tests / name
        run([compiler, "c++", "-target", "x86_64-linux-gnu.2.35", "-std=c++17",
             "-include", source / "psyz_transport_ports.h", copied, "-o", executable, "-lm"],
            source, environment, log)
        rows.append({"name": name, "source_sha256": sha(copied), "executable_sha256": sha(executable),
                     "artifact": str(executable), "compiled": True, "executed": False, "passed": None})
    return rows


def build(args):
    header = args.patched_header.resolve(strict=True)
    require(re.fullmatch(r"[0-9a-f]{64}", args.expected_header_sha or ""), "worker_freeze_header_sha_required")
    require(sha(header) == args.expected_header_sha, "worker_frozen_header_sha_mismatch")
    require(re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", args.label), "invalid_build_label")
    reference = verify_reference()
    require(args.expected_header_sha != reference["psyz_v2.h"], "movement_header_is_unchanged")
    compiler, sdk, tools = pin_compiler_and_sdk()
    root = (CHECKOUT / "out").resolve()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = args.output.resolve() if args.output else root / ("movement-candidate-" + stamp)
    require(output.is_relative_to(root) and output != root, "output_must_be_new_checkout_out_subdirectory")
    output.mkdir(parents=True, exist_ok=False)
    source = output / "source"
    shutil.copytree(REFERENCE, source, symlinks=True)
    shutil.copy2(header, source / "psyz_v2.h")
    source_shas = {name: sha(source / name) for name in reference}
    require([name for name in reference if source_shas[name] != reference[name]] == ["psyz_v2.h"],
            "candidate_source_changed_outside_V2_header")
    sdk_copy = output / "python-sdk"
    shutil.copytree(sdk, sdk_copy, symlinks=True)
    require(sha(sdk_copy / "lib/libpython3.10.so.1.0") == LIBPY_SHA and
            sha(sdk_copy / "include/pyconfig.h") == PYCONFIG_SHA, "sdk_copy_mismatch")
    environment = os.environ.copy()
    environment["ZIG_GLOBAL_CACHE_DIR"] = str(output / "compiler-cache")
    environment["ZIG_LOCAL_CACHE_DIR"] = str(output / "compiler-cache-local")
    log = output / "BUILD.log"
    common = [compiler, "cc", "-target", "x86_64-linux-gnu.2.35", "-m64", "-fPIC", "-std=gnu11",
              "-O0", "-fno-sanitize=all", "-I" + str(sdk_copy / "include"),
              '-DMINQLX_VERSION="' + args.label + '"']
    objects = []
    for index, name in enumerate(MEMBERS):
        target = output / (Path(name).stem + ".o")
        run(common + ["-c", source / name, "-o", target], source, environment, log)
        objects.append(target)
        print(json.dumps({"phase": "compiled", "translation_unit": name, "count": index + 1,
                          "total": len(MEMBERS)}), flush=True)
    artifact = output / "minqlx_psyz_movement_candidate.so"
    run([compiler, "cc", "-target", "x86_64-linux-gnu.2.35", "-shared", "-fPIC", "-fno-sanitize=all",
         "-o", artifact, *objects, sdk_copy / "lib/libpython3.10.so.1.0", "-ldl", "-lm", "-pthread"],
        source, environment, log)
    raw = artifact.read_bytes()
    require(raw[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", raw, 16) == (3, 62),
            "artifact_not_x86_64_linux_shared_ELF")
    candidate_sha = sha(artifact)
    require(candidate_sha != BASELINE, "candidate_native_unchanged")
    require(sha(header) == args.expected_header_sha and
            all(sha(source / name) == value for name, value in source_shas.items()),
            "source_changed_during_compilation")
    verify_reference()
    manifest = make_payload(output, artifact, candidate_sha)
    tests = compile_linux_tests(output, source, compiler, environment, log) if args.compile_linux_tests else []
    proof = {"status": "candidate_built_not_deployed", "created_utc": datetime.now(timezone.utc).isoformat(),
        "artifact": str(artifact), "sha256": candidate_sha, "bytes": len(raw), "build_label": args.label,
        "baseline_native_sha256": BASELINE, "native_source_changes": ["psyz_v2.h"],
        "reference_source_sha256": reference, "source_sha256": source_shas,
        "source_header_sha256": args.expected_header_sha, "toolchain": tools,
        "linux_regression_executables": tests, "linux_tests_executed": False,
        "runtime_display_version": manifest["runtime_display_version"],
        "runtime_loader_verified": False, "engine_smoke_verified": False,
        "deployed": False, "network_used": False,
        "limits": ["Cross-compilation is not Linux execution or live acceptance.",
                   "DSO uses -fno-sanitize=all to preserve accepted legacy detour behavior; separate regression tests retain their normal flags.",
                   "Current remote native, all plugin baselines and unchanged private configs must be freshly verified before deployment."]}
    (output / "BUILD_PROOF.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    return {"status": proof["status"], "output": str(output), "artifact": str(artifact), "sha256": candidate_sha,
            "source_header_sha256": args.expected_header_sha, "runtime_display_version": "v2.0.8",
            "linux_tests_compiled": len(tests), "linux_tests_executed": False, "deployed": False}


def self_test():
    training = ("EXPECTED_NATIVE_SHA = '" + BASELINE + "'\nKEEP = 42\n").encode()
    identity = ("BUILDS = {\n    '" + BASELINE + "': 'accepted-family',\n}\n"
                "DISPLAY = {'accepted-family': 'v2.0.8'}\n").encode()
    new = "1" * 64
    t, i, family = metadata_updates(training, identity, new)
    require(t == training.replace(BASELINE.encode(), new.encode(), 1), "test_trainer_delta")
    require(family == "accepted-family" and BASELINE.encode() in i and new.encode() in i, "test_identity_registry")
    require(b"v2.0.8" in i and b"KEEP = 42" in t, "test_unrelated_metadata_preserved")
    for bad_t, bad_i in [(training.replace(BASELINE.encode(), b"0" * 64), identity),
                         (training, identity.replace(b"v2.0.8", b"v2.1.1")),
                         (training, identity.replace(BASELINE.encode(), new.encode()))]:
        try:
            metadata_updates(bad_t, bad_i, new)
        except RuntimeError:
            pass
        else:
            raise RuntimeError("test_baseline_guard_missing")
    return {"status": "metadata_self_test_passed", "network_used": False,
            "compiler_executed": False, "cases": 6}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--patched-header", type=Path, default=CHECKOUT / "adapter/native/psyz_v2.h")
    parser.add_argument("--expected-header-sha")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--label", default="Psyz0r-F01C-movementfix-20261210")
    parser.add_argument("--compile-linux-tests", action="store_true",
                        help="Compile seven Linux regression executables; does not execute or claim PASS")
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
                          "deployed": False, "network_used": False}, sort_keys=True))
        return 1


if __name__ == "__main__":
    sys.exit(main())
