"""Tests for the precomputed feedback table.

The table is a NumPy rewrite of `feedback()`, so the important thing to pin is that it
agrees with the pure-Python rules -- including the repeated-letter cases -- and that the
fast candidate filter returns exactly what `candidates_matching()` returns.
"""

import pytest

from wordle.feedback import candidates_matching, feedback
from wordle.feedback_table import (
    PATTERN_COUNT,
    candidates_matching_fast,
    decode_pattern,
    feedback_code,
    feedback_table,
    pattern_code,
)
from wordle.vocabulary import answers_vocab, load_answers, load_words


def _code(pattern):
    return pattern_code(pattern)


# ---------------------------------------------------------------------------
# Pattern codes
# ---------------------------------------------------------------------------

def test_pattern_code_round_trips_every_pattern():
    for code in range(PATTERN_COUNT):
        assert pattern_code(decode_pattern(code)) == code


def test_pattern_code_is_base_three_with_position_zero_most_significant():
    assert pattern_code((0, 0, 0, 0, 0)) == 0
    assert pattern_code((2, 2, 2, 2, 2)) == PATTERN_COUNT - 1
    assert pattern_code((1, 0, 0, 0, 0)) == 81
    assert pattern_code((0, 0, 0, 0, 1)) == 1


@pytest.mark.parametrize("bad", [(0, 1), (0, 1, 2, 3, 0), (0, 1, 2, 0, 3), []])
def test_pattern_code_rejects_invalid_patterns(bad):
    with pytest.raises(ValueError):
        pattern_code(bad)


@pytest.mark.parametrize("bad", [-1, PATTERN_COUNT, PATTERN_COUNT + 5])
def test_decode_pattern_rejects_out_of_range_codes(bad):
    with pytest.raises(ValueError):
        decode_pattern(bad)


# ---------------------------------------------------------------------------
# The table agrees with feedback()
# ---------------------------------------------------------------------------

def test_table_shape_and_dtype():
    table = feedback_table()
    answers = load_answers()
    assert table.shape == (len(answers), len(answers))
    assert table.dtype.name == "uint8"


def test_table_matches_feedback_for_every_guess_of_repeated_letter_secrets():
    # 'sassy', 'array' and 'abbey' exercise repeated letters in both directions.
    answers = load_answers()
    index = answers_vocab().index
    table = feedback_table()

    for secret in ("sassy", "array", "abbey", "crane"):
        column = table[:, index[secret]]
        actual = [_code(feedback(guess, secret)) for guess in answers]
        assert column.tolist() == actual


def test_feedback_code_matches_feedback():
    assert feedback_code("crane", "crate") == _code(feedback("crane", "crate"))
    assert feedback_code("aaaba", "ababa") == _code(feedback("aaaba", "ababa"))
    assert feedback_code("ooooo", "books") == _code(feedback("ooooo", "books"))


def test_feedback_code_falls_back_for_non_answer_words():
    guess = next(word for word in load_words() if word not in answers_vocab().index)
    assert feedback_code(guess, "crane") == _code(feedback(guess, "crane"))


# ---------------------------------------------------------------------------
# The fast candidate filter returns the same set as the core one
# ---------------------------------------------------------------------------

def _evidence(secret, guesses):
    return [(guess, feedback(guess, secret)) for guess in guesses]


@pytest.mark.parametrize(
    "secret, guesses",
    [
        ("crane", ["slate", "pious"]),
        ("sassy", ["raise", "crown", "dusty"]),
        ("abbey", ["adieu", "bobby"]),
        ("eerie", ["slate", "their"]),
    ],
)
def test_fast_filter_matches_core_filter(secret, guesses):
    constraints = _evidence(secret, guesses)
    expected = candidates_matching(constraints, load_answers())
    actual = candidates_matching_fast(constraints)
    assert actual == expected


def test_fast_filter_keeps_order_and_restricts_to_given_vocabulary():
    constraints = [("crane", feedback("crane", "crate"))]
    answers = load_answers()
    vocab = answers[:200]
    assert candidates_matching_fast(constraints, vocab) == candidates_matching(constraints, vocab)


def test_fast_filter_supports_non_answer_guesses():
    guess = next(word for word in load_words() if word not in answers_vocab().index)
    constraints = [(guess, feedback(guess, "crane"))]
    assert candidates_matching_fast(constraints) == candidates_matching(constraints, load_answers())


def test_fast_filter_supports_non_answer_vocabulary_words():
    answers = answers_vocab().index
    vocab = list(load_answers()[:50])
    vocab += [word for word in load_words() if word not in answers][:50]
    constraints = [("crane", feedback("crane", "crate"))]
    assert candidates_matching_fast(constraints, vocab) == candidates_matching(constraints, vocab)


def test_fast_filter_with_no_constraints_returns_whole_vocabulary():
    assert candidates_matching_fast([]) == list(load_answers())


def test_fast_filter_can_eliminate_everything():
    constraints = [("crane", (2, 2, 2, 2, 2)), ("slate", (0, 0, 0, 0, 0))]
    assert candidates_matching_fast(constraints) == candidates_matching(constraints, load_answers())
