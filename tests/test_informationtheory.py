"""Tests for the greedy information-theory solver."""

import math
from collections import Counter

import numpy as np
import pytest

from ml.implementations.informationtheory import (
    best_guess,
    choose_guess,
    entropy_picker_for,
    entropy_scores,
)
from wordle.feedback import candidates_matching, feedback

SMALL_WORDS = (
    "tares",
    "lares",
    "rales",
    "rates",
    "ranes",
    "eerie",
    "speed",
    "abide",
)


def _reference_entropy(guess, words):
    """Direct Shannon entropy of the pattern distribution for one guess."""
    outcomes = [
        feedback(guess, word)
        for word in words
        if word != guess
    ]
    counts = Counter(outcomes)
    total = len(outcomes)
    return sum(
        -(count / total) * math.log2(count / total)
        for count in counts.values()
    )


def test_entropy_scores_match_the_reference_feedback_and_shannon_formula():
    scores = entropy_scores(SMALL_WORDS)
    expected = [_reference_entropy(word, SMALL_WORDS) for word in SMALL_WORDS]
    np.testing.assert_allclose(scores, expected, rtol=0.0, atol=1e-12)


def test_entropy_is_zero_when_only_one_other_word_remains():
    scores = entropy_scores(("tares", "lares"))
    np.testing.assert_allclose(scores, [0.0, 0.0], atol=1e-12)


def test_best_guess_breaks_ties_alphabetically():
    assert best_guess(("tares", "lares")) == "lares"
    assert best_guess(("lares", "tares")) == "lares"


def test_choose_guess_returns_a_viable_legal_word():
    history = [("tares", feedback("tares", "rales"))]
    guess = choose_guess(history, SMALL_WORDS)

    assert guess in SMALL_WORDS
    assert guess in candidates_matching(history, SMALL_WORDS)


def test_entropy_picker_for_returns_legal_words_for_several_histories():
    picker = entropy_picker_for(SMALL_WORDS)

    histories = [
        [],
        [("tares", feedback("tares", "rales"))],
        [("tares", feedback("tares", "eerie"))],
    ]
    for history in histories:
        guess = picker(history)
        assert guess in SMALL_WORDS
        assert guess in candidates_matching(history, SMALL_WORDS)


def test_single_viable_word_is_returned_without_scoring():
    history = [("tares", (2, 2, 2, 2, 2))]
    assert choose_guess(history, ("tares", "lares")) == "tares"


def test_inconsistent_history_raises_loudly():
    history = [("tares", (2, 2, 2, 2, 2))]
    with pytest.raises(RuntimeError, match="no viable words"):
        choose_guess(history, ("lares", "rales"))


def test_entropy_scores_rejects_fewer_than_two_words():
    with pytest.raises(ValueError, match="at least two words"):
        entropy_scores(("tares",))


def test_entropy_scores_returns_a_copy_of_the_cached_array():
    scores = entropy_scores(("tares", "lares"))
    scores[0] = 99.0
    np.testing.assert_allclose(entropy_scores(("tares", "lares")), [0.0, 0.0])
