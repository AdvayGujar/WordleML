"""Reference pickers that any new method has to beat.

Every picker here uses the same interface as a learned method: it receives the evidence
so far and returns a word. The comparison is therefore between STRATEGIES, not between
different harnesses.

THE BAR IS "RANDOM CONSISTENT", NOT "RANDOM": choosing uniformly among the candidates
still consistent with the feedback already wins almost every game. Any claimed improvement
has to be measured against that. A policy that ignores the feedback is included as an
ablation, not as the baseline.

WHY THE PICKERS AVOID REPEATING A GUESS: a real solver masks words already played.
Repeating a guess wastes a turn for no information and would make the ablation look worse
for the wrong reason.
"""

from random import Random

from wordle.feedback_table import candidates_matching_fast
from wordle.game import check_guess
from wordle.vocabulary import load_answers, load_words


def random_legal(seed=0):
    """Uniform choice among all legal guesses not yet played.

    WHY THIS IS AN ABLATION: it ignores the feedback entirely. It is here to show what
    the rules alone are worth, not to be the bar a model must beat.
    """
    rng = Random(seed)
    words = load_words()

    def picker(history):
        played = {guess for guess, _ in history}
        available = [word for word in words if word not in played]

        if not available:
            raise RuntimeError("random_legal ran out of unplayed legal words")

        return rng.choice(available)

    return picker


def random_consistent(seed=0):
    """Uniform choice among the ANSWER words consistent with the evidence.

    WHY THIS IS THE BAR: it uses the same information and the same rules a model gets,
    and it wins nearly every game. A model that cannot beat it has learned nothing useful
    about strategy.
    """
    rng = Random(seed)

    def picker(history):
        candidates = candidates_matching_fast(history)
        played = {guess for guess, _ in history}
        available = [word for word in candidates if word not in played]

        if not available:
            # The secret itself is always consistent and unplayed until the game is won,
            # so an empty set means the evidence was impossible or already solved.
            raise RuntimeError(
                "random_consistent found no unplayed candidate; "
                "the evidence is inconsistent with every answer"
            )

        return rng.choice(available)

    return picker


def fixed_word(word):
    """Always guess the same word. The control: it never adapts."""
    check_guess(word)

    def picker(history):
        return word

    return picker


def fixed_opener_random(opener, seed=0):
    """One chosen opening word, then random consistent guessing.

    WHY: it isolates the value of the OPENING move. If a learned method beats this, it has
    learned more than "open well"; if it does not, the opener is the whole story.
    """
    check_guess(opener)
    follower = random_consistent(seed)

    def picker(history):
        if not history:
            return opener
        return follower(history)

    return picker


def baseline_pickers(seed=0):
    """Every baseline, in the order a results table should list them.

    WHY A SINGLE LIST: the script that produces the baseline table and the README that
    describes it must not be able to disagree about which baselines exist.
    """
    return [
        ("random consistent", random_consistent(seed)),
        ("random consistent, opener 'crane'", fixed_opener_random("crane", seed + 1)),
        ("random legal (no feedback)", random_legal(seed + 2)),
        ("fixed word 'crane'", fixed_word("crane")),
    ]


__all__ = [
    "baseline_pickers",
    "fixed_opener_random",
    "fixed_word",
    "random_consistent",
    "random_legal",
]
