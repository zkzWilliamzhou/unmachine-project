"""Freeze and compare observable behavior across an architecture refactor.

Usage:
    python tools/behavior_check.py freeze  golden/before
    python tools/behavior_check.py compare golden/before

The corpus is four real CLI runs plus `--help` and `--version`. Each receipt is
projected through `receipt.golden_view`, which removes run id, timestamp,
wall-clock durations and host facts, then canonicalized to bytes. A single
changed byte fails the comparison.
"""

import hashlib
import json
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from helpers import home_env, invoke, invoke_json, make_project, python  # noqa: E402
from unmachine import receipt as R  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(ROOT), "unmachine_golden_fixture")

HOME_CODE = (
    "import os; p=os.path.join(os.path.expanduser('~'),"
    "'.unmachine_golden_marker'); "
    "print('yes' if os.path.exists(p) else 'no')"
)
SECRET_CODE = "print('API_KEY=sk-goldensecretabcdefghijklmnop')"

CASES = [
    ("case1_hermetic",
     ["--matrix", "quick", "--exclude", "tracked_only"],
     "print('golden-stable')"),
    ("case2_home_dependency",
     ["--matrix", "quick", "--exclude", "tracked_only"], HOME_CODE),
    ("case3_tracked_only",
     ["--matrix", "quick"], "print('golden-tracked')"),
    ("case4_secret_redaction",
     ["--matrix", "quick", "--exclude", "tracked_only"], SECRET_CODE),
]


def setup_fixture():
    if os.path.isdir(FIXTURE):
        shutil.rmtree(FIXTURE)
    proj = os.path.join(FIXTURE, "proj")
    home = os.path.join(FIXTURE, "home")
    os.makedirs(home)
    make_project(proj, {"a.txt": "golden"}, git=True)
    with open(os.path.join(home, ".unmachine_golden_marker"), "w") as fh:
        fh.write("yes")
    return proj, home_env(home)


def _serialize(value):
    if isinstance(value, str):
        return value
    return json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True)


def collect():
    proj, env = setup_fixture()
    out = {}
    for name, opts, code in CASES:
        args = list(opts) + ["--timeout", "15", "--project-root", proj,
                             "--", python(), "-c", code]
        proc, data = invoke_json(args, env_overrides=env)
        if data is None:
            raise RuntimeError("%s produced no JSON: %s %s" %
                               (name, proc.stdout, proc.stderr))
        view = R.golden_view(data)
        out[name] = {
            "canonical_sha256": hashlib.sha256(
                R.canonical_bytes(view)).hexdigest(),
            "canonical_json": json.dumps(view, sort_keys=True, indent=2,
                                          ensure_ascii=True),
            "exit_code": proc.returncode,
            "verdict": data["analysis"]["verdict"],
            "matrix_ids": [m["id"] for m in data["matrix"]],
            "schema_version": data["schema_version"],
        }
    out["cli_help"] = invoke(["--help"]).stdout
    out["cli_version"] = invoke(["--version"]).stdout
    return out


def freeze(target):
    os.makedirs(target, exist_ok=True)
    data = collect()
    manifest = {}
    for key, value in data.items():
        text = _serialize(value)
        with open(os.path.join(target, key + ".txt"), "w",
                  encoding="utf-8") as fh:
            fh.write(text)
        manifest[key] = hashlib.sha256(text.encode("utf-8")).hexdigest()
    with open(os.path.join(target, "manifest.json"), "w",
              encoding="utf-8") as fh:
        json.dump(manifest, fh, sort_keys=True, indent=2)
    print("froze %d observations into %s" % (len(manifest), target))
    for key, digest in sorted(manifest.items()):
        print("  %-24s %s" % (key, digest[:16]))
    return 0


def compare(target):
    data = collect()
    differences = []
    for key, value in data.items():
        path = os.path.join(target, key + ".txt")
        if not os.path.isfile(path):
            differences.append(key + ": frozen observation missing")
            continue
        with open(path, "r", encoding="utf-8") as fh:
            old = fh.read()
        new = _serialize(value)
        if old != new:
            differences.append(key + ": content changed")
    print("compared %d observations against %s" % (len(data), target))
    if differences:
        for d in differences:
            print("  FAIL " + d)
        return 1
    print("  PASS every observation is byte-identical")
    return 0


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in ("freeze", "compare"):
        print(__doc__)
        return 64
    return freeze(sys.argv[2]) if sys.argv[1] == "freeze" else compare(sys.argv[2])


if __name__ == "__main__":
    raise SystemExit(main())
