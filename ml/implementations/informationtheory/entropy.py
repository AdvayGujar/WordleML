"""Expected information (entropy) of Wordle guesses.

WHY THIS MODULE EXISTS: the information-theory solver ranks a candidate guess by the
entropy of the feedback-pattern distribution it induces over the other viable words.
The entropy formula is [DMML 2e §19.2, Eq. 19.3, p. 489]:

    H = -sum_p P(p) * log2 P(p)

Every word in the candidate list is scored against every other word in that list as a
uniform possible secret; the guess itself is excluded from its own outcome set.
"""

from functools import cache

import numpy as np

from wordle.feedback_table import PATTERN_COUNT

PATTERN_LENGTH = 5
PATTERN_STATES = 3
ALPHABET_SIZE = 26
_GREEN = 2
_YELLOW = 1
_ALL_GREEN_CODE = PATTERN_COUNT - 1

# WHY BLOCKS: vectorising both guesses and secrets removes the per-secret Python loop,
# while bounded blocks keep the temporary NumPy arrays small.
_GUESS_BLOCK_SIZE = 2048
_SECRET_BATCH_SIZE = 256


def entropy_scores(words):
    """Return the expected-information score for each word in `words`.

    Each row is scored against every other word in the same list as a uniformly likely
    secret, so a row's outcome set has len(words) - 1 entries. A guess with only one
    remaining outcome has entropy 0. Results are cached by the word tuple; callers get
    a copy so the cached array cannot be mutated.
    """
    words = tuple(words)
    if len(words) < 2:
        raise ValueError("need at least two words to compute entropy, got %d" % len(words))
    return _cached_entropy_scores(words).copy()


def best_guess(words):
    """Return the highest-entropy word, breaking ties alphabetically."""
    words = tuple(words)
    if not words:
        raise ValueError("cannot choose a guess from an empty word list")
    if len(words) == 1:
        return words[0]
    return _cached_best_guess(words)


@cache
def _cached_entropy_scores(words):
    return _compute_entropy_scores(words)


@cache
def _cached_best_guess(words):
    scores = _cached_entropy_scores(words)
    highest = scores.max()
    return min(word for word, score in zip(words, scores) if score == highest)


def _compute_entropy_scores(words):
    letters = _letter_indices(words)
    pattern_counts = _pattern_counts(letters)
    _remove_self_outcome(pattern_counts)

    probabilities = pattern_counts / (len(words) - 1)
    return _entropy_from_probabilities(probabilities)


def _letter_indices(words):
    return np.array(
        [
            [ord(letter) - ord("a") for letter in word]
            for word in words
        ],
        dtype=np.int8,
    )


def _pattern_counts(letters):
    word_count = len(letters)
    counts = np.zeros((word_count, PATTERN_COUNT), dtype=np.uint16)

    for guess_start in range(0, word_count, _GUESS_BLOCK_SIZE):
        guess_stop = min(guess_start + _GUESS_BLOCK_SIZE, word_count)
        block_codes = _codes_for_guess_block(letters[guess_start:guess_stop], letters)
        _add_row_counts(counts, block_codes, guess_start)

    return counts


def _codes_for_guess_block(guess_letters, all_secret_letters):
    """Feedback codes for one guess block against every secret, shape (G, S)."""
    secret_count = len(all_secret_letters)
    codes = np.empty((len(guess_letters), secret_count), dtype=np.uint8)

    for secret_start in range(0, secret_count, _SECRET_BATCH_SIZE):
        secret_stop = min(secret_start + _SECRET_BATCH_SIZE, secret_count)
        codes[:, secret_start:secret_stop] = _codes_for_secret_batch(
            guess_letters,
            all_secret_letters[secret_start:secret_stop],
        )

    return codes


def _add_row_counts(pattern_counts, block_codes, row_start):
    for local_row, row_codes in enumerate(block_codes):
        pattern_counts[row_start + local_row] = np.bincount(
            row_codes,
            minlength=PATTERN_COUNT,
        )


def _codes_for_secret_batch(guess_letters, secret_letters):
    """Vectorised feedback codes for shape (G, 5) guesses against (B, 5) secrets."""
    green = guess_letters[:, None, :] == secret_letters[None, :, :]
    secret_counts = _secret_letter_counts(secret_letters)
    remaining = _remaining_after_greens(guess_letters, secret_counts, green)
    return _finish_pattern_codes(guess_letters, green, remaining)


def _secret_letter_counts(secret_letters):
    alphabet = np.arange(ALPHABET_SIZE, dtype=np.int8)
    presence = secret_letters[:, :, None] == alphabet
    return presence.sum(axis=1).astype(np.int16)


def _remaining_after_greens(guess_letters, secret_counts, green):
    """Supplies left per guess position after greens consume their copies."""
    guess_count = guess_letters.shape[0]
    secret_count = secret_counts.shape[0]
    remaining = np.empty(
        (guess_count, secret_count, PATTERN_LENGTH),
        dtype=np.int16,
    )

    for position in range(PATTERN_LENGTH):
        letter = guess_letters[:, position]
        supply = secret_counts[:, letter].T
        consumed = _greens_for_letter(green, guess_letters, letter)
        remaining[:, :, position] = supply - consumed

    return remaining


def _greens_for_letter(green, guess_letters, letter):
    """Count greens of `letter` anywhere in each guess, shape (G, B)."""
    consumed = np.zeros(green.shape[:2], dtype=np.int16)
    for position in range(PATTERN_LENGTH):
        same_letter = guess_letters[:, position] == letter
        consumed += green[:, :, position] & same_letter[:, None]
    return consumed


def _finish_pattern_codes(guess_letters, green, remaining):
    """Assign yellow after greens, then encode the five colour states in base 3."""
    result = np.zeros(green.shape, dtype=np.uint8)
    result[green] = _GREEN

    for position in range(PATTERN_LENGTH):
        letter = guess_letters[:, position]
        yellow = (~green[:, :, position]) & (remaining[:, :, position] > 0)
        result[:, :, position][yellow] = _YELLOW

        for later in range(position + 1, PATTERN_LENGTH):
            same_later_letter = guess_letters[:, later] == letter
            remaining[:, :, later] -= yellow & same_later_letter[:, None]

    return _encode_patterns(result)


def _encode_patterns(result):
    codes = result[..., 0].astype(np.uint16)
    for position in range(1, PATTERN_LENGTH):
        codes = codes * PATTERN_STATES + result[..., position]
    return codes.astype(np.uint8)


def _remove_self_outcome(pattern_counts):
    """Drop each guess's all-green match against itself."""
    pattern_counts[:, _ALL_GREEN_CODE] -= 1


def _entropy_from_probabilities(probabilities):
    positive = probabilities > 0
    terms = np.zeros_like(probabilities, dtype=np.float64)
    terms[positive] = -probabilities[positive] * np.log2(probabilities[positive])
    return terms.sum(axis=1)
