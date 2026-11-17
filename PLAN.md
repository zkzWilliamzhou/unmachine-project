# Plan: `unmachine`

> A differential diagnostic for ambient machine dependencies. Not a sandbox.
> Not a reproducibility proof. Not an enforcer.

## The problem

A command passes on one laptop and fails in CI, or passes today and fails after a
clean checkout. The usual answer is "works on my machine". The real answer is often
a hidden input: a dotfile in `HOME`, a leftover untracked file, an env var inherited
from a shell, a globally installed binary on `PATH`, a timezone, a locale, a cache,
or an open network path. Existing tools either **enforce** purity (Bazel, Nix,
containers), **trace** syscalls (`strace`, ReproZip), or **compare build artifacts**
(reprotest). None answers, for an arbitrary command, "which one ambient input made
this pass?" with a falsifiable, machine-readable diagnosis.

## Ideas I rejected during the grill

| # | Idea | Why rejected | Verified closest prior art |
|---|---|---|---|
| 1 | Claim-to-evidence verifier for AI coding agents | Space already occupied by several working tools | `datacrate360/agent-countercheck`, `openharnx.dev`, `aliengineering-byte/agenttx`, `ojuschugh1/claimcheck` |
| 2 | Deterministic fact-conservation checker for AI rewrites | Same function already shipped | Wibble rewrite integrity checker, `dsh-plugin-writing-guard`, `preserves_data` verifiers |
| 3 | Numeric/fact provenance against source documents | Same function already shipped | `groundrails`, `@lacspace/factcheck-lite`, `MaXiMo000/sourced`, Proof Engine |

Three rejections, each backed by an independent search. The AI-verification space in
2026 is saturated; the fourth idea deliberately leaves it.

## Falsifiable novelty statement

> No inspected tool combines **arbitrary-command, one-factor-at-a-time ambient
> ablation**, a **repeated baseline that detects intrinsic nondeterminism before any
> attribution**, a **confirmation re-run of implicated factors**, and a **structured
> diagnostic receipt** with conservative verdicts and explicit scope limits.

This is a composition claim, not a claim that `env -i` or empty `HOME` is new.
Strongest falsifiers: `reprotest` (varies build environment), Bazel (detects
undeclared inputs by enforcement), `strace`/ReproZip (trace/capture), tox/Nox
(create alternative envs). Full hostile review: `docs/NOVELTY_REVIEW.md`.

**Honest status: PARTIALLY OVERLAPPING.** Absolute "does not exist anywhere" cannot
be proven. We claim a verified gap, not global novelty.

## What we explicitly refuse to claim

1. First tool to detect hidden dependencies.
2. A secure sandbox, or any OS-level isolation, in pure Python.
3. That dead proxy variables block network access.
4. That clearing `HOME`, `PATH`, or caches proves hermeticity.
5. That a cleaned working directory is a container.
6. That a filesystem diff proves causation.
7. That a Python audit hook observes every filesystem access.
8. That one passing run proves cross-machine reproducibility.
9. That running arbitrary untrusted commands is safe.

## Non-goals

No containers, no root, no `LD_PRELOAD`, no kernel namespaces, no LLM calls, no
network at runtime, no telemetry, no cloud service, no daemon, no config DSL,
no auto-install of anything, no shell mode, no plugins.

## Minimum viable slice

A zero-dependency Python CLI that:

1. Accepts a command as an argv list after `--`. Never invokes a shell.
2. Copies the project into a private temp workspace per run.
3. Runs the command twice under an unchanged ambient baseline.
4. Runs it once per single-factor perturbation (`HOME`, env allowlist, `PATH`,
   `TZ`, locale, hash seed / epoch, untracked-file cleanup, private `TMPDIR`,
   dead proxy).
5. Captures exit status, stdout/stderr SHA-256, capped redacted previews, and a
   compact side-effect diff (paths, sizes, types only; never file content).
6. Re-runs any implicated variant once to confirm the effect repeats.
7. Emits `HERMETIC` (scoped to the tested matrix), `DEPENDS_ON`,
   `NONDETERMINISTIC`, or `INCONCLUSIVE`, plus a JSON receipt that can be
   re-verified offline.
8. Optionally, with `--trace-python`, injects a `sitecustomize` audit hook that
   records Python-level reads outside the workspace, clearly labeled as limited.

## Acceptance criteria (the launch gate)

From the hostile review. Every one must be demonstrated by a test, not asserted.

| Gate | Required demonstration |
|---|---|
| Baseline flakiness | A flaky command gets `NONDETERMINISTIC`, never `DEPENDS_ON` |
| Attribution validity | Only clearing `HOME` exposes a dotfile dependency, repeatably |
| No invented single cause | A two-factor change yields a candidate set, not one cause |
| Escape awareness | Symlink and out-of-workspace access are recorded as observations |
| Network honesty | Proxy perturbation is labeled `best-effort`, never `network blocked` |
| Secret safety | Receipts contain no token, key, or credential content |
| Shell safety | `; rm -rf $HOME` in an argument cannot break out of the argv list |
| Replayability | Receipt carries enough protocol detail to repeat the experiment |
| Backend disclosure | Every control names its strength and what it cannot establish |
| Resource limits | A runaway command is terminated within the timeout |
| Receipt integrity | Tampered receipts fail verification |
| Docs honesty | README lists the prohibited claims and the tool's blind spots |

## Correctness rules that outrank convenience

- One factor changes per variant. Multi-factor runs are labelled exploratory.
- Baseline instability takes priority over every other verdict.
- A variant that fails to spawn, times out, or exceeds a budget is
  `INCONCLUSIVE`, not a dependency.
- An unreproduced effect is `INCONCLUSIVE`, not a dependency.
- `HERMETIC` always prints its scope warning.
- No full file content, no env values, no symlink targets. Absolute paths that
  appear in the user's own command stay in the redacted command display for
  readability; the tool never infers or discovers host paths of its own.
- Everything is deterministic given the same inputs, except documented
  `run_id`, timestamps, and durations.

## Primary success metric (not stars)

Time from opening the README to a first correct diagnosis; 7-day repeat usage;
number of CI gated runs; false-attribution rate on the adversarial corpus.
See `GROWTH.md` for the blunt assessment of the 105k-star request.

## Slice order (red/green, one at a time)

1. `model.py` + `receipt.py` + tests.
2. `envmatrix.py` + tests (single-factor invariant).
3. `workspace.py` + tests (symlinks, bounds, cleanup).
4. `runner.py` + tests (argv, timeout, caps, redaction).
5. `analyzer.py` + tests (flake priority, confirmation).
6. `cli.py` + `report.py` + end-to-end tests.
7. `trace.py` + tests (opt-in, limited).
8. Eight logged review rounds, then a behavior-preserving architecture pass.
