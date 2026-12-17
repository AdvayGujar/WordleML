"""Greedy one-step entropy picker for Wordle.

The picker filters the finite word list to the viable words consistent with every
(guess, pattern) in the history, then returns the viable word with the highest
expected information over the other viable words.

The choice is deterministic for a given history, so repeated states are cached by
`functools.cache`; score arrays themselves are cached in `entropy.py`.
"""

from functools import cache

from wordle.feedback import candidates_matching
from wordle.vocabulary import load_words

from ml.implementations.informationtheory.entropy import best_guess


def choose_guess(history, vocabulary):
    """Pick the highest-entropy viable guess from `vocabulary` for `history`."""
    words = tuple(vocabulary)
    frozen_history = tuple((guess, tuple(pattern)) for guess, pattern in history)
    return _choose_guess_cached(words, frozen_history)


@cache
def _choose_guess_cached(words, history):
    viable = candidates_matching(history, words)

    if not viable:
        raise RuntimeError(
            "no viable words match the feedback history; the evidence is inconsistent"
        )
    if len(viable) == 1:
        return viable[0]

    return best_guess(viable)


def entropy_picker(history):
    """Production picker over the full 14,855-word legal vocabulary."""
    return choose_guess(history, load_words())


def entropy_picker_for(vocabulary):
    """Return a picker over a supplied vocabulary, used for small tests."""
    words = tuple(vocabulary)

    def picker(history):
        return choose_guess(history, words)

    return picker
