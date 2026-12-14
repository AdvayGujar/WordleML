---
tags: [engine, data]
---
# Datasets and splits

## The one rule

If a secret appears in both train and test, test accuracy is meaningless. The split is by
whole **secret**, never by row. `_split_by_secret()` shuffles the 2,315 answers with a
`Random(seed)`, returns the first `n_train` for training and the rest for testing. The
protocol always passes `SEED = 42`, so the split is deterministic. `split_secrets()` is the
public wrapper.

`select_test_secrets(n_test, seed)` returns the **last** `n_test` after the same shuffle.
That is the same tail `_split_by_secret` would have held out, so the class-complete test
set stays stable if the protocol changes.

## Dataset

```python
Dataset(x_train, y_train, x_test, y_test, vocab, max_rounds=0,
        letter_mode="compact", encoder="rounds", split="secret")
```

- `x_train` / `x_test` are feature rows; `y_train` / `y_test` are answer indices into
  `vocab`.
- `width` is derived from the stored recipe (`encoder`, `max_rounds`, `letter_mode`), so a
  train/solve width mismatch is caught rather than silently misread.
- `split` is `"secret"` (disjoint secrets) or `"evidence"` (all classes in train, fresh
  evidence in test).

## The three generators

### `generate(probes, n_train, n_test, seed=None)`

One row per secret, evidence from a **fixed** probe list, colour-only encoding, disjoint
secrets. It is the simplest dataset and the colour-only ablation.

Do not use it for a solver that supplies its own guesses: the solve-time evidence comes
from a different distribution, accuracy collapses, and nothing in the code looks wrong.

### `generate_variable(n_rounds, n_train, n_test, seed=None, max_rounds=5,
letter_mode="compact", guess_picker=None)`

Varied guesses, letter-aware rows, disjoint train/test secrets. Use it for methods whose
job is to generalise to an unseen word: candidate ranking, regression over games, an RL
policy.

Every row is padded to `max_rounds * block`, so one model can be asked at any turn.
`n_rounds` controls how much evidence the row contains; it must be in `[1, max_rounds]`.

### `generate_class_complete(n_rounds, n_test, seed=None, max_rounds=5,
letter_mode="compact", guess_picker=None, test_seed=None)`

Training covers **all 2,315 answers**; the test set asks the model to predict the same
words from **different evidence sequences**. Use it for classification and clustering: a
model over 2,315 classes cannot predict a class it never saw, so holding out secrets would
make top-1 accuracy identically zero.

The test secrets are `select_test_secrets(n_test, seed)`, the held-out tail. Their rows
come from a different RNG (`test_seed`, default `seed + 1000`). The function raises if a
test row is byte-identical to that secret's training row, because that is leakage.
Identical rows for *different* secrets are allowed -- that is genuine Wordle ambiguity.

## Evidence generation

`_secret_rng(seed, secret_index)` gives each secret its own RNG:
`Random((seed or 0) * 1000003 + secret_index)`. The point is that `n` rounds is a prefix
of `n + 1` rounds for the same secret, so "accuracy vs rounds of evidence" compares the
same games cut off earlier, not five unrelated datasets.

`_build_evidence(secret, rng, count, guess_picker)` builds exactly `count` **distinct**
rounds:

- default: draw uniformly from the answer list;
- custom: `guess_picker(round_index, rng, evidence)` sees the growing list;
- repeats are skipped, because a real solver masks words already played;
- an attempt limit (`50 * count + 100`) turns a picker that keeps repeating itself into a
  loud `ValueError` instead of an infinite loop.

`evidence_for(secret, n_rounds, seed=None, max_rounds=5, guess_picker=None)` is the public
wrapper for callers that need raw evidence without duplicating the RNG plumbing.

## Choosing a generator

| Question | Generator |
|---|---|
| Colour-only ablation, fixed probes | `generate` |
| Generalise to an unseen secret | `generate_variable` |
| Classify / cluster answers, all classes must be learnable | `generate_class_complete` |

Using the wrong one produces plausible but meaningless accuracy. The code cannot always
catch it.

The protocol-level split is in `ml/splits.py`; `assert_no_leakage()` belongs at the top of
any experiment that builds its own split.

Pinned by `tests/test_dataset.py`, `tests/test_dataset_variable.py`,
`tests/test_dataset_class_complete.py`, and `tests/test_splits.py`.
