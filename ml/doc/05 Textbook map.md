---
tags: [protocol, textbook]
---
# Textbook map

The full table of contents is `doc/04 Textbook.md`. This note is the index of what each
implementation actually used. Update the row when `01 Math.md` is written, not when the
code is finished.

| Implementation | Question | Book section | Equations | Page | Vault | Status |
|---|---|---|---|---|---|---|
| Information theory | Which guess maximally reduces uncertainty? | Ch 19, §19.2 (entropy, information gain) | Eq. 19.3, Eq. 18.2 | 487 | `ml/implementations/informationtheory/doc/` | Reported |
| Decision trees | Can a tree rank guesses or learn consistency? | Ch 19 | to record | 483 | `ml/implementations/trees/doc/` | Not started |
| Regression | Can word features predict a guess's expected quality? | Ch 23-24, 27 | to record | 589 | `ml/implementations/regression/doc/` | Not started |
| Clustering | Do answers form useful clusters and representatives? | Ch 13-17 | to record | 334 | `ml/implementations/clustering/doc/` | Not started |
| Classification | Can a model score candidate consistency better than the rule? | Ch 18, 22 | to record | 469 | `ml/implementations/classification/doc/` | Not started |

Status values: `Not started` -> `Researching` -> `Math written` -> `Implemented` ->
`Validated` -> `Reported`. `Reported` means the held-out table is in `README.md`.

## Rules

- The vault note carries the exact citation and the equations; this table is an index, not
  a substitute for it.
- If the book does not cover the technique, record that in the implementation's
  `01 Math.md` under "What the book does not cover" and stop before using another source.
- A page number here is the section's starting page. The vault note should cite the page
  the equation actually appears on.
