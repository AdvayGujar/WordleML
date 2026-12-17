"""Tests for the logic behind the interactive Manim Wordle scene."""

import math
from collections import Counter
from itertools import product

import numpy as np
import pytest

import scripts.wordle_manim_logic as logic
from ml.implementations.informationtheory import entropy_scores
from scripts.wordle_manim_logic import (
    ALL_GREEN,
    GuessScore,
    WordleGame,
    actual_bits,
    expected_bits_for_guess,
    format_bits,
    top_guesses,
    viable_words,
)
from wordle.feedback import feedback

WORDS = ("crane", "slate", "stale", "tares", "crate", "trace")


def _pattern_counts(guess, secrets):
    return Counter(feedback(guess, secret) for secret in secrets)


def test_expected_bits_matches_entropy_scores_on_small_vocabulary():
    reference = entropy_scores(WORDS)

    for index, word in enumerate(WORDS):
        direct = expected_bits_for_guess(word, WORDS)
        assert direct == pytest.approx(float(reference[index]), abs=1e-12)
        with_scores = expected_bits_for_guess(word, WORDS, scores=reference)
        assert with_scores == pytest.approx(float(reference[index]), abs=1e-12)


def test_expected_bits_for_non_viable_guess_uses_all_viable_secrets():
    guess = "audio"
    counts = _pattern_counts(guess, WORDS)
    expected = -sum(
        (count / len(WORDS)) * math.log2(count / len(WORDS))
        for count in counts.values()
    )
    assert expected_bits_for_guess(guess, WORDS) == pytest.approx(expected, abs=1e-12)


def test_expected_bits_single_viable_word_is_zero():
    assert expected_bits_for_guess("crane", ("crane",)) == 0.0


def test_top_guesses_ranks_by_bits_with_alphabetical_tie_break():
    ranked = top_guesses(("tares", "crane"))
    assert ranked == [GuessScore("crane", 0.0), GuessScore("tares", 0.0)]


def test_top_guesses_uses_supplied_scores_and_limit():
    scores = np.array([1.0, 3.0, 3.0])
    ranked = top_guesses(("tares", "crane", "slate"), limit=2, scores=scores)
    assert [item.word for item in ranked] == ["crane", "slate"]
    assert all(item.bits == 3.0 for item in ranked)


def test_top_guesses_handles_single_word_and_rejects_empty_or_bad_limit():
    assert top_guesses(("crane",)) == [GuessScore("crane", 0.0)]
    with pytest.raises(ValueError):
        top_guesses(())
    with pytest.raises(ValueError):
        top_guesses(WORDS, limit=0)


def test_parallel_entropy_scores_matches_reference_across_blocks(monkeypatch):
    monkeypatch.setattr(logic, "OPENING_BLOCK_SIZE", 2)
    reference = entropy_scores(WORDS)
    parallel = logic._parallel_entropy_scores(WORDS)
    assert np.allclose(parallel, reference, atol=1e-12)


def test_actual_bits_matches_observed_pattern_probability():
    guess = "crane"
    pattern = feedback(guess, "slate")
    others = [word for word in WORDS if word != guess]
    matches = sum(1 for word in others if feedback(guess, word) == pattern)
    expected = math.log2(len(others) / matches)
    assert actual_bits(guess, pattern, WORDS) == pytest.approx(expected, abs=1e-12)


def test_actual_bits_for_non_viable_guess_counts_all_viable_words():
    guess = "audio"
    pattern = feedback(guess, "slate")
    matches = sum(1 for word in WORDS if feedback(guess, word) == pattern)
    expected = math.log2(len(WORDS) / matches)
    assert actual_bits(guess, pattern, WORDS) == pytest.approx(expected, abs=1e-12)


def test_actual_bits_all_green_is_remaining_uncertainty():
    assert actual_bits("crane", ALL_GREEN, WORDS) == pytest.approx(
        math.log2(len(WORDS)), abs=1e-12
    )


def test_actual_bits_rejects_impossible_pattern_and_bad_pattern():
    possible = {
        feedback("crane", word) for word in WORDS if word != "crane"
    }
    impossible = next(
        pattern
        for pattern in product(range(3), repeat=5)
        if pattern not in possible and pattern != ALL_GREEN
    )
    with pytest.raises(ValueError):
        actual_bits("crane", impossible, WORDS)
    with pytest.raises(ValueError):
        actual_bits("crane", (0, 1), WORDS)
    with pytest.raises(ValueError):
        actual_bits("crane", (0, 1, 2, 0, 3), WORDS)


def test_format_bits_rounds_and_avoids_negative_zero():
    assert format_bits(6.158761) == "6.16 bits"
    assert format_bits(7.4) == "7.40 bits"
    assert format_bits(0.0) == "0.00 bits"
    assert format_bits(-0.0) == "0.00 bits"
    assert format_bits(-0.001) == "0.00 bits"


def test_viable_words_filters_history_and_short_circuits_empty_history():
    assert viable_words([], WORDS) == WORDS
    history = [("tares", feedback("tares", "crane"))]
    viable = viable_words(history, WORDS)
    assert "crane" in viable
    assert all(feedback("tares", word) == history[0][1] for word in viable)


def test_game_submit_records_expected_and_actual_bits_and_updates_viable():
    game = WordleGame("crane", vocabulary=WORDS)
    expected_before = expected_bits_for_guess("tares", WORDS)

    row = game.submit("tares")

    assert row.guess == "tares"
    assert row.pattern == feedback("tares", "crane")
    assert row.expected_bits == pytest.approx(expected_before, abs=1e-12)
    assert row.actual_bits == pytest.approx(
        actual_bits("tares", row.pattern, WORDS), abs=1e-12
    )
    assert game.viable == viable_words(game.history, WORDS)
    assert game.status == "playing"
    assert game.current_input == ""

    viable_before_second = game.viable
    second = game.submit("crane")
    assert second.pattern == ALL_GREEN
    assert second.expected_bits == pytest.approx(
        expected_bits_for_guess("crane", viable_before_second), abs=1e-12
    )
    assert second.actual_bits == pytest.approx(
        math.log2(len(viable_before_second)), abs=1e-12
    )
    assert game.status == "won"


def test_game_typing_limits_and_illegal_guess_rejection():
    game = WordleGame("crane", vocabulary=WORDS)
    for letter in "TARES":
        assert game.append_letter(letter) is True
    assert game.current_input == "tares"
    assert game.append_letter("x") is False
    assert game.remove_letter() is True
    assert game.current_input == "tare"
    with pytest.raises(ValueError):
        game.append_letter("12")

    game.current_input = "zzzzz"
    with pytest.raises(ValueError):
        game.submit_current_input()
    assert game.rows == []
    assert game.history == []
    assert game.viable == WORDS


def test_game_reset_starts_fresh_with_new_secret():
    game = WordleGame("crane", vocabulary=WORDS)
    game.submit("tares")
    game.reset("slate")
    assert game.secret == "slate"
    assert game.history == []
    assert game.rows == []
    assert game.viable == WORDS
    assert game.status == "playing"
    assert game.turn == 1
