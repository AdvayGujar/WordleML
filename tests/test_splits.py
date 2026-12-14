"""Tests for the evaluation split and its leakage guard."""

import pytest

from ml import config
from ml.splits import (
    assert_no_leakage,
    held_out_secrets,
    train_secrets,
    training_secrets,
    validation_secrets,
)
from wordle.dataset import select_test_secrets
from wordle.vocabulary import load_answers


def test_train_split_has_the_configured_size():
    assert len(train_secrets()) == config.N_TRAIN_SECRETS


def test_held_out_split_has_the_configured_size():
    assert len(held_out_secrets()) == config.N_TEST_SECRETS


def test_the_two_halves_are_disjoint_and_complete():
    train = set(train_secrets())
    test = set(held_out_secrets())
    assert train.isdisjoint(test)
    assert train | test == set(load_answers())


def test_split_is_deterministic():
    assert train_secrets() == train_secrets()
    assert held_out_secrets() == held_out_secrets()


def test_held_out_matches_the_class_complete_test_tail():
    """The evaluation set and the classification test set must be the same words."""
    assert held_out_secrets() == select_test_secrets(config.N_TEST_SECRETS, config.SEED)


def test_validation_is_a_slice_of_the_training_half():
    train = set(train_secrets())
    validation = validation_secrets()
    assert len(validation) == config.N_VALIDATION_SECRETS
    assert set(validation) <= train


def test_training_excludes_the_validation_slice():
    fit = training_secrets()
    validation = validation_secrets()
    assert len(fit) == config.N_TRAIN_SECRETS - config.N_VALIDATION_SECRETS
    assert set(fit).isdisjoint(set(validation))
    assert set(fit) | set(validation) == set(train_secrets())


def test_the_default_split_has_no_leakage():
    assert assert_no_leakage() is True


def test_overlapping_halves_are_rejected():
    with pytest.raises(ValueError, match="leak"):
        assert_no_leakage(train=["crane", "apple"], test=["apple", "slate"])


def test_duplicate_secrets_are_rejected():
    with pytest.raises(ValueError, match="duplicates"):
        assert_no_leakage(train=["crane", "crane"], test=["apple"])


def test_split_does_not_mutate_the_cached_answers():
    before = load_answers()
    train_secrets()
    held_out_secrets()
    assert load_answers() is before
