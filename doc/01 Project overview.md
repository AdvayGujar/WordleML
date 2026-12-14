---
tags: [overview]
---
# Project overview

## The question

The rules of Wordle already do most of the work: after a few guesses, 2,315 possible
secrets collapse to a handful. "Can a model play Wordle?" is therefore not an interesting
question. The questions this project measures are:

- How much information does a guess carry about the secret?
- Can a tree or a regressor learn a useful guess ranking from word-level features?
- Do clusters of answers share a useful opening or follow-up?
- Which of these actually beats a random choice among the still-consistent answers?

## The engine is not the experiment

`wordle/` implements the rules and nothing else. It is deliberately small and pinned by
tests. Every method is an experiment layered on top of it:

1. **Game engine** (`wordle/`) -- feedback, legal words, the game loop, encoders, dataset
   generators.
2. **Common architecture** (`ml/`) -- the split, the evaluation harness, the baselines,
   and the shared constants.
3. **Implementations** (`ml/implementations/<name>/`) -- one technique per folder, each
   with its own vault.

A method never edits the first two layers. If it needs a new feature or a new data
generator, that is a change to the shared layer with its own tests.

## A method is a picker

Every strategy is a callable with the same shape:

```python
def picker(history):
    return "crane"
```

`history` is the list of `(guess, pattern)` rounds in play order. The picker never sees the
secret. It may return any legal five-letter guess, including one that cannot be the answer.
An illegal guess fails loudly in `check_guess`.

This is the one seam through which a tree, a regressor, a clustering strategy, or an
information-gain scorer plugs into the harness.

## What a result is

A result is a row produced by `ml.evaluation.evaluate_picker` on a documented secret set:
win rate, mean guesses on wins, mean guesses overall, and the win distribution. The
held-out 400 are read once, for the final table. Everything else is decided on the
validation slice.

See [[02 Evaluation protocol]] for the details and [[03 Baselines]] for the numbers a new
method has to beat.
