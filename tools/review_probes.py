"""Ten independent adversarial probes, one per review round.

Usage: python tools/review_probes.py <1..10>
Each probe prints a single PASS/FAIL line with evidence.
"""

import json
import os
import shutil
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tests"))

from helpers import home_env, invoke, invoke_json, make_project, python  # noqa: E402

BASE = ["--matrix", "quick", "--exclude", "tracked_only", "--timeout", "15"]


def context(files=None):
    tmp = tempfile.mkdtemp(prefix="unmachine-probe-")
    home = os.path.join(tmp, "home")
    os.mkdir(home)
    proj = os.path.join(tmp, "proj")
    make_project(proj, files or {"a.txt": "x"})
    return tmp, home_env(home), proj


def run(proj, env, code, args=None):
    return invoke_json(list(args or BASE) +
                       ["--project-root", proj, "--", python(), "-c", code],
                       env_overrides=env)


def p1_argv():
    tmp, env, proj = context()
    try:
        sentinel = os.path.join(tmp, "pwned")
        payload = "x; echo INJECTED; touch " + sentinel
        proc, data = invoke_json(
            BASE + ["--project-root", proj, "--", python(), "-c",
                    "import sys; print(sys.argv[1])", payload],
            env_overrides=env)
        ok = (data is not None and not os.path.exists(sentinel) and
              payload in data["baseline"][0]["stdout_preview"])
        return ok, "argv passed literally; no shell side effect (%s)" % proc.returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p2_nul_bytes():
    tmp, env, proj = context()
    try:
        with open(os.path.join(proj, "binary.dat"), "wb") as fh:
            fh.write(b"\x00\x01\x02\x00secret\x00\xff")
        proc, data = run(proj, env, "print('binary-ok')")
        ok = data is not None and "Traceback" not in proc.stderr
        return ok, "NUL/binary project content copied and hashed without a crash"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p3_unicode_names():
    tmp, env, proj = context()
    try:
        with open(os.path.join(proj, "café_中文_😀.txt"), "w",
                  encoding="utf-8") as fh:
            fh.write("ok")
        proc, data = run(proj, env, "print('unicode-ok')")
        ok = data is not None and "Traceback" not in proc.stderr
        return ok, "non-ASCII filenames survive copy, snapshot and JSON encoding"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p4_symlink_loop():
    tmp, env, proj = context()
    try:
        os.symlink("loop", os.path.join(proj, "loop"))
        started = time.monotonic()
        proc, data = run(proj, env, "print('loop-ok')")
        elapsed = time.monotonic() - started
        ok = (data is not None and elapsed < 20 and
              "Traceback" not in proc.stderr)
        return ok, "self-referential symlink did not recurse (%.1fs)" % elapsed
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p5_redaction_backtracking():
    from unmachine.runner import redact
    payload = "token=" + "a" * 60000 + " " + "b" * 60000
    started = time.monotonic()
    redact(payload)
    elapsed = time.monotonic() - started
    return elapsed < 2.0, "redaction stayed linear (%.3fs on 120k chars)" % elapsed


def p6_secret_shapes():
    tmp, env, proj = context()
    try:
        secrets = [
            "sk-abcdefghijklmnopqrstuvwxyz123456",
            "AKIAIOSFODNN7EXAMPLE",
            "ghp_abcdefghijklmnopqrstuvwxyz1234",
        ]
        code = ("print('API_KEY=%s'); print('AWS=%s'); print('GITHUB=%s')" %
                tuple(secrets))
        proc, data = run(proj, env, code)
        blob = proc.stdout + proc.stderr + (json.dumps(data) if data else "")
        leaked = [s for s in secrets if s in blob]
        return not leaked, "no secret shape reached stdout or receipt (%s)" % leaked
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p7_receipt_tamper():
    tmp, env, proj = context()
    try:
        out = os.path.join(tmp, "receipt.json")
        proc = invoke(BASE + ["--out", out, "--project-root", proj, "--",
                              python(), "-c", "print(1)"], env_overrides=env)
        if not os.path.isfile(out):
            return False, "receipt was not written: " + proc.stderr
        with open(out, encoding="utf-8") as fh:
            obj = json.load(fh)
        obj["analysis"]["verdict"] = "DEPENDS_ON"
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(obj, fh)
        bad = invoke(["--verify", out])
        return bad.returncode == 4, "modified receipt rejected with exit 4"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p8_golden_determinism():
    from unmachine import receipt as R
    tmp, env, proj = context()
    try:
        _, a = run(proj, env, "print('deterministic')")
        _, b = run(proj, env, "print('deterministic')")
        if a is None or b is None:
            return False, "could not parse one of the receipts"
        same = R.canonical_bytes(R.golden_view(a)) == R.canonical_bytes(
            R.golden_view(b))
        return same, "two independent runs produced identical golden projections"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p9_missing_git_index():
    tmp, env, proj = context()
    try:
        args = ["--matrix", "quick", "--timeout", "15"]
        proc, data = run(proj, env, "print('no-git')", args=args)
        if data is None:
            return False, "no JSON receipt: " + proc.stdout + proc.stderr
        factors = [i["factor"] for i in data["analysis"]["inconclusive_factors"]]
        ok = ("untracked_files" in factors and
              "tracked_only requires" not in proc.stderr and
              proc.returncode in (0, 1, 2, 3))
        return ok, "one variant degraded to INCONCLUSIVE; run continued (%s)" % factors
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def p10_trace_hook():
    tmp, env, proj = context()
    try:
        outside = os.path.join(tmp, "outside.txt")
        with open(outside, "w") as fh:
            fh.write("outside")
        args = ["--matrix", "quick", "--exclude", "tracked_only",
                "--exclude", "empty_home", "--exclude", "frozen_path",
                "--exclude", "c_locale", "--trace-python", "--timeout", "15"]
        proc, data = invoke_json(
            args + ["--project-root", proj, "--", python(), "-c",
                    "open(%r, 'rb').read()" % outside], env_overrides=env)
        if data is None:
            return False, "no JSON receipt: " + proc.stdout + proc.stderr
        t = data["trace"]
        ok = t["activated"] and t["outside_read_events"] > 0 and \
            "not subprocesses" in t["scope"]
        return ok, "activated=%s events=%s scope-stated=%s" % (
            t["activated"], t["outside_read_events"],
            "not subprocesses" in t["scope"])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


PROBES = [
    ("argv injection", p1_argv),
    ("binary/NUL project content", p2_nul_bytes),
    ("unicode filenames", p3_unicode_names),
    ("symlink loop", p4_symlink_loop),
    ("redaction backtracking", p5_redaction_backtracking),
    ("secret shapes", p6_secret_shapes),
    ("receipt tamper", p7_receipt_tamper),
    ("golden determinism", p8_golden_determinism),
    ("missing git index", p9_missing_git_index),
    ("python trace hook", p10_trace_hook),
]


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        print("usage: review_probes.py <1..%d>" % len(PROBES))
        return 64
    idx = int(sys.argv[1])
    if not 1 <= idx <= len(PROBES):
        print("probe out of range")
        return 64
    name, fn = PROBES[idx - 1]
    try:
        ok, detail = fn()
    except Exception as exc:  # a probe crash is itself a finding
        ok, detail = False, "%s: %s" % (type(exc).__name__, exc)
    print("ROUND %d | %-30s | %s | %s" %
          (idx, name, "PASS" if ok else "FAIL", detail))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
