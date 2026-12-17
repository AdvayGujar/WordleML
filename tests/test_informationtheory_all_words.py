"""All-words benchmark for the greedy entropy solver.

WHY A TREE WALK: playing all 14,855 games independently repeats the same cached solver
choices and feedback filtering. Walking the viable partitions visits each distinct game
state once while using the same `best_guess` choice the picker makes.
"""

from collections import defaultdict

import pytest

from ml import config
from ml.implementations.informationtheory import best_guess
from wordle.feedback import feedback
from wordle.vocabulary import load_words

ALL_GREEN = (2, 2, 2, 2, 2)
EXPECTED_DISTRIBUTION = {1: 1, 2: 213, 3: 2572, 4: 5633, 5: 3506, 6: 1524}
EXPECTED_LOSSES = 1406


def _walk(viable, turn, distribution, losses):
    guess = best_guess(viable)
    buckets = defaultdict(list)
    for secret in viable:
        buckets[feedback(guess, secret)].append(secret)

    distribution[turn] += len(buckets.pop(ALL_GREEN, ()))
    remaining = [tuple(group) for group in buckets.values()]

    if turn == config.MAX_GUESSES:
        return losses + sum(len(group) for group in remaining)

    for group in remaining:
        if len(group) == 1:
            distribution[turn + 1] += 1
        else:
            losses = _walk(group, turn + 1, distribution, losses)
    return losses


@pytest.mark.timeout(60)
def test_greedy_entropy_over_all_14855_legal_secrets():
    words = load_words()
    distribution = {turn: 0 for turn in range(1, config.MAX_GUESSES + 1)}
    losses = _walk(tuple(words), 1, distribution, 0)

    wins = sum(distribution.values())
    assert len(words) == 14855
    assert wins == 13449
    assert losses == EXPECTED_LOSSES
    assert distribution == EXPECTED_DISTRIBUTION

    guesses_on_wins = sum(turn * count for turn, count in distribution.items())
    assert wins / len(words) == pytest.approx(13449 / 14855)
    assert guesses_on_wins / wins == pytest.approx(4.264183, abs=1e-6)
    assert (
        guesses_on_wins + config.MAX_GUESSES * losses
    ) / len(words) == pytest.approx(4.428475, abs=1e-6)
