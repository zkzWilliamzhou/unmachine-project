"""Canonical, offline-verifiable receipts. No env values, no file content."""

import hashlib
import json
import os
import sys
from typing import Dict, List, Tuple

from . import SCHEMA_VERSION, __version__

_ALLOWED_TOP = frozenset({
    "schema_version", "tool_version", "python_version", "platform",
    "generated_at", "run_id", "command", "command_sha256", "project_root",
    "policy", "matrix", "baseline", "variants", "analysis", "limitations",
    "prohibited_claims", "trace", "warnings", "digest",
})

LIMITATIONS = [
    "This is a differential diagnostic, not a sandbox or security boundary.",
    "Pure Python cannot block network calls, filesystem access, or signals.",
    "A filesystem diff records paths, sizes and hashes, never file content; "
    "it does not prove causation.",
    "Only the factors in the matrix were tested. HERMETIC is scoped to that matrix.",
    "External side effects (remote APIs, databases, pushes, email) are not observed.",
    "The Python trace hook sees only open() events in the interpreter that loaded it.",
    "Redaction is best-effort; do not share receipts containing sensitive output.",
    "One confirmation run is experimental support, not proof of causation.",
]

PROHIBITED_CLAIMS = [
    "first tool to detect hidden dependencies",
    "secure sandbox or OS-level isolation",
    "dead proxy variables block network access",
    "clearing HOME, PATH or caches proves hermeticity",
    "a cleaned working directory is a container",
    "a filesystem diff proves causation",
    "a Python audit hook observes every filesystem access",
    "one passing run proves cross-machine reproducibility",
    "safe to run arbitrary untrusted commands",
]


def canonical_bytes(obj: dict) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=True, allow_nan=False).encode("utf-8")


def digest_of(body: dict) -> str:
    bare = {k: v for k, v in body.items() if k != "digest"}
    return "sha256:" + hashlib.sha256(canonical_bytes(bare)).hexdigest()


def seal(body: dict) -> dict:
    out = dict(body)
    out["schema_version"] = SCHEMA_VERSION
    out["tool_version"] = __version__
    out["digest"] = digest_of(out)
    return out


def exact_command_digest(command: List[str]) -> str:
    """Bind the exact argv without storing it in a shareable receipt."""
    payload = json.dumps(list(command), ensure_ascii=False,
                         separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def build_receipt(
    command: List[str],
    project_root: str,
    policy: dict,
    matrix: List[dict],
    baseline: List[dict],
    variants: List[dict],
    analysis: dict,
    trace: dict,
    warnings: List[str],
    run_id: str,
    generated_at: str,
    command_sha256: str = "",
) -> dict:
    body = {
        "schema_version": SCHEMA_VERSION,
        "tool_version": __version__,
        "python_version": sys.version.split()[0],
        "platform": sys.platform,
        "generated_at": generated_at,
        "run_id": run_id,
        "command": list(command),
        "command_sha256": command_sha256 or exact_command_digest(command),
        "project_root": project_root,
        "policy": policy,
        "matrix": matrix,
        "baseline": baseline,
        "variants": variants,
        "analysis": analysis,
        "trace": trace,
        "warnings": list(warnings),
        "limitations": list(LIMITATIONS),
        "prohibited_claims": list(PROHIBITED_CLAIMS),
    }
    return seal(body)


def golden_view(receipt: dict) -> dict:
    """Deterministic projection used by the behavior-preservation proof.

    Volatile top-level fields, wall-clock durations, and environment-dependent
    host facts are removed. Everything else is compared byte for byte.
    """
    volatile = {"generated_at", "run_id", "digest", "python_version", "platform"}
    out = {k: v for k, v in receipt.items() if k not in volatile}
    out.pop("command_sha256", None)
    for group in ("baseline", "variants"):
        if group in out:
            out[group] = [
                {k: v for k, v in item.items() if k != "duration_ms"}
                for item in out[group]
            ]
    return {"top": out}


def verify_file(path: str) -> Tuple[bool, str]:
    """Recompute the digest and reject malformed or unknown receipts."""
    try:
        with open(path, "r", encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError) as exc:
        return False, "cannot read receipt: %s" % exc
    if not isinstance(obj, dict):
        return False, "receipt is not a JSON object"
    if obj.get("schema_version") != SCHEMA_VERSION:
        return False, "unsupported schema_version: %r" % obj.get("schema_version")
    unknown = set(obj) - _ALLOWED_TOP
    if unknown:
        return False, "unknown top-level field(s): " + ", ".join(sorted(unknown))
    if not isinstance(obj.get("digest"), str):
        return False, "missing digest"
    expected = digest_of(obj)
    if not _constant_eq(obj["digest"], expected):
        return False, "digest mismatch: receipt was modified after sealing"
    return True, "receipt integrity verified (%s)" % obj["digest"]


def _constant_eq(a: str, b: str) -> bool:
    if len(a) != len(b):
        return False
    acc = 0
    for x, y in zip(a, b):
        acc |= ord(x) ^ ord(y)
    return acc == 0


def safe_write(path: str, receipt: dict) -> None:
    """Write with 0o600. Refuse symlinks and non-regular existing targets."""
    target = os.path.abspath(path)
    if os.path.lexists(target):
        if os.path.islink(target) or not os.path.isfile(target):
            raise OSError("refusing to overwrite non-regular receipt path")
    parent = os.path.dirname(target)
    if parent and not os.path.isdir(parent):
        raise OSError("receipt parent directory does not exist: " + parent)
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(receipt, fh, sort_keys=True, indent=2, ensure_ascii=True)
        fh.write("\n")
