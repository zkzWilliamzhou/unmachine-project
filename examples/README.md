# Examples

## 1. A hidden dotfile dependency

```sh
sh examples/demo.sh
```

Creates a temporary HOME, a marker dotfile, and a tiny Python script that reads
it. Runs the four-factor quick matrix. Expected result: `DEPENDS_ON` with
`home_state`, exit code 1. The fixture has no git index, so `tracked_only`
reports `INCONCLUSIVE` rather than being hidden or guessed. The script removes
only its own `mktemp` directory on exit.

## 2. The product refusing to guess

This is the more important demo. Run a command whose output changes by itself:

```sh
PYTHONPATH=src python -m unmachine --matrix quick --project-root examples \
  -- python3 -c 'import os; print(os.urandom(8).hex())'
```

Expected result: `NONDETERMINISTIC`, exit code 3, zero named factors. The
baseline runs disagree before any perturbation, so attribution is blocked. A
diagnostic tool that invented `TZ` or `locale` here would be lying.

## 3. A real project

```sh
PYTHONPATH=src python -m unmachine --out /tmp/receipt.json -- pytest -q
PYTHONPATH=src python -m unmachine --verify /tmp/receipt.json
```

The second command works offline with no project present. It only recomputes
the SHA-256 seal. It does not authenticate who produced the receipt; see
`SECURITY.md`.

## Adding your own factor

Add a `VariantSpec` to `src/unmachine/envmatrix.py`, declare every env name it
changes in `env_deltas`, and state in `cannot_establish` what the control does
not prove. Then add an adversarial test in `tests/`. `VARIANTS` is a pure data
structure; the CLI, analyzer, and receipt need no changes.
