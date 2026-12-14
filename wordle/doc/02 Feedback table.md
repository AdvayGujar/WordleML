---
tags: [engine, performance]
---
# Feedback table

`feedback()` is pure Python and does a dictionary pass per call. A solver scores thousands
of guesses against thousands of candidates every turn, so the engine precomputes every
answer/answer pair once.

## Shape and encoding

- `feedback_table()` is a `(2315, 2315)` `uint8` array: **row = guess index, column =
  secret index**.
- It is ~5.36 MB (5,359,225 bytes) and built lazily on first use, then cached for the
  process with `functools.cache`.
- A pattern is encoded as one integer in `[0, 243)`: base 3, five digits, position 0 most
  significant. `pattern_code()` and `decode_pattern()` are inverses.
- A whole row of guesses can be compared with one code in a single vectorised equality
  test, which is the point of the encoding.

## Fast candidate filtering

`candidates_matching_fast(constraints, vocab=None)`:

1. Start with an all-true mask over the 2,315 answers.
2. For each `(guess, pattern)` where the guess is an answer, `mask &= table[guess] == code`.
3. If `vocab is None` and every guess is an answer, return the masked answers.
4. Otherwise, check each word in `vocab`. An answer word uses the mask plus the slow
   constraints; a legal-but-not-answer word is checked against *all* constraints with
   `feedback()` by hand, because the table has no column for it.

## Building it

`_codes_for_secret()` does the same green-first, yellow-second pass as `feedback()`, but
vectorised across all 2,315 guesses for one secret:

- `_letter_indices()` turns every answer into a `(2315, 5)` array of 0-25 letter indices.
- `_remaining_after_greens()` computes, per guess position, the secret's count of that
  letter minus the greens it already consumed anywhere in the guess.
- Yellows are awarded left to right, decrementing the remaining supply for later
  positions of the same letter.
- The base-3 dot product turns the five codes into one integer.

The loop over secrets is why the build takes about a second.

## Why it must agree with feedback()

The table is an accelerator, not a second definition of the rules. The tests cross-check
it against `feedback()`; a disagreement is an engine bug, and it would look like a model
that is bad at Wordle. Do not "optimise" the rules into the table.

Pinned by `tests/test_feedback_table.py`.

## Performance consequence

The table covers answer x answer only. A strategy that ranks all 14,855 legal guesses
against 2,315 candidates will fall through to the slow path for the ~12,540 non-answer
guesses every turn. That is the first performance decision a new implementation faces:
restrict the ranking to answers, or extend the table, or vectorise the non-answer path.
