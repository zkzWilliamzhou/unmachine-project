# Start here

`unmachine` diagnoses which ambient machine state a command silently depends
on. It runs a command twice unchanged, then once per single-factor
perturbation, re-runs any suspected factor, and emits a sealed receipt. It is a
differential diagnostic, not a sandbox.

Fastest path:

```sh
sh examples/demo.sh
PYTHONPATH=src:tests python -m unittest discover -s tests -q
```

Then read, in order:

| File | Why |
|---|---|
| `README.md` | what it does, what it refuses to claim, how to run it |
| `docs/NOVELTY_REVIEW.md` | the hostile prior-art review and nine launch gates |
| `PLAN.md` | the three rejected ideas and the falsifiable novelty statement |
| `WORKFLOW.md` | the agent roster, strict-manager rules, and deliverable ledger |
| `ATTRIBUTION.md` | honest status of the requested GitHub skill collections |
| `REVIEW_LOG.md` | ten review rounds, ten defects, one rejected architecture pass |
| `ARCHITECTURE.md` | module boundaries and the behavior-equivalence proof |
| `SECURITY.md` | threat model, data handling, and what is out of scope |
| `GROWTH.md` | why 105,000 stars was not used as a design target |
| `CONTRIBUTING.md` | the gates a change must pass |
| `docs/research/README.md` | raw research agent reports, with their reliability caveats |

Final gate results, from an actual run:

```text
Ran 62 tests in 18.017s             OK
10/10 adversarial probes             PASS
behavior_check compare golden/before  PASS (6/6 byte-identical)
examples/demo.sh                    DEPENDS_ON, home_state, exit 1
```

Only Linux was executed. macOS and Windows are CI targets, not verified
claims. No GitHub repository is published; the `pyproject.toml` deliberately
declares no project URLs rather than fabricating one.
