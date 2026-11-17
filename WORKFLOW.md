# Workflow, agents, and the manager gate

## What "agents" means here, honestly

Two kinds of worker exist in this build:

- **Delegated research agents** (real, separate sub-agents). Four ran in parallel:
  `01` prior-art/novelty, `02` adversarial threat model, `03` star-goal reality
  check, `04` hostile falsification of the final idea. Each produced a Markdown
  report. They could not write code or run tests.
- **Role gates executed by the manager** (me) against the codebase. Architecture,
  implementation, security review, QA, docs, and the refactor are roles, not
  independent autonomous agents. There is no primitive here to spawn custom coding
  agents, so pretending otherwise would be fabrication. Each role still has a hard
  gate and a logged verdict.

## Roster

| Role | Responsibility | Gate |
|---|---|---|
| R1 Research / novelty | Find prior art, try to falsify the idea | Every competitor name must be independently verifiable |
| R2 Threat model | List attack surface and safety limits | Prohibited-claims list must reach the README |
| R3 Reality check | Challenge the 105k-star goal | Honest metric replaces vanity metric |
| R4 Falsifier | Hostile review of the final idea | Nine launch gates become executable tests |
| A1 Architecture | Deep modules, small stable interfaces | `cli.py` stays thin; no I/O in analysis code |
| A2 Implementation | One vertical slice, red then green | Full suite green before next slice |
| A3 Security | argv, paths, secrets, resources | Adversarial corpus green |
| A4 QA | 8+ review rounds with fresh evidence | Every round logs command, finding, fix, re-run |
| A5 Docs | 30-second demo, honest limits | No prohibited claim appears anywhere |
| A6 Refactor | Structure-only architecture pass | Golden receipts byte-identical; CLI help identical |

## Strict manager rules

1. **No conclusion without a command that produced it.** A report saying "tests
   pass" with no run is rejected and reworked.
2. **Verify the verifyers.** Research claims naming repos get an independent search
   before they shape the plan. Unverifiable names are struck from the record.
3. **Reject, do not soften.** An idea that fails the novelty requirement is dropped,
   not rebranded. Three ideas were dropped this way.
4. **Conditional acceptance is conditional.** The final idea was accepted only after
   its hostile review produced nine prohibited claims and nine correctness gates;
   both lists became acceptance criteria in `PLAN.md`.
5. **Process violations are logged.** The R4 report was filed at the wrong path;
   it was read from the actual path and the deviation noted here rather than hidden.
6. **Fresh evidence each round.** A review round re-runs the full suite after the
   last edit; stale results do not count.
7. **Function freeze during refactor.** Any behavioral delta in the architecture
   pass is a regression: revert that part, do not fix forward.

## Workflow

```
grill idea ──> search prior art ──> verify competitor names
     │                                   │
     └── idea fails ──> reject ──> pivot (x3)
                                       │
                          final idea ──> hostile falsifier
                                       │
                          conditional go + 9 gates
                                       │
        PLAN / WORKFLOW / vendored skills / acceptance tests
                                       │
        slice 1..7 (red -> green, full suite each time)
                                       │
        8 review rounds (run, find, fix, re-run, log)
                                       │
        golden freeze ──> architecture refactor ──> equivalence proof
                                       │
                              delivery
```

## Deliverable ledger

- `src/unmachine/` — the program, standard library only.
- `tests/` — unit + adversarial corpus, `unittest`, zero dependencies.
- `REVIEW_LOG.md` — ten rounds with real commands and real findings.
- `ARCHITECTURE.md` — module boundaries and the before/after equivalence proof.
- `golden/before/` — frozen receipts used to prove the refactor changed no function.
- `.agents/skills/` — ten vendored written guidance files; see `ATTRIBUTION.md`.
- `docs/NOVELTY_REVIEW.md` — the curated hostile review that set the launch gates.
- `docs/research/` — the four raw research agent reports and their assets.
- `tools/review_probes.py`, `tools/behavior_check.py` — the two quality gates.
- `examples/` — a runnable 30-second demo and the "refuse to guess" demo.
- `.github/workflows/ci.yml` — offline CI; only Linux was executed here.
