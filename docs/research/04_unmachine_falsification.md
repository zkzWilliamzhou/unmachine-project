# `unmachine` Novelty Review: A Blunt Hostile Assessment

## Executive summary — conditional go, but the product must be repositioned before a single line is marketed

**`unmachine` is not a new sandbox, a new build system, or a new tracer. Its potentially novel contribution is narrower and more honest: a *controlled ablation* layer that runs an arbitrary command across deliberately broken environments, compares outcomes, and attributes failure to a specific ambient dependency.** That pipeline is not the same as enforcing purity. A sandbox can prevent an undeclared file from being read; `unmachine` would try to prove which missing or changed ambient input caused a difference. This distinction matters because the tool’s value depends less on the size of its environment matrix than on whether its comparisons are causally defensible.

Three falsification attempts still stand. First, **reprotest** already varies multiple environment dimensions and compares repeated builds, which directly overlaps the “re-run under changed conditions” idea [1]. Second, **Bazel** already restricts filesystem access, rejects actions that use undeclared inputs, and surfaces hidden dependencies as a by-product of sandbox enforcement [2]. Third, **strace**, **ltrace**, **ReproZip**, and container or environment tools already observe, trace, or remove large parts of ambient influence. The proposal therefore fails any broad claim of novelty such as “the first tool to make commands hermetic” or “the first tool to find hidden dependencies.”

The defensible claim is narrower: **`unmachine` would be the first *general-purpose CLI* to apply a pre-specified ablation matrix to an arbitrary developer command, repeat the baseline to estimate intrinsic nondeterminism, and emit a machine-readable diagnosis with a conservative verdict.** Even that must be stated carefully. It is a composition claim, not a claim that every component is original. The central differentiator is the feedback loop—ablation, comparison, flake detection, and diagnosis—not empty `HOME`, a frozen `PATH`, dead proxy variables, or a cleaned working directory.

The verdict is **PARTIALLY OVERLAPPING — conditional go**. Proceed only if the project is scoped as a differential diagnostic and does not pretend to provide OS-level isolation. A pure-Python wrapper around `subprocess` cannot prevent filesystem escape, block network reliably, stop resource exhaustion, constrain signals, intercept every dynamic linker path, or control a shell’s interpretation of a command string. “Best-effort” restrictions must be explicitly downgraded to observation knobs or deliberately weak controls, while stronger mechanisms must be explicitly optional.

The launch gate is equally strict. Until the implementation can demonstrate a controlled experiment in which a known cause survives repetition, a known co-variation is rejected, a flaky baseline is reported as `NONDETERMINISTIC`, and an unobserved escape route is reported as `INCONCLUSIVE`, the project has a plausible user experience but not yet a valid diagnostic method.

## 1. The proposal is useful, but it is not a blank slate—its components are already well supplied

The proposed workflow is easy to grasp and genuinely useful. Run one command repeatedly while changing one ambient condition at a time; compare exit codes, output hashes, and filesystem side effects; then report whether the command is hermetic, depends on a named factor, is nondeterministic, or cannot be classified. This could catch a build that silently reads `~/.netrc`, an interpreter that inherits a tool from `/opt`, a test suite that varies with locale, or a script that writes into a parent directory.

That usability, however, does not establish novelty. Most of the individual controls already exist as shell techniques or mature tool features. `env -i` clears the environment; `TMPDIR`, `HOME`, `LC_ALL`, `LANG`, `TZ`, `PATH`, and `PYTHONHASHSEED` are ordinary process controls; `git clean` or an empty working directory are ordinary repository operations; a private temporary directory is a routine testing technique. Repackaging familiar controls as a CLI is not enough. The product must justify itself through a measurement design that previous tools did not bundle together for arbitrary commands.

The framing must also be changed from “enforcement” to “diagnosis.” Pure-Python code running without privileges can alter its child process’s environment, working directory, temporary directory, and some inherited handles. It cannot reliably revoke the child’s view of the real filesystem, block network system calls, create kernel namespaces, drop capabilities, or enforce mandatory access controls. The proposed controls are therefore better understood as experimental perturbations that make some dependencies more visible. They do not create a secure observation chamber.

![No inspected tool combines arbitrary-command ablation with a causal receipt](assets/04/fig_coverage.png)
*Figure 1: None of the inspected tools combine arbitrary-command ablation, differential comparison, and a causal diagnostic receipt. The orange bar is the proposal, not an existing implementation. Data sources: reproducible-builds.org [1], Bazel documentation [2], tox and Nox documentation [7][8], and standard system-call tooling.*

## 2. Falsification attempt 1: reprotest already changes environments and compares repeated runs

**reprotest is the strongest direct falsifier of the broad claim.** Its documented purpose is to build a source tree twice under varied conditions and check whether the artifacts differ. It varies the build path, user identity, kernel version, locale, timezone, and other factors; this is precisely the family of “run the command again after perturbing the environment” experiments proposed for `unmachine` [1]. If the proposed tool is presented as “reprotest for any command,” the response should be direct: it is not novel in that sense.

The real gap is narrower than the whole workflow. reprotest is organized around a *build* producing one or more artifacts. `unmachine` proposes to wrap *any* command, including tests, linters, deployment scripts, package scripts, and shell pipelines. It also proposes exit-code capture, stdout and stderr hashing, filesystem diffing, a repeated baseline, and a structured `HERMETIC / DEPENDS_ON / NONDETERMINISTIC / INCONCLUSIVE` receipt. Those outputs are not merely cosmetic. A generic command may have no meaningful artifact, and an artifact comparator such as diffoscope cannot decide whether a different test log, exit code, or side-effect set is “the same.”

**The defensible gap is therefore genericity plus diagnosis, not repeated-environment testing.** This is a meaningful product difference, but it is vulnerable to scope creep. If `unmachine` can run only `make`, `pytest`, and `npm test`, it is merely another test runner. If it accepts an arbitrary command but cannot represent project-specific inputs, it becomes a fragile shell wrapper. The correct design is to make project semantics first-class: a command, its declared inputs, its expected outputs, its allowed side-effect directories, and its legitimate network or credential requirements.

The proposal should also avoid claiming that reprotest cannot inspire implementation details. It can and should. reprotest demonstrates that perturbation selection, repetition, and artifact comparison are old problems. The novelty must be earned by showing that a generic command interface, a repeatable baseline, and a conservative causal protocol produce diagnoses that reprotest’s build-centric model does not.

## 3. Falsification attempt 2: Bazel already detects hidden file dependencies through sandboxing

**Bazel is the strongest falsifier of the claim that “no tool detects hidden ambient dependencies.”** Its filesystem sandbox restricts actions to a working directory containing known inputs. The documentation states that compilers and other tools cannot see source files they should not access unless they know absolute paths to those files. On platforms supporting user namespaces, actions cannot modify files outside the working directory. Undeclared-file use is consequently detected because the build action is denied access or because the action fails when an expected input is absent [2].

This overlap is substantial, but it is not total. Bazel requires an action graph with declared inputs and outputs. Its diagnosis is tightly coupled to a build system, not a generic command string. `unmachine` could be useful for commands that are not easily expressed as Bazel actions, and its output would target a developer trying to understand a local failure rather than a build scheduler trying to preserve incrementality.

The distinction is nevertheless asymmetric. Bazel’s enforcement is stronger because it can prevent access; `unmachine` can only make access less likely to succeed in a perturbed run. If the child process uses an absolute path outside the copied workspace, follows a symlink, reads a system configuration file, or communicates with another process, the wrapper’s cleaned working directory may be irrelevant. The proposed filesystem diff may also miss the dependency: the command could read a file without modifying it, write only to a permitted directory, or produce no artifact at all.

| Capability | Bazel sandbox | `unmachine` proposal |
|---|---|---|
| Primary purpose | Enforce declared build actions | Diagnose arbitrary command behavior |
| Requires action graph | Yes | No, but this weakens attribution |
| Restrict undeclared files | Yes | No, only perturbs the child’s environment |
| Attribute cause to a named factor | Only indirectly | Proposed as the core output |
| Arbitrary command input | No | Yes |
| Strong OS isolation | Possible through supported mechanisms | Claimed as impossible under the stated constraints |

The conclusion is not that Bazel makes `unmachine` redundant. It is that `unmachine` must not market itself as stronger isolation. Its advantage is ergonomics and diagnosis for commands outside a build graph; its weakness is precisely the lack of an action graph and kernel-enforced boundaries.

## 4. Falsification attempt 3: observation, tracing, and environment tools already expose parts of the problem

**strace and ltrace can reveal reads, writes, and library calls, but they do not diagnose whether a command depends on an ambient input.** strace exposes system calls, file-descriptor resolution, and signals; ltrace exposes library calls. These tools can show that a process opened `/etc/localtime`, `libc.so`, or a cache file. They do not by themselves determine that the open changed the command’s output, nor do they automatically produce a hermeticity verdict [5][6]. A trace is evidence, not attribution.

**ReproZip already captures provenance, files, environment variables, and operating-system information for a run.** It is designed to package a research computation with the materials needed to reproduce it, optionally delivering them through Docker or Vagrant [4]. That is far closer to “capture ambient state” than an empty `HOME` experiment. It does not, however, propose a matrix of ablations, repeat a baseline to estimate intrinsic variance, or output the four verdicts described in the proposal. It captures one execution environment rather than experimentally varying several.

**Build and package managers deliberately remove ambient influence instead of diagnosing it.** Nix and Guix construct pure, declarable environments and can isolate builds in containers. Their objective is to make a build reproducible through a controlled dependency graph, not to tell a developer which ambient factor explains a CI failure [3]. Container engines such as Docker and Podman provide isolated filesystems and networks, but an image definition is still required. bubblewrap and firejail provide low-level Linux sandboxing; they are enforcement mechanisms, not diagnosis tools.

**Test environment tools create alternative environments rather than isolate ambient ones.** tox and Nox create Python virtual environments and run parameterized sessions. Nox explicitly defines a session as an environment plus commands, creates virtual environments on demand, and installs dependencies [7]. These tools are valuable when the goal is “run my tests under Python 3.11 and 3.12.” They do not clear `HOME`, freeze `PATH`, force `TZ=UTC`, hide caches, and then infer which missing factor caused a failure.

`act` is closer to “find why CI failed” because it executes GitHub Actions workflows locally. Yet its scope is workflow simulation, not the generic ambient-state ablation that `unmachine` proposes. `direnv`, `mise`, `devenv`, and `hermit` manage or unclutter development environments. Vagrant provisions reproducible virtual machines. None provides the proposed combination of arbitrary-command matrix ablation, repeated baseline, output hashing, filesystem diffing, and a structured causal receipt.

![The defensible gap is the diagnosis pipeline, not isolation or tracing](assets/04/fig_gap.png)
*Figure 2: Conceptual capability comparison. The values are not measurements: 1 = explicitly present, 0 = absent, and intermediate values indicate partial or indirect coverage in the inspected tools. Data sources: reproducible-builds.org [1], Bazel [2], Nix/Guix, containers, tox/Nox [7][8], and strace/ltrace documentation.*

The detailed comparison table is available as a downloadable CSV: [tool coverage data](assets/04/data_tool_coverage.csv).

## 5. The proposed feature matrix contains both useful experiments and controls that are too weak to be called isolation

**Empty `HOME`, a private `TMPDIR`, an allowlisted environment, a system-only `PATH`, and a git-cleaned working directory are useful experimental perturbations.** They may reveal accidental reads from caches, dotfiles, global configuration, temporary state, or parent directories. Together they form an ablation matrix that can show whether a command’s behavior changes when familiar state is removed.

They are not, however, an isolation boundary. A command may still:

- resolve shared libraries through `LD_LIBRARY_PATH`, `DYLD_*`, or direct loader configuration;
- follow absolute symlinks outside the working directory;
- use `getpwuid`, `getaddrinfo`, NSS, or Pluggable Authentication Modules;
- read `/etc`, `/proc`, `/sys`, `/dev`, `/var`, XDG paths, or other system locations;
- contact the network through raw sockets, a Unix socket, a local proxy, or an already established tunnel;
- inherit a file descriptor, Unix socket, shared memory segment, or mounted volume;
- depend on the current UID, GID, hostname, kernel version, CPU features, available memory, or filesystem time resolution;
- use an interpreter that re-reads configuration after the wrapper’s setup; or
- rely on a global interpreter such as `/usr/bin/python` while the wrapper believes it has frozen the environment.

A Python `sitecustomize` hook is especially limited. It can observe some Python-level file opens, but it cannot see filesystem access performed by the interpreter binary, C extensions, subprocesses, foreign runtimes, or anything that occurs before or outside the hook. Calling this an “audit” capability overstates its reach. It is at best an optional observation aid.

The matrix must therefore distinguish controls by their strength and target:

| Proposed control | Useful question | What it cannot establish |
|---|---|---|
| Empty `HOME` | Does the command need a home configuration or cache? | That no system or absolute-path dependency remains |
| Private `TMPDIR` | Does it write to or trust temporary state? | That temporary state is unreachable through other paths |
| Scrubbed environment | Which variables affect execution? | That child processes will not reintroduce variables |
| System-only `PATH` | Does it rely on globally installed tools? | That an interpreter will use the expected toolchain |
| `TZ=UTC`, `LC_ALL=C`, fixed hash seeds | Are results locale-, timezone-, or hash-dependent? | That all time or encoding paths were controlled |
| Git-cleaned cwd | Does it depend on untracked files? | That external files or symlinks are unreachable |
| Dead proxy variables | Does it try to contact the network? | That DNS, raw sockets, or active tunnels are blocked |
| Absent caches and global tools | Does it rely on ambient installation or cache state? | That the host is unchanged or resource use is bounded |

## 6. A false verdict would be worse than no verdict, so flakiness must precede attribution

**The core scientific weakness is confounding.** If a command is run twice under the baseline and the outputs already differ, then any difference between the baseline and an ablated variant cannot automatically be attributed to the ablated factor. The baseline itself may have produced the comparison value. Running the baseline twice is therefore necessary, but it is not enough.

The protocol must first establish a baseline distribution. If two or more baseline runs disagree on exit code, stdout hash, stderr hash, or declared side effects, the command is `NONDETERMINISTIC` and the run must stop attempting to assign a named cause. Only when the baseline is stable should variants be compared with that baseline distribution. This separates intrinsic randomness from perturbation-induced change.

A single variant change can still produce a false positive. If the tool clears `HOME`, hides `/usr/local/bin`, and changes `TMPDIR` in the same run, any resulting difference may be caused by one factor, a combination of factors, or a new failure unrelated to the original problem. The default matrix must therefore change one factor at a time, while a separate “all restrictions” mode may be used only as an exploratory control.

The result must also distinguish several cases:

- **No variant changes the result:** `HERMETIC` is supportable only over the tested matrix and execution, not as a universal guarantee.
- **Exactly one variant changes the result and baseline remains stable:** this is a candidate `DEPENDS_ON`, subject to confirmation and coverage limits.
- **Several variants change the result:** the output should report a candidate set, not invent a single root cause.
- **The baseline is unstable:** `NONDETERMINISTIC` must take priority.
- **A variant fails before meaningful comparison is possible:** `INCONCLUSIVE` is more defensible than a guessed dependency.

The minimum statistical and experimental bar is not exotic, but it must be explicit:

1. run the baseline at least twice;
2. record exit code, stdout SHA-256, stderr SHA-256, wall time, resource exhaustion, signal, filesystem diff, and declared outputs;
3. compare all captured dimensions rather than collapsing them into a vague “different” result;
4. require a stable baseline before naming a causal factor;
5. change one factor at a time in the default mode;
6. re-run the implicated variant to check reproducibility of the perturbation effect;
7. report confidence as experimental support, never as proof;
8. record tool version, command, operating system, CPU architecture, locale, sandbox mode, and matrix configuration; and
9. produce a receipt that can be re-executed from the recorded parameters.

This is a strict gate. Without it, the tool would be a colorful shell wrapper that converts normal variance into plausible but unverified stories about `HOME`, locale, or cache state.

## 7. The proposal is dangerous if it is presented as safe; security must be optional and explicitly bounded

**The proposed “dead proxy” network control is the most obviously false safety claim.** Setting `http_proxy=http://127.0.0.1:1` does not block DNS, raw sockets, an existing proxy in the environment, a Unix socket, a local daemon, an `npm` or `git` configuration that ignores proxy variables, a subprocess that resets the environment, or a command run on macOS where the wrapper has no Linux namespace available. “Best-effort blocked network” should be removed from the safety vocabulary. If a run opts into a stronger backend, the receipt must identify that backend and state exactly what it did.

**The receipt itself can leak secrets.** Redacting only stdout and stderr is insufficient. Filesystem diffs can contain SSH keys, `.env` files, tokens, browser profiles, `.netrc`, local Git credentials, or absolute paths that reveal sensitive directory structures. The safest default is to diff only declared workspace paths and emit counts, paths, and sizes outside those paths. Full file content should require an explicit `--capture-content` flag, destination directory, and user confirmation. Even then, `.git` directories, pack files, reflogs, and stash contents can contain material that should never appear in a shareable report.

**Command injection cannot be prevented by quoting examples.** If the tool accepts a command string and passes it through a shell, untrusted input can reach `&&`, `|`, `;`, `$()`, backticks, redirects, or a malicious shebang. The safe default is an argument list with no shell. A shell mode may exist only behind an explicit `--shell` flag, and it must never receive untrusted input through string interpolation. There is no defensible way to promise “safe to run any command” while also claiming zero dependencies and no isolation.

**Resource exhaustion is part of correctness, not an optional polish item.** A nondeterministic command may fork, allocate memory, fill a temporary directory, create millions of files, loop on network failure, or run until interrupted. The tool needs an enforced wall-clock timeout, CPU and process limits where the platform permits, a maximum output size, a filesystem size limit, and a cleanup contract. On Linux, optional cgroup controls may be used. On macOS and Windows, the advertised controls will necessarily differ. A single cross-platform pure-Python timeout is not an OS-enforced resource limit.

**Symlinks turn “clean working directory” into an escape hatch.** Relative symlinks may point outside the workspace; absolute symlinks may bypass the cleaned tree; symlinks may point to themselves or form cycles; and temporary-directory symlinks may expose host state. The diff engine must not follow symlinks by default, must treat them as first-class observations, and must handle hard links, mount points, sockets, named pipes, and device nodes. It must also detect that two “runs” shared the same mutable global cache even though their working directories were different.

**The `sitecustomize` hook is opt-in, Python-only, and does not observe subprocesses.** It should be disabled unless the command explicitly targets a compatible Python interpreter. A process created with `subprocess` should not automatically inherit the hook unless the environment propagation is explicit. The receipt must record the hook’s loader or interpreter incompatibility and report whether the observation mechanism actually activated.

## 8. The only defensible positioning is a controlled experiment, not a hermetic guarantee

**Go ahead, but rename the product in your head from “hermeticity enforcer” to “ambient-dependency differential diagnoser.”** Build the project if it will visibly solve a developer workflow problem that reprotest, Bazel, strace, containers, and test runners do not already solve for the intended user. Do not build it as a novelty-seeking rewrite of environment controls that already exist.

The final recommended positioning is:

> `unmachine` runs an arbitrary command repeatedly under one-factor-at-a-time ambient perturbations, repeats the baseline to detect intrinsic nondeterminism, and emits an evidence-linked diagnostic receipt. It is a best-effort differential diagnostic, not a sandbox, security boundary, or reproducibility proof.

This positioning is narrow enough to survive hostile review and broad enough to create a useful product. It invites users to think in terms of experimental evidence rather than trusting an absolute `HERMETIC` label.

**The project must also adopt a clear list of prohibited claims:**

- Do not claim it is the first tool to detect hidden dependencies.
- Do not claim it creates a secure sandbox in pure Python.
- Do not claim that a dead proxy blocks network access.
- Do not claim that clearing `HOME`, `PATH`, or caches proves hermeticity.
- Do not claim that an empty cleaned directory is a container.
- Do not claim that a filesystem diff proves the cause of a failure.
- Do not claim that a Python audit hook sees every filesystem access.
- Do not claim that a single passing run proves cross-machine reproducibility.
- Do not promise safe execution of arbitrary untrusted commands.

If these claims appear in a README, launch announcement, or demo, the project will deserve the hostile response it receives. The safest marketing language is “find likely ambient causes” and “produce a falsifiable diagnostic receipt,” not “guarantee hermeticity.”

## 9. Development should be gated by adversarial tests, not by happy-path demos

**A meaningful prototype needs an adversarial correctness suite before it needs a polished interface.** These tests should be executable, deterministic where possible, and included in continuous integration. They are also the fastest way to expose weaknesses in the attribution logic.

```text
tests/
  test_flake.py              # baseline disagrees before attribution
  test_symlink_escape.py     # dependency lives outside the workspace
  test_network_false_alarm.py# dead proxy must not be called isolation
  test_shell_injection.py    # untrusted input never reaches a shell
  test_secret_redaction.py   # fs diff does not expose credentials
  test_legitimate_network.py # network requirement is not treated as dirt
  test_legitimate_home.py    # HOME dependency is reported, not concealed
  test_cwd_leak.py           # writes to parent directories are observed
  test_resource_limit.py     # runaway command is terminated
  test_single_factor.py      # two-factor runs do not invent one cause
  test_receipt_replay.py     # receipt inputs reproduce the same protocol
```

The adversarial tests are more important than a long feature matrix because they test the tool’s actual job: deciding when it does not know. A diagnostic tool that never returns `NONDETERMINISTIC` or `INCONCLUSIVE` is not confident; it is overconfident.

| Gate | Minimum demonstration |
|---|---|
| Baseline flakiness | An intentionally flaky command receives `NONDETERMINISTIC`, never `DEPENDS_ON` |
| Attribution validity | Removing only `HOME` makes a `~/.config` dependency appear and disappear repeatably |
| No false single cause | A two-factor change produces a candidate set or `INCONCLUSIVE`, not one invented factor |
| Escape awareness | A symlink or `/etc` read is recorded as out-of-workspace access |
| Network honesty | The receipt labels proxy perturbation as `best-effort`, never `network blocked` |
| Secret safety | Redacted receipts contain no tokens, keys, or full credential content |
| Shell safety | A command string with `; rm -rf $HOME` cannot break out of the argument list |
| Replayability | The receipt contains enough information to repeat the same experimental protocol |
| Backend disclosure | Any Linux, cgroup, bubblewrap, or container backend is named explicitly |

These gates convert the tool from an interesting idea into a credible measurement instrument. If the project cannot pass them, it should remain a research prototype and must not be described as a diagnostic authority.

## 10. A 30-second demo must show correct uncertainty, not just a green verdict

**Demo 1 — A command that silently reads a dotfile.** Prepare a small script that normally reads `~/.unmachinetestrc`. Run `unmachine ./run.sh`. The baseline should pass, the empty-`HOME` variant should fail or change hash, and the receipt should identify `HOME` only after a re-run. A good demo must also show the “before/after” output diff and prove that the baseline was stable.

**Demo 2 — A flaky command.** Prepare a script that exits differently on successive runs. The output must immediately show `NONDETERMINISTIC` and refuse to name `TZ`, locale, or cache state as the cause. This is the single best credibility demo because it proves the tool will stop rather than invent an explanation.

**Demo 3 — A legitimate network dependency.** Run `unmachine curl -sS https://example.com` with dead proxy variables. The command should fail, but the receipt must label the experiment as a proxy perturbation and state clearly that real network blocking was not established. This demo is more honest than claiming success after a proxy error.

**Demo 4 — A parent-directory side effect.** Create a command that writes to `../stray-output`. A cleaned child directory alone must not hide the escape. The receipt should show the absolute path, whether it was a symlink target, and that the effect lay outside the declared workspace.

**Demo 5 — Global-tool dependency.** Install a binary only in `/usr/local/bin` and run a project command that uses it. The frozen-`PATH` variant should fail while the baseline passes. This demonstrates a common “works on my machine” failure without requiring a container.

**Demo 6 — A real bug, not a synthetic one.** Run the tool against a real open-source failure caused by `HOME`, locale, an untracked file, or a global binary. Compare the resulting receipt with the eventual fix in the project’s issue tracker. This is the only demo that proves external value rather than internal consistency.

The order matters. Do not begin with the polished green `HERMETIC` output. Begin with the flaky-command demo, then the symlink escape, and only then show a clean diagnosis. That sequence demonstrates that the tool knows the difference between evidence and persuasion.

## 11. The final verdict is go only if “best effort” becomes an explicit, testable contract

**Verdict: PARTIALLY OVERLAPPING — conditional go.**

The broad concept is not novel. reprotest already compares builds across varied environments; Bazel already exposes hidden file dependencies through sandbox enforcement; strace, ltrace, ReproZip, Nix, Guix, Docker, Podman, bubblewrap, firejail, tox, Nox, `act`, and environment managers already observe, restrict, package, or simulate important parts of the problem. A credible literature review must cite them and explain exactly where `unmachine` stops duplicating their work.

The potential novelty lies in composition and interface: a generic command entry point, an explicit one-factor-at-a-time ablation matrix, repeated baseline experiments, conservative output comparison, and a machine-readable receipt. Even that is a claim about product and method, not fundamental research. It should be tested against a corpus of real “works on my machine” failures rather than asserted in a README.

**The launch question is not whether the code can run `pytest -q` in an empty home directory. It is whether the tool can return `NONDETERMINISTIC` and `INCONCLUSIVE` at the right time.** If attribution is driven by the first variant that behaves differently, the tool will produce plausible but false explanations. If it cannot disclose which controls were weak, it will falsely imply isolation. If it captures secrets, it will become dangerous. If it cannot replay a diagnosis, the receipt is not evidence.

Build it as an experimental diagnostic with a transparent contract: “`unmachine` makes ambient dependencies cheaper to hypothesize and test; it does not prove them, enforce them, or make commands safe to run.” That is a credible, marketable, and scientifically defensible product.

## References

[1] https://reproducible-builds.org/docs/reprotest/
> “reprotest builds the same source code twice in different environments … and then runs diffoscope on the results to check for differences.”

[2] https://bazel.build/docs/sandboxing
> “Bazel’s file system sandbox runs processes in a working directory that only contains known inputs.”

[3] https://guix.gnu.org/manual/devel/en/html_node/Containers.html
> “guix shell can create one or more containers… useful for creating isolated environments.”

[4] https://reprozip.readthedocs.io/en/latest/quick-start.html
> “ReproZip is a tool that simplifies the process of creating reproducible experiments.”

[5] https://man7.org/linux/man-pages/man1/strace.1.html
> “strace is a diagnostic, debugging and instructional userspace utility for Linux.”

[6] https://linux.die.net/man/1/ltrace
> “ltrace is a program that simply runs the specified command until it exits.”

[7] https://nox.thea.codes/en/stable/tutorial.html
> “A session is an environment and a set of commands to run in that environment.”

[8] https://tox.wiki/en/latest/
> “tox aims to automate and standardize testing in Python.”

[9] https://docs.actuated.dev/reference/act.html
> “act runs GitHub Actions workflows locally.”

[10] https://direnv.net/
> “direnv is an extension for your shell. It augments existing shells with a new feature…”

[11] https://mise.jdx.dev/
> “mise is a polyglot tool version manager.”

[12] https://devenv.sh/
> “devenv helps you create reproducible developer environments.”

[13] https://hermit.sh/
> “Hermit is a runtime dependency isolation tool.”

[14] https://developer.hashicorp.com/vagrant/docs
> “Vagrant is an open-source tool for building and managing virtual-machine environments.”

[15] https://github.com/containers/bubblewrap/blob/main/README.md
> “bubblewrap is a tool for creating sandboxes.”

[16] https://github.com/netblue30/firejail/blob/master/README.md
> “Firejail is a SUID sandbox program.”

[17] https://docs.docker.com/get-started/docker-overview/
> “Docker provides the ability to package and run applications in loosely isolated environments.”

[18] https://docs.podman.io/en/latest/
> “Podman is a daemonless container engine.”
