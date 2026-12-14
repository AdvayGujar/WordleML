---
tags: [protocol, baselines]
---
# Baselines and the bar

`ml/baselines.py` holds the reference pickers. Every one uses the same `picker(history)`
interface as a learned method, so the comparison is between strategies, not harnesses.

| Picker | Behaviour | Why it exists |
|---|---|---|
| `random_consistent(seed)` | Uniform among feedback-consistent answers, unplayed | **The bar.** Uses the same evidence and rules a model gets |
| `random_legal(seed)` | Uniform among all legal words, unplayed | Ablation: what the rules alone are worth |
| `fixed_opener_random(opener, seed)` | One opener, then `random_consistent` | Isolates the value of the opening move |
| `fixed_word(word)` | Always the same word | Control: never adapts |

## Why the bar is not random_legal

Choosing uniformly among the consistent answers already wins about 98% of games. A policy
that ignores the feedback loses almost every game. A method that cannot beat
`random_consistent` has not learned strategy, no matter how well it predicts a label.

The measured table is in `doc/03 Baselines.md`. The short version: a good opener is worth
about a third of a guess, and consistent-random guessing is already strong.

## Details that matter

- None of the pickers repeats a guess. A real solver masks words already played; a repeat
  wastes a turn for no information and would make the ablation look worse for the wrong
  reason.
- `random_consistent` raises if no unplayed candidate remains. The secret itself is always
  consistent and unplayed until the game is won, so that state means the evidence was
  impossible or the game was already solved.
- The seeds differ per baseline in `baseline_pickers(seed)`, so the openers are not
  accidentally correlated.
- `fixed_word` and `fixed_opener_random` call `check_guess` at construction time, so an
  illegal word fails immediately rather than mid-game.

`baseline_pickers(seed)` is the single list the report script and the README both use; the
two cannot disagree about which baselines exist.

Pinned by `tests/test_baselines.py`.
