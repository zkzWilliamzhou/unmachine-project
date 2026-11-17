---
name: codebase-design
description: Use when deciding module boundaries. Prefer deep modules that hide meaningful complexity behind a small, stable, testable interface.
---

# Codebase design

Adapted from the public description of `mattpocock/skills` `codebase-design`.

A deep module hides a lot of behavior behind a small interface. A shallow
module exposes nearly as much as it does. Prefer the former.

Checklist when drawing a boundary:

1. What data crosses this seam? Write it down as a named type.
2. Can the module be tested without spawning a process, touching disk, or
   reading the clock? If yes, keep it pure.
3. Does the module know about CLI flags, exit codes, or output formatting?
   If yes, that knowledge belongs at the edge.
4. Does the interface stay stable when the internals change? If not, the seam
   is in the wrong place.
5. Put the seam where data changes shape, not where a framework calls you.

For this repository: `Session.run()` is the deep interface. `analyzer.py` and
`envmatrix.py` are pure leaves. `cli.py` is deliberately shallow.
