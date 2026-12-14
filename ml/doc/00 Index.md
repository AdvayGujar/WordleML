---
tags: [index, protocol]
---
# Experiment architecture -- vault index

`ml/` is the common experiment architecture. It knows the split, the evaluation harness,
the reference baselines, and the shared constants. It knows nothing about any particular
technique. Implementations live in `ml/implementations/<name>/` and may import from here.

Read in this order:

1. [[01 Constants and split]] -- what the numbers mean and where the split lives.
2. [[02 Evaluation harness]] -- how a picker is scored.
3. [[03 Baselines and the bar]] -- what a new method must beat.
4. [[04 Adding an implementation]] -- the folder and vault recipe.
5. [[05 Textbook map]] -- which book section each implementation uses.

Project context is in `doc/`; the engine is in `wordle/doc/`.

## Source files

| File | Role |
|---|---|
| `ml/config.py` | the single source of truth for split sizes, seed, and game rules |
| `ml/splits.py` | train / validation / held-out, plus the leakage guard |
| `ml/evaluation.py` | `evaluate_picker`, `EvaluationResult`, result formatting |
| `ml/baselines.py` | the reference pickers |
| `ml/implementations/` | one folder per ML technique |
