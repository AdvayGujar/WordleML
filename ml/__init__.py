"""The experiment package: splits, the evaluation harness, and reference pickers.

WHY A SEPARATE PACKAGE FROM `wordle`: the engine is the game. This package is the
experiment protocol -- which secrets are held out, how a picker is scored, and which
baselines a new method must beat. Algorithms go in new modules here.
"""

from ml.baselines import (
    baseline_pickers,
    fixed_opener_random,
    fixed_word,
    random_consistent,
    random_legal,
)
from ml.evaluation import (
    EvaluationResult,
    GameRecord,
    evaluate_picker,
    evaluate_validation,
    first_guess_table,
    format_results_table,
)
from ml.splits import (
    assert_no_leakage,
    held_out_secrets,
    train_secrets,
    training_secrets,
    validation_secrets,
)

__all__ = [
    "EvaluationResult",
    "GameRecord",
    "assert_no_leakage",
    "baseline_pickers",
    "evaluate_picker",
    "evaluate_validation",
    "fixed_opener_random",
    "fixed_word",
    "first_guess_table",
    "format_results_table",
    "held_out_secrets",
    "random_consistent",
    "random_legal",
    "train_secrets",
    "training_secrets",
    "validation_secrets",
]
