---
name: tdd
description: Use when implementing a behavior or fixing a bug. One failing test, then the smallest implementation, then the next behavior. No horizontal test batches.
---

# TDD

Adapted from the public description of `mattpocock/skills` `tdd`.

1. RED: write one failing test for one observable behavior through a public
   interface. Run it. It must fail for the right reason.
2. GREEN: write the smallest implementation that makes it pass. Run the full
   suite, not just the new test.
3. REPEAT: add the next behavior. Do not write all tests up front.
4. REFACTOR: only after green. Structure changes need an equivalence proof.

Hard rules:

- Tests verify behavior, not implementation details. Do not assert on private
  helpers or internal call counts.
- A test that passes on the first run did not test anything. Check the failure.
- Negative and adversarial tests count as real tests. A verifier that only has
  a happy path has not been verified.
- Never soften an assertion to make a red test green. If the expectation was
  wrong, write down why and change the test explicitly.
- After every green, run the whole suite. A stale green is not evidence.
