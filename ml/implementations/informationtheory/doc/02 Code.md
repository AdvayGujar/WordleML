---
tags: [code, information-theory]
---
# Code

## File map

| Path | Role |
|---|---|
| `ml/implementations/informationtheory/entropy.py` | Block-vectorised pattern counts and cached `entropy_scores`; cached `best_guess` with alphabetical tie-break |
| `ml/implementations/informationtheory/picker.py` | History filtering via `candidates_matching`; cached `choose_guess`, `entropy_picker`, `entropy_picker_for` |
| `ml/implementations/informationtheory/__init__.py` | Public exports |
| `ml/implementations/informationtheory/first_guess_entropy.py` | CLI printing the top 10 first guesses by entropy |
| `scripts/play_wordle.py` | Version 1: game selects secret, shows entropy suggestion, accepts Enter/typed guess; `--auto` lets solver play |
| `scripts/wordle_assistant.py` | Version 2: no secret; suggests guess, reads fed-back pattern, suggests next guess |
| `scripts/play_wordle_manim.py` | Graphic version: Manim OpenGL live Wordle board, top-10 ranking, and per-row expected/actual bits |
| `scripts/wordle_manim_logic.py` | Pure game state and bit calculations for the graphic version; parallel opening ranking |
| `tests/test_informationtheory.py` | Formula and picker tests on a small legal vocabulary |
| `tests/test_informationtheory_all_words.py` | All 14,855-legal-secret benchmark pinned to the measured win/loss distribution |
| `tests/test_play_wordle.py` | Terminal game formatting, guided suggestion, win/loss, and picker integration tests |
| `tests/test_wordle_assistant.py` | Pattern parsing and feedback-assistant loop tests |
| `tests/test_play_wordle_manim.py` | Graphic-game state, expected/actual bits, ranking, and parallel score agreement tests |

The engine and shared protocol are not modified.

## Data flow

`history` -> `candidates_matching(history, vocabulary)` -> viable words `S`.

- If `S` has one word, return it.
- Otherwise call `best_guess(S)`: each word is scored against every other word in `S`
  as a uniform possible secret using `entropy_scores(S)`.
- Return the word with the largest score; equal scores are broken alphabetically.

`entropy_picker` uses the full vocabulary from `wordle.vocabulary.load_words()`. No
`data/answers.txt` lookup is used by the solver. Deterministic results are cached by
frozen `(vocabulary, history)` and by viable word tuple.

## Formula map

| Math in [[01 Math]] | Code |
|---|---|
| Feedback pattern distribution $P_g(p)$ | `_codes_for_secret_batch` computes codes for a block of guesses against a batch of secrets via `_remaining_after_greens` and `_finish_pattern_codes`; `_pattern_counts` collects row counts |
| Entropy [DMML 2e §19.2, Eq. 19.3, p. 489] | `_entropy_from_probabilities`: `-sum(p * log2(p))` over positive pattern probabilities |
| Self-exclusion $S \setminus \{g\}$ | `_remove_self_outcome` subtracts the all-green self-pair for every row |
| Bayes/consistency update | `picker.choose_guess` -> `_choose_guess_cached` -> `wordle.feedback.candidates_matching` |
| Argmax with tie-break | `best_guess` -> `_cached_best_guess` |

## Invariants pinned by tests

- `entropy_scores` agrees with the reference `wordle.feedback.feedback()` and a direct
  Shannon calculation on repeated-letter words.
- A guess with one remaining outcome has entropy 0.
- The guess itself is excluded from its outcome counts.
- Ties choose the alphabetically first word deterministically.
- A single viable word is returned without scoring; inconsistent evidence raises loudly.
- The picker returns a legal word from the supplied vocabulary for empty and non-empty
  histories.
- `entropy_scores` returns a copy, so a caller cannot mutate the cached array.

## Graphic play scene

`scripts/play_wordle_manim.py` runs an interactive OpenGL scene
(`manim render --renderer=opengl -l scripts/play_wordle_manim.py PlayWordle`) backed by
`scripts/wordle_manim_logic.py`.

- Left panel: top 10 viable words by expected entropy over the current viable words,
  same ranking and alphabetical tie-break as `best_guess`.
- Left of each played row: the guessed word's expected bits before the guess (its
  self-excluding entropy over the viable words in force before that feedback).
- Right of each played row: actual bits from the observed pattern,
  $\log_2(1/P_g(p))$ under the same uniform prior, with an all-green win resolving
  $\log_2(n)$ bits (the remaining uncertainty).
- Opening top-10 preload: `wordle_manim_logic._parallel_entropy_scores` threads the
  vectorised guess blocks of the same entropy computation (about 5 s instead of ~19 s);
  tests pin it equal to `entropy_scores`. The solver module is unchanged.
- The opening ranking is allowed to compute while the board accepts guesses: expected
  bits for a single guess are computed directly from `feedback` (about 0.02 s), so input
  never blocks on the full 14,855-word matrix.

## Cost and caching

`entropy_scores` vectorises over both guesses and secrets in bounded blocks
(`_GUESS_BLOCK_SIZE = 2048`, `_SECRET_BATCH_SIZE = 256`), cutting the empty-history
opening calculation from about 40 s to about 19 s in this environment. `functools.cache`
stores score arrays per word tuple (`entropy_scores` returns copies), the winning guess
per viable tuple (`best_guess`), and the deterministic picker result per frozen
`(vocabulary, history)` (`choose_guess`). This makes repeated turn states free without
using `data/answers.txt` or loading a precomputed answer table. `load_words()` keeps its
existing process cache in `wordle/vocabulary.py`.
