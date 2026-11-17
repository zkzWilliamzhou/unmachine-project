# Architecture

## The shape

A deep module behind a small interface. `cli.py` parses arguments and renders.
`orchestrator.Session.run()` owns the entire experiment. Everything else is a
leaf with no knowledge of flags, exit codes, or the CLI.

```text
cli.py                    argparse, --verify, --out, stdout rendering, exit codes
  |
  +-> orchestrator.py     Request -> Session.run() -> sealed receipt dict
        |
        +-> envmatrix.py  pure: variant specs, env construction, name-only deltas
        +-> workspace.py  private run roots, symlink-safe copy, compact snapshots
        +-> runner.py     argv-only subprocess, timeouts, caps, redaction, digests
        +-> trace.py      opt-in sitecustomize hook, activation reporting
        +-> analyzer.py   pure: signatures, flake priority, confirmation, verdict
        +-> receipt.py    canonical JSON, SHA-256 seal, offline verification
        +-> report.py     plain text rendering
        +-> model.py      frozen value objects

analyzer.py has no I/O, no clock, and no randomness. That is deliberate: the
most safety-critical reasoning in the program is the easiest part to test.
```

## Seams

| Seam | Data crossing it | Why it is here |
|---|---|---|
| `Request` | immutable experiment description | CLI cannot leak argparse state into measurement |
| `Session.run()` | one sealed receipt dict | All mechanics live behind one call |
| `RunOutcome` | measured run, incl. `comparable` | A failed measurement stays visible as data, never becomes an exception that hides it |
| `VariantSpec` | one named factor and its declared env deltas | The single-factor invariant is a property of the data, not of a comment |
| `digest` | canonical bytes | Verification needs one definition of what was sealed |

## Invariants

1. **One factor per variant.** `envmatrix.VARIANTS` each declare their env
   deltas; `test_each_variant_changes_only_its_declared_names` enforces it.
   Where a factor implies several variable names, the receipt lists all of
   them in `env_name_deltas`.
2. **No marker variables.** The baseline env is byte-identical to ambient.
   A per-variant marker would be an undeclared second factor.
3. **Flake before attribution.** `analyzer` returns `NONDETERMINISTIC` on any
   baseline disagreement and never names a cause afterward.
4. **Confirmation before dependency.** `candidate_ids()` selects re-runs;
   an effect that does not repeat is `INCONCLUSIVE`.
5. **Uniform trace patch.** When `--trace-python` is on, the same `PYTHONPATH`
   patch is applied to baselines, variants, and confirmations. It is a constant
   of the experiment, not a factor.
6. **No implicit execution.** No config discovery, no shell, no install, no
   network. The user's argv is the only command that runs.
7. **Receipts carry their own limits.** `limitations` and
   `prohibited_claims` are sealed fields, not just README prose.

## The architecture pass

`improve-codebase-architecture` was applied as a **structure-only** change. The
frozen rule: public flags, `--help`, `--version`, receipt schema, verdicts, and
exit codes do not move.

### What moved

- `cli.py` shrank from 239 lines to 129. It no longer constructs environments,
  snapshots workspaces, runs processes, selects confirmations, or builds
  receipts.
- `orchestrator.py` was introduced as the single deep module. `Request` is a
  frozen dataclass; `Session` owns `Workspace`, warnings, cleanup, and the
  experiment sequence.
- `analyzer.candidate_ids()` became the explicit re-run selector instead of a
  private probe pass inside the CLI.
- `clock` and `run_id` became injectable `Session` arguments, which made the
  equivalence corpus deterministic without changing normal CLI behavior.
- `TRACE_SCOPE` moved next to the mechanics it describes.

### What did not move

Nine factors in the same order, two baseline runs, one confirmation per
candidate, the same `SETUP_ERROR` handling, the same redaction order, the same
receipt field order, the same report text, the same exit codes.

### Equivalence proof

`tools/behavior_check.py` freezes six observations from four real CLI runs
(hermetic, home dependency, tracked-only, secret redaction) plus `--help` and
`--version`. Each receipt is projected through `receipt.golden_view()` to strip
run id, timestamp, wall-clock durations, digest, and host facts, then
canonicalized and hashed. `golden/before/manifest.json` holds the pre-refactor
SHA-256 values.

```text
$ python tools/behavior_check.py freeze golden/before
froze 6 observations into golden/before

$ python tools/behavior_check.py compare golden/before
compared 6 observations against golden/before
  PASS every observation is byte-identical
COMPARE_EXIT:0
```

Additional gates after the refactor:

```text
Ran 59 tests in 12.161s
OK
ROUND 1..10  all PASS
```

### A regression the gate caught

The first comparison after the refactor did not report a subtle diff. It
crashed:

```text
TypeError: Session._one() missing 1 required positional argument: 'tracked'
```

The refactor had dropped the `tracked` argument at all three call sites. The
golden gate refused to accept a structural change that broke the program, the
call sites were repaired, and the comparison was re-run from scratch. This is
recorded in `REVIEW_LOG.md` as defect 10. No function was changed to make the
comparison pass.

### Known gap in the proof

`golden_view()` deliberately excludes `command_sha256`, because that field was
added in the same pre-refactor change that created the frozen corpus. It is
covered separately: `receipt.exact_command_digest()` is a pure function of the
exact argv, and `test_exact_command_digest_is_stable` verifies it. The proof
compares every other sealed field.

## What I would deepen next

- A `Policy` object replacing the dict literal in `Session._policy()`, so
  limits and matrix selection are validated before any process starts.
- A pluggable isolation backend interface, with the current pure-Python backend
  explicitly labelled `best-effort` in the receipt.
- A replay command that re-runs a recorded protocol from a receipt without
  re-diagnosing.

None of these are in v0.1.0. Each would change the receipt schema, which is
frozen.
