"""Data records. No I/O, no process logic, no global mutable state."""

from dataclasses import asdict, dataclass, field
from typing import Dict, List, Optional


@dataclass(frozen=True)
class VariantSpec:
    """One experimental perturbation. Exactly one named factor changes."""

    id: str
    factor: str
    label: str
    strength: str
    cannot_establish: str
    env_deltas: Dict[str, Optional[str]] = field(default_factory=dict)
    env_mode: str = "deltas"
    workspace_mode: str = "full"

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class SideEffect:
    path: str
    kind: str
    size_before: Optional[int] = None
    size_after: Optional[int] = None
    symlink_escapes: bool = False

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class RunOutcome:
    """One measured run. `comparable` decides whether it may enter attribution."""

    variant_id: str
    variant_factor: str
    status: str
    exit_code: Optional[int]
    stdout_sha256: str
    stderr_sha256: str
    stdout_bytes: int
    stderr_bytes: int
    stdout_preview: str
    stderr_preview: str
    duration_ms: int
    comparable: bool
    incomparable_reason: str = ""
    side_effects: List[SideEffect] = field(default_factory=list)
    trace_events: List[dict] = field(default_factory=list)
    trace_active: bool = False
    limits_applied: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "variant_id": self.variant_id,
            "variant_factor": self.variant_factor,
            "status": self.status,
            "exit_code": self.exit_code,
            "stdout_sha256": self.stdout_sha256,
            "stderr_sha256": self.stderr_sha256,
            "stdout_bytes": self.stdout_bytes,
            "stderr_bytes": self.stderr_bytes,
            "stdout_preview": self.stdout_preview,
            "stderr_preview": self.stderr_preview,
            "duration_ms": self.duration_ms,
            "comparable": self.comparable,
            "incomparable_reason": self.incomparable_reason,
            "side_effects": [s.to_dict() for s in self.side_effects],
            "trace_events": list(self.trace_events),
            "trace_active": self.trace_active,
            "limits_applied": list(self.limits_applied),
        }


@dataclass(frozen=True)
class Limits:
    timeout_seconds: float = 30.0
    max_output_bytes: int = 1024 * 1024
    max_preview_bytes: int = 240
    max_files: int = 20000
    max_total_bytes: int = 256 * 1024 * 1024
    max_depth: int = 24
    max_traces: int = 200

    def to_dict(self) -> dict:
        return asdict(self)
