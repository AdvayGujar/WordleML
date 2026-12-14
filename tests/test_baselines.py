"""Tests for the reference pickers."""

import pytest

from ml.baselines import (
    baseline_pickers,
    fixed_opener_random,
    fixed_word,
    random_consistent,
    random_legal,
)
from wordle.feedback import feedback
from wordle.feedback_table import candidates_matching_fast
from wordle.vocabulary import load_answers, load_words

SECRET = load_answers()[0]


def play_sequence(picker, turns=5):
    """Run a picker against a real secret and return the history it built."""
    history = []

    for _ in range(turns):
        guess = picker(history)
        pattern = feedback(guess, SECRET)
        history.append((guess, pattern))

    return history


def test_random_legal_returns_a_legal_guess():
    assert random_legal(seed=0)([]) in set(load_words())


def test_random_legal_never_repeats_a_guess():
    history = play_sequence(random_legal(seed=7))
    guesses = [guess for guess, _ in history]
    assert len(set(guesses)) == len(guesses)


def test_random_legal_is_deterministic():
    assert random_legal(seed=3)([]) == random_legal(seed=3)([])


def test_random_consistent_returns_an_answer():
    assert random_consistent(seed=0)([]) in set(load_answers())


def test_random_consistent_obeys_the_feedback():
    history = play_sequence(random_consistent(seed=11), turns=4)

    # The last chosen guess must be consistent with every earlier round.
    final_guess, _ = history[-1]
    assert final_guess in candidates_matching_fast(history[:-1])


def test_random_consistent_never_repeats_a_guess():
    history = play_sequence(random_consistent(seed=5))
    guesses = [guess for guess, _ in history]
    assert len(set(guesses)) == len(guesses)


def test_random_consistent_raises_on_impossible_evidence():
    # 'crane' all-green leaves exactly 'crane', which is already played.
    history = [("crane", (2, 2, 2, 2, 2))]
    with pytest.raises(RuntimeError, match="no unplayed candidate"):
        random_consistent(seed=0)(history)


def test_fixed_word_always_returns_the_word():
    picker = fixed_word("crane")
    assert picker([]) == "crane"
    assert picker([("apple", (0, 0, 0, 0, 0))]) == "crane"


def test_fixed_word_rejects_an_illegal_word():
    with pytest.raises(ValueError):
        fixed_word("zzzzz")


def test_fixed_opener_random_opens_with_the_opener():
    picker = fixed_opener_random("slate", seed=0)
    assert picker([]) == "slate"
    assert picker([("slate", feedback("slate", SECRET))]) in set(load_answers())


def test_fixed_opener_rejects_an_illegal_word():
    with pytest.raises(ValueError):
        fixed_opener_random("zzzzz")


def test_baseline_pickers_have_unique_names_and_are_callable():
    baselines = baseline_pickers(seed=0)
    names = [name for name, _ in baselines]
    assert len(names) == len(set(names))
    assert all(callable(picker) for _, picker in baselines)
    assert any("random consistent" == name for name in names)
