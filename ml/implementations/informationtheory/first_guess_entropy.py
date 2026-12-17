"""Rank every legal first guess by expected information (entropy).

For each guess, treat every OTHER word in data/words.txt as the possible secret
(14,854 secrets, uniform prior; data/answers.txt is not used). Group the secrets
by the feedback pattern they produce and compute:

    H = sum_x p(x) * log2(1 / p(x))

Run from the repository root:

    python -m ml.implementations.informationtheory.first_guess_entropy
"""

from wordle.vocabulary import load_words

from ml.implementations.informationtheory.entropy import entropy_scores


def main():
    words = load_words()
    scores = entropy_scores(words)
    ranked = sorted(
        zip(scores, words),
        key=lambda item: (-item[0], item[1]),
    )

    print(
        "Top 10 opening guesses by entropy (uniform over %d other words):"
        % (len(words) - 1)
    )
    for rank, (score, word) in enumerate(ranked[:10], start=1):
        print("%2d. %s  %.6f bits" % (rank, word, score))


if __name__ == "__main__":
    main()
