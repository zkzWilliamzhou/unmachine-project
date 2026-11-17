"""Plain-text rendering. Short lines, no decoration that implies certainty."""

from typing import List

from . import DEPENDS_ON, HERMETIC, INCONCLUSIVE, NONDETERMINISTIC

_RULE = "-" * 68


def render(receipt: dict) -> str:
    a = receipt["analysis"]
    verdict = a["verdict"]
    lines: List[str] = []
    lines.append("unmachine %s  |  %s" % (receipt["tool_version"], verdict))
    lines.append(_RULE)
    lines.append("command : %s" % " ".join(receipt["command"]))
    lines.append("matrix  : %d factors, %d baseline runs" %
                 (len(receipt["matrix"]), len(receipt["baseline"])))
    lines.append("scope   : differential diagnostic, not a sandbox")
    lines.append(_RULE)

    if verdict == NONDETERMINISTIC:
        lines.append("Baseline runs disagree. No factor is attributed.")
        for note in a["notes"]:
            lines.append("  " + note)
    elif verdict == DEPENDS_ON:
        lines.append("Factors that changed the result (each confirmed once):")
        for dep in a["dependencies"]:
            e = dep["evidence"]
            lines.append("  %-22s baseline exit=%s -> variant exit=%s" %
                         (dep["factor"], e["baseline_exit"], e["variant_exit"]))
    elif verdict == INCONCLUSIVE:
        lines.append("Not enough evidence to name a factor.")
        for item in a["inconclusive_factors"]:
            lines.append("  %-22s %s" % (item["factor"], item["reason"]))
    elif verdict == HERMETIC:
        lines.append("No dependency detected in the tested matrix.")
        for note in a["notes"]:
            lines.append("  " + note)

    if a.get("inconclusive_factors") and verdict == DEPENDS_ON:
        lines.append("Unresolved factors (not counted as dependencies):")
        for item in a["inconclusive_factors"]:
            lines.append("  %-22s %s" % (item["factor"], item["reason"]))

    best_effort = [m for m in receipt["matrix"] if m["strength"] == "best-effort"]
    if best_effort:
        lines.append(_RULE)
        lines.append("Best-effort controls (not isolation):")
        for item in best_effort:
            lines.append("  %s: %s" % (item["id"], item["label"]))
            lines.append("    cannot establish: %s" % item["cannot_establish"])
    if receipt.get("warnings"):
        lines.append("Warnings:")
        for w in receipt["warnings"]:
            lines.append("  " + w)
    lines.append(_RULE)
    lines.append("Limits : " + receipt["limitations"][0])
    lines.append("          " + receipt["limitations"][2])
    lines.append("Receipt: %s" % receipt["digest"])
    return "\n".join(lines)
