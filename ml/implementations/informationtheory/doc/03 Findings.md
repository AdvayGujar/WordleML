---
tags: [findings, information-theory]
---
# Findings

## First-guess entropy (uniform over the other 14,854 words)

Command:

```bash
.venv/bin/python -m ml.implementations.informationtheory.first_guess_entropy
```

Top 5 of the 14,855 legal guesses:

| Rank | Word | Entropy (bits) |
|---|---|---|
| 1 | `tares` | 6.158761 |
| 2 | `lares` | 6.114175 |
| 3 | `rales` | 6.096211 |
| 4 | `rates` | 6.083441 |
| 5 | `ranes` | 6.076178 |

## Validation

Run through `ml.evaluation.evaluate_validation(entropy_picker)` on the 200 validation
secrets. The picker opened with `tares` in every game.

| Date | Command | Secrets | Win rate | Mean guesses (wins) | Mean guesses (all) | Wins by turn | Change |
|---|---|---|---|---|---|---|---|
| 2026-12-17 | `evaluate_validation(entropy_picker)` | 200 validation | 97.5% | 4.19 | 4.24 | 2:6, 3:36, 4:87, 5:46, 6:20 | initial |

## Held-out

Run once after the vectorised/cached implementation and tests were frozen, through
`ml.evaluation.evaluate_picker(entropy_picker)` on the default 400 held-out secrets. No
hyper-parameter or code choice was made from this table.

| Date | Command | Secrets | Win rate | Mean guesses (wins) | Mean guesses (all) | Wins by turn | Change |
|---|---|---|---|---|---|---|---|
| 2026-12-17 | `evaluate_picker(entropy_picker)` | 400 held-out | 95.0% | 4.21 | 4.29 | 2:3, 3:71, 4:185, 5:87, 6:34 | final, reported once |

The picker opened with `tares` in all 400 games. Runtime in this environment with caching:
about 18.9 s for the first-guess entropy ranking, 28 s for validation, and 36 s for the
held-out run.

## All 14,855-word benchmark

Every word in `data/words.txt` was used once as the secret (not just the 2,315 answers),
with the greedy entropy solver choosing every guess. This is recorded in the test suite as
`tests/test_informationtheory_all_words.py`; the information-theory code was not changed
for the benchmark.

- Wins: 13,449; losses: 1,406; win rate: **90.54%** (13,449 / 14,855).
- Mean attempts on wins: **4.264**.
- Mean attempts overall (a loss counts as 6): **4.428**.

| Attempts | Games | Share |
|---|---:|---:|
| 1 | 1 | 0.01% |
| 2 | 213 | 1.43% |
| 3 | 2,572 | 17.31% |
| 4 | 5,633 | 37.92% |
| 5 | 3,506 | 23.60% |
| 6 | 1,524 | 10.26% |
| Loss | 1,406 | 9.47% |

## What failed

None in the implemented solver.
