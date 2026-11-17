# unmachine

Your command passes on your laptop and fails in CI. `unmachine` finds which
invisible machine state it borrowed.

It runs your command twice with nothing changed, then once per single-factor
perturbation: empty `HOME`, minimal inherited environment, system-only `PATH`,
`TZ=UTC`, `LC_ALL=C`, frozen hash seed, only git-tracked files, a private temp
directory, and a dead proxy. It hashes stdout and stderr, records side-effect
paths, re-runs any suspected factor, and names only factors whose effect repeats.

## Read this first

`unmachine` is a **differential diagnostic**. It is not a sandbox, a security
boundary, or a reproducibility proof. Pure Python cannot block network calls,
filesystem access, or signals. A dead proxy is a perturbation, not isolation.
A filesystem diff records paths, sizes, and truncated hashes; it never records
file content and never proves causation.

We do not claim any of these:

- first tool to detect hidden dependencies
- a secure sandbox or OS-level isolation
- that dead proxy variables block network access
- that clearing `HOME`, `PATH`, or caches proves hermeticity
- that a cleaned working directory is a container
- that a filesystem diff proves causation
- that a Python audit hook observes every filesystem access
- that one passing run proves cross-machine reproducibility
- that running arbitrary untrusted commands is safe

Full reasoning and prior art: `docs/NOVELTY_REVIEW.md`.

## Run it

Python 3.9 or newer. No dependencies, no install step, no network, no account.

This repository is not published to a GitHub URL yet. Unzip it, enter the
directory, and run straight from the source tree:

```sh
cd unmachine
PYTHONPATH=src python -m unmachine --matrix quick -- pytest -q
```

To install the console script locally, use `pip install -e . --no-build-isolation`
and then run `unmachine -- pytest -q`. Either way there are no runtime
dependencies and no network calls.

Every option goes **before** the `--`. Everything after `--` is your command,
passed as an argv list. No shell is involved.

```sh
# all nine factors, write a receipt
unmachine --out receipt.json -- make build

# verify a receipt offline, with no project or network
unmachine --verify receipt.json

# machine-readable output for CI
unmachine --json -- npm test > receipt.json

# opt-in, Python-only read observation (limited, see below)
unmachine --trace-python -- python -c "print(1)"
```

## A 30-second demo

This version uses a temporary `HOME`, so it never touches your real dotfiles.

```sh
mkdir -p demo home && cd demo
echo "present" > ../home/.unmachine_demo
printf 'import os\nprint("found" if os.path.exists(os.path.expanduser("~/.unmachine_demo")) else "missing")\n' > run.py
HOME="$(cd ../home && pwd)" PYTHONPATH=../src python -m unmachine \
  --matrix quick --project-root . -- python run.py
```

Real output from that command, on a directory with no git index:

```text
unmachine 0.1.0  |  DEPENDS_ON
--------------------------------------------------------------------
command : python run.py
matrix  : 4 factors, 2 baseline runs
scope   : differential diagnostic, not a sandbox
--------------------------------------------------------------------
Factors that changed the result (each confirmed once):
  home_state             baseline exit=0 -> variant exit=0
Unresolved factors (not counted as dependencies):
  untracked_files        workspace setup failed: tracked_only requires a readable git index
Warnings:
  git tracked-file list unavailable; tracked_only cannot be measured
--------------------------------------------------------------------
Limits : This is a differential diagnostic, not a sandbox or security boundary.
          A filesystem diff records paths, sizes and hashes, never file content; it does not prove causation.
Receipt: sha256:bca8a67a1c54552d77d6aaa08d5bb7cb145468dc66620830f2b0ddc4aef405fc
```

Exit code is 1. `empty_home` removed the dotfile, the baseline printed `found`,
that variant printed `missing`, and the effect repeated on confirmation. The
report also shows one factor it could not measure rather than hiding it. That
unresolved line is the tool refusing to guess.

Second demo, and the more important one: run a command whose output changes on
its own. `unmachine` prints `NONDETERMINISTIC` and refuses to name a cause. That
refusal is the product working correctly.

## Verdicts

| Verdict | Meaning | Exit |
|---|---|---|
| `HERMETIC` | No dependency detected in the tested matrix, on this machine, at this time | 0 |
| `DEPENDS_ON` | One or more factors changed the result and repeated once | 1 |
| `INCONCLUSIVE` | A run failed, timed out, could not be staged, or an effect did not repeat | 2 |
| `NONDETERMINISTIC` | Baseline runs disagree before any perturbation | 3 |

`NONDETERMINISTIC` always wins. A diagnostic tool that invents a cause is worse
than one that says it does not know.

## Receipts

`--out` writes a canonical JSON receipt with a SHA-256 seal. `unmachine
--verify FILE` recomputes the seal offline and rejects tampering, unknown
fields, and unsupported schema versions. The receipt records:

- the redacted command plus a SHA-256 of the exact argv, so secrets in arguments
  do not appear but the experiment can still be matched to a known command;
- the factor matrix with each control's strength and what it cannot establish;
- two baseline runs, one run per factor, and one confirmation run per candidate;
- exit codes, output hashes, redacted previews, and side-effect paths;
- the verdict, the limitations, and the prohibited-claims list.

It never records environment variable **values**, file contents, or symlink
targets. It records variable names only.

## What the matrix changes

| Variant | Factor | Strength |
|---|---|---|
| `empty_home` | `HOME` and XDG dirs replaced with empty private dirs | observation |
| `scrubbed_env` | only a minimal allowlist of variables survives | observation |
| `frozen_path` | `PATH` restricted to system directories | observation |
| `utc_timezone` | `TZ=UTC` | observation |
| `c_locale` | `LC_ALL=C`, `LANG=C` | observation |
| `frozen_hash_seed` | `PYTHONHASHSEED=0`, fixed `SOURCE_DATE_EPOCH` | observation |
| `tracked_only` | workspace contains only git-tracked files | observation |
| `private_tmp` | `TMPDIR`, `TMP`, `TEMP` point at a fresh private dir | observation |
| `dead_proxy` | proxy variables point at a closed local port | best-effort |

One factor changes per run. Where one named factor implies several variable
names, the receipt lists every name. `--matrix quick` uses four factors.
`--include` and `--exclude` select individual ids.

## Safety

- Commands are argv lists. `shell=False` everywhere. Nothing is interpolated.
- Each run gets a private temporary workspace. `.git`, `.hg`, and `.svn` are
  not copied. Symlinks are copied as links and never followed.
- File count, total size, depth, output size, CPU time, and wall time are
  bounded. Cleanup removes only directories `unmachine` created.
- stdout and stderr previews are redacted and capped. File content is never
  captured.
- Receipts are written with mode `0600` and refuse symlink targets.
- The `--trace-python` hook is opt-in, records only `open()` events outside the
  workspace in the interpreter that loaded it, and reports when it did not
  activate. It does not see subprocesses, C extensions, or other runtimes.

See `SECURITY.md` for the threat model and disclosure policy.

## Correctness gates

The adversarial suite in `tests/` covers: flaky baselines taking priority,
candidate confirmation, no invented single cause, symlink escapes, parent
directory side effects, secret redaction, argv injection, timeouts, receipt
replay and tampering, and honest labelling of the proxy perturbation. Run it
with:

```sh
PYTHONPATH=src:tests python -m unittest discover -s tests -v
```

`REVIEW_LOG.md` records ten review rounds. `ARCHITECTURE.md` records the
behavior-preservation proof for the architecture pass. Raw research agent
reports are in `docs/research/`; the curated version is `docs/NOVELTY_REVIEW.md`.

## License

MIT. See `LICENSE`.
