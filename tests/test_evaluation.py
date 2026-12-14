"""Tests for the single evaluation harness."""

import pytest

from ml.evaluation import (
    evaluate_picker,
    evaluate_validation,
    first_guess_table,
    format_results_table,
)
from ml.splits import held_out_secrets
from wordle.vocabulary import load_answers

FIRST, SECOND = load_answers()[0], load_answers()[1]
WRONG = "crane"


def test_a_win_on_the_first_guess_is_scored():
    result = evaluate_picker(lambda history: FIRST, [FIRST], name="oracle")

    assert result.games_played == 1
    assert result.wins == 1
    assert result.losses == 0
    assert result.win_rate == 1.0
    assert result.mean_guesses_on_wins == 1.0
    assert result.mean_guesses_all == 1.0
    assert result.guess_distribution[1] == 1


def test_a_loss_is_scored_and_does_not_count_as_zero_guesses():
    result = evaluate_picker(lambda history: WRONG, [FIRST], name="wrong")

    assert result.win_rate == 0.0
    assert result.losses == 1
    assert result.mean_guesses_on_wins == 0.0
    assert result.mean_guesses_all == 6.0
    assert result.games[0].guesses_used == 0
    assert len(result.games[0].history) == 6


def test_losses_are_penalised_in_the_overall_mean():
    def picker(history):
        return WRONG

    result = evaluate_picker(picker, [FIRST, WRONG], name="mixed")

    # One loss (counted as 6) and one win in 1 => (6 + 1) / 2.
    assert result.win_rate == 0.5
    assert result.mean_guesses_on_wins == 1.0
    assert result.mean_guesses_all == 3.5


def test_a_second_turn_win_lands_in_the_right_bucket():
    def picker(history):
        return WRONG if not history else FIRST

    result = evaluate_picker(picker, [FIRST], name="two")

    assert result.mean_guesses_on_wins == 2.0
    assert result.guess_distribution[2] == 1
    assert result.guess_distribution[1] == 0


def test_the_picker_receives_the_growing_history():
    seen = []

    def picker(history):
        seen.append(list(history))
        return WRONG

    evaluate_picker(picker, [FIRST], name="recorder")

    assert [len(history) for history in seen] == [0, 1, 2, 3, 4, 5]


def test_a_custom_max_guesses_is_honoured():
    result = evaluate_picker(lambda history: WRONG, [FIRST], name="short", max_guesses=2)

    assert result.max_guesses == 2
    assert result.mean_guesses_all == 2.0
    assert len(result.games[0].history) == 2


def test_first_guess_counts_are_collected():
    def picker(history):
        return WRONG if not history else FIRST

    result = evaluate_picker(picker, [FIRST, SECOND], name="openers")

    assert result.first_guesses == {WRONG: 2}


def test_the_default_name_comes_from_the_function():
    def my_picker(history):
        return WRONG

    result = evaluate_picker(my_picker, [FIRST])
    assert result.name == "my_picker"


def test_an_illegal_guess_fails_loudly():
    with pytest.raises(ValueError, match="legal word list"):
        evaluate_picker(lambda history: "zzzzz", [FIRST], name="illegal")


def test_empty_secrets_are_rejected():
    with pytest.raises(ValueError, match="at least one"):
        evaluate_picker(lambda history: WRONG, [], name="empty")


def test_duplicate_secrets_are_rejected():
    with pytest.raises(ValueError, match="duplicates"):
        evaluate_picker(lambda history: WRONG, [FIRST, FIRST], name="dupe")


def test_a_non_answer_secret_is_rejected():
    with pytest.raises(ValueError, match="not an answer word"):
        evaluate_picker(lambda history: WRONG, ["zzzzz"], name="unknown")


def test_the_held_out_set_is_the_default_when_none_is_passed(monkeypatch):
    """The safe default must be the reserved set, not the training set."""
    import ml.evaluation as evaluation

    calls = {}

    def fake_play(secret, picker, max_guesses):
        calls.setdefault("secrets", []).append(secret)
        raise AssertionError("stop after the first game")

    monkeypatch.setattr(evaluation, "play_game_detailed", fake_play)

    with pytest.raises(AssertionError):
        evaluate_picker(lambda history: WRONG)

    assert calls["secrets"] == [held_out_secrets()[0]]


def test_validation_evaluation_uses_the_validation_slice():
    result = evaluate_validation(lambda history: WRONG, name="validation check")
    assert result.games_played == 200


def test_summary_is_a_readable_line():
    result = evaluate_picker(lambda history: FIRST, [FIRST], name="oracle")
    assert "100.0% win rate" in result.summary()


def test_results_table_contains_the_picker_and_its_numbers():
    result = evaluate_picker(lambda history: FIRST, [FIRST], name="oracle")
    table = format_results_table([result])

    assert "| Picker | Win rate |" in table
    assert "oracle" in table
    assert "100.0%" in table


def test_first_guess_table_ranks_by_count():
    table = first_guess_table({"crane": 2, "slate": 5})
    assert "slate" in table.splitlines()[2]
    assert "crane" in table.splitlines()[3]
