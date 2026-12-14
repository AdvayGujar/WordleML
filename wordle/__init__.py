"""The Wordle game engine: rules, vocabulary, game loop, features, and datasets.

WHY A RE-EXPORTING PACKAGE: a notebook or an experiment should be able to write

    from wordle import feedback, feedback_table, load_answers, play_game_detailed

instead of remembering which internal module each name lives in. The submodules stay
importable, and the public names are listed in `__all__`.
"""

from wordle.dataset import (
    Dataset,
    evidence_for,
    generate,
    generate_class_complete,
    generate_variable,
    select_test_secrets,
    split_secrets,
)
from wordle.feedback import candidates_matching, feedback
from wordle.feedback_table import (
    PATTERN_COUNT,
    candidates_matching_fast,
    decode_pattern,
    feedback_code,
    feedback_table,
    pattern_code,
)
from wordle.features import (
    ALPHABET,
    GREEN_OFFSET,
    LETTER_STATES,
    NEVER,
    ONEHOT_BLOCK,
    COMPACT_BLOCK,
    ELIMINATED,
    PADDING,
    PRESENT,
    encode,
    encode_letter_state,
    encode_rounds,
    round_block_size,
)
from wordle.game import (
    GameResult,
    GameState,
    check_guess,
    play_game,
    play_game_detailed,
)
from wordle.vocabulary import Vocabulary, answers_vocab, load_answers, load_words

__all__ = [
    "ALPHABET",
    "COMPACT_BLOCK",
    "Dataset",
    "ELIMINATED",
    "GREEN_OFFSET",
    "GameResult",
    "GameState",
    "LETTER_STATES",
    "NEVER",
    "ONEHOT_BLOCK",
    "PADDING",
    "PATTERN_COUNT",
    "PRESENT",
    "Vocabulary",
    "answers_vocab",
    "candidates_matching",
    "candidates_matching_fast",
    "check_guess",
    "decode_pattern",
    "encode",
    "encode_letter_state",
    "encode_rounds",
    "evidence_for",
    "feedback",
    "feedback_code",
    "feedback_table",
    "generate",
    "generate_class_complete",
    "generate_variable",
    "load_answers",
    "load_words",
    "pattern_code",
    "play_game",
    "play_game_detailed",
    "round_block_size",
    "select_test_secrets",
    "split_secrets",
]
