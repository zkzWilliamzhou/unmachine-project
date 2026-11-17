---
name: verification-before-completion
description: Use before any claim that work is done. Requires fresh, reproducible evidence from an actual run, not a recollection or an assertion.
---

# Verification before completion

Adapted from the public description of `obra/superpowers`
`verification-before-completion`.

1. Never say "done", "passing", "fixed", or "all tests pass" from memory.
2. Run the command. Show the command and its real exit code.
3. Evidence must be fresh: generated after the last edit to the relevant code.
4. A claim about a refactor requires a before/after behavior comparison, not just a
   green test suite.
5. If a check cannot be run, say so. UNVERIFIED is a valid result; a guessed PASS is
   a defect.
6. Negative tests count. A verifier that only passes its own happy path has not been
   verified.
7. Keep a log: round number, what was examined, what was found, what changed, and
   the command that proves the change.

A manager rejects any report that contains a conclusion without a command that
produced it.
