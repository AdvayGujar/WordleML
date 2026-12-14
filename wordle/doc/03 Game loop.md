---
tags: [engine, game]
---
# Game loop

## GameState

`GameState` holds the evidence for one game as a list of `(guess, pattern)` pairs in play
order. `add_guess()` appends one round.

`is_solved(secret)` is true only when the **most recent** guess equals the secret. Checking
the whole history would wrongly report "solved" after a later, non-matching guess. The
length check comes first, so an empty history returns `False`.

## Legality

`check_guess(guess)` rejects anything that is not a five-letter word in `data/words.txt`
with a `ValueError` that names the bad value. It returns the word on success.

The legal set is cached as a `frozenset`; rebuilding it from the 14,855-word tuple every
turn would dominate a few hundred games.

`feedback()` assumes a five-letter word. Without `check_guess`, an illegal guess would
produce meaningless colours and a confusing failure much later.

## play_game_detailed

```python
play_game_detailed(secret, game_picker, max_guesses=6) -> GameResult
```

For each of `max_guesses` turns:

1. Call `game_picker(game_state.guesses)`.
2. `check_guess` the returned word.
3. Compute `feedback(guess, secret)`.
4. Append `(guess, pattern)` to the state.
5. Stop and return a win if the last guess is the secret.

On a loss, `GameResult.guesses_used` is `0` and `history` still contains all
`max_guesses` rounds. `play_game()` returns just `guesses_used`, so a loss is `0` there
too. The evaluation harness converts that to `max_guesses` for the overall mean.

The picker never receives the secret; it sees only the growing history.

## Invariants

- A win stops the game immediately; no further guess is recorded.
- A loss records exactly `max_guesses` rounds.
- An illegal guess raises rather than producing junk feedback.
- `max_guesses < 1` raises.
- The secret must be a five-letter string (membership in the answer list is checked by the
  evaluation harness, not here).

Pinned by `tests/test_game.py`.
