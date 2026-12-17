---
tags: [research, information-theory, prior-art]
---
# 3Blue1Brown -- Solving Wordle using information theory

**Video:** [Solving Wordle using information theory](https://www.youtube.com/watch?v=v68zYyaEmEA)
(30:38, Grant Sanderson)

A worked introduction to entropy through Wordle. This note is a summary, not a transcript.
The on-screen values below were read from the video frames. It is prior art for the
implementation, not the source of the implementation's math; the book mapping is in
[[research/Notes for our implementation]].

## The game and the word lists

- Six guesses, five letters, three colours per position: $3^5 = 243$ possible feedback
  patterns.
- **12,972 allowed guesses** and **2,315 possible answers** (on-screen at 04:00). This
  project has 14,855 legal guesses and the same 2,315 answers.
- The official answer list is visible in the site's source, so using it is overfitting to
  the test set. 3b1b first builds a solver that avoids the list, using English word
  frequencies instead. He then deliberately uses the list for the "best possible score"
  analysis.

## Information

An observation with probability $p$ carries

$$I(p) = \log_2 \frac{1}{p} = -\log_2 p$$

bits. One bit halves the space of possibilities, two bits quarter it, three bits cut it to
an eighth, and so on. Bits add when independent observations compose; probabilities
multiply. That is why the logarithm appears.

## Entropy

Entropy is the expected information of a distribution:

$$H(X) = \sum_x p(x)\,I(p(x)) = -\sum_x p(x)\log_2 p(x).$$

It measures two things at once:

- how flat the distribution is -- closer to uniform means higher entropy;
- how many outcomes are effectively in play -- for a uniform distribution over $N$
  outcomes, $H = \log_2 N$.

So $2^H$ is an "effective number of equally likely outcomes". With 243 patterns, the
maximum possible entropy is $\log_2 243 \approx 7.92$ bits (shown on screen at 13:00).

## Two different entropies in the game

### 1. The expected information of a guess

For a guess $g$, let $P(p \mid g)$ be the probability of seeing feedback pattern $p$ under
the current prior over secrets:

$$P(p \mid g) = \sum_{s:\ \mathrm{feedback}(g,s)=p} P(s).$$

The expected information from the guess is the entropy of that pattern distribution:

$$H(\text{pattern} \mid g) = -\sum_p P(p \mid g)\log_2 P(p \mid g).$$

This is the number the video shows as a guess's "entropy". It is largest when the feedback
is hard to predict, because an unpredictable observation teaches you the most.

### 2. The remaining uncertainty after feedback

After seeing pattern $p$, the posterior over secrets is the prior restricted to the bucket
and renormalised:

$$P(s \mid p,g) \propto P(s)\,\mathbf{1}[\mathrm{feedback}(g,s)=p].$$

The remaining uncertainty is the entropy of that posterior:

$$H(S \mid p,g) = -\sum_s P(s \mid p,g)\log_2 P(s \mid p,g).$$

With a uniform prior this is simply $\log_2(\text{number of consistent answers})$. With a
non-uniform prior it can be much smaller than $\log_2(\text{matches})$. The video's
16-match example has four words at $p = 0.247$ and twelve at $p = 0.001$, giving about
2.11 bits, not $\log_2 16 = 4$ bits.

### Bridge to the book

Because the feedback is deterministic given the secret and the guess,
$H(\text{pattern} \mid S) = 0$, so

$$H(S) - H(S \mid \text{pattern}) = H(\text{pattern}) = I(S;\text{pattern}).$$

A guess is a 243-way split of the candidate set, and maximising the expected information is
the same criterion as information gain in a decision-tree split. The implementation's
`01 Math.md` will cite Zaki & Meira Ch 19 §19.2 for this; the video is the motivation.

## Version 1: uniform prior over the lexicon

- Prior: every one of the 12,972 legal words is equally likely to be the answer.
- At each turn, compute $H(\text{pattern} \mid g)$ for every legal guess and pick the
  maximum.
- No endgame correction: keep maximising information until one candidate remains.
- Initial uncertainty: 13.66 bits ($2^{13.66} \approx 12{,}972$).
- One-step top picks: `tares` 6.19, `lares` 6.15, `rales` 6.11, `rates` 6.10, `teras`
  6.08, `nares` 6.07, `soare` 6.06, `tales` 6.05, `reais` 6.05, `tears` 6.03, `arles`
  6.03, `tores` 6.02, `salet` 6.02.
- Concrete distributions: `WEARY` has 4.90 bits, `SLATE` 5.87 bits. For `WEARY`, a
  58-match pattern has $p = 58/12972 = 0.0045$, a 273-match pattern has $p = 0.0210$, and
  a 489-match pattern has $p = 0.0377$.
- Average over all 2,315 answers: **4.124 guesses**.

## Version 2: word-frequency prior and a score-aware endgame

- Prior: word frequencies from Google Books Ngram (via Mathematica), sorted and mapped
  through the sigmoid

  $$\sigma(x) = \frac{1}{1+e^{-x}}$$

  to a probability of being an answer. Examples: `which` maps to 0.002061, `braid` to
  0.000002. The cut-off and width were chosen by eye.
- Entropy now uses the non-uniform prior. The remaining-uncertainty number is no longer
  just $\log_2(\text{matches})$: one state has 526 matches but 8.02 bits, about 259
  effective candidates, because many matches are very unlikely.
- Endgame: pure information is not the same as minimising guesses. A likely answer can be a
  better guess than an information-rich obscure word. He fits an empirical function
  $f(\text{uncertainty bits}) \to \text{expected additional guesses}$ from version 1 games.
  The on-screen expected-score expression for guessing `words` is

  $$E[\text{Score}] = 0.58 \cdot 4 + (1-0.58)\cdot\left(1 + f(1.44-1.27)\right).$$

  The 0.58 is the model's probability that `words` is the answer; 4 is the current turn;
  $1.44-1.27=0.17$ bits is the expected remaining uncertainty after the guess.
- Average: **3.601** on the summary slide. An earlier before/after run shows 3.621, so
  treat 3.60-3.62 as the version 2 range.

## Version 3: the true answer list and two-step search

- Prior: uniform over the official 2,315 answers (deliberate overfit).
- Two-step lookahead: for each first guess and each pattern, choose the best second guess by
  entropy; average those second-step values weighted by the pattern probabilities.
- Then simulate the top candidates over all 2,315 answers.
- The summary slide shows **3.256** under "use true word list (plus 1 or 2 other tricks)".
  The narration at 28:18 quotes about **3.43** for the true-list + two-step run. The exact
  number depends on which extra tricks are included.
- Starting uncertainty is about 11.17 bits. The maximum expected information after the
  first two guesses is 10.01 bits, leaving about 1.16 bits -- roughly two candidates -- in
  the best case. He argues an average below 3 is impossible because there is not enough
  room to guarantee the answer on turn 3 after only two guesses.
- The video says `crane` is the best opener. The follow-up corrects that: the result was
  affected by a repeated-letter bug. See
  [[research/3Blue1Brown - Opener correction]].

## Caveats

- **Greedy entropy is a heuristic, not the objective.** The objective is the expected number
  of guesses (or the probability of winning within six). One-step entropy can rank a guess
  highly that two-step search or full simulation demotes. The endgame needs a score-aware
  rule.
- **Using the official answer list is overfitting.** A frequency prior is more robust, but
  it is still a modelling choice about which words are plausible answers.
- **His simulation may record scores above six**; this project's harness caps at six and
  counts a loss as six. Do not compare averages directly.
- **The repeated-letter bug is real.** The main video's `crane` result came from a slightly
  different game. This project's `feedback()` is the reference and `feedback_table()` is
  cross-checked against it, so the same class of bug is already guarded.

## Timestamps

- 00:00 -- information theory framing
- 04:00 -- 12,972 allowed guesses, 2,315 answers
- 08:00 -- bits
- 09:00 -- $I = -\log_2 p$
- 10:28 -- expected information
- 11:30 -- `WEARY` 4.90 vs `SLATE` 5.87
- 11:44 -- entropy
- 13:00 -- maximum entropy $\log_2 243 = 7.92$
- 13:54 -- version 1
- 15:00 -- `tares` 6.19 and the top picks
- 17:50 -- 4.124
- 18:30 -- word-frequency prior
- 19:30 -- sigmoid
- 21:30 -- 16 matches, 2.11 bits
- 22:00 -- two applications of entropy
- 23:30 -- version 2
- 25:30 -- expected-score endgame
- 27:30 -- $E[\text{Score}]$ expression
- 28:30 -- 4.124 / 3.601 / 3.256
- 29:30 -- 11.17 bits, 10.01 bits, 1.16 bits left
