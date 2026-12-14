"""Tests for dataset.generate -- fixed probes, colour-only rows, and the no-leakage split.

The split-by-secret guarantee is critical: if a secret appears in both train and test,
test accuracy becomes meaningless. That is the most important test in this file.
"""

import pytest

from wordle.dataset import Dataset, _play_probes, _split_by_secret, generate
from wordle.features import encode
from wordle.vocabulary import answers_vocab, load_answers

PROBES = ["crane", "slate"]
N_TRAIN = 300
N_TEST = 100
SEED = 42


@pytest.fixture(scope="module")
def dataset():
    """One shared dataset -- generation plays probes against 400 secrets."""
    return generate(PROBES, N_TRAIN, N_TEST, SEED)


# ---------------------------------------------------------------------------
# Dataset container / counts
# ---------------------------------------------------------------------------

def test_generate_returns_a_dataset(dataset):
    assert isinstance(dataset, Dataset)


def test_dataset_counts_match_the_requested_split(dataset):
    assert len(dataset.x_train) == N_TRAIN
    assert len(dataset.y_train) == N_TRAIN
    assert len(dataset.x_test) == N_TEST
    assert len(dataset.y_test) == N_TEST


def test_feature_and_label_lists_are_aligned(dataset):
    assert len(dataset.x_train) == len(dataset.y_train)
    assert len(dataset.x_test) == len(dataset.y_test)


def test_dataset_carries_the_answers_vocabulary(dataset):
    assert dataset.vocab is answers_vocab()


# ---------------------------------------------------------------------------
# Feature-vector shape
# ---------------------------------------------------------------------------

def test_every_row_has_the_same_feature_length(dataset):
    expected = len(PROBES) * 5
    assert {len(row) for row in dataset.x_train} == {expected}
    assert {len(row) for row in dataset.x_test} == {expected}


def test_feature_length_tracks_the_number_of_probes():
    one = generate(["crane"], 50, 20, SEED)
    three = generate(["crane", "slate", "stare"], 50, 20, SEED)
    assert {len(row) for row in one.x_train} == {5}
    assert {len(row) for row in three.x_train} == {15}


def test_dataset_width_describes_its_own_rows():
    """Legacy colour-only rows are 5 x probes, not max_rounds x round_block_size."""
    one = generate(["crane"], 50, 20, SEED)
    two = generate(["crane", "slate"], 50, 20, SEED)
    assert one.width == 5
    assert two.width == 10
    assert all(len(row) == one.width for row in one.x_train + one.x_test)
    assert all(len(row) == two.width for row in two.x_train + two.x_test)


def test_features_contain_only_valid_codes(dataset):
    for row in dataset.x_train + dataset.x_test:
        assert all(code in (-1, 0, 1, 2) for code in row)


# ---------------------------------------------------------------------------
# The critical guarantee: no leakage
# ---------------------------------------------------------------------------

def test_no_secret_appears_in_both_train_and_test(dataset):
    train_words = {dataset.vocab.word_at(i) for i in dataset.y_train}
    test_words = {dataset.vocab.word_at(i) for i in dataset.y_test}
    assert train_words & test_words == set(), "train/test secrets overlap -- leakage!"


def test_train_and_test_secret_sets_are_disjoint(dataset):
    train_secrets = {dataset.vocab.word_at(i) for i in dataset.y_train}
    test_secrets = {dataset.vocab.word_at(i) for i in dataset.y_test}
    assert train_secrets.isdisjoint(test_secrets)


def test_no_duplicate_secrets_within_train(dataset):
    assert len(set(dataset.y_train)) == len(dataset.y_train)


def test_no_duplicate_secrets_within_test(dataset):
    assert len(set(dataset.y_test)) == len(dataset.y_test)


# ---------------------------------------------------------------------------
# Row correctness: each row must come from its own secret
# ---------------------------------------------------------------------------

def test_every_row_matches_the_secret_its_label_points_to(dataset):
    for x, y in zip(dataset.x_train, dataset.y_train):
        secret = dataset.vocab.word_at(y)
        assert x == encode(_play_probes(secret, PROBES), len(PROBES))


def test_every_test_row_matches_the_secret_its_label_points_to(dataset):
    for x, y in zip(dataset.x_test, dataset.y_test):
        secret = dataset.vocab.word_at(y)
        assert x == encode(_play_probes(secret, PROBES), len(PROBES))


def test_labels_are_valid_vocabulary_indices(dataset):
    all_labels = dataset.y_train + dataset.y_test
    assert min(all_labels) >= 0
    assert max(all_labels) < len(load_answers())


# ---------------------------------------------------------------------------
# Determinism
# ---------------------------------------------------------------------------

def test_same_seed_produces_identical_data():
    a = generate(PROBES, 50, 20, SEED)
    b = generate(PROBES, 50, 20, SEED)
    assert a.x_train == b.x_train
    assert a.y_train == b.y_train
    assert a.x_test == b.x_test
    assert a.y_test == b.y_test


def test_different_seeds_produce_different_splits():
    a = generate(PROBES, 50, 20, 1)
    b = generate(PROBES, 50, 20, 2)
    assert a.y_train != b.y_train


# ---------------------------------------------------------------------------
# _play_probes
# ---------------------------------------------------------------------------

def test_play_probes_returns_a_guess_pattern_pair_per_probe():
    evidence = _play_probes("apple", ["crane", "slate"])
    assert len(evidence) == 2
    assert [guess for guess, _ in evidence] == ["crane", "slate"]
    assert all(len(pattern) == 5 for _, pattern in evidence)


def test_play_probes_uses_real_feedback():
    assert _play_probes("crane", ["crane"]) == [("crane", (2, 2, 2, 2, 2))]


def test_play_probes_is_pure():
    assert _play_probes("apple", PROBES) == _play_probes("apple", PROBES)


# ---------------------------------------------------------------------------
# _split_by_secret
# ---------------------------------------------------------------------------

def test_split_by_secret_is_disjoint_and_complete():
    answers = load_answers()
    train, test = _split_by_secret(answers, 100, SEED)
    assert len(train) == 100
    assert len(train) + len(test) == len(answers)
    assert set(train).isdisjoint(set(test))


def test_split_by_secret_is_reproducible():
    answers = load_answers()
    assert _split_by_secret(answers, 100, SEED) == _split_by_secret(answers, 100, SEED)


def test_split_by_secret_rejects_an_impossible_train_size():
    answers = load_answers()
    with pytest.raises(ValueError):
        _split_by_secret(answers, 0, SEED)
    with pytest.raises(ValueError):
        _split_by_secret(answers, len(answers), SEED)
    with pytest.raises(ValueError):
        _split_by_secret(answers, len(answers) + 1, SEED)


def test_split_by_secret_does_not_mutate_the_cached_answers():
    answers = load_answers()
    before = tuple(answers)
    _split_by_secret(answers, 100, SEED)
    assert tuple(load_answers()) == before
