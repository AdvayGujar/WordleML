---
tags: [research, information-theory, prior-art]
---
# 3Blue1Brown -- Opener correction

**Video:** [Oh, wait, actually the best Wordle opener is not "crane"...](https://www.youtube.com/watch?v=fRed0Xmc2Wg)
(10:52)

A follow-up to [[research/3Blue1Brown - Solving Wordle]]. The information-theory lesson is
unchanged; one result is. The numbers below are the on-screen table at 08:30.

## The bug

The optimized feedback function mishandled repeated letters. Example: guess `SPEED`,
answer `ABIDE`.

- The answer has one `E`.
- The first `E` in the guess is yellow; the second is grey.
- If the answer had two `E`s, such as `ERASE`, both `E`s would be yellow.

The function was a speed optimization. The correct rule is the green-first, yellow-second
pass; precomputing all patterns is the real speedup, so the shortcut was unnecessary. The
bug affected a small fraction of cases, mostly words with repeated letters, but it changed
the opener analysis.

This project's `feedback()` is the reference for that rule and `feedback_table()` is
cross-checked against it in the tests, so the same class of bug is already guarded.

## Corrected one-step ranking

Uniform prior over the 2,315 answers; every legal guess scored by expected information:

| Rank | Word | $E[I]$ |
|---|---|---|
| 1 | `soare` | 5.89 |
| 2 | `roate` | 5.88 |
| 3 | `raise` | 5.88 |
| 4 | `raile` | 5.87 |
| 5 | `reast` | 5.87 |
| 6 | `slate` | 5.86 |
| 7 | `crate` | 5.83 |
| 8 | `salet` | 5.83 |
| 9 | `irate` | 5.83 |
| 10 | `trace` | 5.83 |

`soare` is an archaic variant of "soar", a young hawk. The main video's uniform-over-12,972
ranking had `tares` first; the prior changes the ranking.

## Corrected two-step ranking

For each first guess, take the best second guess for every pattern and average its
information, weighted by the pattern probabilities:

| Rank | Word | First step | Second step | Total |
|---|---|---|---|---|
| 1 | `slane` | 5.77 | 4.27 | 10.04 |
| 2 | `slate` | 5.86 | 4.18 | 10.03 |
| 3 | `salet` | 5.83 | 4.18 | 10.02 |
| 4 | `trace` | 5.83 | 4.18 | 10.01 |
| 5 | `crate` | 5.83 | 4.18 | 10.01 |
| 6 | `reast` | 5.87 | 4.14 | 10.01 |
| 7 | `carle` | 5.77 | 4.24 | 10.01 |
| 8 | `roast` | 5.65 | 4.35 | 10.00 |
| 9 | `torse` | 5.72 | 4.27 | 10.00 |
| 10 | `carse` | 5.77 | 4.23 | 10.00 |

`soare` falls to 14th on this metric. `slane` is a turf-cutting spade. The top of the list
is a very tight race: 10.04 down to 9.99 bits across fifteen candidates.

## Corrected full-game result

Simulating all 2,315 games for the top 250 candidates gives the lowest average scores:

| Rank | Opener | Average score |
|---|---|---|
| 1 | `salet` | 3.433 |
| 2 | `crate` | 3.434 |
| 3 | `trace` | 3.435 |
| 4 | `slate` | 3.436 |
| 5 | `reast` | 3.438 |
| 6 | `crane` | 3.438 |
| 7 | `slane` | 3.439 |
| 8 | `slant` | 3.440 |
| 9 | `carte` | 3.441 |
| 10 | `carle` | 3.443 |

`salet` is a light medieval helmet (some captions render it "Salé"). It wins by a
thousandth of a guess: the top three are within 0.002. `crate` and `trace` are real Wordle
answers, so they have the advantage of a possible hole-in-one; `salet` is not, so it cannot
win on turn 1. The main video's `crane` was an artifact of the bug; here it sits sixth,
0.005 behind.

## Lessons

- **One-step entropy is a heuristic.** The one-step leader (`soare`) is not the two-step
  leader (`slane`) and not the full-game leader (`salet`). Deeper search reorders the list.
- **The "best opener" is overfit** to the official answer list and the prior. If the list
  changes, the result changes.
- **The differences are tiny.** The top ten are separated by about 0.01 guesses. The
  transferable lesson is the method, not the word.
- **Human play is different.** We do not memorise the list or run exhaustive searches; we
  use vowel/letter intuition.
- The video points to Jonathan Olson's blog post for more exploration of optimal follow-up
  guesses.

## Timestamps

- 00:00 -- the bug
- 00:30 -- `SPEED` / `ABIDE` colouring
- 02:53 -- the corrected result
- 04:30 -- `crane` tree and pattern probabilities
- 05:30 -- one-step leader `soare`
- 06:00 -- computing the two-step tree
- 07:30 -- 2,315 games, top 250 candidates
- 08:30 -- final tables: one step, two steps, lowest average score
- 09:20 -- overfitting to the answer list; "probably not the best for us"
