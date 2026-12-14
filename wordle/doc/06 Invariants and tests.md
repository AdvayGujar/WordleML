---
tags: [engine, tests]
---
# Invariants and tests

The engine is the foundation. A bug here does not look like a bug; it looks like a model
that is bad at Wordle. These invariants are pinned by the suite.

| Invariant | Test |
|---|---|
| `feedback()` is correct for repeated letters, greens, yellows, greys | `tests/test_feedback.py` |
| `candidates_matching()` returns exactly the consistent words | `tests/test_feedback.py` |
| `pattern_code` / `decode_pattern` round-trip over all 243 codes | `tests/test_feedback_table.py` |
| The table agrees with `feedback()` for every answer pair it covers | `tests/test_feedback_table.py` |
| `candidates_matching_fast()` agrees with the slow path, including non-answer guesses | `tests/test_feedback_table.py` |
| The word lists are the documented sizes and contain no duplicates | `tests/test_vocabulary.py` |
| `check_guess` rejects an illegal or wrong-length guess | `tests/test_game.py` |
| A win stops the game; a loss records `max_guesses` rounds and `guesses_used == 0` | `tests/test_game.py` |
| The picker receives the growing history | `tests/test_game.py`, `tests/test_evaluation.py` |
| Encoders pad with `-1`, reject malformed rounds, and raise past `max_rounds` | `tests/test_features.py`, `tests/test_features_rounds.py` |
| `encode_letter_state` gives green precedence over yellow over grey | `tests/test_features_rounds.py` |
| `Dataset.width` matches the stored recipe | `tests/test_dataset.py` |
| `generate_variable` train/test secrets are disjoint | `tests/test_dataset_variable.py` |
| `generate_class_complete` covers every class and rejects a duplicated test row | `tests/test_dataset_class_complete.py` |
| `assert_no_leakage` rejects overlap, duplicates, and wrong sizes | `tests/test_splits.py` |

## When you change the engine

1. Change the rule in one place: `feedback()` is the source of truth; the table follows.
2. Update the test that pins the old behaviour.
3. Update the note in this vault that explains the rule.
4. Run the full suite: `.venv/bin/python -m pytest -q`.

A silent rule change invalidates every earlier number. If a result was already reported,
say which numbers are now stale and rerun them; do not quietly leave the README table.

The engine has no upstream repository. The tests and this vault are the record of what the
rules are.
