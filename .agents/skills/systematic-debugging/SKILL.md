---
name: systematic-debugging
description: Use when a test fails or a verdict is wrong. Requires a reproducible failure, a falsifiable hypothesis, and a fresh verification run before declaring a fix.
---

# Systematic debugging

Adapted from the public description of `obra/superpowers`
`systematic-debugging`.

1. Reproduce the failure with a command. If it cannot be reproduced, it is not
   a bug report; it is a guess.
2. State one falsifiable hypothesis and the observation that would disprove it.
3. Change exactly one thing. Re-run. Record what changed.
4. If the observation contradicts the hypothesis, discard the hypothesis in
   writing. Do not patch around it.
5. After the fix, run the full suite and every adversarial probe, not just the
   test that failed.
6. Add a regression test that would have caught the original failure.
7. Verify before claiming completion. See `verification-before-completion`.

Worked example from this build: the first architecture comparison crashed with
`Session._one() missing 1 required positional argument: 'tracked'`. The
hypothesis was a dropped argument at the call sites, not a golden-corpus
mismatch. Three call sites were fixed, the corpus was re-compared from scratch,
and the defect was logged as defect 10 in `REVIEW_LOG.md`.
