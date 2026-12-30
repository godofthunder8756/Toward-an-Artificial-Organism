"""Engineering-only factorial on known F5 records; never edit the historical module."""
import hashlib
import inspect
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from unittest.mock import patch

from active_self_perception_v6 import study as v6

ROOT = Path(__file__).resolve().parents[1]
SEEDS = (26116, 26117, 26120, 26121)
FAMILY = "F5_heldout_double_shift"


def variant(equal_learning, equal_steering):
    # Only substitute the two policy predicates, after pinning the historical source.
    module = v6.body
    path = Path(module.__file__)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest != "a642be3b39a3faf74c0e28be04f7291bd44c4bb7c9201ac5ca94e1dd896cbc11":
        raise ValueError("Unexpected Phase 12A solver")
    source = inspect.getsource(module.step_organism)
    for predicate, flag in (
        ('mode == "no_second_order_pi"', equal_learning),
        ('mode in ("no_second_order_pi", "fixed_reflex", "symbolic_4bit_with_eff")', equal_steering),
    ):
        if source.count(predicate) != 1 or type(flag) is not bool:
            raise ValueError("Ambiguous intervention")
        source = source.replace(predicate, str(flag))
    scope = vars(module).copy()
    exec(compile(source, "<F5 engineering factorial>", "exec"), scope)
    return scope["step_organism"]


def trial(job):
    seed, learning, steering = job
    if seed not in SEEDS:
        raise ValueError("Known seeds only")
    with patch.object(v6.body, "step_organism", variant(learning, steering)):
        result = v6.body.run_trial(FAMILY, "full_predictive", seed)
    result.update(equal_learning=learning, equal_steering=steering)
    return result


def run():
    archive = ROOT / "embodied_predictive_field_results_v1" / "confirmatory" / "raw_trials.json"
    old = json.loads(archive.read_bytes())["trials"]
    jobs = [(s, l, m) for s in SEEDS for l in (False, True) for m in (False, True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(trial, jobs))
    for row in rows:
        if row["equal_learning"] == row["equal_steering"]:
            mode = "no_second_order_pi" if row["equal_learning"] else "full_predictive"
            reference, = [r for r in old if r["family"] == FAMILY and r["seed"] == row["seed"] and r["mode"] == mode]
            actual = {k: row[k] for k in reference}
            actual["mode"] = mode
            if actual != reference:
                raise ValueError("Historical control did not replay in full")
    return dict(status="engineering_only", governance=v6.FLAGS, rows=rows,
                archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(run(), allow_nan=False))
