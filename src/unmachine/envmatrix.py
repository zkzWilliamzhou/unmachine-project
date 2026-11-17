"""The experiment matrix.

Every variant changes exactly one named factor. All env deltas a variant applies
are recorded in its spec and shipped in the receipt, so a reader can audit what
"one factor" meant. Nothing here executes a process.
"""

import os
from typing import Dict, Iterable, List, Optional

from .model import VariantSpec

HOME_TOKEN = "@EMPTY_HOME@"
TMP_TOKEN = "@PRIVATE_TMP@"
PROXY_SENTINEL = "http://127.0.0.1:1"
FROZEN_EPOCH = "1700000000"

_FROZEN_PATH = (
    r"C:\Windows\System32;C:\Windows" if os.name == "nt" else "/usr/bin:/bin"
)

_ALLOWLIST = (
    "PATH", "HOME", "SYSTEMROOT", "COMSPEC", "WINDIR", "PATHEXT", "USERPROFILE"
)

# Python's expanduser("~") ignores HOME on Windows and reads USERPROFILE (then
# HOMEDRIVE + HOMEPATH). Clearing only HOME would make empty_home a no-op there,
# so the same single "home_state" factor declares the extra names on Windows.
_HOME_DELTAS = {
    "HOME": HOME_TOKEN,
    "XDG_CONFIG_HOME": HOME_TOKEN + "/.config",
    "XDG_CACHE_HOME": HOME_TOKEN + "/.cache",
    "XDG_DATA_HOME": HOME_TOKEN + "/.local/share",
}
_HOME_LABEL = "empty HOME and empty XDG config/cache/data dirs"
if os.name == "nt":
    _HOME_DELTAS["USERPROFILE"] = HOME_TOKEN
    _HOME_LABEL += " and Windows USERPROFILE"

BASELINE = VariantSpec(
    id="baseline",
    factor="none",
    label="ambient baseline (unchanged machine environment)",
    strength="control",
    cannot_establish=(
        "Nothing by itself. This is the reference condition for all comparisons."
    ),
)

VARIANTS: List[VariantSpec] = [
    VariantSpec(
        id="empty_home",
        factor="home_state",
        label=_HOME_LABEL,
        strength="observation",
        cannot_establish=(
            "That no system config, absolute-path dependency, or external cache remains."
        ),
        env_deltas=dict(_HOME_DELTAS),
    ),
    VariantSpec(
        id="scrubbed_env",
        factor="inherited_env",
        label="only a minimal allowlist of inherited variables survives",
        strength="observation",
        cannot_establish="That child processes will not reintroduce variables.",
        env_mode="allowlist",
    ),
    VariantSpec(
        id="frozen_path",
        factor="path",
        label="PATH restricted to system directories",
        strength="observation",
        cannot_establish="That the interpreter will use the expected toolchain.",
        env_deltas={"PATH": _FROZEN_PATH},
    ),
    VariantSpec(
        id="utc_timezone",
        factor="timezone",
        label="TZ forced to UTC",
        strength="observation",
        cannot_establish="That all time conversion paths were controlled.",
        env_deltas={"TZ": "UTC"},
    ),
    VariantSpec(
        id="c_locale",
        factor="locale",
        label="LC_ALL and LANG forced to C",
        strength="observation",
        cannot_establish="That every encoding or collation path was controlled.",
        env_deltas={"LC_ALL": "C", "LANG": "C"},
    ),
    VariantSpec(
        id="frozen_hash_seed",
        factor="hash_seed_and_epoch",
        label="PYTHONHASHSEED and SOURCE_DATE_EPOCH frozen",
        strength="observation",
        cannot_establish="That randomness, wall clock, or scheduling were controlled.",
        env_deltas={"PYTHONHASHSEED": "0", "SOURCE_DATE_EPOCH": FROZEN_EPOCH},
    ),
    VariantSpec(
        id="tracked_only",
        factor="untracked_files",
        label="workspace contains only git-tracked files",
        strength="observation",
        cannot_establish="That ignored build outputs or external files are unreachable.",
        workspace_mode="tracked",
    ),
    VariantSpec(
        id="private_tmp",
        factor="temp_state",
        label="TMPDIR/TMP/TEMP pointed at a fresh private directory",
        strength="observation",
        cannot_establish="That temp state is unreachable through other paths.",
        env_deltas={"TMPDIR": TMP_TOKEN, "TMP": TMP_TOKEN, "TEMP": TMP_TOKEN},
    ),
    VariantSpec(
        id="dead_proxy",
        factor="proxy_perturbation",
        label="proxy variables pointed at a closed local port",
        strength="best-effort",
        cannot_establish=(
            "That DNS, raw sockets, active tunnels, or non-proxy network paths are "
            "blocked. This is a proxy perturbation, not network isolation."
        ),
        env_deltas={
            "HTTP_PROXY": PROXY_SENTINEL,
            "HTTPS_PROXY": PROXY_SENTINEL,
            "ALL_PROXY": PROXY_SENTINEL,
            "http_proxy": PROXY_SENTINEL,
            "https_proxy": PROXY_SENTINEL,
            "all_proxy": PROXY_SENTINEL,
            "NO_PROXY": "",
            "no_proxy": "",
        },
    ),
]

QUICK_IDS = ("empty_home", "tracked_only", "c_locale", "frozen_path")


def select_variants(
    matrix: str = "all",
    include: Optional[Iterable[str]] = None,
    exclude: Optional[Iterable[str]] = None,
) -> List[VariantSpec]:
    """Return the ordered variant list. Raises ValueError on unknown ids."""
    known = {v.id: v for v in VARIANTS}
    inc = set(include or ())
    exc = set(exclude or ())
    unknown = (inc | exc) - set(known)
    if unknown:
        raise ValueError("unknown variant id(s): " + ", ".join(sorted(unknown)))

    if matrix == "quick":
        chosen = [v for v in VARIANTS if v.id in set(QUICK_IDS)]
    elif matrix == "all":
        chosen = list(VARIANTS)
    else:
        raise ValueError("unknown matrix: " + str(matrix))

    chosen = [v for v in chosen if v.id not in exc]
    by_id = {v.id: v for v in chosen}
    for vid in sorted(inc):
        if vid not in by_id:
            by_id[vid] = known[vid]
    if inc:
        chosen = [v for v in VARIANTS if v.id in by_id]
    return chosen


def _resolve(value: Optional[str], home_dir: str, tmp_dir: str) -> Optional[str]:
    if value is None:
        return None
    out = value.replace(HOME_TOKEN, home_dir).replace(TMP_TOKEN, tmp_dir)
    return out


def _set_ci(env: Dict[str, str], key: str, value: Optional[str]) -> None:
    """Set or remove a variable, respecting case-insensitive env on Windows."""
    folded = key.upper()
    for existing in [k for k in env if k.upper() == folded]:
        del env[existing]
    if value is not None:
        env[key] = value


def build_env(
    spec: VariantSpec,
    ambient: Dict[str, str],
    home_dir: str = "",
    tmp_dir: str = "",
) -> Dict[str, str]:
    """Build the child environment for one run.

    No marker variable is injected: adding a per-variant variable would itself be
    a second changed factor and would confound the experiment.
    """
    if spec.env_mode == "allowlist":
        allowed = {k.upper() for k in _ALLOWLIST}
        env = {k: v for k, v in ambient.items() if k.upper() in allowed}
    elif spec.env_mode == "deltas":
        env = dict(ambient)
    else:
        raise ValueError("unknown env_mode: " + spec.env_mode)

    for key, raw in spec.env_deltas.items():
        _set_ci(env, key, _resolve(raw, home_dir, tmp_dir))
    return env


def factor_delta(spec: VariantSpec, ambient: Dict[str, str],
                 home_dir: str, tmp_dir: str) -> Dict[str, List[str]]:
    """Audit helper: which variable NAMES changed relative to ambient.

    Only names are returned. Values are never returned and never enter a receipt.
    """
    built = build_env(spec, ambient, home_dir, tmp_dir)
    before = {k.upper() for k in ambient}
    after = {k.upper() for k in built}
    changed_values = {
        k.upper() for k in set(ambient) & set(built)
        if ambient[k] != built[k]
    }
    return {
        "added": sorted(after - before),
        "removed": sorted(before - after),
        "changed": sorted(changed_values),
    }
