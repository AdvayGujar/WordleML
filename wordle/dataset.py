"""Simulate games -> (X, y), with splits that cannot leak.

THE ONE RULE THIS MODULE EXISTS TO ENFORCE: if a secret appears in both train and test,
test accuracy is meaningless. The split is therefore by whole SECRET, never by row.

WHY THERE ARE THREE GENERATORS:

- `generate()`: fixed probes, colour-only rows. Simple, and a useful ablation.
- `generate_variable()`: varied guesses, letter-aware rows, disjoint train/test secrets.
  Use this for methods whose job is to predict a secret it has never seen (RL policies,
  candidate ranking, regression over games).
- `generate_class_complete()`: every class in train, fresh evidence in test. Use this for
  classification and clustering: a model over 2,315 classes cannot predict a class it was
  never shown, so holding out secrets would make top-1 accuracy identically zero.

Pick the generator that matches the question. Using the wrong split is not an error the
code can always catch -- the numbers still look plausible.
"""

from dataclasses import dataclass
from random import Random

from wordle.feedback import feedback
from wordle.features import (
    ALPHABET,
    LETTER_STATES,
    encode,
    encode_rounds,
    round_block_size,
)
from wordle.vocabulary import answers_vocab, load_answers

# The encoders a Dataset row can have been produced by. `width` needs to know which one,
# because the three have different width formulas.
ENCODINGS = ("colour", "rounds", "letter_state")

# How train/test were separated.
#   "secret"   - disjoint secrets (train classes and test classes differ)
#   "evidence" - all classes in train, fresh evidence in test (needed for a classifier)
SPLITS = ("secret", "evidence")


@dataclass
class Dataset:
    """Train/test features, labels, the label vocabulary, and the encoding recipe.

    WHY the recipe is stored: a dataset that does not describe its own width is a trap.
    The solver has to rebuild a feature vector for the model, and if it guessed the wrong
    max_rounds or letter mode the rows would have the wrong width -- or, worse, the right
    width with the wrong meaning. Storing the recipe makes the dataset self-describing.

    WHY split: "secret" means train and test secrets are disjoint; "evidence" means every
    class appears in train and test rows come from fresh evidence sequences.
    """

    x_train: list
    y_train: list
    x_test: list
    y_test: list
    vocab: object
    max_rounds: int = 0
    letter_mode: str = "compact"
    encoder: str = "rounds"
    split: str = "secret"

    @property
    def width(self):
        """Expected number of features per row, derived from the stored recipe.

        WHY: the solver asserts its rebuilt vectors against this before predicting. A
        train/solve width mismatch is the quiet failure mode so make the expected width
        computable instead of remembered.
        """
        if self.encoder == "colour":
            return 5 * self.max_rounds
        if self.encoder == "rounds":
            return self.max_rounds * round_block_size(self.letter_mode)
        if self.encoder == "letter_state":
            return len(ALPHABET) * LETTER_STATES
        raise ValueError("encoder must be one of %r, got %r" % (ENCODINGS, self.encoder))


def _play_probes(secret, probes):
    """Play a FIXED list of probes against one secret and return (probe, pattern) pairs.

    WHY: this is the fixed-probe generator's workhorse. `generate_variable()` deliberately
    does NOT use it -- fixed probes are exactly what causes a train/solve distribution
    shift when the solver picks its own guesses.
    """
    evidence = []

    for probe in probes:
        pattern = feedback(probe, secret)
        evidence.append((probe, pattern))

    return evidence


def _split_by_secret(answers, n_train, seed):
    """Split the answer list into disjoint train/test secrets.

    WHY THIS IS THE MOST IMPORTANT FUNCTION HERE: the split is by whole SECRET, never by
    row. If a secret appeared in both halves, the model would effectively be tested on
    words it had memorised and test accuracy would be meaningless. Every other guarantee
    in this file rests on this one.
    """
    if not 0 < n_train < len(answers):
        raise ValueError("n_train must be in (0, %d)" % len(answers))

    shuffled = list(answers)
    Random(seed).shuffle(shuffled)

    return shuffled[:n_train], shuffled[n_train:]


def generate(probes, n_train, n_test, seed=None):
    """Original generator: one row per secret, evidence from a FIXED probe list.

    WHY STILL HERE: it remains the simplest way to build a dataset, and it is the
    colour-only ablation. It is NOT what you want for a solver that supplies its own
    guesses at solve time -- see `generate_variable()` for the fix.
    """
    answers = load_answers()
    vocab = answers_vocab()

    train_secrets, test_secrets = _split_by_secret(answers, n_train, seed)
    test_secrets = test_secrets[:n_test]

    x_train, y_train = [], []
    for secret in train_secrets:
        evidence = _play_probes(secret, probes)
        x_train.append(encode(evidence, len(probes)))
        y_train.append(vocab.index_of(secret))

    x_test, y_test = [], []
    for secret in test_secrets:
        evidence = _play_probes(secret, probes)
        x_test.append(encode(evidence, len(probes)))
        y_test.append(vocab.index_of(secret))

    return Dataset(x_train, y_train, x_test, y_test, vocab, len(probes), "compact", "colour")


def _secret_rng(seed, secret_index):
    """A deterministic RNG for one secret.

    WHY PER-SECRET rather than one RNG for the whole run: it makes n rounds a PREFIX of
    n+1 rounds for the same secret. The 1-round dataset and the 5-round dataset then
    describe the same games, merely cut off earlier -- which is what makes "accuracy vs
    rounds of evidence" a fair comparison rather than five unrelated datasets.
    """
    return Random((seed if seed is not None else 0) * 1000003 + secret_index)


def _build_evidence(secret, rng, count, guess_picker):
    """Build `count` DISTINCT rounds of (guess, pattern) evidence against one secret.

    WHY evidence is built incrementally: a custom picker needs everything played so far
    to choose a sensible next guess. The default picker does not, but passing the growing
    list is what makes a consistent or on-policy picker possible.

    WHY the default draws uniformly from answers: it is simple, reproducible, and keeps
    the generator honest about what "random training evidence" means. A custom picker can
    close the gap to the solver's own distribution.

    WHY a real solver never repeats a guess: the solver masks words already played, so
    training evidence containing repeats would describe games it can never actually play.

    WHY the attempt limit: a picker that keeps returning the same word would otherwise
    loop here FOREVER, and an infinite loop during data generation looks like a hang
    rather than a bug in the picker. Fail loudly instead.
    """
    answers = load_answers()
    evidence = []
    seen = set()
    attempts = 0
    limit = 50 * count + 100

    while len(evidence) < count:
        attempts += 1

        if attempts > limit:
            raise ValueError(
                "guess_picker produced only %d distinct guess(es) but %d were needed; "
                "it must return distinct words (%d attempts)"
                % (len(evidence), count, attempts)
            )

        if guess_picker is None:
            guess = answers[rng.randrange(len(answers))]
        else:
            guess = guess_picker(len(evidence), rng, list(evidence))

        if guess in seen:
            continue

        seen.add(guess)
        evidence.append((guess, feedback(guess, secret)))

    return evidence


def generate_variable(n_rounds, n_train, n_test, seed=None, max_rounds=5,
                      letter_mode="compact", guess_picker=None):
    """Evidence from VARIED guesses, not fixed probes.

    WHY THIS EXISTS: `generate()` builds evidence from a fixed probe list, but a solver
    supplies its OWN guesses at solve time. Training on one and solving with the other
    asks the model about letter/colour combinations it never saw, accuracy collapses, and
    nothing in the code looks wrong. Drawing varied guesses puts the letter/colour
    combinations back inside the training space.

    WHY max_rounds: every row is padded to max_rounds * round_block_size(letter_mode), so
    one model can be asked at any point in the game. n_rounds controls how much evidence a
    given dataset contains -- the accuracy-vs-rounds comparison.

    WHY guess_picker: its signature is guess_picker(round_index, rng, evidence), where
    evidence is the [(guess, pattern), ...] list built so far. It lets you generate
    consistent or on-policy data later without changing this module.
    """
    if not 1 <= n_rounds <= max_rounds:
        raise ValueError("n_rounds must be in [1, %d], got %r" % (max_rounds, n_rounds))

    answers = load_answers()
    vocab = answers_vocab()

    train_secrets, test_secrets = _split_by_secret(answers, n_train, seed)
    test_secrets = test_secrets[:n_test]

    def encode_secrets(secrets):
        rows, labels = [], []

        for secret in secrets:
            index = vocab.index_of(secret)
            rng = _secret_rng(seed, index)
            evidence = _build_evidence(secret, rng, n_rounds, guess_picker)

            rows.append(encode_rounds(evidence, max_rounds, letter_mode))
            labels.append(index)

        return rows, labels

    x_train, y_train = encode_secrets(train_secrets)
    x_test, y_test = encode_secrets(test_secrets)

    return Dataset(x_train, y_train, x_test, y_test, vocab, max_rounds, letter_mode, "rounds")


def select_test_secrets(n_test, seed=None):
    """Pick the deterministic subset of secrets used as the class-complete test set.

    WHY the LAST n_test after shuffling: this is the same held-out tail `_split_by_secret`
    would have produced, so the test secrets stay stable if the protocol changes. They are
    still present in the class-complete TRAINING set (every class must be learnable); what
    is held out is the evidence sequence, not the word.
    """
    answers = load_answers()

    if not 0 <= n_test <= len(answers):
        raise ValueError("n_test must be in [0, %d]" % len(answers))

    shuffled = list(answers)
    Random(seed).shuffle(shuffled)

    return shuffled[len(shuffled) - n_test:]


def split_secrets(n_train, seed=None):
    """Public wrapper around `_split_by_secret` for callers outside this module.

    WHY: evaluation and the experiment runner need disjoint train/test secrets without
    reaching into a private helper. The guarantee is unchanged.
    """
    return _split_by_secret(load_answers(), n_train, seed)


def evidence_for(secret, n_rounds, seed=None, max_rounds=5, guess_picker=None):
    """Build n_rounds of (guess, pattern) evidence for one secret.

    WHY: callers that need raw evidence (a feature builder, a solver) should not duplicate
    the `_build_evidence` + `_secret_rng` plumbing. Using the same per-secret RNG keeps n
    rounds a prefix of n+1 rounds.
    """
    if not 1 <= n_rounds <= max_rounds:
        raise ValueError("n_rounds must be in [1, %d], got %r" % (max_rounds, n_rounds))

    index = answers_vocab().index_of(secret)
    return _build_evidence(secret, _secret_rng(seed, index), n_rounds, guess_picker)


def generate_class_complete(n_rounds, n_test, seed=None, max_rounds=5,
                            letter_mode="compact", guess_picker=None, test_seed=None):
    """Class-complete generator: every class in train, fresh evidence in test.

    WHY THIS REPLACES A SECRET-SPLIT FOR CLASSIFICATION: a model over 2,315 answer classes
    can only output classes it has learned. If 400 secrets were held out of training,
    every test label would be an unseen class and top-1 accuracy would be identically
    zero -- no matter how good the model is. So training covers ALL 2,315 secrets, and the
    test set asks the model to predict the same words from DIFFERENT evidence sequences.

    WHY the test rows use a different seed: they must be unseen examples, not copies of
    the training rows. The function raises if a test row is byte-identical to the training
    row for the same secret, because that would be leakage. Identical rows for DIFFERENT
    secrets are allowed (and are genuine Wordle ambiguity).

    WHY test_seed is separate: it lets the test evidence be regenerated/offset without
    changing the training rows. The default is seed + 1000.
    """
    if not 1 <= n_rounds <= max_rounds:
        raise ValueError("n_rounds must be in [1, %d], got %r" % (max_rounds, n_rounds))

    answers = load_answers()
    vocab = answers_vocab()
    test_secrets = select_test_secrets(n_test, seed)

    if test_seed is None:
        test_seed = (seed if seed is not None else 0) + 1000

    x_train, y_train = [], []
    train_row_by_label = {}

    for index, secret in enumerate(answers):
        rng = _secret_rng(seed, index)
        evidence = _build_evidence(secret, rng, n_rounds, guess_picker)
        row = encode_rounds(evidence, max_rounds, letter_mode)

        x_train.append(row)
        y_train.append(index)
        train_row_by_label[index] = tuple(row)

    x_test, y_test = [], []

    for secret in test_secrets:
        index = vocab.index_of(secret)
        rng = _secret_rng(test_seed, index)
        evidence = _build_evidence(secret, rng, n_rounds, guess_picker)
        row = encode_rounds(evidence, max_rounds, letter_mode)

        if tuple(row) == train_row_by_label[index]:
            raise ValueError(
                "test evidence for %r is identical to its training evidence; pass a "
                "different test_seed (currently %r)" % (secret, test_seed)
            )

        x_test.append(row)
        y_test.append(index)

    return Dataset(x_train, y_train, x_test, y_test, vocab, max_rounds, letter_mode,
                   "rounds", "evidence")
