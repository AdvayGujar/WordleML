# AGENTS.md

## What this project is

A Machine Learning course project: measure how well different ML techniques solve Wordle
under one shared, honest evaluation protocol.

The engine is not the experiment. The experiment is the choice of features, model, and
guess-selection strategy. Every method is scored by playing the same held-out secrets
through the same harness, so a table row is comparable to every other row.

The engine is self-contained. Its rules are pinned by the tests in `tests/`; there is no
upstream repository to compare against.

## Start here

Read the vault for the area you are about to touch. The vaults explain how the code works
and why; this file is the contract.

| Area | Vault | Read first |
|---|---|---|
| Whole project | `doc/` | `doc/00 Index.md` |
| Game engine | `wordle/doc/` | `wordle/doc/00 Index.md` |
| Experiment protocol | `ml/doc/` | `ml/doc/00 Index.md` |
| One ML implementation | `ml/implementations/<name>/doc/` | its `00 Index.md` |

Also read `doc/FAILURES.md` if it exists (this project uses `doc/`, singular). Before
writing any formula, read the implementation's `01 Math.md` and the textbook section it
cites.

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

```
WordleML/
├── AGENTS.md
├── README.md
├── data/                          # read-only word lists
│   ├── words.txt                  # 14,855 legal guesses
│   └── answers.txt                # 2,315 possible secrets
├── doc/                           # PROJECT VAULT (Obsidian): the whole experiment
│   ├── 00 Index.md
│   ├── 01 Project overview.md
│   ├── 02 Evaluation protocol.md
│   ├── 03 Baselines.md
│   ├── 04 Textbook.md
│   ├── 05 Vault conventions.md
│   ├── 06 Glossary.md
│   └── 07 Roadmap.md
├── references/                    # textbook pointer; the book is not vendored
├── wordle/                        # GAME ENGINE (rules only, no ML)
│   ├── doc/                       # engine vault
│   ├── feedback.py
│   ├── feedback_table.py
│   ├── vocabulary.py
│   ├── game.py
│   ├── features.py
│   └── dataset.py
├── ml/                            # COMMON EXPERIMENT ARCHITECTURE
│   ├── doc/                       # protocol vault
│   ├── config.py                  # split sizes, seed, game rules
│   ├── splits.py                  # train / validation / held-out
│   ├── evaluation.py              # one harness, one score format
│   ├── baselines.py               # the reference pickers
│   └── implementations/           # ONE FOLDER PER ML TECHNIQUE
│       ├── __init__.py            # package marker; imports nothing
│       └── <technique>/
│           ├── __init__.py        # exposes the picker / ranker
│           ├── <code>.py
│           └── doc/               # implementation vault
│               ├── 00 Index.md
│               ├── 01 Math.md
│               ├── 02 Code.md
│               └── 03 Findings.md
├── scripts/                       # runnable experiment entry points
└── tests/                         # engine and protocol tests
```

The three layers are deliberately separate:

- `wordle/` is the game. It knows the rules and nothing about learning.
- `ml/` is the shared protocol. It knows the split, the harness, and the baselines, and
  nothing about any particular technique.
- `ml/implementations/<technique>/` is one experiment. It may import from `wordle/` and
  `ml/`, and it must not change either.

The picker interface is the one seam every method plugs into:

```python
def picker(history):          # history = [(guess, pattern), ...] in play order
    return "crane"            # a legal five-letter guess
```

A picker never receives the secret. `check_guess` rejects an illegal word loudly.

## The textbook is the only source of math

Every method is **book-first**: its `01 Math.md` reproduces the relevant definitions,
objective, and update equations from the textbook, with the chapter, section, equation,
and page, before any implementation code is written.

The book:

> Mohammed J. Zaki and Wagner Meira, Jr. *Data Mining and Machine Learning: Fundamental
> Concepts and Algorithms*, 2nd edition. Cambridge University Press, March 2020.
> ISBN 978-1108473989.

The book is not vendored. The committed notes cite it by chapter, section, equation, and
page, so they do not depend on a local file being present.

If this checkout has `references/LOCAL_PATHS.md`, it records the path on this machine. That
file is gitignored. Forkers can create it from `references/LOCAL_PATHS.example.md`, or use
their own copy. The book's official site hosts the same second edition online at
<https://dataminingbook.info/book_html/>; the printed chapter/section/page is the citation
in either case.

Rules:

- Cite as `[DMML 2e §19.2, p. 487]` in the vault and in the code that implements the
  formula.
- Define every symbol in `01 Math.md` before using it in code.
- Applying a book formula to Wordle evidence is expected. The formula is the book's; the
  mapping from `(guess, pattern)` history to the book's variables is an application step.
  Label it as an adaptation, not as book math.
- If the book does not cover the technique, stop and ask before using another source.
  Blogs, papers, and library documentation are not a substitute for the book.

`doc/04 Textbook.md` holds the full table of contents and the technique-to-chapter map.

## Knowledge vaults

Each part of the repository has an Obsidian vault. A vault is a folder containing
`.obsidian/`; open the folder itself as a vault. The vaults are separate, so a wiki link
does not cross a vault boundary -- refer to another vault's file by its repository path in
backticks.

| Vault | Explains |
|---|---|
| `doc/` | The project: question, protocol, baselines, textbook, glossary, roadmap |
| `wordle/doc/` | The engine: feedback rules, table, game loop, encoders, datasets |
| `ml/doc/` | The common architecture: constants, split, harness, baselines, how to add a method |
| `ml/implementations/<name>/doc/` | One method: its math, its code, its findings |

Every vault has a `00 Index.md` that maps its notes. A note explains one concept and links
its neighbours; it does not restate `AGENTS.md`.

### Required notes in an implementation vault

- `00 Index.md` -- the question the method answers, status, and links to the other notes.
- `01 Math.md` -- the book's math, book-first, with citations; written before the code.
- `02 Code.md` -- file map, data flow, the function that implements each formula, and the
  invariants the tests pin.
- `03 Findings.md` -- validation runs and tables, what failed and why, and the final
  held-out run when it happens. A held-out number is recorded once, not iterated on.

### Building a new implementation vault

1. Create `ml/implementations/<technique>/` with an `__init__.py` and its `doc/` vault.
2. Create `<new vault>/.obsidian/app.json`. Copy the settings from an existing vault so
   link behaviour and attachment handling match.
3. Write `00 Index.md`: state the question and list the notes you are about to write.
4. Write `01 Math.md` from the textbook, with citations. Do not write implementation code
   until the objective and update rule are written.
5. Implement the picker, then write `02 Code.md` mapping each formula to its function.
6. Run on validation, record every run in `03 Findings.md`, then run held-out once and
   record that table separately.
7. Link the new vault from `ml/doc/05 Textbook map.md` and from `doc/07 Roadmap.md`.

The detailed template, including the note headings, is
`ml/doc/04 Adding an implementation.md`.

A vault is complete when a session that reads only the vault can state the method's
question, the book section its math comes from, where the code lives, and the latest
validation result.

Obsidian conventions:

- Notes are Markdown. Math is LaTeX: `$...$` inline, `$$...$$` for a display equation.
- Use wiki links (`[[01 Math]]`) inside one vault and repository paths across vaults.
- Commit `.obsidian/app.json`; never commit `.obsidian/workspace.json`, caches, or
  `.trash/`.
- Keep the PDF and other large reference files out of the vaults.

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
  `UPPER_CASE`. No `camelCase`.
- Package-absolute imports (`from wordle.game import ...`, `from ml.splits import ...`).
  Run from the repository root.
- The engine rules are fixed. If a rule changes, update the tests and the engine vault
  together; a silent rule change invalidates every earlier number.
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
  alternative to `doc/FAILURES.md`, then take the documented alternative.

## Commits

- One concern per commit; the message says what changed and why.
- Commit as the repository owner: the author and committer are `git config user.name` and
  `git config user.email`. Do not pass `--author` or set `GIT_AUTHOR_*` /
  `GIT_COMMITTER_*`.
- The message carries no attribution: no `Co-Authored-By:` trailer, no "Generated with"
  line, and no model, tool, or agent name. The trailer block stays empty.
- Do not delete files, force-push, rewrite history, or run destructive commands without
  asking.

## Adding an implementation

The full recipe is `ml/doc/04 Adding an implementation.md`. The short version:

1. State the question the method answers (e.g. "which guess maximises expected information
   about the secret?"), not just the technique.
2. Create `ml/implementations/<technique>/` and its `doc/` vault. Write `01 Math.md` from
   the textbook before writing code.
3. Import split sizes, seeds, and game constants from `ml/config.py`. Do not restate them.
4. Expose the method as a picker, or as a ranking function that a small picker wraps.
5. Add unit tests for the calculation and one test that the picker always returns a legal
   guess. Run `pytest`.
6. Tune on validation and record every run in `03 Findings.md`.
7. Run the held-out evaluation once, record that table in `03 Findings.md`, and paste it
   into `README.md`. Link the vault from `ml/doc/05 Textbook map.md`.

Done means: `pytest` is green, the baseline report still runs, the picker is legal on
every turn, every reported number came from `evaluate_picker` on the documented split, and
the implementation vault explains the math, the code, and the findings.

## Skills

Project skills live in `.agents/skills/<name>/SKILL.md`; global skills in
`~/.agents/skills/<name>/SKILL.md`. Read the matching `SKILL.md` before improvising a
procedure. Propose a new skill (name + one-line summary) and wait for approval before
creating it.
