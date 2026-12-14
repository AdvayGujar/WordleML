"""The game loop: evidence, legality checks, and one full game.

WHY THIS IS THE ONLY GAME LOOP: training scripts, evaluation, and a human play mode all
drive a *picker* through the same code. A second copy of the loop would drift from this
one, and the drift would show up as a difference between training and evaluation.
"""

from dataclasses import dataclass
from functools import cache

from wordle.feedback import feedback
from wordle.vocabulary import load_words


class GameState:
    """Holds the evidence built up during one game, as (guess, pattern) pairs.

    WHY: the picker needs to see everything played so far to decide the next guess.
    Keeping each guess and its colours together is what lets a solver use its own
    previous guesses as evidence.
    """

    def __init__(self):
        self._guesses = []

    @property
    def guesses(self):
        return self._guesses

    def add_guess(self, guess, pattern):
        """Append one round of evidence, in play order."""
        self._guesses.append((guess, pattern))

    def is_solved(self, secret):
        """True when the most recent guess was the secret.

        WHY only the last guess: once a guess matches, the game is over. Checking the
        whole history would wrongly report "solved" after a later, non-matching guess.
        The length check comes first so an empty history returns False.
        """
        return bool(self._guesses) and self._guesses[-1][0] == secret


@dataclass
class GameResult:
    """Outcome of a finished game.

    WHY NOT an int: a win rate, an average guess count, or a printed board all need more
    than the number of guesses. `guesses_used` is 0 on a loss, matching `play_game()`.
    """

    won: bool
    guesses_used: int
    history: list
    secret: str


@cache
def _legal_words():
    """The set of legal guesses, built once.

    WHY CACHED: `load_words()` returns a 14,855-entry tuple. Rebuilding a set from it on
    every turn of every game would dominate the runtime of a few hundred games.
    """
    return frozenset(load_words())


def check_guess(guess):
    """Reject an illegal guess loudly instead of silently producing junk feedback.

    WHY: `feedback()` assumes a five-letter word. A model or a human supplying anything
    else would otherwise be fed straight into it, producing meaningless colours and a
    confusing failure much later. This points the error at its source.
    """
    if not isinstance(guess, str) or len(guess) != 5:
        raise ValueError("guess must be a 5-letter word, got %r" % (guess,))
    if guess not in _legal_words():
        raise ValueError("guess %r is not in the legal word list" % (guess,))
    return guess


def play_game_detailed(secret, game_picker, max_guesses=6):
    """Run a full game and return the GameResult.

    WHY: this is the loop that actually plays Wordle -- ask the picker, colour the
    guess, record the evidence, stop on a win. Driving a picker rather than hardcoding
    a strategy means the same loop runs a random baseline, a trained model, or a human.
    """
    if not isinstance(secret, str) or len(secret) != 5:
        raise ValueError("secret must be a 5-letter word, got %r" % (secret,))
    if max_guesses < 1:
        raise ValueError("max_guesses must be positive, got %r" % (max_guesses,))

    game_state = GameState()

    for _ in range(max_guesses):
        guess = check_guess(game_picker(game_state.guesses))
        pattern = feedback(guess, secret)
        game_state.add_guess(guess, pattern)

        if game_state.is_solved(secret):
            return GameResult(True, len(game_state.guesses), list(game_state.guesses), secret)

    return GameResult(False, 0, list(game_state.guesses), secret)


def play_game(secret, game_picker, max_guesses=6):
    """Run one game and return the number of guesses used (0 on a loss)."""
    return play_game_detailed(secret, game_picker, max_guesses).guesses_used
