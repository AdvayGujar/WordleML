---
tags: [baselines, results]
---
# Baselines

The reference table is produced by `python -m scripts.baseline_report` on the 400 held-out
secrets:

| Picker | Win rate | Mean guesses (wins) | Mean guesses (all) | Wins by turn |
|---|---|---|---|---|
| random consistent | 97.8% | 4.05 | 4.09 | 2:16, 3:79, 4:188, 5:85, 6:23 |
| random consistent, opener 'crane' | 98.2% | 3.72 | 3.76 | 1:1, 2:34, 3:133, 4:141, 5:75, 6:9 |
| random legal (no feedback) | 0.0% | 0.00 | 6.00 | - |
| fixed word 'crane' | 0.2% | 1.00 | 5.99 | 1:1 |

## What the rows mean

- **random consistent** is the bar. It uses the same evidence and the same rules a learned
  method gets, and it wins almost every game. A method that cannot beat it has not learned
  strategy.
- **random consistent, opener 'crane'** isolates the opening move. A good opener is worth
  about a third of a guess (4.09 -> 3.76 overall). If a method only beats the first row by
  opening well, the opener is the whole story.
- **random legal** ignores the feedback entirely. It is an ablation showing what the rules
  alone are worth, not a baseline to clear.
- **fixed word 'crane'** never adapts. It is the control.

## How the pickers behave

- `random_consistent(seed)` filters the answer list to the feedback-consistent candidates,
  removes words already played, and chooses uniformly.
- `random_legal(seed)` chooses uniformly from all legal words, unplayed.
- `fixed_opener_random(opener, seed)` plays the opener first, then delegates to
  `random_consistent`.
- `fixed_word(word)` always returns the same word.

None of them repeats a guess: a real solver masks words already played, and a repeat wastes
a turn for no information.

## The rule

The README table changes only from a fresh harness run. Never hand-edit a number. If a new
method changes the table, say which command produced it.

The code is in `ml/baselines.py`; the harness that scores it is in `ml/evaluation.py`.
