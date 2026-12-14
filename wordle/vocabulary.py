"""The two word lists, and the word <-> index mapping used as labels.

WHY TWO LISTS: Wordle accepts 14,855 legal guesses but only 2,315 of them can be the
secret. The answers are the label space and the candidate set; the legal words are
what the game will accept as a guess. Guessing an answer is always legal.
"""

from dataclasses import dataclass
from functools import cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


@dataclass(frozen=True)
class Vocabulary:
    """An ordered word list plus its reverse index.

    Frozen so a caller cannot silently replace the cached word list and leave the
    index describing different words.
    """

    words: tuple
    index: dict

    def index_of(self, word):
        return self.index[word]

    def word_at(self, index):
        return self.words[index]


def _read(name):
    with open(DATA_DIR / name) as handle:
        return tuple(line.strip() for line in handle if line.strip())


@cache
def load_words():
    """All 14,855 words the game accepts as guesses."""
    return _read("words.txt")


@cache
def load_answers():
    """All 2,315 words that can be the secret."""
    return _read("answers.txt")


@cache
def answers_vocab():
    """The answer list with its label index.

    WHY CACHED: every dataset row and every evaluation needs the same mapping, and
    rebuilding a 2,315-entry dict per game would be pure waste.
    """
    answers = load_answers()
    return Vocabulary(words=answers, index={word: i for i, word in enumerate(answers)})
