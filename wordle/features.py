"""Evidence -> model input.

WHY THIS MODULE EXISTS: a model cannot read (guess, pattern) pairs. It reads a numeric
vector, and the choice of encoding decides what the model can learn. Two facts are in the
evidence and both matter:

- the COLOURS say what the game told us;
- the GUESS WORD says what we asked. Without it, a pattern of (1,0,0,0,0) against
  "crane" and against "stout" describe different facts but would encode identically.

`encode()` is the legacy colour-only encoder, kept because it is a useful ablation.
`encode_rounds()` and `encode_letter_state()` are the two letter-aware encoders.
"""

ALPHABET = "abcdefghijklmnopqrstuvwxyz"
LETTER_INDEX = {letter: i for i, letter in enumerate(ALPHABET)}

# WHY -1: every slot needs a "no evidence here yet" value that can never be confused with
# real evidence. It sits outside every real range (colours 0..2, letter indices 0..25,
# one-hot slots 0/1). Using 0 instead would read as "grey" for colours and "letter absent"
# for one-hot slots.
PADDING = -1

# WHY the split: "compact" carries 5 letter INDICES per round (tiny, good for trees);
# "onehot" carries 5 x 26 one-hot letters (wide, but linear/kNN/SVM models can use the
# letter identity directly instead of treating a letter as an ordinal number).
COMPACT_BLOCK = 10       # 5 colours + 5 letter indices (0..25)
ONEHOT_BLOCK = 135       # 5 colours + 5 x 26 one-hot letters

LETTER_MODES = ("compact", "onehot")

# WHY 8: each letter gets a one-hot over mutually exclusive states, so the model reads
# "letter e is green at position 0" directly rather than inferring it from raw codes.
LETTER_STATES = 8        # never / eliminated / present-somewhere / green@0 .. green@4
NEVER, ELIMINATED, PRESENT = 0, 1, 2
GREEN_OFFSET = 3


def encode(game_state, probes):
    """Colour-only encoder: concatenate the 5 colour codes of each round, pad with -1.

    WHY STILL HERE: it is the simplest encoder and a useful ablation. It deliberately
    ignores the guess word, so two different guesses with the same colours collide.
    Do NOT use it for a solver that picks its own guesses -- see the module docstring.
    """
    vector_color = []

    for _, pattern in game_state:
        vector_color.extend(pattern)

    while len(vector_color) < probes * 5:
        vector_color.append(-1)

    return vector_color


def _check_round(guess, pattern):
    """Reject malformed evidence loudly.

    WHY: a guess of the wrong length or a colour outside 0/1/2 would otherwise be encoded
    into a plausible-looking feature vector, and the model would be blamed for the
    resulting rubbish accuracy. Failing here points at the real culprit.
    """
    if len(guess) != 5:
        raise ValueError("guess must be 5 letters, got %r" % (guess,))
    if len(pattern) != 5:
        raise ValueError("pattern must have 5 colours, got %r" % (pattern,))
    for letter in guess:
        if letter not in LETTER_INDEX:
            raise ValueError("guess %r has a non-lowercase-letter character %r" % (guess, letter))
    for color in pattern:
        if color not in (0, 1, 2):
            raise ValueError("pattern %r has a colour outside 0/1/2" % (pattern,))


def round_block_size(letter_mode="compact"):
    """Width of one round block.

    WHY: callers must compute and ASSERT the total width (max_rounds * round_block_size)
    instead of hardcoding 50 or 675. Hardcoded widths are how a train/solve mismatch
    sneaks in silently -- the single most common way this pipeline breaks.
    """
    if letter_mode == "compact":
        return COMPACT_BLOCK
    if letter_mode == "onehot":
        return ONEHOT_BLOCK
    raise ValueError("letter_mode must be one of %r, got %r" % (LETTER_MODES, letter_mode))


def encode_rounds(guesses, max_rounds=5, letter_mode="compact"):
    """Encode (guess, pattern) evidence as padded per-round blocks.

    WHY: this is the encoder that makes "one model for every turn" possible. The evidence
    grows from 1 to 5 rounds as the game goes on; padding to max_rounds means the vector
    width never changes, so a single model can be asked at turn 2 and at turn 6 alike.

    Raises if given more rounds than max_rounds rather than silently growing the vector.
    """
    block = round_block_size(letter_mode)
    rounds = len(guesses)

    if rounds > max_rounds:
        raise ValueError(
            "got %d rounds of evidence but max_rounds=%d; slice the history first, "
            "e.g. guesses[:max_rounds]" % (rounds, max_rounds)
        )

    vector = []

    for guess, pattern in guesses:
        _check_round(guess, pattern)
        vector.extend(pattern)

        if letter_mode == "compact":
            vector.extend(LETTER_INDEX[letter] for letter in guess)
        else:
            for letter in guess:
                onehot = [0] * len(ALPHABET)
                onehot[LETTER_INDEX[letter]] = 1
                vector.extend(onehot)

    while len(vector) < max_rounds * block:
        vector.append(PADDING)

    return vector


def encode_letter_state(guesses):
    """Aggregate every round into one fixed-size letter-state vector (26 x 8 = 208).

    WHY: this is the rival to `encode_rounds`. Instead of storing rounds side by side,
    it folds all evidence into per-letter facts ("eliminated", "present somewhere",
    "green at position p"). The length is constant with no padding at all, and the
    information still grows with each round that is played.

    WHY green outranks yellow outranks grey: a confirmed fact must never be overwritten
    by weaker evidence from a later round. The repeated-letter case proves it matters --
    feedback("error", "shear") returns greys for r AND a green at position 4, and a naive
    "grey means eliminated" rule would delete a letter that is genuinely in the secret.

    WHY "always grey" is a sound test for "not in the secret": `feedback()` awards yellow
    greedily until the secret's supply of that letter runs out, so any letter that
    appears in a guess AND is in the secret must earn at least one yellow or green.
    """
    never = [True] * len(ALPHABET)
    present = [False] * len(ALPHABET)
    green_at = [PADDING] * len(ALPHABET)

    for guess, pattern in guesses:
        _check_round(guess, pattern)

        for position, (letter, color) in enumerate(zip(guess, pattern)):
            i = LETTER_INDEX[letter]
            never[i] = False

            if color == 2:
                if green_at[i] == PADDING:
                    green_at[i] = position
            elif color == 1:
                present[i] = True

    vector = []

    for i in range(len(ALPHABET)):
        if green_at[i] != PADDING:
            state = GREEN_OFFSET + green_at[i]
        elif present[i]:
            state = PRESENT
        elif not never[i]:
            state = ELIMINATED
        else:
            state = NEVER

        onehot = [0] * LETTER_STATES
        onehot[state] = 1
        vector.extend(onehot)

    return vector
