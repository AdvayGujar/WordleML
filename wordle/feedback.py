"""The rules of Wordle: colour feedback and candidate filtering.

WHY THIS MODULE IS THE FOUNDATION: every other module either calls `feedback()` or
depends on its correctness. A bug here does not look like a bug -- it looks like a model
that is bad at Wordle.
"""


def feedback(guess, secret):
    """Return the five colour codes of `guess` against `secret`.

    0 = grey (not in the secret), 1 = yellow (in the secret, wrong position),
    2 = green (in the secret, right position).

    WHY TWO PASSES: the repeated-letter rule is the only subtle part. A green match
    uses up one copy of that letter in the secret, so a duplicate copy in the guess
    cannot also be yellow. Greens are counted first; yellows consume whatever supply
    is left. Doing yellow first would award colours the secret cannot back.
    """
    result = [0] * 5
    remaining = {}

    for letter in secret:
        remaining[letter] = remaining.get(letter, 0) + 1

    for position in range(5):
        if guess[position] == secret[position]:
            result[position] = 2
            remaining[secret[position]] -= 1

    for position in range(5):
        if result[position] == 2:
            continue

        letter = guess[position]
        if remaining.get(letter, 0) > 0:
            result[position] = 1
            remaining[letter] -= 1

    return tuple(result)


def candidates_matching(constraints, vocab):
    """Return every word in `vocab` consistent with all (guess, pattern) evidence.

    WHY THIS IS THE HEART OF THE SOLVER: once the rules are trusted, the information
    from a game is exactly "which secrets would have produced these colours". The
    candidate set is the answer to that question, and every strategy is a choice of
    how to shrink it next.
    """
    result = []

    for word in vocab:
        consistent = True

        for guess, pattern in constraints:
            if feedback(guess, word) != pattern:
                consistent = False
                break

        if consistent:
            result.append(word)

    return result
