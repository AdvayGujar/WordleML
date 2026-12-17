---
tags: [math, information-theory]
---
# Math

Source: [DMML 2e §19.2, Eq. 19.3, p. 489] and [DMML 2e §18.1, Eq. 18.2, p. 469].

## Problem

Given the feedback history so far, keep the viable words consistent with every
observation. For each viable word $g$, measure how much information its feedback would
provide about the secret, assuming the other viable words are equally likely secrets.
Return the guess with the highest expected information.

## Symbols

| Symbol | Meaning |
|---|---|
| $W$ | all 14,855 legal words in `data/words.txt` |
| $h$ | feedback history: $(g, p)$ pairs played so far |
| $S$ | viable words: words in $W$ consistent with every $(g,p)$ in $h$ |
| $g$ | candidate guess taken from $S$ |
| $s$ | possible secret taken from $S \setminus \{g\}$ |
| $p$ | five-colour feedback pattern produced by `feedback(g, s)` |
| $D$ | the set of labelled points in the book; here the possible secret outcomes for a candidate guess |
| $c_i$ | book class label; here the $i$-th feedback pattern |
| $k$ | number of classes/patterns; here at most $3^5 = 243$ |
| $P(c_i\mid D)$ | fraction of outcomes in $D$ carrying class $c_i$ |
| $N_g(p)$ | number of $s \in S \setminus \{g\}$ with `feedback(g, s) = p` |
| $n$ | number of viable words, $n = |S|$ |
| $P_g(p)$ | probability of pattern $p$ for guess $g$: $N_g(p)/(n-1)$ |
| $H(D)$ | entropy of the class distribution on $D$, in bits |

## Definitions and equations

The book defines the entropy of a set of labelled points $D$ over $k$ classes as
[DMML 2e §19.2, Eq. 19.3, p. 489]:

$$H(D) = -\sum_{i=1}^{k} P(c_i\mid D)\log_2 P(c_i\mid D).$$

Here $P(c_i\mid D)$ is the probability of class $c_i$ in $D$ and $k$ is the number of
classes. If one class has probability 1, $H(D)=0$; if all $k$ classes are equally likely,
$H(D)=\log_2 k$.

For a candidate guess $g$, apply Eq. (19.3) to the distribution of feedback patterns over
the other viable words. The probability of pattern $p$ is

$$P_g(p) = \frac{N_g(p)}{n-1}, \qquad \sum_{p} P_g(p) = 1 \quad (n > 1),$$

and the expected information of the guess is the entropy of that pattern distribution:

$$E[I(g)] = \sum_{p} P_g(p)\log_2\frac{1}{P_g(p)}
= -\sum_{p} P_g(p)\log_2 P_g(p).$$

The term $\log_2(1/P_g(p))$ is the information carried by observing pattern $p$.

The candidate set update uses Bayes' rule [DMML 2e §18.1, Eq. 18.2, p. 469]:

$$P(c_i\mid x) = \frac{P(x\mid c_i)P(c_i)}{P(x)}.$$

Under a uniform prior over viable words and deterministic feedback, this leaves the
uniform distribution on the viable words that produce the observed pattern.

## Algorithm

For an empty history, $S = W$. After each round, filter $S$ to words whose feedback against
the played guess equals the observed pattern:

$$S' = \{s \in S : \text{feedback}(g, s) = p\}.$$

If $|S'| = 1$, the only viable word is the answer; return it. Otherwise, for every viable
candidate guess $g \in S'$, compute the pattern counts $N_g(p)$ over the other viable words
$s \in S' \setminus \{g\}$, compute $E[I(g)]$ using the equation above, and choose the
guess with the largest value. Break ties deterministically by alphabetical word order.

## Adaptation to Wordle

The book's class labels are treated as feedback patterns. The book's labelled set $D$ is
the current viable vocabulary excluding the candidate guess itself. The uniform prior over
viable words, the exclusion of the guess from its own outcome set, the 243-pattern mapping
through Wordle's green-first/yellow-second rule, and the alphabetical tie-break are
application choices, not book equations.

## What the book does not cover

The book does not define a Wordle guess-selection policy, the feedback encoding, or a
six-turn stopping rule. Those are project rules from `wordle/` and `ml/config.py`.
