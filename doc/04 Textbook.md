---
tags: [textbook, reference]
---
# Textbook

The only source of math for this project.

> Mohammed J. Zaki and Wagner Meira, Jr. *Data Mining and Machine Learning: Fundamental
> Concepts and Algorithms*, 2nd edition. Cambridge University Press, March 2020.
> ISBN 978-1108473989.

The book is **not** vendored: it is a large scanned PDF and would dominate the repository.
The committed notes cite it by chapter, section, equation, and page, so they do not depend
on a local file being present.

If `references/LOCAL_PATHS.md` exists in this checkout, it records the path on this machine
(gitignored). Forkers can copy `references/LOCAL_PATHS.example.md` and set their own path,
or read the same second edition online:

- <https://dataminingbook.info/book_html/>

Most pages of the scanned PDF are images, so the online edition is the practical reading
route. Cite the printed chapter, section, equation, and page regardless of which copy you
read.

## Book-first rule

Every implementation starts with `01 Math.md`, written before the code:

1. Locate the technique in the table below and read the section in the book.
2. Reproduce the definitions, objective, and update equations in LaTeX.
3. Cite each one as `[DMML 2e §13.1, Eq. 13.1, p. 334]`.
4. Define every symbol.
5. Only then write the code, with the same citation in the function's docstring.

Applying a book formula to Wordle evidence is expected: the formula is the book's, the
mapping from `(guess, pattern)` history to the book's variables is an application step.
Label that step as an adaptation. If the book does not cover the technique, stop and ask
before using another source.

## Table of contents

Part I -- Data analysis foundations

| Ch | Title | Key sections |
|---|---|---|
| 1 | Data Mining and Analysis | data matrix, attributes, algebraic/geometric view, probabilistic view |
| 2 | Numeric Attributes | univariate, bivariate, multivariate, normalization, normal distribution |
| 3 | Categorical Attributes | univariate, bivariate, multivariate, distance and angle, discretization |
| 4 | Graph Data | graph concepts, topological attributes, centrality |
| 5 | Kernel Methods | kernel matrix, vector kernels, operations in feature space |
| 6 | High-dimensional Data | volumes, diagonals, density of the multivariate normal |
| 7 | Dimensionality Reduction | PCA (7.2), kernel PCA (7.3), SVD (7.4) |

Part II -- Frequent pattern mining

| Ch | Title |
|---|---|
| 8 | Itemset Mining |
| 9 | Summarizing Itemsets |
| 10 | Sequence Mining |
| 11 | Graph Pattern Mining |
| 12 | Pattern and Rule Assessment |

Part III -- Clustering

| Ch | Title | Key sections |
|---|---|---|
| 13 | Representative-based Clustering | K-means (13.1), kernel K-means (13.2), EM (13.3) |
| 14 | Hierarchical Clustering | agglomerative (14.2) |
| 15 | Density-based Clustering | DBSCAN (15.1), kernel density estimation (15.2), DENCLUE (15.3) |
| 16 | Spectral and Graph Clustering | graph cuts (16.2), Markov clustering (16.3) |
| 17 | Clustering Validation | external (17.1), internal (17.2), relative (17.3) |

Part IV -- Classification

| Ch | Title | Key sections |
|---|---|---|
| 18 | Probabilistic Classification | Bayes (18.1), naive Bayes (18.2), kNN (18.3) |
| 19 | Decision Tree Classifier | decision tree algorithm, entropy and information gain (19.2) |
| 20 | Linear Discriminant Analysis | optimal linear discriminant (20.1), kernel (20.2) |
| 21 | Support Vector Machines | margins (21.1), linear (21.2), soft margin (21.3), kernel (21.4), training (21.5) |
| 22 | Classification Assessment | performance measures (22.1), evaluation (22.2), bias-variance (22.3), ensembles (22.4) |

Part V -- Regression

| Ch | Title | Key sections |
|---|---|---|
| 23 | Linear Regression | model (23.1), bivariate (23.2), multiple (23.3), ridge (23.4), kernel (23.5), lasso (23.6) |
| 24 | Logistic Regression | binary (24.1), multiclass (24.2) |
| 25 | Neural Networks | neuron (25.1), regression and classification (25.2), one hidden layer (25.3), deep MLP (25.4) |
| 26 | Deep Learning | RNN (26.1), LSTM (26.2), CNN (26.3), regularization (26.4) |
| 27 | Regression Evaluation | univariate (27.1), multiple (27.2) |

## Technique map

Where the project's planned implementations should look first:

| Technique | Book |
|---|---|
| Entropy, information gain | Ch 19, §19.2 (decision-tree split criteria) |
| Decision tree | Ch 19 |
| Representative clustering (K-means, EM) | Ch 13, §13.1 and §13.3 |
| Hierarchical clustering | Ch 14 |
| Density clustering | Ch 15 |
| Spectral / graph clustering | Ch 16 |
| Clustering validation | Ch 17 |
| Bayes, naive Bayes, kNN | Ch 18 |
| LDA | Ch 20 |
| SVM | Ch 21 |
| Classification assessment, ensembles | Ch 22 |
| Linear regression, ridge, lasso | Ch 23 |
| Logistic regression | Ch 24 |
| Neural networks | Ch 25 |
| Deep learning | Ch 26 |
| Regression evaluation | Ch 27 |
| PCA / SVD | Ch 7 |
| Kernels | Ch 5 |

The per-implementation record of what was actually used is `ml/doc/05 Textbook map.md`.
