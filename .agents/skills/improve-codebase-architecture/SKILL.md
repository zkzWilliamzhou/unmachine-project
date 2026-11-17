---
name: improve-codebase-architecture
description: Use to find deepening opportunities in a codebase, then apply one at a time behind a preserved public interface. Requires a behavior-equivalence proof before and after.
---

# Improve codebase architecture

Adapted from the public description of `mattpocock/skills`
`improve-codebase-architecture` and `codebase-design`.

## Find opportunities

Look for: modules with a wide interface and little behavior; logic that knows about
CLI flags, file I/O, and business rules at once; duplicated normalization; implicit
globals; functions that cannot be tested without spawning a process.

## Prefer deep modules

A lot of behavior behind a small, stable, testable interface. Put the seam where the
data changes shape, not where the framework happens to call you.

## Hard constraint: no function changes

This skill is a **structure-only** pass. Before starting:

1. Freeze a golden corpus of real CLI invocations and their full JSON receipts.
2. Record the full test suite result and exit codes.
3. Refactor. Public CLI flags, output schema, exit codes, and verdict semantics are
   frozen. Only internal boundaries move.
4. After: byte-compare golden receipts (excluding documented nondeterministic
   fields), re-run the full suite, and diff the public CLI `--help` output.
5. Any behavioral delta is a regression. Revert that part, do not "fix forward".

If the equivalence proof is missing, the refactor did not happen. Report the
before/after evidence in `ARCHITECTURE.md`.
