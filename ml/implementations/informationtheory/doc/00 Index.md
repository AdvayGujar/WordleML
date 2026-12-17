---
tags: [index, information-theory]
---
# Information theory -- vault

## Question

Which viable guess maximises the expected information about the secret under a uniform
prior over the other viable words? The solver is greedy: at each turn it filters to the
viable words and picks the highest-entropy one; repeated deterministic states reuse cached
results.

## Notes

1. [[01 Math]] -- book-first entropy definition, symbols, and the selection rule from
   [DMML 2e §19.2, Eq. 19.3, p. 489] and Bayes' rule [§18.1, Eq. 18.2, p. 469].
2. [[02 Code]] -- file map, data flow, formula map, invariants, and cost.
3. [[03 Findings]] -- validation table, held-out table, and first-guess ranking.

## Research notes

- [[research/3Blue1Brown - Solving Wordle]]
- [[research/3Blue1Brown - Opener correction]]
- [[research/Notes for our implementation]]

## Status

| Item | State |
|---|---|
| `01 Math.md` | Written |
| Solver implementation | Implemented |
| Unit tests | Passing (`tests/test_informationtheory.py`, `tests/test_informationtheory_all_words.py`, `tests/test_play_wordle_manim.py`) |
| Validation (200 secrets) | 97.5% win rate, 4.24 mean guesses overall |
| Held-out run | 95.0% win rate, 4.29 mean guesses overall; reported once |
| All-words benchmark (14,855 secrets) | 90.54% win rate, 4.264 mean on wins, 4.428 overall (loss = 6) |

## How to run

```bash
.venv/bin/python -m ml.implementations.informationtheory.first_guess_entropy
.venv/bin/python -m scripts.play_wordle
.venv/bin/python -m scripts.play_wordle --auto --seed 42
.venv/bin/python -m scripts.wordle_assistant
.venv/bin/manim render --renderer=opengl -l scripts/play_wordle_manim.py PlayWordle
.venv/bin/python -m pytest -q tests/test_informationtheory.py tests/test_play_wordle.py tests/test_wordle_assistant.py tests/test_play_wordle_manim.py
```

There are two terminal versions and one graphic version:

- `scripts.play_wordle`: the game picks a secret and prints the entropy solver's best
  next guess; press Enter to accept it, type another legal word, or `quit`.
- `scripts.wordle_assistant`: no secret is selected; the solver prints its best next
  guess and you feed back the five-colour pattern to get the following guess.
- `scripts.play_wordle_manim`: a live Manim window for playing by keyboard; the left
  panel shows the top 10 next guesses with expected bits, and each played row shows the
  guessed word's expected bits before the guess (left) and actual bits from the observed
  feedback (right).

The solver picker is:

```python
from ml.implementations.informationtheory import entropy_picker

guess = entropy_picker(history)
```

It uses only `data/words.txt` as its universe and never reads `data/answers.txt`.
