---
tags: [research, information-theory, design]
---
# Notes for our implementation

Design notes from the two videos, not code. The implementation itself is not started.

## What our protocol changes

| Thing | 3Blue1Brown | This project |
|---|---|---|
| Answers | 2,315, uniform in the final analysis | 2,315, uniform; the harness secret distribution |
| Legal guesses | 12,972 | 14,855 |
| Score | His simulation can exceed six | Capped at six; a loss counts as six |
| Opener choice | Uses all 2,315 answers | Must come from `training_secrets()` / `validation_secrets()`; the held-out 400 are read once |
| Bar | His own solver versions | `random_consistent`: 97.8% wins, 4.09 mean guesses on the held-out 400 |

The last row is the big one. 3b1b deliberately overfits the opener analysis to the full
answer list. We cannot: choosing an opener, a prior, or a hyper-parameter on the held-out
400 would leak the final test set. Any such choice must be made on the training half, with
the 200-secret validation slice as the tuning signal.

## What to borrow

- The pattern partition: for a guess, group the candidate secrets by feedback and compute
  the expected information of that distribution.
- The distinction between the expected information of a guess and the remaining uncertainty
  of the posterior.
- The score-aware endgame. Pure information is not the objective; a likely answer can be a
  better guess than an information-rich obscure word.
- The greedy vs deeper-search lesson. One-step entropy is a heuristic; measure it against
  the harness, do not assume it is optimal.
- The `2^H` intuition: entropy in bits is an effective number of equally likely candidates.

## What not to copy

- **The repeated-letter bug.** Our `feedback()` is the reference and `feedback_table()` is
  cross-checked against it. Do not write a faster pattern function without the same
  cross-check.
- **The word-frequency prior as the truth.** In our harness the secrets are uniform over
  the 2,315 answers. A frequency prior is an ablation, not the protocol distribution.
- **The opener claims.** The main video's `crane` was an artifact of the bug; the corrected
  leader is `salet` by a thousandth of a guess. The method is the point.
- **His average scores.** Different word list, prior, endgame, and loss handling. Only
  numbers from `ml.evaluation.evaluate_picker` are comparable.

## Book-first mapping

The implementation's `01 Math.md` is not written yet. It must come from Zaki & Meira before
any code:

- Entropy $H(X) = -\sum_x p(x)\log_2 p(x)$ and information gain: **Ch 19 §19.2, p. 487**.
- Bayes' rule and the posterior over candidates: **Ch 18 §18.1, p. 469**.
- Expectation and probability: **Ch 1-2**.
- If we fit a score curve from uncertainty to expected guesses: regression, **Ch 23,
  p. 589**. The feature and target design would be ours, but the fitting math is the book's.
- The actual equations, symbols, and pages go in `01 Math.md`; record the exact page the
  equation appears on, not just the section start.

The video notes are prior art. They use the same standard Shannon definitions, but the
implementation citation is the book.

## Open questions

- Rank all 14,855 legal guesses, or only the 2,315 answers? The feedback table covers
  answers; non-answer guesses fall through to the slow path. Measure the upside before
  paying the cost.
- One-step entropy only, or a bounded two-step lookahead on the top candidates? Two-step is
  the difference between `soare` and `slane` in the video, but it is expensive.
- What endgame rule replaces the fitted score curve? A simple expected-score heuristic or a
  win-probability tie-break may be enough.
- How to break ties deterministically so a rerun reproduces the same games.
- Does a frequency prior beat the uniform prior on validation? It is an ablation, not the
  default.
