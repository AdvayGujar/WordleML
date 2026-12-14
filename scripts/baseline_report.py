"""Measure the reference baselines on the held-out secrets.

Run from the repository root:

    python -m scripts.baseline_report
    python -m scripts.baseline_report --games 100
"""

import argparse

from ml import config
from ml.baselines import baseline_pickers
from ml.evaluation import evaluate_picker, first_guess_table, format_results_table
from ml.splits import held_out_secrets


def main():
    parser = argparse.ArgumentParser(description="Measure the reference baselines")
    parser.add_argument(
        "--games",
        type=int,
        default=config.N_TEST_SECRETS,
        help="how many held-out secrets to play (default: %(default)s)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=config.SEED,
        help="baseline RNG seed (default: %(default)s)",
    )
    arguments = parser.parse_args()

    if not 1 <= arguments.games <= config.N_TEST_SECRETS:
        parser.error("--games must be in [1, %d]" % config.N_TEST_SECRETS)

    secrets = held_out_secrets()[:arguments.games]
    print("held-out secrets: %d" % len(secrets))
    print()

    results = [
        evaluate_picker(picker, secrets, name=name)
        for name, picker in baseline_pickers(arguments.seed)
    ]

    print(format_results_table(results))
    print()

    bar = next(result for result in results if result.name == "random consistent")
    print("Opening guesses, random consistent:")
    print(first_guess_table(bar.first_guesses, limit=10))


if __name__ == "__main__":
    main()
