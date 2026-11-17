# Review log

Method: each round runs one distinct adversarial probe
(`python tools/review_probes.py N`) and a **fresh** full suite
(`python -m unittest discover -s tests -q`). A round with a red suite is
rejected even when its probe passed. Commands and results below are from actual
runs, not reconstructed.

## Baseline: first suite run

`Ran 52 tests ... FAILED (failures=8)`. Those eight failures were the input to
the first five rounds, not evidence of a working program.

## Defects found and fixed

| # | Defect | Fix | Evidence |
|---|---|---|---|
| 1 | Test harness appended `--json` after `--`; argparse REMAINDER handed it to the child, so no JSON was produced | `invoke_json` inserts the flag before the `--` boundary; README and `--help` state that options must precede `--` | 8 CLI failures → JSON parsed |
| 2 | `tracked_only` without a readable git index raised `WorkspaceError` and aborted the entire diagnosis | Staging failure now becomes a `SETUP_ERROR` outcome with `comparable=False`; that one factor is `INCONCLUSIVE` | probe 9, `test_no_git_index_degrades_one_variant_not_the_whole_run` |
| 3 | The exact command argv was stored in the receipt, so a secret in an argument leaked into a shareable file | Receipt stores a redacted command display plus SHA-256 of the exact argv; new `command_sha256` field whitelisted | probe 6, `test_secret_does_not_reach_receipt` |
| 4 | `analyze()` left unconfirmed candidates in `candidates` **and** in `inconclusive_factors`, double-reporting them | Candidates are fully resolved; added `candidate_ids()` as the explicit re-run selector | `tests/test_analyzer.py` |
| 5 | `golden_view()` kept `duration_ms` inside nested runs and `python_version`/`platform` at the top, so an equivalence proof would be nondeterministic | Volatile and host-dependent fields stripped; durations stripped from nested runs | probe 8, `tools/behavior_check.py` |
| 6 | If a written receipt failed its self-check, the code rebuilt a receipt with a new id but never rewrote the file | Self-check failure now aborts with exit 2 and a clear error | `test_receipt_file_writes_and_verifies` |
| 7 | `PLAN.md` claimed no absolute host paths appear in receipts; paths from the user's own command do appear | Claim corrected to say the tool never infers or discovers host paths | `PLAN.md` |
| 8 | `report.py` printed "That DNS ... are blocked" under a "best-effort" heading, which reads like a blocking claim | Reworded to `cannot establish: ...`, with the label `Best-effort controls (not isolation)` | real demo output in `README.md` |
| 9 | `test_side_effect_change_is_part_of_signature` asserted on the `candidates` field that defect 4 removed | Test now uses `candidate_ids()` and asserts the resolved `INCONCLUSIVE` verdict | round 10 suite |
| 10 | Architecture refactor dropped the captured `tracked` argument: `_one(spec)` raised `TypeError` on every CLI run | All three call sites pass `tracked` explicitly | equivalence gate, second comparison |

## Rounds 1 to 9: probes passed, suites red, all rejected

Each of these rounds ran its own probe and its own fresh suite. Every probe
passed. Every suite reported `FAILED (failures=1)` on the same stale assertion
(defect 9). As manager I rejected all nine rounds. A green probe does not
excuse a red suite.

| Round | Probe examined | Probe | Fresh suite | Verdict |
|---|---|---|---|---|
| 1 | argv injection | PASS | 53 tests, 1 failure | REJECTED |
| 2 | binary / NUL project content | PASS | 53 tests, 1 failure | REJECTED |
| 3 | unicode filenames | PASS | 53 tests, 1 failure | REJECTED |
| 4 | self-referential symlink loop | PASS | 53 tests, 1 failure | REJECTED |
| 5 | redaction backtracking (120k chars) | PASS | 53 tests, 1 failure | REJECTED |
| 6 | secret shapes in output and argv | PASS | 53 tests, 1 failure | REJECTED |
| 7 | receipt tamper rejection | PASS | 53 tests, 1 failure | REJECTED |
| 8 | golden determinism | PASS | 53 tests, 1 failure | REJECTED |
| 9 | missing git index degradation | PASS | 53 tests, 1 failure | REJECTED |

## Round 10: clean-slate gate, accepted

Defect 9 fixed, `--trace-python` covered by three new tests and a tenth probe.

```text
Ran 56 tests in 11.968s
OK
SUITE_EXIT:0
ROUND 1..10  all PASS
ROUND 10 | python trace hook | PASS | activated=True events=2 scope-stated=True
```

## Architecture gate: a regression was caught

The behavior corpus was frozen **before** the refactor: four real CLI runs
(hermetic, home dependency, tracked-only, secret redaction) plus `--help` and
`--version`. Six observations, each SHA-256 recorded in
`golden/before/manifest.json`.

The first comparison after the refactor failed with a crash, not a difference:

```text
TypeError: Session._one() missing 1 required positional argument: 'tracked'
```

That is defect 10. The golden gate did its job: it refused to let a structural
change masquerade as behavior-preserving. After the fix:

```text
=== BEHAVIOR COMPARE ===
compared 6 observations against golden/before
  PASS every observation is byte-identical
COMPARE_EXIT:0
=== FULL SUITE ===
Ran 59 tests in 12.161s
OK
SUITE_EXIT:0
=== ALL 10 PROBES ===
ROUND 1..10 all PASS
```

Three tests were added for the new `Session` interface (56 → 59). The public
surface did not change: same flags, same help text, same version string, same
receipt schema, same verdicts, same exit codes.

## What was examined but not changed

- Probe 5 measured redaction on 120,000 characters at 0.002s. No regex change
  was needed.
- Probes 2, 3 and 4 found no crash on binary content, non-ASCII names, or a
  symlink loop. No code change was needed.
- The `dead_proxy` control was checked in the full matrix and still carries
  `strength: best-effort` with an explicit `not network isolation` statement.

## Final delivery gate

Run after packaging, all ten research reports, the CI workflow, the examples,
the contributor guide, and the platform-portability fixes were added.

```text
=== COMPILE ===
OK  (python -m compileall -q src tests tools)
=== FULL SUITE ===
Ran 62 tests in 18.037s
OK
SUITE_EXIT:0
=== BEHAVIOR COMPARE ===
compared 6 observations against golden/before
  PASS every observation is byte-identical
COMPARE_EXIT:0
=== 10 PROBES ===
ROUND 1..10 all PASS
PROBES_FAIL:0
=== DEMO SCRIPT ===
DEPENDS_ON, factor home_state, exit code 1 (expected)
```

Test count moved 59 → 62: two tests for `exact_command_digest()` and the
redacted command display, one test that every home-state env key resolves into
the private directory. No receipt field changed, so the pre-refactor golden
corpus still matches byte for byte.

Platform portability found one real defect worth recording: Python on Windows
reads `USERPROFILE`, not `HOME`, for `expanduser("~")`. Clearing only `HOME`
would have made the `empty_home` factor a silent no-op there. The Windows-only
delta is declared in `envmatrix.py`, the test fixtures use `home_env()` from
`tests/helpers.py`, and Linux receipts are unchanged. The Windows path was
**not** executed here; it is a reasoned fix plus a CI target, not a verified
result.

## Honest limits of this log

Ten rounds of automated probes and full-suite runs are not a formal security
audit. They do not cover Windows, macOS, containers, cgroups, real network
egress, or a malicious host. Those remain out of scope and are listed in
`SECURITY.md` and `docs/NOVELTY_REVIEW.md`. Only Linux was executed.
