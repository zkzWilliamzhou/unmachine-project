# Contributing

## Run the gates

```sh
PYTHONPATH=src:tests python -m unittest discover -s tests -q
for i in $(seq 1 10); do python tools/review_probes.py "$i"; done
python tools/behavior_check.py compare golden/before
```

On Windows, set `PYTHONPATH=src;tests`. The tools scripts compute their own
import paths, so they need no `PYTHONPATH` at all.

`golden/before` was frozen on Linux. Environment-name deltas and the frozen
`PATH` differ by platform, so that corpus is Linux-specific. Re-freeze it on a
new platform with `python tools/behavior_check.py freeze golden/<platform>` and
say plainly which platform produced it.

Only Linux was executed in the session that produced v0.1.0. macOS and Windows
are CI targets, not verified claims. Symlink creation on Windows may need
Developer Mode or administrator privileges; `tests/test_workspace.py` covers it.

## Before you change a receipt field

The receipt schema is frozen for v0.1.0. Adding a top-level field means:

1. add it to `_ALLOWED_TOP` in `src/unmachine/receipt.py`;
2. add a test that rejects receipts without it or with an unknown sibling;
3. re-freeze the golden corpus and record why in `REVIEW_LOG.md`;
4. update `README.md` and `ARCHITECTURE.md`.

Do not add a field that carries environment values, file contents, or symlink
targets. Those are permanent exclusions.

## Before you refactor

Freeze first. Compare after. If a single observation differs, revert that part.
Do not change behavior to make a comparison pass. Read
`.agents/skills/improve-codebase-architecture/SKILL.md`.

## Before you claim anything works

Run the command. Paste the command and its exit code into the PR description.
"Tests pass" with no run is not a report. Read
`.agents/skills/verification-before-completion/SKILL.md`.

## Writing rules

Docs and CLI strings follow `.agents/skills/writing-guidelines/SKILL.md` and
`.agents/skills/stop-slop/SKILL.md`. No invented benchmarks, user counts,
testimonials, or star counts. State limits before features. If a claim cannot be
backed by a command or a source, cut it.

## Reporting security issues

See `SECURITY.md`. Do not attach production receipts to public issues. They can
contain redacted-but-still-sensitive command text.

## License

MIT. By contributing you agree your contribution is licensed under MIT.
