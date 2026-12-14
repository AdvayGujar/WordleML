"""Tests for the game rules in feedback.py.

Repeated letters are the classic bug: a green match uses a copy of the letter, so a
duplicate in the guess cannot also be yellow. These lock that behaviour in.
"""

import pytest

from wordle.feedback import candidates_matching, feedback
from wordle.vocabulary import load_answers, load_words


# ---------------------------------------------------------------------------
# feedback(): the documented repeated-letter cases
# ---------------------------------------------------------------------------

def test_feedback_known_cases():
    assert feedback("aaaba", "ababa") == (2, 0, 2, 2, 2)
    assert feedback("error", "shear") == (1, 0, 0, 0, 2)
    assert feedback("crane", "crate") == (2, 2, 2, 0, 2)


def test_feedback_identical_word_is_all_green():
    assert feedback("apple", "apple") == (2, 2, 2, 2, 2)


def test_feedback_no_shared_letters_is_all_grey():
    assert feedback("crane", "spilt") == (0, 0, 0, 0, 0)


def test_feedback_returns_five_colour_codes():
    pattern = feedback("crane", "apple")
    assert len(pattern) == 5
    assert all(code in (0, 1, 2) for code in pattern)


# ---------------------------------------------------------------------------
# Repeated letters -- the caveat worth calling out explicitly
# ---------------------------------------------------------------------------

def test_yellow_is_awarded_only_as_often_as_the_letter_remains():
    assert feedback("array", "crane") == (1, 2, 0, 0, 0)


def test_green_is_not_downgraded_to_yellow():
    assert feedback("aaabb", "aabbb") == (2, 2, 0, 2, 2)


def test_surplus_guess_letters_are_grey_not_yellow():
    assert feedback("ooooo", "books") == (0, 2, 2, 0, 0)


def test_repeated_greens_all_stay_green():
    assert feedback("eeeee", "eerie") == (2, 2, 0, 0, 2)


def test_greens_are_counted_before_yellows():
    assert feedback("aaaaa", "ababa") == (2, 0, 2, 0, 2)


def test_grey_when_guess_letter_count_exceeds_secret_count():
    assert feedback("sassy", "crane") == (0, 1, 0, 0, 0)


# ---------------------------------------------------------------------------
# candidates_matching()
# ---------------------------------------------------------------------------

def test_candidates_matching_narrows_to_the_secret():
    constraints = [("crane", feedback("crane", "apple"))]
    candidates = candidates_matching(constraints, load_answers())
    assert "apple" in candidates
    assert len(candidates) < len(load_answers())


def test_candidates_matching_all_green_is_exactly_the_secret():
    secret = "apple"
    constraints = [(secret, feedback(secret, secret))]
    assert candidates_matching(constraints, load_answers()) == [secret]


def test_candidates_matching_with_no_constraints_returns_everything():
    answers = load_answers()
    assert candidates_matching([], answers) == list(answers)


def test_candidates_matching_accepts_any_iterable():
    assert candidates_matching([], ["apple", "crane"]) == ["apple", "crane"]


def test_candidates_matching_every_result_is_consistent():
    constraints = [
        ("crane", feedback("crane", "apple")),
        ("slate", feedback("slate", "apple")),
    ]
    candidates = candidates_matching(constraints, load_words())
    assert candidates, "expected at least one candidate"
    for word in candidates:
        for guess, pattern in constraints:
            assert feedback(guess, word) == pattern


def test_feedback_rejects_nothing_but_returns_a_tuple():
    """The result type is part of the contract: it compares equal to tuple evidence."""
    assert isinstance(feedback("crane", "apple"), tuple)
