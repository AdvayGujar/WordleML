"""Tests for game.py -- the solve-time driver.

Includes regression tests for the bugs the original engine found in review:
  1. a misspelled __init__ that left _guesses uninitialised
  2. is_solved() raising IndexError on an empty history
"""

import pytest

from wordle.feedback import feedback
from wordle.game import GameState, play_game, play_game_detailed


# ---------------------------------------------------------------------------
# GameState
# ---------------------------------------------------------------------------

def test_game_state_starts_empty():
    assert GameState().guesses == []


def test_add_guess_records_the_pair():
    state = GameState()
    state.add_guess("crane", (2, 0, 1, 0, 0))
    assert state.guesses == [("crane", (2, 0, 1, 0, 0))]


def test_add_guess_appends_in_order():
    state = GameState()
    state.add_guess("crane", (2, 0, 1, 0, 0))
    state.add_guess("slate", (0, 2, 0, 1, 0))
    assert [guess for guess, _ in state.guesses] == ["crane", "slate"]


def test_is_solved_on_empty_history_does_not_crash():
    assert GameState().is_solved("apple") is False


def test_is_solved_true_for_the_matching_last_guess():
    state = GameState()
    state.add_guess("crane", (0, 0, 0, 0, 0))
    state.add_guess("apple", (2, 2, 2, 2, 2))
    assert state.is_solved("apple") is True


def test_is_solved_false_for_a_non_matching_last_guess():
    state = GameState()
    state.add_guess("crane", (0, 0, 0, 0, 0))
    assert state.is_solved("apple") is False


def test_is_solved_only_looks_at_the_most_recent_guess():
    state = GameState()
    state.add_guess("apple", (2, 2, 2, 2, 2))
    state.add_guess("crane", (0, 0, 0, 0, 0))
    assert state.is_solved("apple") is False


# ---------------------------------------------------------------------------
# play_game
# ---------------------------------------------------------------------------

def test_play_game_returns_guesses_used_on_a_win():
    assert play_game("apple", lambda guesses: "apple") == 1


def test_play_game_returns_count_across_several_guesses():
    def picker(guesses):
        return "crane" if len(guesses) == 0 else "apple"

    assert play_game("apple", picker) == 2


def test_play_game_returns_zero_on_a_loss():
    assert play_game("apple", lambda guesses: "crane") == 0


def test_play_game_never_exceeds_max_guesses():
    calls = []

    def picker(guesses):
        calls.append(len(guesses))
        return "crane"

    assert play_game("apple", picker, max_guesses=3) == 0
    assert len(calls) == 3


def test_play_game_respects_a_custom_max_guesses():
    def picker(guesses):
        return "apple" if len(guesses) == 4 else "crane"

    assert play_game("apple", picker, max_guesses=5) == 5
    assert play_game("apple", picker, max_guesses=4) == 0


def test_play_game_records_real_feedback_not_the_picker_word():
    seen = {}

    def picker(guesses):
        seen["guesses"] = list(guesses)
        return "crane" if len(guesses) == 0 else "apple"

    play_game("apple", picker)
    guess, pattern = seen["guesses"][0]
    assert guess == "crane"
    assert pattern == feedback("crane", "apple")


def test_play_game_records_all_green_when_the_guess_is_correct():
    calls = []

    def picker(guesses):
        calls.append(list(guesses))
        return "crane" if len(guesses) == 0 else "apple"

    play_game("crane", picker)
    assert len(calls) == 1
    assert feedback("crane", "crane") == (2, 2, 2, 2, 2)


def test_play_game_passes_growing_evidence_to_the_picker():
    lengths = []

    def picker(guesses):
        lengths.append(len(guesses))
        return "crane"

    play_game("apple", picker, max_guesses=4)
    assert lengths == [0, 1, 2, 3]


def test_play_game_probes_then_model_flow():
    probes = ["crane", "slate"]
    phases = []

    def picker(guesses):
        if len(guesses) < len(probes):
            phases.append("probe")
            return probes[len(guesses)]
        phases.append("model")
        return "apple"

    used = play_game("apple", picker)
    assert phases == ["probe", "probe", "model"]
    assert used == 3


# ---------------------------------------------------------------------------
# Legality and the detailed result
# ---------------------------------------------------------------------------

def test_play_game_rejects_a_guess_that_is_not_a_word():
    with pytest.raises(ValueError):
        play_game("apple", lambda guesses: "zzzzz")
    with pytest.raises(ValueError):
        play_game("apple", lambda guesses: "four")


def test_play_game_detailed_reports_a_win():
    result = play_game_detailed("apple", lambda guesses: "apple")
    assert result.won is True
    assert result.guesses_used == 1
    assert result.history == [("apple", (2, 2, 2, 2, 2))]
    assert result.secret == "apple"


def test_play_game_detailed_reports_a_loss():
    result = play_game_detailed("apple", lambda guesses: "crane")
    assert result.won is False
    assert result.guesses_used == 0
    assert len(result.history) == 6
    assert result.secret == "apple"


def test_play_game_detailed_rejects_a_bad_secret():
    with pytest.raises(ValueError):
        play_game_detailed("appl", lambda guesses: "crane")


def test_play_game_detailed_rejects_a_non_positive_max_guesses():
    with pytest.raises(ValueError):
        play_game_detailed("apple", lambda guesses: "crane", max_guesses=0)
