"""Run one command. argv only, never a shell. Bounded output and wall time.

Pure Python cannot enforce OS-level isolation. The limits here are best-effort
process controls and are recorded in the receipt under `limits_applied`.
"""

import hashlib
import os
import re
import signal
import subprocess
import time
from typing import Dict, List, Optional, Tuple

from .model import Limits, RunOutcome

_SECRET_PATTERNS = [
    re.compile(r"(?i)\b(?:api[_-]?key|token|secret|password|passwd|authorization|"
               r"bearer|private[_-]?key)\s*[:=]\s*[^\s\"']{4,}"),
    re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}\b"),
    re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b"),
]
_REDACTED = "[REDACTED]"


def redact(text: str) -> str:
    """Best-effort scrub. Callers must still avoid capturing file content."""
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub(_REDACTED, text)
    home = os.path.expanduser("~")
    if home and home != "~":
        text = text.replace(home, "~")
    return text


def _digest_and_size(path: str) -> Tuple[str, int]:
    h = hashlib.sha256()
    size = 0
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
            size += len(chunk)
    return h.hexdigest(), size


def _preview(path: str, cap: int) -> str:
    with open(path, "rb") as fh:
        raw = fh.read(cap)
    text = raw.decode("utf-8", "replace")
    text = redact(text)
    return text.replace("\x00", "\\x00")


def _child_limits(timeout: float, cap: int) -> None:
    try:
        import resource  # POSIX only
        cpu = int(timeout) + 5
        resource.setrlimit(resource.RLIMIT_CPU, (cpu, cpu + 5))
        fsize = max(cap * 16, 1024 * 1024)
        resource.setrlimit(resource.RLIMIT_FSIZE, (fsize, fsize))
    except Exception:
        pass


def _kill_group(proc: subprocess.Popen) -> None:
    if os.name == "nt":
        try:
            proc.terminate()
        except OSError:
            pass
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
    except (OSError, ProcessLookupError):
        try:
            proc.terminate()
        except OSError:
            pass


def run_once(
    argv: List[str],
    env: Dict[str, str],
    cwd: str,
    io_dir: str,
    variant_id: str,
    variant_factor: str,
    limits: Limits,
) -> RunOutcome:
    """Execute `argv` once and return a measured outcome."""
    if not argv:
        raise ValueError("argv must not be empty")

    stdout_path = os.path.join(io_dir, "stdout.bin")
    stderr_path = os.path.join(io_dir, "stderr.bin")
    applied: List[str] = ["argv_only", "wall_timeout", "output_read_cap"]
    preexec = None
    if os.name != "nt":
        applied.append("posix_rlimit_cpu")
        applied.append("posix_rlimit_fsize")
        preexec = lambda: _child_limits(limits.timeout_seconds,  # noqa: E731
                                        limits.max_output_bytes)

    started = time.monotonic()
    status = "EXITED"
    exit_code: Optional[int] = None
    reason = ""
    try:
        with open(stdout_path, "wb") as out, open(stderr_path, "wb") as err:
            proc = subprocess.Popen(
                argv, cwd=cwd, env=env, stdout=out, stderr=err,
                stdin=subprocess.DEVNULL, shell=False,
                start_new_session=(os.name != "nt"), preexec_fn=preexec,
            )
            try:
                exit_code = proc.wait(timeout=limits.timeout_seconds)
            except subprocess.TimeoutExpired:
                status = "TIMEOUT"
                reason = "wall clock timeout after %ss" % limits.timeout_seconds
                _kill_group(proc)
                try:
                    exit_code = proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    if os.name == "nt":
                        proc.kill()
                    else:
                        try:
                            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                        except OSError:
                            proc.kill()
                    exit_code = proc.wait()
    except (OSError, ValueError) as exc:
        status = "SPAWN_ERROR"
        reason = "%s: %s" % (type(exc).__name__, str(exc)[:200])
        for p in (stdout_path, stderr_path):
            if not os.path.exists(p):
                with open(p, "wb"):
                    pass

    duration = int((time.monotonic() - started) * 1000)
    out_hash, out_size = _digest_and_size(stdout_path)
    err_hash, err_size = _digest_and_size(stderr_path)

    if status == "EXITED" and exit_code is not None and exit_code < 0:
        status = "RESOURCE_EXCEEDED"
        reason = "child terminated by signal %d" % (-exit_code)
    if status == "EXITED" and out_size + err_size > limits.max_output_bytes * 2:
        applied.append("output_over_budget_warning")

    comparable = status == "EXITED"
    if not comparable and not reason:
        reason = "run did not complete cleanly (%s)" % status

    return RunOutcome(
        variant_id=variant_id,
        variant_factor=variant_factor,
        status=status,
        exit_code=exit_code,
        stdout_sha256=out_hash,
        stderr_sha256=err_hash,
        stdout_bytes=out_size,
        stderr_bytes=err_size,
        stdout_preview=_preview(stdout_path, limits.max_preview_bytes),
        stderr_preview=_preview(stderr_path, limits.max_preview_bytes),
        duration_ms=duration,
        comparable=comparable,
        incomparable_reason=reason,
        limits_applied=applied,
    )
