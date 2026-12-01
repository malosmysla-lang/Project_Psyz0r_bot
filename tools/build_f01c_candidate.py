"""Build the F01-C delta on the accepted transport source in the pinned compiler.

Upstream source and binaries remain outside Git. The compiler runs with no
network, read-only reference mounts and bounded CPU/memory. This does not deploy.
"""
import argparse
import ast
import base64
import hashlib
import json
from pathlib import Path
import subprocess


def template(module, name):
    for node in ast.parse(module).body:
        if isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == name
            for target in node.targets
        ):
            # The reviewed driver has a literal template followed by .replace().
            value = node.value
            if isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute):
                return ast.literal_eval(value.func.value)
    raise ValueError("Missing reviewed template: " + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transport-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    transport = args.transport_root.resolve()
    candidate = transport / "candidate-transport-v1"
    reviewed = (transport / "build_transport_candidate.py").read_text(encoding="utf-8")
    scope = json.loads((transport / "CANDIDATE_TRANSPORT_SCOPE_MANIFEST.json").read_text(encoding="utf-8"))
    payload = {}
    for row in scope["changed_public_files"]:
        relative = row["relative"]
        path = candidate / relative
        if not path.is_file() or ".." in Path(relative).parts:
            raise ValueError("Invalid transport payload member")
        payload[relative] = path.read_bytes()
    for path in (candidate / "runtime").rglob("*.py"):
        payload[path.relative_to(candidate).as_posix()] = path.read_bytes()
    payload["tests/transport_role_gate_matrix.c"] = (candidate / "tests/transport_role_gate_matrix.c").read_bytes()
    # Keep every accepted transport/inherited source file. Only this stage's
    # native controller and its regression harness are replaced.
    payload["source/psyz_v2.h"] = (root / "adapter/native/psyz_v2.h").read_bytes()
    payload["tests/prealpha_native_tests.cpp"] = (root / "tests/prealpha_native_tests.cpp").read_bytes()
    control = (candidate / "source/psyz_control_lab.h").read_text(encoding="utf-8")
    old_label = "PSYZ_BUILD version=V2.0.0-red_rj_instruction stage=F01-B revision=1"
    new_label = "PSYZ_BUILD version=F01C-test-20261201 stage=F01-C revision=1"
    assert control.count(old_label) == 1
    assert new_label in (root / "adapter/native/psyz_control_lab.h").read_text(encoding="utf-8")
    payload["source/psyz_control_lab.h"] = control.replace(old_label, new_label).encode()
    makefile = (candidate / "source/Makefile").read_text(encoding="utf-8")
    assert makefile.count("V2.0.0-red_rj_instruction") == 3
    payload["source/Makefile"] = makefile.replace("V2.0.0-red_rj_instruction", "Psyz0r-F01C-test-20261201").encode()
    overlays = {name: base64.b64encode(data).decode("ascii") for name, data in payload.items()}
    container = template(reviewed, "container").replace("PUBLIC_OVERLAYS", repr(overlays))
    container = container.replace("assert b'V2.0.0-red_rj_instruction' in artifact", "assert b'Psyz0r-F01C-test-20261201' in artifact")
    container = container.replace("'TRANSPORT_CANDIDATE_BUILT_TESTED_NOT_DEPLOYED'", "'F01C_CANDIDATE_BUILT_TESTED_NOT_DEPLOYED'")
    remote = template(reviewed, "remote").replace("CONTAINER_CODE", repr(base64.b64encode(container.encode()).decode()))
    command = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=8", "-o", "StrictHostKeyChecking=yes",
               "-o", "IPQoS=none", "root@78.17.47.29", "python3", "-"]
    result = subprocess.run(command, input=remote, text=True, encoding="utf-8", capture_output=True, timeout=330)
    if result.returncode:
        raise SystemExit("Pinned compiler SSH failed; no deployment attempted")
    proof = json.loads(result.stdout)
    args.output.mkdir(parents=True, exist_ok=True)
    if "public_artifact_base64" in proof:
        artifact = base64.b64decode(proof.pop("public_artifact_base64"))
        if hashlib.sha256(artifact).hexdigest() != proof["candidate_sha256"]:
            raise ValueError("Compiler artifact hash mismatch")
        (args.output / "minqlx_psyz_f01c.so").write_bytes(artifact)
    proof["source_sha256"] = hashlib.sha256(payload["source/psyz_v2.h"]).hexdigest()
    proof["test_sha256"] = hashlib.sha256(payload["tests/prealpha_native_tests.cpp"]).hexdigest()
    proof["control_overlay_sha256"] = hashlib.sha256(payload["source/psyz_control_lab.h"]).hexdigest()
    proof["stage"] = "F01-C owner-test candidate; release 2.0 not accepted"
    (args.output / "BUILD_PROOF.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(proof))
    if proof.get("status") != "F01C_CANDIDATE_BUILT_TESTED_NOT_DEPLOYED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
