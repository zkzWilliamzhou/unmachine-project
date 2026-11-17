"""Shared test helpers. Standard library only."""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")


def python():
    return sys.executable


def home_env(home):
    """Ambient overrides that make expanduser('~') resolve to `home`.

    On POSIX, HOME is enough. On Windows, Python reads USERPROFILE first, so
    setting only HOME would silently break the home-dependency fixtures.
    """
    env = {"HOME": home}
    if os.name == "nt":
        env["USERPROFILE"] = home
        env["HOMEDRIVE"] = os.path.splitdrive(home)[0]
        env["HOMEPATH"] = os.path.splitdrive(home)[1]
    return env


def invoke(args, env_overrides=None, cwd=None, timeout=240):
    env = dict(os.environ)
    existing = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = SRC + (os.pathsep + existing if existing else "")
    if env_overrides:
        env.update(env_overrides)
    proc = subprocess.run(
        [python(), "-m", "unmachine"] + list(args),
        env=env, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, timeout=timeout, shell=False,
    )
    return proc


def invoke_json(args, **kwargs):
    """Insert --json before the `--` boundary.

    argparse.REMAINDER treats everything after `--` as command arguments, so a
    flag appended at the end would be handed to the child process instead.
    """
    argv = list(args)
    if "--" in argv:
        idx = argv.index("--")
        argv = argv[:idx] + ["--json"] + argv[idx:]
    else:
        argv.append("--json")
    proc = invoke(argv, **kwargs)
    try:
        data = json.loads(proc.stdout)
    except ValueError:
        data = None
    return proc, data


def make_project(path, files, git=False):
    os.makedirs(path, exist_ok=True)
    for rel, content in files.items():
        full = os.path.join(path, rel)
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w", encoding="utf-8") as fh:
            fh.write(content)
    if git:
        subprocess.run(["git", "init", "-q", path], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        subprocess.run(["git", "-C", path, "add", "-A"], check=False,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return path


def fake_outcome(vid="baseline", factor="none", status="EXITED", exit_code=0,
                 out="h0", err="e0", comparable=None, preview="", effects=None,
                 reason=""):
    from unmachine.model import RunOutcome, SideEffect
    if comparable is None:
        comparable = status == "EXITED"
    return RunOutcome(
        variant_id=vid, variant_factor=factor, status=status,
        exit_code=exit_code, stdout_sha256=out, stderr_sha256=err,
        stdout_bytes=0, stderr_bytes=0, stdout_preview=preview,
        stderr_preview="", duration_ms=1, comparable=comparable,
        incomparable_reason=reason,
        side_effects=[SideEffect(p, k) for p, k in (effects or [])],
    )
