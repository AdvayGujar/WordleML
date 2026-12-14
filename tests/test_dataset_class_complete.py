"""Tests for the class-complete generator.

The key distinction from generate_variable(): a classifier cannot predict a class it has
never seen, so training covers every answer word and the held-out set is fresh EVIDENCE,
not unseen secrets.
"""

import pytest

from wordle.dataset import (
    Dataset,
    evidence_for,
    generate_class_complete,
    select_test_secrets,
    split_secrets,
)
from wordle.features import round_block_size
from wordle.vocabulary import load_answers, answers_vocab

MAX_ROUNDS = 5
N_TEST = 60
SEED = 42
MODE = "compact"
WIDTH = MAX_ROUNDS * round_block_size(MODE)


@pytest.fixture(scope="module")
def dataset():
    return generate_class_complete(3, N_TEST, SEED, MAX_ROUNDS, MODE)


def test_returns_a_dataset_with_the_requested_counts(dataset):
    assert isinstance(dataset, Dataset)
    assert len(dataset.x_train) == len(load_answers())
    assert len(dataset.y_train) == len(load_answers())
    assert len(dataset.x_test) == N_TEST
    assert len(dataset.y_test) == N_TEST


def test_records_the_evidence_split_and_width(dataset):
    assert dataset.split == "evidence"
    assert dataset.encoder == "rounds"
    assert dataset.max_rounds == MAX_ROUNDS
    assert dataset.letter_mode == MODE
    assert dataset.width == WIDTH


def test_every_class_appears_in_training_once(dataset):
    """This is the property the secret split could not provide."""
    labels = set(dataset.y_train)
    assert labels == set(range(len(load_answers())))
    assert len(dataset.y_train) == len(labels)


def test_every_test_label_is_a_learned_class(dataset):
    assert set(dataset.y_test) <= set(dataset.y_train)


def test_every_row_has_the_same_width(dataset):
    assert {len(row) for row in dataset.x_train + dataset.x_test} == {WIDTH}


def test_test_secrets_are_the_shuffled_tail():
    answers = load_answers()
    selected = select_test_secrets(N_TEST, SEED)
    assert len(selected) == N_TEST
    assert len(set(selected)) == N_TEST
    assert set(selected) <= set(answers)


def test_select_test_secrets_is_reproducible_and_rejects_bad_counts():
    assert select_test_secrets(N_TEST, SEED) == select_test_secrets(N_TEST, SEED)
    with pytest.raises(ValueError):
        select_test_secrets(-1, SEED)
    with pytest.raises(ValueError):
        select_test_secrets(len(load_answers()) + 1, SEED)


def test_no_test_row_is_a_copy_of_its_own_training_row():
    """Different evidence for the same secret -- never the identical feature row."""
    vocab = answers_vocab()

    for rounds in (1, 2, 3, 4, 5):
        ds = generate_class_complete(rounds, N_TEST, SEED, MAX_ROUNDS, MODE)
        train_row = {label: tuple(row) for row, label in zip(ds.x_train, ds.y_train)}

        for row, label in zip(ds.x_test, ds.y_test):
            assert tuple(row) != train_row[label], (
                "test row for %r is its training row (rounds=%d)"
                % (vocab.word_at(label), rounds)
            )


def test_test_rows_are_prefixes_across_round_counts():
    """The 1-round and 5-round test rows describe the same games, cut off earlier."""
    short = generate_class_complete(1, N_TEST, SEED, MAX_ROUNDS, MODE)
    long = generate_class_complete(5, N_TEST, SEED, MAX_ROUNDS, MODE)
    block = round_block_size(MODE)

    long_row = {label: row for row, label in zip(long.x_test, long.y_test)}

    for row, label in zip(short.x_test, short.y_test):
        assert row[:block] == long_row[label][:block]


def test_same_seed_produces_identical_data():
    a = generate_class_complete(3, N_TEST, SEED, MAX_ROUNDS, MODE)
    b = generate_class_complete(3, N_TEST, SEED, MAX_ROUNDS, MODE)
    assert a.x_train == b.x_train and a.y_train == b.y_train
    assert a.x_test == b.x_test and a.y_test == b.y_test


def test_different_seeds_produce_different_data():
    a = generate_class_complete(3, N_TEST, 1, MAX_ROUNDS, MODE)
    b = generate_class_complete(3, N_TEST, 2, MAX_ROUNDS, MODE)
    assert a.x_train != b.x_train


def test_a_copy_of_the_training_evidence_is_rejected():
    """A picker that ignores the RNG makes test == train; that must fail loudly."""
    with pytest.raises(ValueError):
        generate_class_complete(1, 5, SEED, MAX_ROUNDS, MODE,
                                lambda round_index, rng, evidence: "crane")


def test_rejects_an_impossible_round_count():
    with pytest.raises(ValueError):
        generate_class_complete(0, N_TEST, SEED, MAX_ROUNDS, MODE)
    with pytest.raises(ValueError):
        generate_class_complete(6, N_TEST, SEED, MAX_ROUNDS, MODE)


def test_split_secrets_is_public_and_disjoint():
    train, test = split_secrets(100, SEED)
    assert len(train) == 100
    assert set(train).isdisjoint(set(test))
    assert len(train) + len(test) == len(load_answers())


def test_evidence_for_is_prefix_and_deterministic():
    secret = load_answers()[0]
    one = evidence_for(secret, 1, SEED, MAX_ROUNDS)
    five = evidence_for(secret, 5, SEED, MAX_ROUNDS)
    assert one == five[:1]
    assert evidence_for(secret, 5, SEED, MAX_ROUNDS) == five
    with pytest.raises(ValueError):
        evidence_for(secret, 0, SEED, MAX_ROUNDS)
