"""Tests for generate_variable -- varied-guess evidence with a stable width."""

import pytest

from wordle.dataset import Dataset, _secret_rng, generate_variable
from wordle.features import ALPHABET, PADDING, round_block_size
from wordle.vocabulary import answers_vocab, load_answers

MAX_ROUNDS = 5
N_TRAIN = 200
N_TEST = 60
SEED = 42
MODE = "compact"
WIDTH = MAX_ROUNDS * round_block_size(MODE)


@pytest.fixture(scope="module")
def dataset():
    return generate_variable(3, N_TRAIN, N_TEST, SEED, MAX_ROUNDS, MODE)


def guess_letters_of(row, round_index, mode=MODE):
    """Decode the guessed word out of one round block."""
    block = round_block_size(mode)
    chunk = row[round_index * block:(round_index + 1) * block]

    if mode == "compact":
        return "".join(ALPHABET[int(i)] for i in chunk[5:10])

    letters = []
    for position in range(5):
        start = 5 + position * len(ALPHABET)
        segment = chunk[start:start + len(ALPHABET)]
        letters.append(ALPHABET[segment.index(1)])
    return "".join(letters)


# ---------------------------------------------------------------------------
# Shape and self-description
# ---------------------------------------------------------------------------

def test_returns_a_dataset_with_the_requested_counts(dataset):
    assert isinstance(dataset, Dataset)
    assert len(dataset.x_train) == N_TRAIN
    assert len(dataset.x_test) == N_TEST
    assert len(dataset.y_train) == N_TRAIN
    assert len(dataset.y_test) == N_TEST


def test_records_its_own_width_so_the_solver_can_match_it(dataset):
    assert dataset.max_rounds == MAX_ROUNDS
    assert dataset.letter_mode == MODE
    assert dataset.encoder == "rounds"
    assert dataset.width == WIDTH


def test_every_row_has_the_same_width_at_any_round_count():
    for rounds in (1, 2, 3, 4, 5):
        ds = generate_variable(rounds, 40, 15, SEED, MAX_ROUNDS, MODE)
        assert {len(row) for row in ds.x_train} == {WIDTH}
        assert {len(row) for row in ds.x_test} == {WIDTH}


def test_labels_are_valid_vocabulary_indices(dataset):
    labels = dataset.y_train + dataset.y_test
    assert min(labels) >= 0
    assert max(labels) < len(load_answers())


def test_carries_the_answers_vocabulary(dataset):
    assert dataset.vocab is answers_vocab()


# ---------------------------------------------------------------------------
# The critical guarantee: no leakage
# ---------------------------------------------------------------------------

def test_no_secret_appears_in_both_train_and_test(dataset):
    train_words = {dataset.vocab.word_at(i) for i in dataset.y_train}
    test_words = {dataset.vocab.word_at(i) for i in dataset.y_test}
    assert train_words & test_words == set(), "train/test secrets overlap -- leakage!"


def test_split_does_not_mutate_the_cached_answers(dataset):
    assert len(load_answers()) == 2315


# ---------------------------------------------------------------------------
# Variable length
# ---------------------------------------------------------------------------

def test_more_rounds_means_less_padding():
    one = generate_variable(1, 20, 8, SEED, MAX_ROUNDS, MODE)
    five = generate_variable(5, 20, 8, SEED, MAX_ROUNDS, MODE)

    def padding_count(row):
        return sum(1 for value in row if value == PADDING)

    assert padding_count(one.x_train[0]) > padding_count(five.x_train[0])
    assert padding_count(five.x_train[0]) == 0


def test_rounds_are_a_prefix_of_longer_runs():
    """Same seed + same secret => the n-round row starts with the n-round evidence."""
    one = generate_variable(1, 30, 10, SEED, MAX_ROUNDS, MODE)
    five = generate_variable(5, 30, 10, SEED, MAX_ROUNDS, MODE)

    five_by_label = {label: row for label, row in zip(five.y_train, five.x_train)}
    block = round_block_size(MODE)

    for label, row in zip(one.y_train, one.x_train):
        assert row[:block] == five_by_label[label][:block]


def test_guesses_within_a_game_are_distinct():
    ds = generate_variable(5, 30, 10, SEED, MAX_ROUNDS, MODE)
    for row in ds.x_train:
        guesses = [guess_letters_of(row, r) for r in range(5)]
        assert len(set(guesses)) == 5


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------

def test_same_seed_produces_identical_data():
    a = generate_variable(3, 30, 10, SEED, MAX_ROUNDS, MODE)
    b = generate_variable(3, 30, 10, SEED, MAX_ROUNDS, MODE)
    assert a.x_train == b.x_train and a.y_train == b.y_train
    assert a.x_test == b.x_test and a.y_test == b.y_test


def test_different_seeds_produce_different_data():
    a = generate_variable(3, 30, 10, 1, MAX_ROUNDS, MODE)
    b = generate_variable(3, 30, 10, 2, MAX_ROUNDS, MODE)
    assert a.y_train != b.y_train


def test_secret_rng_is_reproducible():
    assert _secret_rng(SEED, 7).random() == _secret_rng(SEED, 7).random()
    assert _secret_rng(SEED, 7).random() != _secret_rng(SEED, 8).random()


# ---------------------------------------------------------------------------
# Arguments
# ---------------------------------------------------------------------------

def test_rejects_an_impossible_round_count():
    with pytest.raises(ValueError):
        generate_variable(0, 30, 10, SEED, MAX_ROUNDS, MODE)
    with pytest.raises(ValueError):
        generate_variable(6, 30, 10, SEED, MAX_ROUNDS, MODE)


def test_honours_a_custom_guess_picker():
    calls = []
    words = ["crane", "slate"]

    def picker(round_index, rng, evidence):
        calls.append((round_index, len(evidence)))
        return words[round_index]

    ds = generate_variable(2, 20, 8, SEED, MAX_ROUNDS, MODE, picker)
    # The picker is called once per round for every secret: 20 train + 8 test, 2 rounds each.
    assert len(calls) == 28 * 2
    assert calls[:2] == [(0, 0), (1, 1)]
    assert guess_letters_of(ds.x_train[0], 0) == "crane"
    assert guess_letters_of(ds.x_train[0], 1) == "slate"


def test_custom_picker_sees_the_growing_evidence():
    seen = []

    def picker(round_index, rng, evidence):
        seen.append(list(evidence))
        return ["crane", "slate"][round_index]

    generate_variable(2, 1, 1, SEED, MAX_ROUNDS, MODE, picker)

    assert seen[0] == []
    assert seen[2] == []
    assert len(seen[1]) == 1 and seen[1][0][0] == "crane"
    assert len(seen[3]) == 1 and seen[3][0][0] == "crane"


def test_a_stuck_picker_raises_instead_of_looping_forever():
    with pytest.raises(ValueError):
        generate_variable(2, 20, 8, SEED, MAX_ROUNDS, MODE,
                          lambda round_index, rng, evidence: "crane")


def test_onehot_mode_produces_the_wider_rows():
    ds = generate_variable(2, 20, 8, SEED, MAX_ROUNDS, "onehot")
    assert {len(row) for row in ds.x_train} == {MAX_ROUNDS * round_block_size("onehot")}
    assert guess_letters_of(ds.x_train[0], 0, "onehot") == guess_letters_of(
        generate_variable(2, 20, 8, SEED, MAX_ROUNDS, MODE).x_train[0], 0
    )
