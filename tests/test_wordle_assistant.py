"""Tests for the Wordle feedback-pattern assistant."""

import pytest

from scripts.wordle_assistant import parse_pattern, play_assistant


def _scripted_input(values):
    iterator = iter(values)

    def input_fn(prompt):
        return next(iterator)

    return input_fn


def test_parse_pattern_accepts_digits_letters_and_squares():
    assert parse_pattern("01221") == (0, 1, 2, 2, 1)
    assert parse_pattern("b y g g y") == (0, 1, 2, 2, 1)
    assert parse_pattern("⬜🟨🟩🟩🟨") == (0, 1, 2, 2, 1)


def test_parse_pattern_rejects_bad_length_or_symbols():
    with pytest.raises(ValueError, match="5 entries"):
        parse_pattern("0122")
    with pytest.raises(ValueError, match="must use"):
        parse_pattern("0122x")


def test_assistant_updates_history_and_solves():
    seen = []

    def picker(history):
        seen.append(list(history))
        return "tares" if not history else "crane"

    lines = []
    result = play_assistant(
        input_fn=_scripted_input(["01221", "22222"]),
        output_fn=lines.append,
        picker=picker,
    )
    assert result is True
    assert seen == [[], [("tares", (0, 1, 2, 2, 1))]]
    assert any("best guess: tares" in line for line in lines)
    assert any("best guess: crane" in line for line in lines)
    assert any("Solved!" in line for line in lines)


def test_assistant_reprompts_after_invalid_pattern():
    lines = []
    result = play_assistant(
        input_fn=_scripted_input(["bad", "22222"]),
        output_fn=lines.append,
        picker=lambda history: "crane",
    )
    assert result is True
    assert any("5 entries" in line for line in lines)


def test_assistant_quit_before_pattern():
    lines = []
    result = play_assistant(
        input_fn=_scripted_input(["quit"]),
        output_fn=lines.append,
        picker=lambda history: "crane",
    )
    assert result is None
    assert any("Assistant stopped." in line for line in lines)


def test_assistant_handles_inconsistent_history():
    def broken_picker(history):
        raise RuntimeError("no viable words")

    lines = []
    result = play_assistant(
        input_fn=_scripted_input(["00000"]),
        output_fn=lines.append,
        picker=broken_picker,
    )
    assert result is None
    assert any("Solver error: no viable words" in line for line in lines)


def test_assistant_stops_after_non_green_last_guess(monkeypatch):
    monkeypatch.setattr("scripts.wordle_assistant.config.MAX_GUESSES", 1)
    lines = []
    result = play_assistant(
        input_fn=_scripted_input(["01221"]),
        output_fn=lines.append,
        picker=lambda history: "tares",
    )
    assert result is False
    assert any("Reached the 1-guess limit" in line for line in lines)
