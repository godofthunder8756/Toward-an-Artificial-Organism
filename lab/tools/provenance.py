"""Provenance record for an analysis (audit response, 2026-11-29, finding 3).

The studies' SOURCES lists are hand-maintained and miss modules in their import graphs. This tool records, for
a runner module: the git commit and whether the tracked tree is clean (with a hash of any diff), the SHA-256 of
every project Python module actually loaded when the runner is imported (the executable dependency graph, not
a list), and the SHA-256 of every checkpoint in the given weight directories. It is additive: no runner or
frozen file is changed, and existing source_sha256 records are kept as they are.

    python tools/provenance.py run_p0c_supplied p0c_supplied/train_confirm/weights > p0c_supplied/confirm/provenance.json
"""
import hashlib
import importlib
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout


def record(runner: str, weight_dirs=()):
    sys.path.insert(0, ROOT)
    os.chdir(ROOT)
    importlib.import_module(runner)
    mods = {}
    for m in list(sys.modules.values()):
        f = getattr(m, "__file__", None)
        if not f or not f.endswith(".py") or not os.path.isabs(f):     # relative names are not project files
            continue
        if f.startswith(ROOT + os.sep) and os.path.isfile(f):
            mods[os.path.relpath(f, ROOT)] = _sha(f)
    diff = _git("diff", "HEAD")
    ckpt = {}
    for d in weight_dirs:
        for fn in sorted(os.listdir(d)):
            p = os.path.join(d, fn)
            if os.path.isfile(p):
                ckpt[os.path.relpath(p, ROOT)] = _sha(p)
    return {"runner": runner, "git_head": _git("rev-parse", "HEAD").strip(),
            "tracked_tree_clean": diff == "", "diff_sha256": hashlib.sha256(diff.encode()).hexdigest() if diff else None,
            "untracked": [l[3:] for l in _git("status", "--porcelain").splitlines() if l.startswith("??")],
            "python": sys.version.split()[0], "torch": __import__("torch").__version__,
            "numpy": __import__("numpy").__version__,
            "modules_sha256": dict(sorted(mods.items())), "checkpoints_sha256": ckpt}


if __name__ == "__main__":
    print(json.dumps(record(sys.argv[1], sys.argv[2:]), indent=1))
