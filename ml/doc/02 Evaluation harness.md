---
tags: [protocol, evaluation]
---
# Evaluation harness

One harness, so a table row is comparable to every other row. A baseline measured by its
own script and a model measured by its training loop would differ in some invisible way --
a different max-guesses, a different secret set, a different definition of "average
guesses" -- and the table would compare two different experiments.

## The call

```python
evaluate_picker(picker, secrets=None, name=None, max_guesses=config.MAX_GUESSES)
```

- `picker(history)` returns a legal five-letter word. It never sees the secret.
- `secrets` defaults to `held_out_secrets()`; the safe case is the default.
- `name` defaults to the picker function's `__name__`.

`_check_secrets()` rejects an empty set, a duplicate secret, or a word that is not in
`data/answers.txt`. A typo in a secret would otherwise produce a plausible-looking loss.

The harness calls `play_game_detailed(secret, picker, max_guesses)` once per secret and
records a `GameRecord(secret, won, guesses_used, history)`.

## The score

`EvaluationResult` exposes:

| Property | Definition |
|---|---|
| `games_played` | Number of secrets |
| `wins` / `losses` | Won games / the rest |
| `win_rate` | `wins / games_played` |
| `mean_guesses_on_wins` | Mean `guesses_used` over won games only |
| `mean_guesses_all` | Mean over every game, with a loss counted as `max_guesses` |
| `guess_distribution` | Counts for turns 1..`max_guesses`; losses are not a turn |
| `first_guesses` | How often each opening word was used |

`mean_guesses_on_wins` must never be quoted alone: a policy that loses its hard games
looks better on it. `mean_guesses_all` is the honest number.

`summary()` is a one-line log string. `format_results_table(results)` produces the
Markdown table used in the README; `first_guess_table(counts)` formats the opener
histogram.

## Validation vs held-out

```python
evaluate_validation(picker, name=None, max_guesses=config.MAX_GUESSES)
```

scores on `validation_secrets()` and labels the result `"validation"` by default. Use it
for every tuning decision. The held-out set is read once, for the final table.

## What a result must include

Quote all four: win rate, mean guesses on wins, mean guesses overall, and the win
distribution. A number without the secret set and the command that produced it is not a
result.

Pinned by `tests/test_evaluation.py`.
