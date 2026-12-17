"""Wordle game state and information-theory calculations for the Manim scene.

WHY THIS MODULE EXISTS: the Manim scene needs the same uniform-prior entropy numbers as
the solver, plus per-guess before/after bits and a testable game state. Keeping this
logic free of Manim lets tests pin those numbers without opening a window.

Numbers follow the solver's uniform prior over viable words in data/words.txt:
- expected bits are the entropy of the feedback-pattern distribution, as in
  `ml.implementations.informationtheory.entropy` [DMML 2e §19.2, Eq. 19.3, p. 489];
- actual bits are log2(1 / P(observed pattern)) from the same distribution, with an
  all-green win resolving log2(n) bits.
"""

from __future__ import annotations

import math
import os
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

import ml.implementations.informationtheory.entropy as entropy_impl
from ml import config as ml_config
from ml.implementations.informationtheory import entropy_scores
from wordle.feedback import candidates_matching, feedback
from wordle.game import check_guess
from wordle.vocabulary import load_answers, load_words

ALL_GREEN = (2, 2, 2, 2, 2)
TOP_GUESS_COUNT = 10
PATTERN_LENGTH = 5
BIT_PRECISION = 2
OPENING_BLOCK_SIZE = 1024
OPENING_MAX_WORKERS = 8


@dataclass(frozen=True)
class GuessScore:
    """One ranked guess and its expected information in bits."""

    word: str
    bits: float


@dataclass(frozen=True)
class PlayedRow:
    """One submitted guess with its before/after information numbers."""

    guess: str
    pattern: tuple
    expected_bits: float
    actual_bits: float


def viable_words(history, vocabulary=None):
    """Return every word consistent with the (guess, pattern) history."""
    words = tuple(load_words() if vocabulary is None else vocabulary)
    if not history:
        return words
    return tuple(candidates_matching(history, words))


def _parallel_entropy_scores(words):
    """Same entropy scores as entropy_scores, split across threads for the UI.

    WHY: the opening 14,855-word matrix takes ~19 s single-threaded, which makes the
    first top-10 panel feel stuck. The vectorised NumPy blocks release the GIL, so
    scoring guess blocks in parallel cuts the wait to a few seconds. The solver module
    is not modified; tests pin this output equal to entropy_scores.
    """
    words = tuple(words)
    if len(words) < 2:
        raise ValueError("need at least two words to compute entropy, got %d" % len(words))
    letters = entropy_impl._letter_indices(words)
    word_count = len(words)
    pattern_count = entropy_impl.PATTERN_COUNT
    counts = np.zeros((word_count, pattern_count), dtype=np.uint16)
    ranges = [
        (start, min(start + OPENING_BLOCK_SIZE, word_count))
        for start in range(0, word_count, OPENING_BLOCK_SIZE)
    ]

    def score_block(bounds):
        start, stop = bounds
        codes = entropy_impl._codes_for_guess_block(letters[start:stop], letters)
        block_counts = np.zeros((stop - start, pattern_count), dtype=np.uint16)
        for local_row, row_codes in enumerate(codes):
            block_counts[local_row] = np.bincount(row_codes, minlength=pattern_count)
        return start, block_counts

    workers = max(1, min(OPENING_MAX_WORKERS, len(ranges), os.cpu_count() or 1))
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for start, block_counts in executor.map(score_block, ranges):
            counts[start : start + len(block_counts)] = block_counts

    entropy_impl._remove_self_outcome(counts)
    probabilities = counts / (word_count - 1)
    return entropy_impl._entropy_from_probabilities(probabilities)


def top_guesses(viable, limit=TOP_GUESS_COUNT, scores=None):
    """Rank viable words by expected information, ties broken alphabetically."""
    viable = tuple(viable)
    if not viable:
        raise ValueError("cannot rank guesses with no viable words")
    if limit < 1:
        raise ValueError("limit must be positive, got %r" % (limit,))
    if len(viable) == 1:
        return [GuessScore(viable[0], 0.0)]

    values = entropy_scores(viable) if scores is None else scores
    ranked = sorted(
        zip(viable, values),
        key=lambda item: (-float(item[1]), item[0]),
    )
    return [GuessScore(word, float(bits)) for word, bits in ranked[:limit]]


def expected_bits_for_guess(guess, viable, scores=None):
    """Expected information of `guess` over the viable secrets before feedback.

    Inside the viable set this is the solver's self-excluding entropy. A legal guess
    outside the viable set has no self-outcome to remove, so it is scored over all
    viable words as secrets; both cases follow [DMML 2e §19.2, Eq. 19.3, p. 489].
    Without precomputed `scores`, this scores one guess directly instead of triggering
    the full 14,855-guess entropy matrix.
    """
    viable = tuple(viable)
    if not viable:
        raise ValueError("cannot score a guess with no viable words")
    if len(viable) == 1:
        return 0.0

    if guess in viable and scores is not None:
        return float(scores[viable.index(guess)])

    other_secrets = tuple(word for word in viable if word != guess)
    if not other_secrets:
        return 0.0
    return _entropy_of_pattern_distribution(guess, other_secrets)


def _entropy_of_pattern_distribution(guess, secrets):
    counts = Counter(feedback(guess, secret) for secret in secrets)
    total = len(secrets)
    entropy = -sum(
        (count / total) * math.log2(count / total) for count in counts.values()
    )
    return 0.0 if entropy == 0.0 else entropy


def actual_bits(guess, pattern, viable_before):
    """Information in bits carried by the observed feedback pattern.

    Uses the same uniform prior as the expected-bits calculation: the outcome set is
    the viable words other than `guess` when the guess is viable, otherwise all viable
    words. The information of pattern p is log2(1 / P(p)). An all-green guess resolves
    the secret, so its observed information is the remaining uncertainty log2(n).
    """
    pattern = tuple(pattern)
    if len(pattern) != PATTERN_LENGTH or any(code not in (0, 1, 2) for code in pattern):
        raise ValueError("pattern must be five codes in {0,1,2}, got %r" % (pattern,))
    viable = tuple(viable_before)
    word_count = len(viable)
    if word_count == 0:
        raise ValueError("cannot compute information with no viable words")

    if pattern == ALL_GREEN:
        return math.log2(word_count)

    guess_is_viable = guess in viable
    outcome_count = word_count - 1 if guess_is_viable else word_count
    if outcome_count <= 0:
        raise ValueError("no other viable words to score the feedback against")

    matches = sum(
        1
        for word in viable
        if word != guess and feedback(guess, word) == pattern
    )
    if matches == 0:
        raise ValueError(
            "feedback %r is inconsistent with the %d viable words" % (pattern, word_count)
        )
    return math.log2(outcome_count / matches)


def format_bits(bits):
    """Format a bits value for the panels; avoid printing negative zero."""
    value = 0.0 if abs(float(bits)) < 0.5 * 10 ** (-BIT_PRECISION) else float(bits)
    return f"{value:.{BIT_PRECISION}f} bits"


class WordleGame:
    """State of one Wordle game: history, viable words, and per-row bits."""

    def __init__(self, secret, vocabulary=None):
        self.vocabulary = tuple(load_words() if vocabulary is None else vocabulary)
        self.secret = _validate_secret(secret)
        self.history = []
        self.rows = []
        self.viable = self.vocabulary
        self._scores = None
        self.status = "playing"
        self.current_input = ""

    @property
    def turn(self):
        return len(self.rows) + 1

    def reset(self, secret):
        """Start a fresh game with a new secret in the same vocabulary."""
        self.secret = _validate_secret(secret)
        self.history = []
        self.rows = []
        self.viable = self.vocabulary
        self._scores = None
        self.status = "playing"
        self.current_input = ""

    def _current_scores(self):
        if len(self.viable) < 2:
            return None
        if self._scores is None:
            self._scores = entropy_scores(self.viable)
        return self._scores

    def top_guesses(self, limit=TOP_GUESS_COUNT):
        return top_guesses(self.viable, limit=limit, scores=self._current_scores())

    def expected_bits(self, guess):
        # Use precomputed scores only if they already exist; otherwise score this one
        # guess directly. Calling _current_scores() here would trigger the full
        # 14,855-word entropy matrix and block the opening guess for ~20 seconds.
        scores = self._scores if guess in self.viable else None
        return expected_bits_for_guess(guess, self.viable, scores=scores)

    def append_letter(self, letter):
        normalized = letter.lower()
        if len(normalized) != 1 or not normalized.isalpha():
            raise ValueError("letter must be one alphabetic character, got %r" % (letter,))
        if self.status != "playing" or len(self.current_input) >= PATTERN_LENGTH:
            return False
        self.current_input += normalized
        return True

    def remove_letter(self):
        if self.status != "playing" or not self.current_input:
            return False
        self.current_input = self.current_input[:-1]
        return True

    def submit(self, guess):
        """Play a legal guess; return its PlayedRow and advance the game."""
        if self.status != "playing":
            raise RuntimeError("the game is already over")
        guess = check_guess(guess)
        expected = self.expected_bits(guess)
        pattern = feedback(guess, self.secret)
        actual = actual_bits(guess, pattern, self.viable)
        row = PlayedRow(guess, pattern, expected, actual)

        self.history.append((guess, pattern))
        self.rows.append(row)
        self.current_input = ""
        self.viable = viable_words(self.history, self.vocabulary)
        self._update_status()
        if self.status == "playing" and len(self.viable) >= 2:
            self._scores = entropy_scores(self.viable)
        else:
            self._scores = None
        return row

    def submit_current_input(self):
        return self.submit(self.current_input)

    def _update_status(self):
        if self.rows[-1].guess == self.secret:
            self.status = "won"
        elif len(self.rows) >= ml_config.MAX_GUESSES:
            self.status = "lost"
        else:
            self.status = "playing"


def _validate_secret(secret):
    if not isinstance(secret, str) or len(secret) != PATTERN_LENGTH:
        raise ValueError("secret must be a 5-letter word, got %r" % (secret,))
    lowered = secret.lower()
    check_guess(lowered)
    return lowered


def fixed_secret_from_environment():
    """Return WORDLE_SECRET if set, validated against data/answers.txt."""
    raw = os.environ.get("WORDLE_SECRET")
    if raw is None:
        return None
    word = raw.strip().lower()
    if word not in frozenset(load_answers()):
        raise ValueError("WORDLE_SECRET %r is not in data/answers.txt" % raw)
    return word


def seed_from_environment():
    """Return the integer WORDLE_SEED, or None when unset."""
    raw = os.environ.get("WORDLE_SEED")
    if raw is None:
        return None
    try:
        return int(raw)
    except ValueError as error:
        raise ValueError("WORDLE_SEED must be an integer, got %r" % raw) from error
