"""Experiment mechanics behind one small interface: `Session.run()`.

Everything that measures, compares, seals, or cleans up lives here. The CLI only
parses arguments and presents the returned receipt. This is a structure-only
module: public flags, receipt fields, verdicts and exit codes are frozen by
`tools/behavior_check.py`.
"""

import datetime
import os
import secrets
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from . import analyzer, envmatrix, receipt as receipt_mod, runner, trace
from .model import Limits, RunOutcome, VariantSpec
from .workspace import Workspace, WorkspaceError

TRACE_SCOPE = (
    "opt-in sitecustomize hook; observes open() events outside the workspace in "
    "the interpreter that loaded it only; not subprocesses, C extensions, "
    "interpreter startup, or foreign runtimes"
)


@dataclass(frozen=True)
class Request:
    """The complete, immutable description of one diagnosis."""

    command: List[str]
    project_root: str
    matrix: str = "all"
    include: Tuple[str, ...] = ()
    exclude: Tuple[str, ...] = ()
    timeout: float = 30.0
    max_output_bytes: int = 1024 * 1024
    trace_python: bool = False


class Session:
    """Owns the whole experiment. `run()` returns a sealed receipt dict.

    `ambient`, `clock`, and `run_id` are injectable for tests and for the
    behavior-equivalence harness. Defaults reproduce a normal CLI run exactly.
    """

    def __init__(
        self,
        request: Request,
        ambient: Optional[Dict[str, str]] = None,
        clock: Optional[Callable[[], str]] = None,
        run_id: Optional[str] = None,
    ):
        self.request = request
        self.ambient = dict(os.environ if ambient is None else ambient)
        self._now = clock or (lambda: datetime.datetime.now(
            datetime.timezone.utc).isoformat())
        self._run_id = run_id or secrets.token_hex(16)
        self._validate()
        self.limits = Limits(timeout_seconds=request.timeout,
                             max_output_bytes=request.max_output_bytes)
        self.workspace = Workspace(request.project_root, self.limits)
        self.warnings: List[str] = list(self.workspace.warnings)
        self.cleanup_errors: List[str] = []

    def _validate(self) -> None:
        r = self.request
        if r.timeout <= 0 or r.timeout > 3600:
            raise ValueError("--timeout must be in (0, 3600]")
        if r.max_output_bytes < 1024:
            raise ValueError("--max-output-bytes must be at least 1024")
        if not r.command:
            raise ValueError("a command is required")

    def run(self) -> dict:
        try:
            return self._experiment()
        finally:
            self.cleanup_errors = self.workspace.close()

    # ---------- internals ----------

    @staticmethod
    def _setup_failure(spec: VariantSpec, reason: str) -> RunOutcome:
        import hashlib
        empty = hashlib.sha256(b"").hexdigest()
        return RunOutcome(
            variant_id=spec.id, variant_factor=spec.factor,
            status="SETUP_ERROR", exit_code=None,
            stdout_sha256=empty, stderr_sha256=empty,
            stdout_bytes=0, stderr_bytes=0,
            stdout_preview="", stderr_preview="",
            duration_ms=0, comparable=False,
            incomparable_reason="workspace setup failed: " + reason,
        )

    def _one(self, spec: VariantSpec, tracked) -> RunOutcome:
        try:
            paths = self.workspace.make_run(spec.workspace_mode, tracked)
        except WorkspaceError as exc:
            return self._setup_failure(spec, str(exc))
        env = envmatrix.build_env(spec, self.ambient, paths.home, paths.tmp)
        events_path = ""
        if self.request.trace_python:
            patch, events_path = trace.prepare(paths.run_root, paths.work)
            env.update(patch)  # applied to every run, including both baselines
        before = self.workspace.snapshot(paths.run_root)
        outcome = runner.run_once(
            self.request.command, env, paths.work, paths.io,
            spec.id, spec.factor, self.limits,
        )
        after = self.workspace.snapshot(paths.run_root)
        outcome.side_effects = self.workspace.diff(before, after)
        if events_path:
            events, active = trace.read_events(
                events_path, self.limits.max_traces, paths.work)
            outcome.trace_events = events
            outcome.trace_active = active
        return outcome

    def _matrix(self, specs: Sequence[VariantSpec]) -> List[dict]:
        matrix = []
        for spec in specs:
            item = spec.to_dict()
            item["env_name_deltas"] = envmatrix.factor_delta(
                spec, self.ambient, "@EMPTY_HOME@", "@PRIVATE_TMP@")
            matrix.append(item)
        return matrix

    def _policy(self, specs: Sequence[VariantSpec]) -> dict:
        return {
            "limits": self.limits.to_dict(),
            "matrix_mode": self.request.matrix,
            "baseline_runs": 2,
            "confirmation_runs_per_candidate": 1,
            "single_factor_per_variant": True,
            "trace_python": bool(self.request.trace_python),
            "ambient_env_names": sorted({k.upper() for k in self.ambient}),
            "included_variants": [s.id for s in specs],
            "excluded_variants": list(self.request.exclude),
            "side_effect_capture": "paths, sizes, truncated hashes only",
            "command_display": "best-effort redacted",
        }

    def _experiment(self) -> dict:
        request = self.request
        tracked = self.workspace.tracked_paths()
        specs = envmatrix.select_variants(
            request.matrix, request.include, request.exclude)
        if tracked is None and any(s.workspace_mode == "tracked" for s in specs):
            self.warnings.append(
                "git tracked-file list unavailable; tracked_only cannot be measured"
            )

        baselines = [self._one(envmatrix.BASELINE, tracked) for _ in range(2)]
        variants = [self._one(s, tracked) for s in specs]

        confirmations: Dict[str, RunOutcome] = {}
        for vid in analyzer.candidate_ids(baselines, variants):
            spec = next(s for s in specs if s.id == vid)
            confirmations[vid] = self._one(spec, tracked)

        analysis = analyzer.analyze(baselines, variants, confirmations)
        all_runs = baselines + variants + list(confirmations.values())
        trace_block = {
            "enabled": bool(request.trace_python),
            "activated": any(o.trace_active for o in all_runs),
            "scope": TRACE_SCOPE,
            "outside_read_events": sum(len(o.trace_events) for o in all_runs),
        }
        if request.trace_python and not trace_block["activated"]:
            self.warnings.append(
                "Python trace hook did not activate; no observation made")

        return receipt_mod.build_receipt(
            command=[runner.redact(a) for a in request.command],
            command_sha256=receipt_mod.exact_command_digest(request.command),
            project_root=runner.redact(os.path.realpath(request.project_root)),
            policy=self._policy(specs),
            matrix=self._matrix(specs),
            baseline=[o.to_dict() for o in baselines],
            variants=[o.to_dict() for o in variants] +
                     [o.to_dict() for o in confirmations.values()],
            analysis=analysis,
            trace=trace_block,
            warnings=self.warnings,
            run_id=self._run_id,
            generated_at=self._now(),
        )
