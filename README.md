# WordleML

A Machine Learning course project built on a Wordle game engine.

The question is not "can a model play Wordle?" -- the rules already narrow 2,315 possible
secrets to a handful after a few guesses. The questions worth measuring are:

- How much information does a guess carry about the secret?
- Can a tree or a regressor learn a useful guess ranking from word-level features?
- Do clusters of answers share a useful opening or follow-up?
- Which of these actually beats a random choice among the still-consistent answers?

Every method answers through the same evaluation protocol on the same held-out secrets, so
the results are comparable rather than anecdotes.

## Layout

```
data/
├── words.txt          # 14,855 legal guesses
└── answers.txt        # 2,315 possible secrets

doc/                   # project Obsidian vault: overview, protocol, textbook, roadmap
references/            # textbook pointer; the book is not vendored

wordle/                # the game engine (rules, no ML)
├── doc/               # engine Obsidian vault
├── feedback.py        # feedback() and candidates_matching()
├── feedback_table.py  # cached 2,315 x 2,315 feedback codes + fast filtering
├── vocabulary.py      # word lists + word <-> index mapping
├── game.py            # GameState, legality check, the play loop
├── features.py        # evidence -> numeric feature vector
└── dataset.py         # simulated games -> (X, y), with non-leaking splits

ml/                    # the shared experiment architecture
├── doc/               # protocol Obsidian vault
├── config.py          # split sizes, seed, game rules -- the single source of truth
├── splits.py          # train / validation / held-out, plus the leakage guard
├── evaluation.py      # one harness: play a picker, score it, format the table
├── baselines.py       # the reference pickers a new method must beat
└── implementations/   # one folder per technique
    └── <name>/
        ├── __init__.py
        ├── <code>.py
        └── doc/       # implementation vault: math, code, findings

tests/                 # 214 tests covering the engine and the protocol
scripts/               # runnable experiments (`python -m scripts.<name>`)
```

## Documentation

Each part of the repository has an Obsidian vault: `doc/` for the project, `wordle/doc/`
for the engine, `ml/doc/` for the shared protocol, and `ml/implementations/<name>/doc/`
for one method. Open the folder itself as a vault. Start at `doc/00 Index.md`.

An implementation's math comes from Zaki & Meira (2nd ed.), cited by chapter, section,
equation, and page. The book is not vendored; `doc/04 Textbook.md` records the citation and
the technique-to-chapter map.

The course presentation and written literature survey are in `presentation/`:
`Wordle_Literature_Survey.pptx` and `Literature_Survey.md`.

## Setup

Python 3.12:

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest -q
```

## Quickstart

```python
from wordle import feedback, feedback_table, play_game_detailed
from ml.baselines import random_consistent
from ml.evaluation import evaluate_picker
from ml.splits import held_out_secrets

feedback("crane", "crate")        # (2, 2, 2, 0, 2)
feedback_table().shape            # (2315, 2315), built lazily

result = evaluate_picker(random_consistent(seed=0), held_out_secrets()[:20])
print(result.summary())
```

Measure the reference baselines on all 400 held-out secrets:

```bash
.venv/bin/python -m scripts.baseline_report
.venv/bin/python -m scripts.baseline_report --games 100   # quicker look
```

## Play Wordle

Terminal game with the entropy solver's suggestion each turn:

```bash
.venv/bin/python -m scripts.play_wordle
.venv/bin/python -m scripts.play_wordle --auto --seed 42
```

Graphic version in a live Manim OpenGL window (system Cairo/Pango required; on macOS:
`brew install cairo pango pkg-config`):

```bash
.venv/bin/manim render --renderer=opengl -l scripts/play_wordle_manim.py PlayWordle
```

The board is in the centre. Type a five-letter word and press Enter, Backspace to delete,
`R` after a game ends to start a new game, or Esc to quit. The left panel lists the top 10
viable guesses and their expected bits. Each played row shows the guess's expected bits
before the guess on its left (hypothetical max/average) and the actual bits from the
observed feedback on its right. Set `WORDLE_SECRET=tares` or `WORDLE_SEED=42` to reproduce
a secret.

## The evaluation protocol

The constants live in `ml/config.py`; the split lives in `ml/splits.py`.

| Set | Size | Use |
|---|---|---|
| Training half | 1,915 secrets | fitting and analysis |
| Validation slice | 200 of those | tuning, model selection, stopping |
| Held-out set | 400 secrets | the final table, read once |

- The split is by whole **secret**, never by row. A secret in both halves makes every
  accuracy number meaningless.
- A method is a **picker**: `picker(history) -> word`, where `history` is the list of
  `(guess, pattern)` rounds so far. It never sees the secret.
- Score through `ml.evaluation.evaluate_picker`. It reports win rate, mean guesses on
  wins, mean guesses overall (a loss counts as six), and the win distribution.
- The bar is `random_consistent` -- uniform over the answers still consistent with the
  feedback. It already wins almost every game. `random_legal`, which ignores the feedback,
  is an ablation, not the baseline.

## Reference results

Baseline rows are generated by `python -m scripts.baseline_report` on the 400 held-out
secrets. The information-theory row is measured with `evaluate_picker(entropy_picker)` on
the same held-out secrets.

| Picker | Win rate | Mean guesses (wins) | Mean guesses (all) | Wins by turn |
|---|---|---|---|---|
| random consistent | 97.8% | 4.05 | 4.09 | 2:16, 3:79, 4:188, 5:85, 6:23 |
| random consistent, opener 'crane' | 98.2% | 3.72 | 3.76 | 1:1, 2:34, 3:133, 4:141, 5:75, 6:9 |
| random legal (no feedback) | 0.0% | 0.00 | 6.00 | - |
| fixed word 'crane' | 0.2% | 1.00 | 5.99 | 1:1 |
| greedy entropy | 95.0% | 4.21 | 4.29 | 2:3, 3:71, 4:185, 5:87, 6:34 |

The interesting comparison is the first two rows: a good opener is worth about a third of
a guess, and consistent-random guessing is already a strong policy. Any learned method has
to clear that bar, not the 0% of a policy that ignores the feedback.

## Course roadmap

The engine and the protocol are ready; the algorithms are the work. A clean split:

| Technique | Implementation folder | The question it answers |
|---|---|---|
| Information theory | `ml/implementations/informationtheory/` | Which guess maximally reduces uncertainty about the secret? Entropy, expected remaining candidates, information gain. |
| Decision trees | `ml/implementations/trees/` | Can a tree learn candidate consistency or a guess ranking from letter/colour features? Which features matter? |
| Regression | `ml/implementations/regression/` | Can a model predict a guess's expected quality (remaining candidates, entropy) from word-level features, and rank guesses with it? |
| Clustering | `ml/implementations/clustering/` | Do answers form clusters by feedback signature or letter makeup, and does a cluster representative make a good guess? |
| Supervised classification | `ml/implementations/classification/` | Can a model score "is this candidate consistent?" better than the rule alone? Use `generate_class_complete`. |

Each new implementation should expose a picker (or a ranking function a small picker
wraps), import the shared constants from `ml/config.py`, and be measured through the
harness. It also gets a vault holding its math, code explanation, and findings, as
described in `ml/doc/04 Adding an implementation.md`. Tune on validation; report the
held-out run once.

## Engine guarantees

- `feedback()` is pure and handles repeated letters with a green-first, yellow-second pass.
- `candidates_matching()` returns every word consistent with all the evidence.
- `feedback_table()` is a pure accelerator, cross-checked against `feedback()` in the tests.
- `play_game_detailed()` refuses an illegal guess instead of producing junk feedback.
- `Dataset.width` is derived from the stored recipe (encoder, rounds, letter mode), so a
  train/solve width mismatch is caught rather than silently misread.
- The answer split is held out in code: `ml/splits.py` can assert non-overlap.
- The engine is self-contained; the tests and `wordle/doc/` are the record of the rules.
