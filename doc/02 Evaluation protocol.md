---
tags: [protocol]
---
# Evaluation protocol

The protocol is fixed. It lives in code in `ml/config.py` and `ml/splits.py`; this note
explains what those modules enforce and why.

## The split

| Set | Size | Use |
|---|---|---|
| Training half | 1,915 secrets | Fitting and analysis |
| Validation slice | 200 of those | Tuning, model selection, stopping |
| Held-out set | 400 secrets | The final table, read once |

`SEED = 42`, `N_TRAIN_SECRETS = 1915`, `N_TEST_SECRETS = 400`,
`N_VALIDATION_SECRETS = 200`. The held-out 400 are the tail after shuffling, which matches
the class-complete test set in `wordle.dataset.select_test_secrets(400, 42)`.

A split is by whole **secret**, never by row. A secret in both halves makes every accuracy
number meaningless, and the leak is invisible in the results -- a contaminated run looks
exactly like a good one. `ml.splits.assert_no_leakage` is the guard.

## The picker

```python
def picker(history):          # [(guess, pattern), ...] in play order
    return "crane"            # any legal five-letter guess
```

The picker never receives the secret. `check_guess` rejects a word outside `data/words.txt`
with a `ValueError` instead of producing junk feedback.

## The score

`evaluate_picker(picker, secrets=None, name=None, max_guesses=6)` plays one game per secret
and returns an `EvaluationResult`:

- **Win rate** -- wins / games.
- **Mean guesses on wins** -- average over won games only. Flattering on its own, because
  a policy that loses its hard games looks good here.
- **Mean guesses overall** -- average over every game, counting a loss as six. This is the
  honest number.
- **Win distribution** -- how many games were won on turn 1, 2, ... 6. Two policies can
  share a win rate and differ entirely in when they win.

The default `secrets` is `held_out_secrets()`, so a caller who forgets the argument gets
the reserved set rather than the training set.

## The rules

- Tune on `validation_secrets()`. Do not read the held-out set to choose a feature, a
  hyper-parameter, or a stopping point.
- Run the held-out evaluation once, for the final table.
- Quote all four numbers, not just the flattering one.
- The bar is `random_consistent`, not `random_legal`. Uniform choice among the
  feedback-consistent answers already wins ~98-99% of games; a policy that ignores the
  feedback is an ablation.
- `generate_variable` holds out whole secrets. `generate_class_complete` keeps every class
  in train and holds out fresh evidence. Using the wrong generator produces plausible but
  meaningless accuracy.

## Reproduce it

```bash
.venv/bin/python -m scripts.baseline_report
.venv/bin/python -m scripts.baseline_report --games 100
```

The harness code is explained in `ml/doc/02 Evaluation harness.md`.
