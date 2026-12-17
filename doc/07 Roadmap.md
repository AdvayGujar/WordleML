---
tags: [roadmap]
---
# Roadmap

The engine and the protocol are ready. The algorithms are the work. Each row becomes a
folder under `ml/implementations/` with its own vault; the book column is the first place
to look for the math.

| Technique | The question it answers | Book | Folder | Status |
|---|---|---|---|---|
| Information theory | Which guess maximally reduces uncertainty about the secret? Entropy, expected remaining candidates, information gain. | Ch 19, §19.2 | `ml/implementations/informationtheory/` | Reported |
| Decision trees | Can a tree learn candidate consistency or a guess ranking from letter/colour features? Which features matter? | Ch 19 | `ml/implementations/trees/` | Not started |
| Regression | Can a model predict a guess's expected quality (remaining candidates, entropy) from word-level features and rank guesses with it? | Ch 23-24, 27 | `ml/implementations/regression/` | Not started |
| Clustering | Do answers form clusters by feedback signature or letter makeup, and does a cluster representative make a good guess? | Ch 13-17 | `ml/implementations/clustering/` | Not started |
| Supervised classification | Can a model score "is this candidate consistent?" better than the rule alone? Use `generate_class_complete`. | Ch 18, 22 | `ml/implementations/classification/` | Not started |

The order is a suggestion; the protocol is not. A method that cannot beat `random
consistent` on validation has not learned strategy, regardless of how interesting the
technique is.

When an implementation starts:

1. Change its status to `Researching`, then `Validated` after a validation run.
2. Link its vault from `ml/doc/05 Textbook map.md`.
3. Record the exact book section and page actually used in `01 Math.md`.
4. When the held-out run is done, add the row to `README.md` and mark the status `Reported`.

See `doc/05 Vault conventions.md` for the required notes.
