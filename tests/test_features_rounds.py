"""Tests for the letter-aware encoders in features.py.

These are the encoders a solver uses. `encode()` itself is pinned by test_features.py and
must not change.
"""

import pytest

from wordle.features import (
    ALPHABET,
    COMPACT_BLOCK,
    ELIMINATED,
    GREEN_OFFSET,
    LETTER_STATES,
    NEVER,
    ONEHOT_BLOCK,
    PADDING,
    PRESENT,
    encode,
    encode_letter_state,
    encode_rounds,
    round_block_size,
)
from wordle.feedback import feedback

MAX_ROUNDS = 5
BLOCK = 8


def block_of(vector, letter_index):
    """The 8-slot state block for one letter."""
    start = letter_index * BLOCK
    return vector[start:start + BLOCK]


# ---------------------------------------------------------------------------
# Width: the property that lets ONE model serve every turn
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("mode,expected", [("compact", 50), ("onehot", 675)])
@pytest.mark.parametrize("rounds", [0, 1, 2, 3, 4, 5])
def test_width_is_constant_at_every_round_count(mode, expected, rounds):
    evidence = [("crane", (2, 0, 1, 0, 0)) for _ in range(rounds)]
    assert len(encode_rounds(evidence, MAX_ROUNDS, mode)) == expected


def test_round_block_size_matches_the_encoded_block():
    assert round_block_size("compact") == COMPACT_BLOCK
    assert round_block_size("onehot") == ONEHOT_BLOCK
    assert COMPACT_BLOCK == 5 + 5
    assert ONEHOT_BLOCK == 5 + 5 * len(ALPHABET)


def test_round_block_size_rejects_an_unknown_mode():
    with pytest.raises(ValueError):
        round_block_size("nonsense")


# ---------------------------------------------------------------------------
# Layout: colours then letters, padding only in the tail
# ---------------------------------------------------------------------------

def test_a_compact_round_round_trips_to_colours_then_letter_indices():
    vector = encode_rounds([("crane", (2, 0, 1, 0, 0))], MAX_ROUNDS)
    assert vector[:10] == [2, 0, 1, 0, 0, 2, 17, 0, 13, 4]


def test_unplayed_rounds_are_padding_only():
    vector = encode_rounds([("crane", (0, 0, 0, 0, 0))], MAX_ROUNDS)
    assert vector[10:] == [PADDING] * 40


def test_an_empty_history_is_all_padding():
    assert encode_rounds([], MAX_ROUNDS) == [PADDING] * 50
    assert encode_rounds([], MAX_ROUNDS, "onehot") == [PADDING] * 675


def test_padding_is_distinguishable_from_grey():
    grey = encode_rounds([("crane", (0, 0, 0, 0, 0))], MAX_ROUNDS)
    assert grey[0] == 0
    assert grey[10] == PADDING


def test_onehot_rounds_have_exactly_one_hot_letter_per_position():
    vector = encode_rounds([("crane", (0, 0, 0, 0, 0))], MAX_ROUNDS, "onehot")
    for position in range(5):
        start = 5 + position * len(ALPHABET)
        slot = vector[start:start + len(ALPHABET)]
        assert sum(slot) == 1


# ---------------------------------------------------------------------------
# THE point of the redesign: letters are now carried
# ---------------------------------------------------------------------------

def test_the_same_pattern_from_different_guesses_encodes_differently():
    pattern = (1, 2, 0, 0, 0)
    assert encode_rounds([("crane", pattern)], MAX_ROUNDS) != encode_rounds(
        [("slate", pattern)], MAX_ROUNDS
    )


def test_the_old_colour_only_encoder_still_ignores_the_guess():
    pattern = (1, 2, 0, 0, 0)
    assert encode([("crane", pattern)], 1) == encode([("slate", pattern)], 1)


# ---------------------------------------------------------------------------
# Purity and mutation
# ---------------------------------------------------------------------------

def test_encode_rounds_is_pure():
    evidence = [("crane", (2, 0, 1, 0, 0))]
    assert encode_rounds(evidence, MAX_ROUNDS) == encode_rounds(evidence, MAX_ROUNDS)


def test_encode_rounds_does_not_mutate_its_input():
    evidence = [("crane", (2, 0, 1, 0, 0))]
    before = list(evidence)
    encode_rounds(evidence, MAX_ROUNDS)
    assert evidence == before


def test_encode_letter_state_does_not_mutate_its_input():
    evidence = [("crane", (2, 0, 1, 0, 0))]
    before = list(evidence)
    encode_letter_state(evidence)
    assert evidence == before


# ---------------------------------------------------------------------------
# Loud failure on bad input
# ---------------------------------------------------------------------------

def test_too_many_rounds_raises_instead_of_growing_the_vector():
    evidence = [("crane", (2, 0, 1, 0, 0))] * 6
    with pytest.raises(ValueError):
        encode_rounds(evidence, MAX_ROUNDS)


@pytest.mark.parametrize("bad", [("cran", (0, 0, 0, 0, 0)),
                                 ("cranes", (0, 0, 0, 0, 0)),
                                 ("cr4ne", (0, 0, 0, 0, 0)),
                                 ("crane", (0, 0, 0, 0)),
                                 ("crane", (0, 0, 3, 0, 0))])
def test_malformed_evidence_raises(bad):
    with pytest.raises(ValueError):
        encode_rounds([bad], MAX_ROUNDS)
    with pytest.raises(ValueError):
        encode_letter_state([bad])


# ---------------------------------------------------------------------------
# encode_letter_state
# ---------------------------------------------------------------------------

def test_letter_state_has_the_right_length_and_one_state_per_letter():
    vector = encode_letter_state([])
    assert len(vector) == 26 * LETTER_STATES == 208
    for letter_index in range(len(ALPHABET)):
        assert sum(block_of(vector, letter_index)) == 1


def test_every_letter_starts_as_never_guessed():
    vector = encode_letter_state([])
    for letter_index in range(len(ALPHABET)):
        assert block_of(vector, letter_index)[NEVER] == 1


def test_free_letters_are_eliminated_and_used_letters_are_not():
    vector = encode_letter_state([("crane", (0, 0, 0, 0, 0))])
    crane = "crane"
    for letter_index, letter in enumerate(ALPHABET):
        block = block_of(vector, letter_index)
        if letter in crane:
            assert block[ELIMINATED] == 1
        else:
            assert block[NEVER] == 1


def test_yellow_becomes_present_and_green_records_its_position():
    vector = encode_letter_state([("crane", (2, 0, 1, 0, 0))])
    assert block_of(vector, ALPHABET.index("c"))[GREEN_OFFSET + 0] == 1
    assert block_of(vector, ALPHABET.index("a"))[PRESENT] == 1


def test_green_outranks_grey_from_the_same_round():
    """feedback("error", "shear") is (1,0,0,0,2): r is grey at 1 and 2 but green at 4.

    Treating that grey as elimination would delete a letter that IS in the secret -- and
    the symptom would look like a bad model rather than a bad feature.
    """
    assert feedback("error", "shear") == (1, 0, 0, 0, 2)

    vector = encode_letter_state([("error", feedback("error", "shear"))])

    assert block_of(vector, ALPHABET.index("r"))[GREEN_OFFSET + 4] == 1
    assert block_of(vector, ALPHABET.index("r"))[ELIMINATED] == 0
    assert block_of(vector, ALPHABET.index("e"))[PRESENT] == 1
    assert block_of(vector, ALPHABET.index("o"))[ELIMINATED] == 1


def test_green_outranks_weaker_evidence_from_a_later_round():
    evidence = [("crane", (2, 0, 0, 0, 0)), ("crate", (2, 0, 0, 0, 0))]
    vector = encode_letter_state(evidence)
    assert block_of(vector, ALPHABET.index("c"))[GREEN_OFFSET + 0] == 1


def test_letter_state_grows_with_evidence_but_keeps_its_length():
    short = encode_letter_state([("crane", (2, 0, 1, 0, 0))])
    long = encode_letter_state([("crane", (2, 0, 1, 0, 0)), ("slate", (0, 1, 0, 2, 0))])
    assert len(short) == len(long) == 208
    assert short != long
