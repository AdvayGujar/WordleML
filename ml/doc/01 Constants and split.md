---
tags: [protocol, split]
---
# Constants and split

## Single source of truth

`ml/config.py` defines the numbers that decide what a result means. A different split size
makes win rates incomparable; a different definition of "average guesses" changes what
"better" means. Import them; never restate them.

| Constant | Value | Meaning |
|---|---|---|
| `SEED` | 42 | Shuffle seed for the split and the default RNG seed |
| `N_TRAIN_SECRETS` | 1915 | Size of the training half |
| `N_TEST_SECRETS` | 400 | Size of the held-out set |
| `N_VALIDATION_SECRETS` | 200 | Validation slice inside the training half |
| `MAX_GUESSES` | 6 | Guesses per game |
| `MAX_ROUNDS` | 6 | Rounds of evidence an encoder pads to |
| `OBSERVATION_MODE` | `"rounds"` | Default observation encoding |

`OBSERVATION_MODES` also lists `"letter_state"`. The widths these imply are in
`wordle/doc/04 Encoders.md`.

## The split

`ml/splits.py` owns the split and reuses `wordle.dataset.split_secrets`, so there is only
one definition of "held out".

| Function | Returns | Use |
|---|---|---|
| `train_secrets()` | 1,915 secrets | Fitting and analysis |
| `training_secrets()` | 1,715 secrets | The training half minus the validation slice |
| `validation_secrets()` | 200 secrets | Tuning, model selection, stopping |
| `held_out_secrets()` | 400 secrets | The final table, read once |

The split is deterministic: the same seed always produces the same words. The 400 held-out
secrets are the last 400 after shuffling, which is the same tail
`select_test_secrets(400, 42)` produces for the class-complete dataset.

The entire split is cached with `functools.cache`; it is computed once per process.

## The leakage guard

```python
assert_no_leakage(train=None, test=None)
```

Raises if the two halves overlap, contain duplicates, or have the wrong size when called
with the defaults. Call it at the top of an experiment that builds its own split. The leak
it guards against is invisible in the results: a contaminated run looks exactly like a
good one.

Pinned by `tests/test_splits.py`.
