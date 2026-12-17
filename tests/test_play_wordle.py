"""Tests for the terminal Wordle game."""

from scripts.play_wordle import format_feedback, format_guess, play_game


def _scripted_input(values):
    iterator = iter(values)

    def input_fn(prompt):
        return next(iterator)

    return input_fn


def _constant_picker(word):
    def picker(history):
        return word

    return picker


def test_format_feedback_maps_codes_to_squares():
    assert format_feedback((0, 1, 2, 0, 1)) == "⬜🟨🟩⬜🟨"


def test_format_guess_prints_letters_above_feedback():
    output = format_guess("crane", (2, 2, 2, 2, 2))
    assert output == "C R A N E\n🟩🟩🟩🟩🟩"


def test_enter_accepts_solver_suggestion_and_wins_on_first_guess():
    seen = []

    def fake_picker(history):
        seen.append(list(history))
        return "crane"

    lines = []
    result = play_game(
        "crane",
        input_fn=_scripted_input([""]),
        output_fn=lines.append,
        picker=fake_picker,
    )
    assert result is True
    assert seen == [[]]
    assert any("Entropy suggestion: crane" in line for line in lines)
    assert any("You won in 1 guess!" in line for line in lines)


def test_player_can_type_a_different_legal_guess():
    lines = []
    result = play_game(
        "crane",
        input_fn=_scripted_input(["crane"]),
        output_fn=lines.append,
        picker=_constant_picker("tares"),
    )
    assert result is True
    assert any("C R A N E" in line for line in lines)


def test_illegal_guess_is_rejected_then_a_legal_guess_win():
    lines = []
    result = play_game(
        "crane",
        input_fn=_scripted_input(["zzzzz", "crane"]),
        output_fn=lines.append,
        picker=_constant_picker("tares"),
    )
    assert result is True
    assert any("not in the legal word list" in line for line in lines)


def test_suggestion_updates_with_the_current_history():
    seen = []

    def fake_picker(history):
        seen.append(list(history))
        return "tares" if not history else "crane"

    lines = []
    result = play_game(
        "crane",
        input_fn=_scripted_input(["tares", ""]),
        output_fn=lines.append,
        picker=fake_picker,
    )
    assert result is True
    assert len(seen) == 2
    assert len(seen[0]) == 0
    assert len(seen[1]) == 1
    assert any("Entropy suggestion: crane" in line for line in lines)


def test_quit_stops_the_game():
    lines = []
    result = play_game(
        "crane",
        input_fn=_scripted_input(["quit"]),
        output_fn=lines.append,
        picker=_constant_picker("tares"),
    )
    assert result is None
    assert any("Game ended." in line for line in lines)


def test_loss_reveals_the_secret():
    lines = []
    result = play_game(
        "crane",
        input_fn=_scripted_input(["tares"] * 6),
        output_fn=lines.append,
        picker=_constant_picker("tares"),
    )
    assert result is False
    assert any("The secret was CRANE." in line for line in lines)


def test_auto_mode_uses_the_picker_each_turn():
    calls = []
    lines = []

    def fake_picker(history):
        calls.append(len(history))
        return "crane"

    result = play_game(
        "crane",
        output_fn=lines.append,
        picker=fake_picker,
        auto=True,
    )
    assert result is True
    assert calls == [0]
