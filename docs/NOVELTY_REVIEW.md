# Novelty review: the hostile version

This document records the attempts to falsify the idea, not a launch pitch.
Four research agents worked in parallel: prior art, threat model, star-goal
reality check, and a hostile falsifier of the final idea.

## Three ideas were rejected

| Idea | Verified closest prior art |
|---|---|
| Verify AI coding agents did what they claimed | `datacrate360/agent-countercheck`, `openharnx.dev`, `aliengineering-byte/agenttx`, `ojuschugh1/claimcheck`, `yebiguo/proofrun` |
| Deterministic fact conservation across AI rewrites | Wibble's Citation & Rewrite Integrity Checker, `dsh-plugin-writing-guard`, `preserves_data` verifiers |
| Numeric and entity provenance against source documents | `groundrails`, `@lacspace/factcheck-lite`, `MaXiMo000/sourced`, Proof Engine |

Each competitor name was independently checked with a second search before it
was allowed to change the plan. The AI-verification space in 2026 is saturated,
so the fourth idea left that space.

## Falsifiers of the final idea

| Tool | What it already does | Remaining gap |
|---|---|---|
| reprotest | Varies build path, user, kernel version, locale, timezone and compares build artifacts | Organized around a build producing artifacts; no generic command, exit code, output hash, or side-effect comparison |
| Bazel sandbox | Restricts actions to declared inputs; undeclared reads fail | Requires an action graph; enforces rather than diagnoses; not for arbitrary commands |
| strace / ltrace | Shows syscalls and library calls | Evidence, not attribution. No verdict |
| ReproZip | Captures files, env vars and OS info for one run | No ablation matrix, no repeated baseline, no structured verdict |
| Nix, Guix, Docker, bubblewrap | Construct pure or isolated environments | Enforcement, not a diagnosis of which ambient input mattered |
| tox, Nox | Create parameterized virtual environments | Do not clear `HOME`, freeze `TZ`, hide caches, then attribute a difference |
| act | Runs GitHub Actions locally | Workflow simulation, not ambient-state ablation |
| `env -i`, empty `HOME`, frozen `PATH` | Ordinary shell controls | Primitives, not a controlled experiment with a receipt |

## Verdict

**PARTIALLY OVERLAPPING, conditional go.** The defensible claim is narrow:

> The first general-purpose CLI to apply a pre-specified one-factor-at-a-time
> ablation matrix to an arbitrary command, repeat the baseline to detect
> intrinsic nondeterminism before attribution, confirm implicated factors, and
> emit a conservative, machine-readable diagnostic receipt.

This is a composition claim. `env -i`, empty `HOME`, and clean checkouts are old.
We claim no global novelty and no originality for any individual control.

## Nine prohibited claims

1. First tool to detect hidden dependencies.
2. A secure sandbox or OS-level isolation in pure Python.
3. Dead proxy variables block network access.
4. Clearing `HOME`, `PATH`, or caches proves hermeticity.
5. A cleaned working directory is a container.
6. A filesystem diff proves causation.
7. A Python audit hook observes every filesystem access.
8. One passing run proves cross-machine reproducibility.
9. Running arbitrary untrusted commands is safe.

These appear in `README.md`, `PLAN.md`, and every receipt's
`prohibited_claims` field.

## Minimum experimental bar

1. Run the baseline at least twice.
2. Capture exit code, stdout/stderr hashes, wall time, status, and side effects.
3. Compare all captured dimensions, not a vague "different".
4. Require a stable baseline before naming a cause.
5. Change one factor at a time by default.
6. Re-run each implicated variant to check the effect repeats.
7. Report experimental support, never proof.
8. Record tool version, command, platform, and matrix configuration.
9. Emit a receipt that can be re-verified offline.

A tool that never returns `NONDETERMINISTIC` or `INCONCLUSIVE` is not confident;
it is overconfident.

## Known blind spots

- A command can read `/etc`, use absolute paths, follow an inherited file
  descriptor, resolve shared libraries through the loader, or talk to a Unix
  socket. The cleaned workspace does not stop that.
- A command can read a file without modifying it, so a side-effect diff may
  miss the dependency entirely.
- `sitecustomize` cannot see interpreter startup reads, C extensions,
  subprocesses, or foreign runtimes.
- Resource limits are process-level and best-effort, not kernel-enforced
  isolation. `RLIMIT_FSIZE` and `RLIMIT_CPU` are POSIX only.
- Full determinism is not attainable on a normal host. Uncontrolled inputs are
  reported as `INCONCLUSIVE`, not hidden.
