"""The one place where a guess picker is measured.

WHY A SINGLE HARNESS: a comparison table is only meaningful if every row was produced by
the same code, on the same secrets, with the same rules. A baseline measured by its own
script and a model measured by its training loop would differ in some invisible way -- a
different max-guesses, a different secret set, a different definition of "average guesses"
-- and the table would then be comparing two different experiments.

WHAT A PICKER IS: a callable that receives the evidence so far, as a list of
(guess, pattern) pairs, and returns the next guess word. It never sees the secret. Every
baseline, tree, regressor, or clustering strategy plugs into this one interface:

    def picker(history):
        return "crane"

A picker that returns a word outside the legal list fails loudly through `check_guess`;
it is not silently repaired.
"""

from dataclasses import dataclass
from statistics import mean

from ml import config
from ml.splits import held_out_secrets, validation_secrets
from wordle.game import play_game_detailed
from wordle.vocabulary import load_answers


@dataclass(frozen=True)
class GameRecord:
    """What happened in one game."""

    secret: str
    won: bool
    guesses_used: int
    history: tuple


@dataclass(frozen=True)
class EvaluationResult:
    """The score of one picker over one set of secrets."""

    name: str
    games: tuple
    max_guesses: int

    @property
    def games_played(self):
        return len(self.games)

    @property
    def wins(self):
        return sum(1 for game in self.games if game.won)

    @property
    def losses(self):
        return self.games_played - self.wins

    @property
    def win_rate(self):
        return self.wins / self.games_played if self.games else 0.0

    @property
    def mean_guesses_on_wins(self):
        """Average guesses over WON games only.

        WHY report both this and `mean_guesses_all`: a policy that loses its hard games
        looks better on this number alone, so it must never be quoted by itself.
        """
        values = [game.guesses_used for game in self.games if game.won]
        return mean(values) if values else 0.0

    @property
    def mean_guesses_all(self):
        """Average guesses over every game, counting a loss as a full max_guesses game."""
        if not self.games:
            return 0.0
        return mean(
            game.guesses_used if game.won else self.max_guesses
            for game in self.games
        )

    @property
    def guess_distribution(self):
        """How many games were won on turn 1, 2, ... max_guesses. Losses are not a turn."""
        distribution = {turn: 0 for turn in range(1, self.max_guesses + 1)}

        for game in self.games:
            if game.won:
                distribution[game.guesses_used] += 1

        return distribution

    @property
    def first_guesses(self):
        """How often each opening word was used."""
        counts = {}

        for game in self.games:
            if game.history:
                word = game.history[0][0]
                counts[word] = counts.get(word, 0) + 1

        return counts

    def summary(self):
        """A one-line summary, for logs."""
        return (
            "%s: %.1f%% win rate, %.2f guesses on wins, %.2f guesses overall"
            % (self.name, self.win_rate * 100, self.mean_guesses_on_wins, self.mean_guesses_all)
        )


def evaluate_picker(picker, secrets=None, name=None, max_guesses=config.MAX_GUESSES):
    """Play every secret with this picker and score the result.

    WHY secrets IS CHECKED AGAINST THE ANSWER LIST: a typo in a secret would otherwise
    produce a plausible-looking loss and send someone debugging their model. The answer
    list is the set of words a Wordle secret can actually be.

    WHY the held-out secrets are the default: the common case should be the safe one. A
    caller who forgets to pass `secrets` gets the reserved evaluation set, not the
    training set.
    """
    secrets = held_out_secrets() if secrets is None else list(secrets)
    _check_secrets(secrets)

    if name is None:
        name = getattr(picker, "__name__", "picker")

    games = []

    for secret in secrets:
        result = play_game_detailed(secret, picker, max_guesses)
        games.append(
            GameRecord(
                secret=secret,
                won=result.won,
                guesses_used=result.guesses_used,
                history=tuple(result.history),
            )
        )

    return EvaluationResult(
        name=name,
        games=tuple(games),
        max_guesses=max_guesses,
    )


def evaluate_validation(picker, name=None, max_guesses=config.MAX_GUESSES):
    """Score a picker on the validation slice of the training secrets.

    WHY A SEPARATE FUNCTION: the validation secrets are training secrets, so experiments
    must not accidentally reserve them for a final table. Keeping the call explicit makes
    the intent readable.
    """
    return evaluate_picker(
        picker,
        validation_secrets(),
        name="validation" if name is None else name,
        max_guesses=max_guesses,
    )


def format_results_table(results):
    """Format a list of EvaluationResults as a Markdown table.

    WHY THE DISTRIBUTION IS A COLUMN: two policies can share a win rate and differ
    entirely in *when* they win. Putting the distribution beside the win rate stops a
    reader from comparing the wrong thing.
    """
    header = (
        "| Picker | Win rate | Mean guesses (wins) | Mean guesses (all) | Wins by turn |"
    )
    divider = "|---|---|---|---|---|"

    lines = [header, divider]

    for result in results:
        distribution = ", ".join(
            "%d:%d" % (turn, count)
            for turn, count in sorted(result.guess_distribution.items())
            if count
        )
        lines.append(
            "| %s | %.1f%% | %.2f | %.2f | %s |"
            % (
                result.name,
                result.win_rate * 100,
                result.mean_guesses_on_wins,
                result.mean_guesses_all,
                distribution or "-",
            )
        )

    return "\n".join(lines)


def first_guess_table(counts, limit=10):
    """Format an opening-guess histogram as a Markdown table of the most used openers."""
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit]

    lines = ["| Opening guess | Times used |", "|---|---|"]
    for word, count in ranked:
        lines.append("| %s | %d |" % (word, count))

    return "\n".join(lines)


def _check_secrets(secrets):
    """Reject an empty set, a duplicate secret, or a word that cannot be a secret.

    WHY duplicates matter: they silently weight one game twice and change every mean.
    """
    if not secrets:
        raise ValueError("secrets must contain at least one answer word")

    answers = set(load_answers())

    if len(set(secrets)) != len(secrets):
        raise ValueError("secrets must not contain duplicates")

    for secret in secrets:
        if not isinstance(secret, str) or secret not in answers:
            raise ValueError(
                "secret %r is not an answer word; evaluation secrets must come from data/answers.txt"
                % (secret,)
            )
