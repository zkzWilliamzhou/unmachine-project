"""Attribution. This module is pure: no I/O, no clocks, no randomness.

Rules, in priority order:
  1. An unstable baseline means NONDETERMINISTIC. No cause is named.
  2. A variant that could not be measured is INCONCLUSIVE, not a dependency.
  3. A changed variant is only a candidate until a confirmation run repeats it.
  4. Several candidates stay a set. We never invent a single root cause.
"""

from typing import Dict, List, Optional, Sequence, Tuple

from . import DEPENDS_ON, HERMETIC, INCONCLUSIVE, NONDETERMINISTIC
from .model import RunOutcome


def signature(o: RunOutcome) -> Tuple:
    """The dimensions that must match for two runs to count as the same result."""
    effects = tuple(sorted((e.path, e.kind) for e in o.side_effects))
    return (o.status, o.exit_code, o.stdout_sha256, o.stderr_sha256, effects)


def candidate_ids(baselines: Sequence[RunOutcome],
                  variants: Sequence[RunOutcome]) -> List[str]:
    """Variant ids worth re-running. Returns [] when attribution is unsafe."""
    if len(baselines) < 2 or any(not b.comparable for b in baselines):
        return []
    sigs = {signature(b) for b in baselines}
    if len(sigs) > 1:
        return []
    base = next(iter(sigs))
    return [o.variant_id for o in variants
            if o.comparable and signature(o) != base]


def _short_reason(o: RunOutcome) -> str:
    bits = ["status=%s" % o.status, "exit=%s" % o.exit_code]
    if o.stdout_preview:
        bits.append("stdout=%r" % o.stdout_preview[:60])
    if o.stderr_preview:
        bits.append("stderr=%r" % o.stderr_preview[:60])
    return ", ".join(bits)


def analyze(
    baselines: Sequence[RunOutcome],
    variants: Sequence[RunOutcome],
    confirmations: Optional[Dict[str, RunOutcome]] = None,
) -> dict:
    """Return the verdict block. `confirmations` maps variant id to its re-run."""
    confirmations = confirmations or {}
    result = {
        "verdict": None,
        "baseline_stable": False,
        "baseline_signatures": [],
        "dependencies": [],
        "candidates": [],
        "inconclusive_factors": [],
        "unchanged_factors": [],
        "notes": [],
    }

    if len(baselines) < 2:
        result["verdict"] = INCONCLUSIVE
        result["notes"].append("fewer than two baseline runs were recorded")
        return result

    base_sigs = [signature(o) for o in baselines]
    result["baseline_signatures"] = [
        {"exit_code": o.exit_code, "stdout_sha256": o.stdout_sha256,
         "stderr_sha256": o.stderr_sha256, "status": o.status}
        for o in baselines
    ]

    if any(not o.comparable for o in baselines):
        result["verdict"] = INCONCLUSIVE
        result["notes"].append(
            "a baseline run did not complete cleanly: " +
            "; ".join(o.incomparable_reason for o in baselines if not o.comparable)
        )
        return result

    if len(set(base_sigs)) > 1:
        result["verdict"] = NONDETERMINISTIC
        result["notes"].append(
            "baseline runs disagree without any perturbation; "
            "no factor can be attributed"
        )
        result["notes"].extend(_short_reason(o) for o in baselines)
        return result

    result["baseline_stable"] = True
    base_sig = base_sigs[0]
    originals = {o.variant_id: o for o in variants}

    for o in variants:
        if not o.comparable:
            result["inconclusive_factors"].append({
                "factor": o.variant_factor,
                "variant_id": o.variant_id,
                "reason": o.incomparable_reason or o.status,
            })
            continue
        if signature(o) == base_sig:
            result["unchanged_factors"].append(o.variant_factor)
            continue
        result["candidates"].append({
            "factor": o.variant_factor,
            "variant_id": o.variant_id,
            "evidence": {
                "baseline": _short_reason(baselines[0]),
                "variant": _short_reason(o),
                "baseline_exit": baselines[0].exit_code,
                "variant_exit": o.exit_code,
                "baseline_stdout_sha256": baselines[0].stdout_sha256,
                "variant_stdout_sha256": o.stdout_sha256,
            },
        })

    for cand in result["candidates"]:
        vid = cand["variant_id"]
        again = confirmations.get(vid)
        if again is None:
            result["inconclusive_factors"].append({
                "factor": cand["factor"], "variant_id": vid,
                "reason": "no confirmation re-run was recorded",
            })
            continue
        if not again.comparable:
            result["inconclusive_factors"].append({
                "factor": cand["factor"], "variant_id": vid,
                "reason": "confirmation run did not complete cleanly",
            })
            continue
        if signature(again) != signature(originals[vid]):
            result["inconclusive_factors"].append({
                "factor": cand["factor"], "variant_id": vid,
                "reason": "the effect did not repeat in the confirmation run",
            })
            continue
        result["dependencies"].append({
            "factor": cand["factor"],
            "variant_id": vid,
            "strength": "observed difference repeated once",
            "evidence": cand["evidence"],
        })

    # Every candidate has now been resolved into either a dependency or an
    # inconclusive factor. Leaving raw candidates here would double-report them.
    result["candidates"] = []

    if result["dependencies"]:
        result["verdict"] = DEPENDS_ON
        if len(result["dependencies"]) > 1:
            result["notes"].append(
                "multiple factors changed the result; reported as a set, "
                "not a single root cause"
            )
    elif result["inconclusive_factors"]:
        result["verdict"] = INCONCLUSIVE
    else:
        result["verdict"] = HERMETIC
        result["notes"].append(
            "no dependency detected within the tested matrix on this machine "
            "and at this time"
        )
    return result
