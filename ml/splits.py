"""The train / validation / held-out split of the answer list.

WHY THIS EXISTS: the only thing standing between a real held-out evaluation and a fake
one is whether the evaluated secrets can ever appear during training. That is a one-line
property of the secret list, and it is far too important to leave implicit.

WHY IT REUSES THE CORE SPLIT: `wordle.dataset.split_secrets` already splits by whole
SECRET and is already tested. A second split protocol here would be a second definition
of "held out", and the two would drift apart.

The split is deterministic: the same seed always produces the same 1,915 training secrets
and the same 400 held-out secrets, so every algorithm and every rerun is evaluated on
exactly the same words. The held-out tail also matches `select_test_secrets(400, SEED)`,
which is what the class-complete dataset uses.
"""

from functools import cache

from ml import config
from wordle.dataset import split_secrets


@cache
def _split():
    return split_secrets(config.N_TRAIN_SECRETS, config.SEED)


def train_secrets():
    """The secrets an algorithm is allowed to see during training or tuning."""
    return list(_split()[0])


def held_out_secrets():
    """The secrets reserved for the final measurement. Read them once, for the table."""
    return list(_split()[1])


def training_secrets():
    """The secrets actually used to fit: the training half minus the validation slice."""
    return train_secrets()[:-config.N_VALIDATION_SECRETS]


def validation_secrets():
    """The validation slice: training secrets deliberately not fitted on.

    WHY A SLICE OF THE TRAINING HALF: the held-out 400 may be read once, for the final
    table. Hyper-parameters, the learning curve, and the decision to stop all have to be
    decided on something else, or the final number is a number that was tuned on the test
    set.
    """
    return train_secrets()[-config.N_VALIDATION_SECRETS:]


def assert_no_leakage(train=None, test=None):
    """Raise if the two halves overlap, contain duplicates, or are the wrong size.

    WHY AN ASSERTION AND NOT A COMMENT: the leak this guards against is invisible in the
    results -- a contaminated run looks exactly like a good one. Call it at the top of an
    experiment that builds its own split.
    """
    using_defaults = train is None and test is None
    train = train_secrets() if train is None else list(train)
    test = held_out_secrets() if test is None else list(test)

    if using_defaults:
        if len(train) != config.N_TRAIN_SECRETS:
            raise ValueError(
                "expected %d training secrets, got %d"
                % (config.N_TRAIN_SECRETS, len(train))
            )

        if len(test) != config.N_TEST_SECRETS:
            raise ValueError(
                "expected %d held-out secrets, got %d"
                % (config.N_TEST_SECRETS, len(test))
            )

    if len(set(train)) != len(train):
        raise ValueError("training secrets contain duplicates")

    if len(set(test)) != len(test):
        raise ValueError("held-out secrets contain duplicates")

    overlap = set(train) & set(test)
    if overlap:
        raise ValueError(
            "leak: %d secret(s) are in both halves, e.g. %r"
            % (len(overlap), sorted(overlap)[0])
        )

    return True
