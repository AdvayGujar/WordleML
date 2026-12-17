"""Play a Wordle game in the terminal with information-theory suggestions.

Version 1: the game picks a secret and prints the entropy solver's best next guess
each turn. Press Enter to play that suggestion, type another legal word, or `quit`.

Run from the repository root:

    python -m scripts.play_wordle
    python -m scripts.play_wordle --seed 42
    python -m scripts.play_wordle --auto

`--auto` lets the solver play the entire game without prompting.
"""

import argparse
from random import Random

from ml import config
from ml.implementations.informationtheory import entropy_picker
from wordle.feedback import feedback
from wordle.game import check_guess
from wordle.vocabulary import load_answers

_MARKERS = {0: "\u2b1c", 1: "\U0001f7e8", 2: "\U0001f7e9"}
_QUIT_COMMANDS = ("q", "quit")


def format_feedback(pattern):
    """Turn a feedback tuple into the familiar grey/yellow/green squares."""
    return "".join(_MARKERS[code] for code in pattern)


def format_guess(guess, pattern):
    """Format one played guess and its feedback for the terminal."""
    return "%s\n%s" % (" ".join(guess.upper()), format_feedback(pattern))


def _prompt_guided(turn, suggestion, input_fn, output_fn):
    """Read Enter-to-accept, a typed legal guess, or quit."""
    prompt = "Guess %d/%d [Enter=%s, or type a word; quit]: " % (
        turn,
        config.MAX_GUESSES,
        suggestion,
    )
    while True:
        try:
            raw = input_fn(prompt)
        except (EOFError, KeyboardInterrupt):
            return None

        command = raw.strip().lower()
        if command in _QUIT_COMMANDS:
            return None
        if not command:
            return suggestion
        try:
            return check_guess(command)
        except ValueError as error:
            output_fn(str(error))


def _next_guess(history, turn, input_fn, output_fn, picker, auto):
    if auto:
        output_fn("Entropy solver is thinking...")
        return picker(history)

    output_fn("Computing entropy suggestion...")
    suggestion = picker(history)
    output_fn("Entropy suggestion: %s" % suggestion)
    return _prompt_guided(turn, suggestion, input_fn, output_fn)


def play_game(secret, input_fn=input, output_fn=print, picker=entropy_picker, auto=False):
    """Play one terminal game; return True on a win, False on loss, None on quit."""
    history = []
    output_fn("Wordle: guess a 5-letter word. You have %d guesses." % config.MAX_GUESSES)

    for turn in range(1, config.MAX_GUESSES + 1):
        guess = _next_guess(history, turn, input_fn, output_fn, picker, auto)
        if guess is None:
            output_fn("Game ended.")
            return None

        pattern = feedback(guess, secret)
        history.append((guess, pattern))
        output_fn(format_guess(guess, pattern))
        if guess == secret:
            output_fn("You won in %d guess%s!" % (turn, "" if turn == 1 else "es"))
            return True

    output_fn("Out of guesses. The secret was %s." % secret.upper())
    return False


def main(argv=None):
    parser = argparse.ArgumentParser(description="Play Wordle in the terminal")
    parser.add_argument("--seed", type=int, default=None, help="random seed for the secret")
    parser.add_argument(
        "--auto",
        action="store_true",
        help="let the entropy solver play the whole game",
    )
    arguments = parser.parse_args(argv)
    rng = Random(arguments.seed)

    while True:
        secret = rng.choice(load_answers())
        outcome = play_game(secret, auto=arguments.auto)
        if outcome is None or arguments.auto:
            return
        again = input("Play again? [y/N]: ").strip().lower()
        if again not in ("y", "yes"):
            return


if __name__ == "__main__":
    main()
