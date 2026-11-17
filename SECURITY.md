# Security policy

## Scope

`unmachine` runs a command the user supplies. That is its purpose, not a
vulnerability. The security question is what the tool does beyond running that
command: what it executes implicitly, what it records, and what it deletes.

Report issues privately to the maintainers before public disclosure. Include a
reproducer that does not contain real credentials. We aim to acknowledge within
72 hours. Do not attach production receipts to public issues.

## What the tool refuses to do

- No shell. Commands are argv lists with `shell=False`. There is no `--shell`
  flag and no string interpolation into a command.
- No automatic command discovery. It never reads `package.json`,
  `pyproject.toml`, Makefiles, or CI YAML to decide what to execute.
- No dependency installation, no lifecycle scripts, no `npm install`, no
  `pip install`, no network access of its own.
- No writes to the original project. Each run copies into a private temp root.
- No `git clean`, no `git checkout`, no commits, no index changes, no stash,
  no tags. `git` is used read-only via `ls-files`.
- No following symlinks while copying or snapshotting. `.git`, `.hg`, `.svn`
  are not copied.
- No deletion outside directories created by this process. Cleanup is scoped
  to the recorded `mkdtemp` roots.

## Bounds

File count, total bytes, directory depth, captured output size, per-run wall
time, POSIX CPU time, and POSIX file size are bounded. A run that hits a bound
becomes `INCONCLUSIVE`, never a dependency. On Windows, POSIX `setrlimit`
controls are unavailable and the receipt records that.

## Data handling

- Environment variable **names** are recorded. Values are not.
- stdout and stderr are stored as SHA-256 digests plus a capped, redacted
  preview. Full output is never written to a receipt.
- The redacted command display is stored alongside a SHA-256 of the exact argv.
  Redaction is best-effort and pattern-based; a novel secret shape can survive
  it. Treat receipts as sensitive until reviewed.
- Filesystem diffs store relative paths, sizes, kinds, and truncated content
  hashes. No file content and no symlink targets.
- Receipts are written with mode `0600`. `safe_write` refuses symlink targets
  and non-regular existing files.
- `--trace-python` is opt-in. Its hook writes `open()` paths outside the
  workspace to a private JSONL file and reports whether it activated. It does
  not observe subprocesses, C extensions, or interpreter startup. When enabled,
  the same `PYTHONPATH` patch is applied to baselines, variants, and
  confirmation runs, so it is a constant of the experiment rather than a
  changed factor.

## Honest limitations

Pure Python cannot create a secure sandbox. It cannot block raw sockets, DNS,
absolute-path reads, inherited descriptors, signals, or kernel-level resource
use. Dead proxy variables are a perturbation, not network isolation. A child
process retains the invoking user's permissions. Do not use `unmachine` as a
security control, and do not run untrusted commands with it.

A local receipt proves content integrity only. Without an external signing key
it cannot authenticate who produced it. `unmachine --verify` detects
modification after sealing; it does not establish provenance.

## Out of scope

Supply-chain attacks on the host interpreter, a compromised `PATH` used by the
user's own command, malicious git hooks in the source project, and any claim
that a `HERMETIC` verdict means the command is safe or portable.
