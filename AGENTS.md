# AGENTS.md

## What this project is

A Machine Learning course project: measure how well different ML techniques solve Wordle
under one shared, honest evaluation protocol. The game engine is a snake_case port of the
personal Wordle project at `../Wordle`; that repository is the reference and must not be
modified from here.

The engine is not the experiment. The experiment is the choice of features, model, and
guess-selection strategy. Every method is scored by playing the same held-out secrets
through the same harness, so a table row is comparable to every other row.

## Commands

Run everything from the repository root with the project venv:

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt

.venv/bin/python -m pytest -q                       # full suite
.venv/bin/python -m scripts.baseline_report         # 400 held-out games, ~seconds
.venv/bin/python -m scripts.baseline_report --games 100
```

Scripts live under `scripts/` and are run as modules (`python -m scripts.<name>`), not as
file paths, so package imports resolve.

## Layout

| Path | What it holds |
|---|---|
| `data/` | `words.txt` (14,855 legal guesses), `answers.txt` (2,315 secrets). Read-only. |
| `wordle/` | Game engine: rules, vocabulary, feedback table, game loop, encoders, dataset generators. |
| `ml/` | Experiment protocol: shared constants, splits, evaluation harness, reference baselines. New algorithms go here. |
| `tests/` | Engine and protocol tests. New behaviour needs a test. |
| `scripts/` | Runnable experiment entry points. |

The picker interface is the one seam every method plugs into:

```python
def picker(history):          # history = [(guess, pattern), ...] in play order
    return "crane"            # a legal five-letter guess
```

A picker never receives the secret. `check_guess` rejects an illegal word loudly.

## The evaluation protocol

This is the part that makes the project ML rather than a collection of demos. Treat it as
fixed.

- `ml/config.py` is the single source of truth: `SEED = 42`, `N_TRAIN_SECRETS = 1915`,
  `N_TEST_SECRETS = 400`, `N_VALIDATION_SECRETS = 200`, six guesses.
- `ml/splits.py` owns the split. The 400 held-out secrets are the last 400 after shuffling,
  matching the class-complete test set.
- Tune on `validation_secrets()` (200 training secrets). Read `held_out_secrets()` once,
  for the final table. A number produced after tuning on the held-out set is not a result.
- Score every method through `ml.evaluation.evaluate_picker`. It returns win rate, mean
  guesses on wins, mean guesses overall (losses count as six), and the win distribution.
  Quote all four, not just the flattering one.
- The bar is `random_consistent`, not `random_legal`: choosing uniformly among the
  feedback-consistent answers already wins ~98-99% of games. A method that cannot beat it
  has not learned strategy.
- Call `assert_no_leakage(train, test)` whenever you build a split of your own. A leak is
  invisible in the results; a contaminated run looks exactly like a good one.

## Conventions

- Python 3.12, `snake_case` everywhere. Classes are `PascalCase`; constants are
  `UPPER_CASE`. No `camelCase` -- this port deliberately differs from `../Wordle` here.
- Package-absolute imports (`from wordle.game import ...`, `from ml.splits import ...`).
  Run from the repository root.
- Keep engine behaviour identical to upstream. If a rule changes, update the tests and
  re-run the parity check against `../Wordle`; a silent rule change invalidates every
  earlier number.
- `feedback()` is the source of truth. `feedback_table()` is a cached accelerator and must
  agree with it; the tests pin that agreement. Do not "optimise" the rules into the table.
- `feedback_table()` is a 2,315 x 2,315 uint8 array (~5.4 MB) built lazily and cached.
  Never rebuild it per game or per turn.
- `Dataset` describes its own width. Assert against `dataset.width` instead of hardcoding
  50, 60, 250, or 675.
- `generate_variable` holds out whole secrets (for methods that must generalise to an
  unseen word). `generate_class_complete` holds out fresh evidence but keeps every class
  in train (for classifiers and clustering). Using the wrong one produces plausible but
  meaningless accuracy.
- Module docstrings explain WHY the module exists. Inline comments explain non-obvious
  choices, not what the next line does.

## Coding standards

- Functions do one thing. Aim under ~30 lines; split past ~50. Max ~3 nesting levels and
  ~4 parameters; group more into an object.
- Files stay focused. Consider splitting past ~300-400 lines.
- Names describe intent (`remaining`, not `n`; `is_solved()`, not `check()`). Booleans read
  as questions. No magic numbers or strings -- name the constant.
- Validate at boundaries (picker output, file contents, API responses). Fail loudly with a
  message that names the bad value. No empty `except`, no swallowed errors.
- Keep state local; pass dependencies in. Clean up files, processes, and servers reliably.
- No secrets, keys, or tokens in code, tests, logs, or prompts. If one appears, stop, say
  so, and rotate it.
- Prefer the standard library and existing utilities. Do not add a dependency without
  asking.
- Delete dead code and debug prints. Comments explain why. No TODOs without context.
- Make the simplest thing that works; state real trade-offs briefly instead of silently
  choosing.
- Update tests and docs in the same change as the behaviour. When accuracy or strategy
  changes, the README table changes only from a fresh harness run.

## Verification

- Run `pytest` after every meaningful change. Never say something works unless you ran it
  and saw it pass.
- Add a test for every new behaviour and every bug fix. A model result without a harness
  run is not evidence.
- If a command cannot be run, say so explicitly rather than implying success.
- When an approach fails twice, stop. Write the attempt, the failure, the cause, and the
  alternative to `docs/FAILURES.md`, then take the documented alternative.

## Commits

- One concern per commit; the message says what changed and why.
- Never add AI attribution: no `Co-Authored-By:` trailer, no "Generated with" line, no
  model or tool name in the message.
- The author and committer stay the configured user identity. Do not pass `--author` or set
  `GIT_AUTHOR_*` / `GIT_COMMITTER_*`.
- Do not delete files, force-push, rewrite history, or run destructive commands without
  asking.

## Adding an algorithm

1. State the question the method answers (e.g. "which guess maximises expected information
   about the secret?"), not just the technique.
2. Put it in a new `ml/<topic>.py` module: `information.py`, `trees.py`, `regression.py`,
   `clustering.py`. Keep data prep in `wordle/`.
3. Import split sizes, seeds, and game constants from `ml/config.py`. Do not restate them.
4. Expose it as a picker or as a ranking function that a small picker wraps.
5. Add unit tests for the calculation and one test that the picker always returns a legal
   guess.
6. Tune on validation. Then run the held-out evaluation once and paste the harness table
   into `README.md`.

Done means: `pytest` is green, the baseline report still runs, and every reported number
came from `evaluate_picker` on the documented split.

## Skills

Project skills live in `.agents/skills/<name>/SKILL.md`; global skills in
`~/.agents/skills/<name>/SKILL.md`. Read the matching `SKILL.md` before improvising a
procedure. Propose a new skill (name + one-line summary) and wait for approval before
creating it.
