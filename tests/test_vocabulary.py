"""Tests for vocabulary.py -- word lists and the word <-> index mapping."""

import pytest

from wordle.vocabulary import Vocabulary, answers_vocab, load_answers, load_words


def test_load_words_returns_the_full_legal_guess_list():
    assert len(load_words()) == 14855


def test_load_answers_returns_the_possible_secrets():
    assert len(load_answers()) == 2315


def test_every_answer_is_also_a_legal_guess():
    assert set(load_answers()).issubset(set(load_words()))


def test_all_words_are_lowercase_and_five_letters():
    for word in load_words():
        assert len(word) == 5
        assert word.islower()


def test_loads_are_cached_to_the_same_object():
    assert load_words() is load_words()
    assert load_answers() is load_answers()


def test_answers_vocab_is_cached():
    assert answers_vocab() is answers_vocab()


def test_vocab_index_round_trips():
    vocab = answers_vocab()
    for i in (0, 1, 100, len(vocab.words) - 1):
        assert vocab.index_of(vocab.word_at(i)) == i


def test_vocab_covers_every_answer_exactly_once():
    vocab = answers_vocab()
    assert len(vocab.words) == len(load_answers())
    assert len(vocab.index) == len(load_answers())
    assert set(vocab.index) == set(load_answers())


def test_known_first_answer():
    vocab = answers_vocab()
    assert vocab.word_at(0) == "aback"
    assert vocab.index_of("aback") == 0


def test_vocab_is_frozen_against_attribute_rebinding():
    vocab = answers_vocab()
    with pytest.raises(Exception):
        vocab.words = ("nope",)


def test_vocabulary_can_be_built_over_an_arbitrary_word_list():
    vocab = Vocabulary(words=("apple", "crane"), index={"apple": 0, "crane": 1})
    assert vocab.index_of("crane") == 1
    assert vocab.word_at(0) == "apple"
