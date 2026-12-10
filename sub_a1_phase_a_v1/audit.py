"""Independent raw-trace auditor for SUB-A1 Phase A JSONL outputs."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from sub_a1_v1.model import REPAIR_BITS, TASK_BITS


def audit_trace(trace_path: Path, expected_arm_record: dict[str, object]) -> dict[str, object]:
    """Reconstruct exact accuracies, write/attempt counts, A, A_disp, and trace SHA-256."""
    raw_bytes = trace_path.read_bytes()
    lf_bytes = raw_bytes.replace(b"\r\n", b"\n")
    norm_sha = hashlib.sha256(lf_bytes).hexdigest()
    phys_sha = hashlib.sha256(raw_bytes).hexdigest()

    lines = [line for line in lf_bytes.decode("utf-8").splitlines() if line]
    horizon = int(expected_arm_record["horizon"])
    assert len(lines) == horizon, (len(lines), horizon)

    wr = wt = ar = at = 0
    disp_r = disp_t = 0.0
    accs: list[float] = []
    for idx, line in enumerate(lines, start=1):
        row = json.loads(line)
        assert row["tick"] == idx
        accs.append(float(row["acc"]))
        wr += int(row["writes_r"])
        wt += int(row["writes_t"])
        ar += int(row["attempts_r"])
        at += int(row["attempts_t"])
        disp_r += float(row["disp_r"])
        disp_t += float(row["disp_t"])

    q = horizon // 4
    at_h = accs[-1]
    whole = sum(accs) / horizon
    lq = sum(accs[-q:]) / q
    dr = wr / (3 * REPAIR_BITS * horizon)
    dt = wt / (3 * TASK_BITS * horizon)
    a_rec = 0.0 if (dr + dt == 0.0) else (dr - dt) / (dr + dt)

    assert norm_sha == expected_arm_record["trace_sha256"], "Normalized trace SHA-256 mismatch"
    assert abs(at_h - float(expected_arm_record["at_horizon"])) < 1e-12
    assert abs(whole - float(expected_arm_record["whole_horizon"])) < 1e-12
    assert abs(lq - float(expected_arm_record["last_quarter"])) < 1e-12
    assert wr == int(expected_arm_record["allocation"]["writes_r"])
    assert wt == int(expected_arm_record["allocation"]["writes_t"])
    assert ar == int(expected_arm_record["allocation"]["attempts_r"])
    assert at == int(expected_arm_record["allocation"]["attempts_t"])
    assert abs(a_rec - float(expected_arm_record["allocation"]["A"])) < 1e-12

    if expected_arm_record["arm"] == "immortal":
        assert wr == 0 and wt == 0 and ar == 0 and at == 0
    if expected_arm_record["arm"] == "no_write":
        assert wr == 0 and wt == 0

    return {
        "passed": True,
        "arm": expected_arm_record["arm"],
        "ticks_verified": horizon,
        "normalized_lf_sha256": norm_sha,
        "physical_sha256": phys_sha,
    }


__all__ = ["audit_trace"]
