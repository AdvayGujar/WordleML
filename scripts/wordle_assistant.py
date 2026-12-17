"""Wordle assistant: feed feedback patterns, get the entropy solver's next guess.

Version 2: no secret is selected or passed to this program. The solver suggests the
best next guess from the entropy implementation; you play it in your own game and
enter the five-colour pattern you received.

Run from the repository root:

    python -m scripts.wordle_assistant

Accepted pattern formats (left to right for the five positions):

- digits: `0` grey, `1` yellow, `2` green, e.g. `01221`
- letters: `b` grey, `y` yellow, `g` green, e.g. `byg...`
- emoji: `⬜` grey, `🟨` yellow, `🟩` green
"""

from ml import config
from ml.implementations.informationtheory import entropy_picker

_LETTER_CODES = {"b": 0, "w": 0, "y": 1, "g": 2}
_EMOJI_CODES = {"\u2b1c": 0, "\u2b1b": 0, "\U0001f7e8": 1, "\U0001f7e9": 2}
_QUIT_COMMANDS = ("q", "quit")
_ALL_GREEN = (2, 2, 2, 2, 2)


def parse_pattern(text):
    """Parse a five-position feedback pattern into a 0/1/2 tuple."""
    compact = "".join(text.split())
    if len(compact) != 5:
        raise ValueError(
            "pattern must have 5 entries (0/1/2, b/y/g, or squares), got %r" % text
        )

    if all(character in "012" for character in compact):
        return tuple(int(character) for character in compact)

    lowered = compact.lower()
    if all(character in _LETTER_CODES for character in lowered):
        return tuple(_LETTER_CODES[character] for character in lowered)

    if all(character in _EMOJI_CODES for character in compact):
        return tuple(_EMOJI_CODES[character] for character in compact)

    raise ValueError(
        "pattern must use 0/1/2, b/y/g, or ⬜/🟨/🟩; got %r" % text
    )


def _read_pattern(guess, input_fn, output_fn):
    prompt = (
        "Pattern for %s [0/1/2, b/y/g, or ⬜🟨🟩; quit]: " % guess
    )
    while True:
        try:
            raw = input_fn(prompt)
        except (EOFError, KeyboardInterrupt):
            return None

        if raw.strip().lower() in _QUIT_COMMANDS:
            return None

        try:
            return parse_pattern(raw)
        except ValueError as error:
            output_fn(str(error))


def play_assistant(input_fn=input, output_fn=print, picker=entropy_picker):
    """Suggest guesses and update from fed-back patterns; no secret is used."""
    history = []
    output_fn("Wordle assistant: feed the pattern after each suggested guess.")
    output_fn("Legend: 0/⬜ grey, 1/🟨 yellow, 2/🟩 green. Type quit to stop.")

    for turn in range(1, config.MAX_GUESSES + 1):
        output_fn("Computing entropy guess...")
        try:
            guess = picker(history)
        except RuntimeError as error:
            output_fn("Solver error: %s" % error)
            return None

        output_fn("Turn %d/%d -- best guess: %s" % (turn, config.MAX_GUESSES, guess))
        pattern = _read_pattern(guess, input_fn, output_fn)
        if pattern is None:
            output_fn("Assistant stopped.")
            return None

        if pattern == _ALL_GREEN:
            output_fn("Solved! %s is the secret." % guess.upper())
            return True

        history.append((guess, pattern))

    output_fn("Reached the %d-guess limit; no further guess to suggest." % config.MAX_GUESSES)
    return False


def main():
    play_assistant()


if __name__ == "__main__":
    main()
