"""Tests for the legacy colour-only encoder.

The point of `encode` is a *fixed-length* numeric vector, so most of these assert exact
length and content rather than just "it ran". It deliberately ignores the guess word; a
solver that picks its own guesses must not use it.
"""

from wordle.features import encode


def test_encode_single_probe_has_five_features():
    assert encode([("crane", (2, 0, 1, 0, 0))], 1) == [2, 0, 1, 0, 0]


def test_encode_concatenates_probe_patterns_in_order():
    probes = [
        ("crane", (2, 0, 1, 0, 0)),
        ("slate", (0, 2, 0, 1, 0)),
    ]
    assert encode(probes, 2) == [2, 0, 1, 0, 0, 0, 2, 0, 1, 0]


def test_encode_pads_with_minus_one_up_to_requested_length():
    probes = [
        ("crane", (2, 0, 1, 0, 0)),
        ("slate", (0, 2, 0, 1, 0)),
    ]
    result = encode(probes, 3)
    assert result == [2, 0, 1, 0, 0, 0, 2, 0, 1, 0, -1, -1, -1, -1, -1]


def test_encode_length_is_always_probes_times_five():
    for n_probes in (1, 2, 3, 4, 5):
        probes = [("crane", (2, 2, 2, 2, 2))] * n_probes
        assert len(encode(probes, n_probes)) == n_probes * 5
        assert len(encode(probes[:1], n_probes)) == n_probes * 5


def test_encode_with_no_evidence_is_all_padding():
    assert encode([], 2) == [-1] * 10


def test_encode_padding_is_distinguishable_from_grey():
    padded = encode([("crane", (0, 0, 0, 0, 0))], 2)
    assert padded == [0, 0, 0, 0, 0, -1, -1, -1, -1, -1]


def test_encode_produces_only_valid_colour_codes_and_padding():
    result = encode([("crane", (2, 1, 0, 1, 2))], 3)
    assert all(code in (-1, 0, 1, 2) for code in result)


def test_encode_is_pure():
    probes = [("crane", (2, 0, 1, 0, 0)), ("slate", (0, 2, 0, 1, 0))]
    assert encode(probes, 2) == encode(probes, 2)


def test_encode_does_not_mutate_its_input():
    probes = [("crane", (2, 0, 1, 0, 0))]
    before = list(probes)
    encode(probes, 3)
    assert probes == before


def test_encode_ignores_the_guess_word_itself():
    """Colour-only encoding: the same pattern from different words matches."""
    assert encode([("crane", (1, 2, 0, 0, 0))], 1) == encode(
        [("slate", (1, 2, 0, 0, 0))], 1
    )
