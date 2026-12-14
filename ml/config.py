"""Shared constants for the experiments.

WHY A MODULE FOR CONSTANTS: the numbers here decide what the results MEAN. A different
split size makes win rates incomparable between experiments; a different definition of
"average guesses" changes what "better" means. Defining them once keeps the report and
the code from quietly describing different runs.

THE PROTOCOL ENCODED HERE:

- The split is `SEED = 42`, `N_TRAIN_SECRETS = 1915`, so the 400 held-out secrets are
  `shuffled[1915:]` (the tail, matching the class-complete test set).
- The held-out 400 may be read once, for the final table. Hyper-parameters, learning
  curves, and stopping decisions use the 200-secret validation slice of the training half.
- A game is the standard six guesses.
"""

# ---------------------------------------------------------------------------
# Data split
# ---------------------------------------------------------------------------

SEED = 42

N_TRAIN_SECRETS = 1915
N_TEST_SECRETS = 400

# WHY A VALIDATION SLICE: everything except the final number has to be decided on data
# the method was not tuned against. The 400 are reserved for the last measurement.
N_VALIDATION_SECRETS = 200

# ---------------------------------------------------------------------------
# Game rules
# ---------------------------------------------------------------------------

MAX_GUESSES = 6
MAX_ROUNDS = MAX_GUESSES

# ---------------------------------------------------------------------------
# Observation
# ---------------------------------------------------------------------------
#
# "rounds"       -> encode_rounds(history, MAX_ROUNDS, "compact")  -> 6 x 10 = 60 dims
# "letter_state" -> encode_letter_state(history)                   -> 26 x 8 = 208 dims
#
OBSERVATION_MODES = ("rounds", "letter_state")
OBSERVATION_MODE = "rounds"
