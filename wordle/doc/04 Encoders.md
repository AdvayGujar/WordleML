---
tags: [engine, features]
---
# Encoders

A model cannot read `(guess, pattern)` pairs. It reads a numeric vector, and the encoding
decides what it can learn. Two facts matter:

- the **colours** say what the game told us;
- the **guess word** says what we asked. A pattern of `(1,0,0,0,0)` against "crane" and
  against "stout" describes different facts but would encode identically without it.

`PADDING = -1` marks "no evidence here yet". It sits outside every real range (colours
0..2, letter indices 0..25, one-hot 0/1), so it cannot be confused with grey or "letter
absent". Using 0 instead would be ambiguous.

## The three encoders

### `encode(game_state, probes)` -- colour-only

Concatenate the five colour codes of each round and pad to `probes * 5` with `-1`.
It deliberately ignores the guess word, so two different guesses with the same colours
collide. It is the legacy encoder and a useful **ablation**, not a solver input.

### `encode_rounds(guesses, max_rounds=5, letter_mode="compact")` -- per-round blocks

One block per round, padded to `max_rounds` blocks:

| `letter_mode` | Block | Contents |
|---|---|---|
| `compact` | 10 | 5 colours + 5 letter indices (0..25) |
| `onehot` | 135 | 5 colours + 5 x 26 one-hot letters |

The constant width is what lets one model be asked at turn 2 and at turn 6 alike. The
encoder raises if given more rounds than `max_rounds`; it does not silently grow.

`compact` is small and good for trees. `onehot` is wide but lets a linear model, kNN, or
SVM use letter identity directly instead of treating a letter index as an ordinal number.

### `encode_letter_state(guesses)` -- 26 x 8 aggregate

No padding. All evidence is folded into per-letter facts:

| State | Meaning |
|---|---|
| `NEVER` (0) | The letter has not appeared in any guess. |
| `ELIMINATED` (1) | The letter appeared, but always grey. |
| `PRESENT` (2) | The letter has a yellow. |
| `GREEN_OFFSET + p` (3..7) | The letter has a green at position `p`. |

Precedence is green > present > eliminated > never: a confirmed fact must not be
overwritten by weaker evidence from a later round. The repeated-letter case proves it
matters: a naive "grey means eliminated" rule would delete a letter that is genuinely in
the secret.

Why "always grey" is a sound test for "not in the secret": `feedback()` awards yellow
greedily until the secret's supply of that letter runs out, so a letter that appears in a
guess and is in the secret must earn at least one yellow or green.

## Widths

| Encoder | Width |
|---|---|
| `colour` | `5 * max_rounds` |
| `rounds`, `compact` | `10 * max_rounds` |
| `rounds`, `onehot` | `135 * max_rounds` |
| `letter_state` | `26 * 8 = 208` |

With the protocol's `MAX_ROUNDS = 6`: 30, 60, 810, and 208.

`Dataset.width` derives the expected width from the stored recipe. A solver asserts its
rebuilt vectors against `dataset.width`; hardcoding 50, 60, 250, or 675 is how a
train/solve mismatch sneaks in.

`_check_round()` rejects a wrong-length guess or pattern, a non-lowercase letter, or a
colour outside 0/1/2, so a malformed history fails at the encoder instead of producing a
plausible-looking vector.

Pinned by `tests/test_features.py` and `tests/test_features_rounds.py`.
