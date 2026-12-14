---
tags: [engine, rules]
---
# Feedback rules

`feedback(guess, secret)` returns five integers:

| Code | Colour | Meaning |
|---|---|---|
| 0 | grey | The letter is not in the secret, or its supply was already used. |
| 1 | yellow | The letter is in the secret but not at this position. |
| 2 | green | The letter is at this position. |

## The two-pass rule

The interesting case is a repeated letter. Greens are counted first, because a green uses
up one copy of that letter in the secret. Yellows then consume whatever supply is left.
Doing yellow first would award colours the secret cannot back.

Example:

```python
feedback("error", "shear") == (1, 0, 0, 0, 2)
```

The final `r` is green and consumes shear's only `r`; the two earlier `r`s in "error"
cannot also be yellow, so they are grey. The `e` at position 0 is yellow: shear has an
`e`, just not at position 0.

This is why a naive "grey means the letter is absent" rule is wrong. The rule that *is*
sound: if a letter appears in a guess and is in the secret, it must earn at least one
yellow or green somewhere in that guess. `encode_letter_state` relies on this.

## Candidate filtering

`candidates_matching(constraints, vocab)` returns every word in `vocab` that would have
produced exactly the recorded patterns for every guess. It is the slow, pure-Python
reference; `candidates_matching_fast()` is the vectorised equivalent in
[[02 Feedback table]].

The candidate set is the heart of the solver: once the rules are trusted, the information
from a game is exactly "which secrets would have produced these colours".

## Invariants

- Pure and deterministic: the same pair always returns the same tuple.
- Five entries, each in `{0, 1, 2}`.
- The secret is always consistent with its own feedback.

Pinned by `tests/test_feedback.py`.
