---
tags: [index, engine]
---
# Wordle engine -- vault index

`wordle/` is the game and nothing else. It knows the rules, the words, the feedback table,
the game loop, the encoders, and the dataset generators. It has no model, no split policy,
and no evaluation. Those live in `ml/`.

Read in this order:

1. [[01 Feedback rules]] -- the source of truth for the colours.
2. [[02 Feedback table]] -- the cached accelerator and fast filtering.
3. [[03 Game loop]] -- how a picker is driven through a game.
4. [[04 Encoders]] -- evidence to a numeric vector.
5. [[05 Datasets and splits]] -- three generators with three different leakage guards.
6. [[06 Invariants and tests]] -- what must stay true.

The working contract is the repository `AGENTS.md`. The experiment protocol is explained
in `doc/02 Evaluation protocol.md` and `ml/doc/`.

## Source files

| File | Role |
|---|---|
| `wordle/feedback.py` | `feedback()`, `candidates_matching()` |
| `wordle/feedback_table.py` | precomputed codes, `candidates_matching_fast()` |
| `wordle/vocabulary.py` | word lists and the answer index |
| `wordle/game.py` | `GameState`, `check_guess`, `play_game_detailed()` |
| `wordle/features.py` | three encoders |
| `wordle/dataset.py` | `Dataset` and the three generators |
