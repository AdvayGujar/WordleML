---
tags: [glossary]
---
# Glossary

Terms this project uses precisely.

**Answer / secret** -- one of the 2,315 words in `data/answers.txt`. Only these can be the
hidden word. The two terms are interchangeable; the code calls it `secret`.

**Guess** -- a word submitted to the game. There are 14,855 legal guesses in
`data/words.txt`; every answer is also a legal guess.

**Feedback / pattern** -- the five colour codes for one guess against one secret:
`0` grey (not in the secret), `1` yellow (in the secret, wrong position), `2` green (right
position). `feedback()` is the source of truth; repeated letters use a green-first,
yellow-second pass.

**Candidate set** -- every answer consistent with all the feedback so far. The secret is
always in it until the game is won. `candidates_matching_fast` computes it from the
precomputed table.

**Consistent** -- a word is consistent with the evidence when it would have produced the
same feedback for every guess played. Choosing among consistent words is the
`random_consistent` strategy.

**History** -- the list of `(guess, pattern)` rounds in play order. It is the only input a
picker receives.

**Picker** -- a callable `picker(history) -> word`. It never sees the secret. Every method
plugs into this interface.

**Opener** -- the first guess of a game, when the history is empty.

**Win rate** -- wins divided by games played.

**Mean guesses on wins** -- average guesses over won games only. Flattering in isolation.

**Mean guesses overall** -- average over every game, with a loss counted as six. The honest
score.

**Win distribution** -- how many games were won on turn 1, 2, ... 6. Losses are not a turn.

**Training half** -- the 1,915 secrets an algorithm may see during fitting and analysis.

**Validation slice** -- the last 200 of the training half. Tuning, model selection, and
stopping happen here. It is training data, not a final table.

**Held-out set** -- the 400 secrets reserved for the final table. Read once.

**Leakage** -- a secret, or a row derived from a secret, appearing in both the training and
evaluation side. The result looks good and means nothing. `assert_no_leakage` guards it.

**Class-complete split** -- every answer class is present in training; the test set holds
out fresh *evidence* for the same words. Needed for classifiers that can only predict
classes they have seen (`generate_class_complete`).

**Variable split** -- whole secrets are disjoint between train and test
(`generate_variable`). Needed for methods that must generalise to an unseen word.

**Book-first** -- the implementation's math is reproduced from Zaki & Meira, with a
citation, before the code is written.

**Vault** -- a folder opened in Obsidian, marked by `.obsidian/`. It explains the code
beside it; it is not a second copy of the code.
