---
tags: [protocol, implementation]
---
# Adding an implementation

An implementation is a folder, not a file. It owns its code and its vault; it does not
change the engine or the shared protocol.

## Folder layout

```
ml/implementations/<name>/
├── __init__.py          # exposes the picker (and the ranking function, if any)
├── <code>.py            # the calculation and the strategy
└── doc/                 # Obsidian vault
    ├── .obsidian/app.json
    ├── 00 Index.md
    ├── 01 Math.md
    ├── 02 Code.md
    └── 03 Findings.md
```

Tests stay in the top-level `tests/`, named `test_<name>.py`, matching the rest of the
project. A runnable report, if the method needs one, goes in `scripts/<name>_report.py` and
calls the shared harness rather than reimplementing scoring.

## Steps

1. **State the question.** Write `00 Index.md`: what the method answers (e.g. "which guess
   maximises expected information about the secret?"), not just the technique name. Link
   the notes you are about to write.
2. **Write the math.** `01 Math.md` is book-first: find the technique in `doc/04 Textbook.md`,
   reproduce the definitions and equations, and cite chapter, section, equation, and page.
   Define every symbol. Do not write implementation code before this note exists.
3. **Implement.** Put the calculation in `<code>.py` and expose a picker (or a ranking
   function a small picker wraps) from `__init__.py`. Import split sizes, seeds, and game
   constants from `ml/config.py`.
4. **Test.** Unit-test the calculation on small hand-checkable inputs. Add one test that the
   picker returns a legal guess from several histories, including the empty history.
5. **Validate.** Score with `evaluate_validation`. Record every run in `03 Findings.md`.
6. **Report once.** Run the held-out evaluation once, record that table separately, and add
   the row to `README.md`.
7. **Link.** Point `ml/doc/05 Textbook map.md` at the implementation and update its row in
   `doc/07 Roadmap.md`.

## The math note

`01 Math.md` should answer these headings:

```markdown
# Math

Source: [DMML 2e §..., Eq. ..., p. ...]

## Problem
What the method is trying to optimise, in one paragraph.

## Symbols
| Symbol | Meaning |
|---|---|
| ... | ... |

## Definitions and equations
The book's definitions and equations, reproduced in LaTeX, with a citation each.

## Algorithm
The update rule or decision rule, step by step.

## Adaptation to Wordle
How `(guess, pattern)` history maps to the book's variables. Label this as an
application step; it is not book math.

## What the book does not cover
Any gap, recorded explicitly. Stop and ask before filling it from another source.
```

## The code note

`02 Code.md` should answer:

- **File map** -- what each file and public function does.
- **Data flow** -- history -> candidate set / feature vector -> score -> guess.
- **Formula map** -- each equation in `01 Math.md` -> the function that implements it.
- **Invariants** -- what the tests pin (legality, determinism, width, no secret access).
- **Cost** -- what is computed per turn, and what is cached once.

Do not paste whole functions; the source already shows them. Explain the choices and the
non-obvious consequences.

## The findings note

`03 Findings.md` is the only place results live. Use a table per run:

| Date | Command | Secrets | Win rate | Mean guesses (wins) | Mean guesses (all) | Distribution | Change |
|---|---|---|---|---|---|---|---|
| ... | `evaluate_validation(...)` | 200 validation | ... | ... | ... | ... | initial |

Then a short "What failed" section: the attempt, the symptom, the cause, the alternative.
A failure written down is worth more than a result that happened to work.

The held-out run goes in its own section, once. If the method changes after that, mark the
old row **superseded** and rerun; do not edit the old number away.

## Code rules

- A picker returns a legal five-letter word and never reads the secret.
- A ranking function takes the history and returns an ordered list of legal words; the
  picker wrapper takes the first unplayed one.
- Use `candidates_matching_fast()` for the candidate set. It is fast for answer guesses
  and falls back to the slow path for legal non-answer guesses -- see
  `wordle/doc/02 Feedback table.md`.
- Cache anything expensive (tables, feature matrices) at module level with
  `functools.cache`; never rebuild it per turn.
- Do not restate `SEED`, the split sizes, or `MAX_GUESSES`. Import `ml.config`.
- Do not edit `wordle/` or the shared `ml/` modules to make a method fit. If the shared
  layer needs a new feature, that is a separate change with its own tests and vault note.

## Done checklist

- [ ] `01 Math.md` cites the book and defines every symbol.
- [ ] Code docstrings cite the same section.
- [ ] Unit test for the calculation; legal-guess test for the picker.
- [ ] `.venv/bin/python -m pytest -q` is green.
- [ ] `.venv/bin/python -m scripts.baseline_report` still runs.
- [ ] Validation table is in `03 Findings.md`.
- [ ] Held-out run recorded once; `README.md` row added.
- [ ] Vault linked from `05 Textbook map` and `doc/07 Roadmap.md`.
