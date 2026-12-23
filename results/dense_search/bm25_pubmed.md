# BM25 over all of PubMed against the dense search (20 intervention test reviews, top 50,000 each)

CLEF TAR 2019 Subtask 1 labels (positives only; every include counts in the denominator). Macro over reviews, in %. R@50000 = share of the includes among the candidates. pool_in_dense: share of the system's candidates that are also dense candidates. R_union_with_dense: includes among the union of both candidate sets.

|                                                 |   R@100 |   R@1000 |   R@5000 |   R@50000 |   AP |   pool_in_dense |   R_union_with_dense |   n |
|:------------------------------------------------|--------:|---------:|---------:|----------:|-----:|----------------:|---------------------:|----:|
| ('CLEF abs', 'BM25 (hyde)')                     |    33.2 |     59.5 |     75.7 |      84.1 | 17.8 |            26.5 |                 93.6 |  20 |
| ('CLEF abs', 'BM25 (title)')                    |    23   |     42.5 |     58   |      75.4 |  6.2 |            21.4 |                 94.3 |  20 |
| ('CLEF abs', 'Dense search (MedCPT, HyDE)')     |    39   |     66.7 |     84.5 |      93.2 | 17.5 |           100   |                 93.2 |  20 |
| ('CLEF abs', 'MedCPT (title)')                  |    27.1 |     56.8 |     76.1 |      93.6 |  9.4 |            33.6 |                 94.7 |  20 |
| ('CLEF content', 'BM25 (hyde)')                 |    42.6 |     72.6 |     84.4 |      90.6 | 19   |            27.8 |                 97   |  18 |
| ('CLEF content', 'BM25 (title)')                |    20   |     42.8 |     66.7 |      82   |  4.8 |            22.2 |                 97.1 |  18 |
| ('CLEF content', 'Dense search (MedCPT, HyDE)') |    55.2 |     81.2 |     92.4 |      97   | 15.9 |           100   |                 97   |  18 |
| ('CLEF content', 'MedCPT (title)')              |    33.7 |     73.9 |     89.8 |      96.6 |  7.3 |            33.6 |                 97.1 |  18 |

## BM25 minus dense search (points; 95% bootstrap CI over reviews, paired randomization test, Holm over the 20 tests)

| labels       | system       | metric   |   n |    diff |   ci_low |   ci_high | bm25_better   |     p |   p_holm |
|:-------------|:-------------|:---------|----:|--------:|---------:|----------:|:--------------|------:|---------:|
| CLEF abs     | BM25 (title) | R@100    |  20 | -15.96  |  -21.913 |   -10.366 | 1/20          | 0     |    0.001 |
| CLEF abs     | BM25 (title) | R@1000   |  20 | -24.24  |  -35.546 |   -13.542 | 1/20          | 0     |    0.003 |
| CLEF abs     | BM25 (title) | R@5000   |  20 | -26.504 |  -37.066 |   -16.025 | 1/20          | 0     |    0.001 |
| CLEF abs     | BM25 (title) | R@50000  |  20 | -17.806 |  -27.703 |    -8.997 | 2/20          | 0     |    0.003 |
| CLEF abs     | BM25 (title) | AP       |  20 | -11.363 |  -17.366 |    -6.41  | 3/20          | 0     |    0.001 |
| CLEF abs     | BM25 (hyde)  | R@100    |  20 |  -5.758 |  -10.484 |    -1.195 | 4/20          | 0.028 |    0.138 |
| CLEF abs     | BM25 (hyde)  | R@1000   |  20 |  -7.219 |  -12.882 |    -2.067 | 4/20          | 0.017 |    0.104 |
| CLEF abs     | BM25 (hyde)  | R@5000   |  20 |  -8.892 |  -14.214 |    -4.261 | 2/20          | 0.001 |    0.009 |
| CLEF abs     | BM25 (hyde)  | R@50000  |  20 |  -9.106 |  -14.424 |    -4.723 | 0/20          | 0     |    0.001 |
| CLEF abs     | BM25 (hyde)  | AP       |  20 |   0.274 |   -2.873 |     3.458 | 11/20         | 0.869 |    0.869 |
| CLEF content | BM25 (title) | R@100    |  18 | -35.166 |  -45.619 |   -24.426 | 1/18          | 0     |    0.001 |
| CLEF content | BM25 (title) | R@1000   |  18 | -38.44  |  -54.22  |   -22.762 | 1/18          | 0     |    0.003 |
| CLEF content | BM25 (title) | R@5000   |  18 | -25.772 |  -37.923 |   -14.5   | 1/18          | 0     |    0.003 |
| CLEF content | BM25 (title) | R@50000  |  18 | -15.026 |  -26.365 |    -6.136 | 0/18          | 0.001 |    0.009 |
| CLEF content | BM25 (title) | AP       |  18 | -11.074 |  -16.313 |    -6.291 | 1/18          | 0     |    0.003 |
| CLEF content | BM25 (hyde)  | R@100    |  18 | -12.572 |  -19.874 |    -5.42  | 4/18          | 0.004 |    0.031 |
| CLEF content | BM25 (hyde)  | R@1000   |  18 |  -8.583 |  -18.92  |     1.293 | 5/18          | 0.121 |    0.364 |
| CLEF content | BM25 (hyde)  | R@5000   |  18 |  -7.985 |  -15.121 |    -1.682 | 2/18          | 0.031 |    0.138 |
| CLEF content | BM25 (hyde)  | R@50000  |  18 |  -6.374 |  -10.886 |    -2.579 | 0/18          | 0.004 |    0.031 |
| CLEF content | BM25 (hyde)  | AP       |  18 |   3.116 |   -2.729 |     9.625 | 9/18          | 0.361 |    0.722 |

## MedCPT (title) minus a second system (as above; Holm over these 20 tests)

| labels       | a              | b                           | metric   |   n |    diff |   ci_low |   ci_high | a_better   |     p |   p_holm |
|:-------------|:---------------|:----------------------------|:---------|----:|--------:|---------:|----------:|:-----------|------:|---------:|
| CLEF abs     | MedCPT (title) | Dense search (MedCPT, HyDE) | R@100    |  20 | -11.913 |  -19.792 |    -4.355 | 4/20       | 0.007 |    0.082 |
| CLEF abs     | MedCPT (title) | Dense search (MedCPT, HyDE) | R@1000   |  20 |  -9.879 |  -19.373 |    -1.016 | 6/20       | 0.049 |    0.291 |
| CLEF abs     | MedCPT (title) | Dense search (MedCPT, HyDE) | R@5000   |  20 |  -8.417 |  -15.173 |    -2.41  | 4/20       | 0.019 |    0.148 |
| CLEF abs     | MedCPT (title) | Dense search (MedCPT, HyDE) | R@50000  |  20 |   0.392 |   -0.848 |     1.662 | 6/20       | 0.562 |    1     |
| CLEF abs     | MedCPT (title) | Dense search (MedCPT, HyDE) | AP       |  20 |  -8.121 |  -14.183 |    -2.875 | 4/20       | 0.007 |    0.082 |
| CLEF abs     | MedCPT (title) | BM25 (title)                | R@100    |  20 |   4.048 |   -3.309 |    11.056 | 12/20      | 0.3   |    1     |
| CLEF abs     | MedCPT (title) | BM25 (title)                | R@1000   |  20 |  14.36  |    5.023 |    23.651 | 16/20      | 0.008 |    0.084 |
| CLEF abs     | MedCPT (title) | BM25 (title)                | R@5000   |  20 |  18.087 |    8.662 |    27.935 | 13/20      | 0.002 |    0.032 |
| CLEF abs     | MedCPT (title) | BM25 (title)                | R@50000  |  20 |  18.198 |    9.809 |    27.613 | 15/20      | 0     |    0.001 |
| CLEF abs     | MedCPT (title) | BM25 (title)                | AP       |  20 |   3.242 |    1.492 |     5.272 | 15/20      | 0.001 |    0.023 |
| CLEF content | MedCPT (title) | Dense search (MedCPT, HyDE) | R@100    |  18 | -21.444 |  -32.193 |   -11.555 | 1/18       | 0     |    0.009 |
| CLEF content | MedCPT (title) | Dense search (MedCPT, HyDE) | R@1000   |  18 |  -7.371 |  -17.593 |     1.953 | 4/18       | 0.171 |    0.854 |
| CLEF content | MedCPT (title) | Dense search (MedCPT, HyDE) | R@5000   |  18 |  -2.631 |   -7.805 |     1.31  | 3/18       | 0.34  |    1     |
| CLEF content | MedCPT (title) | Dense search (MedCPT, HyDE) | R@50000  |  18 |  -0.405 |   -1.316 |     0.102 | 1/18       | 1     |    1     |
| CLEF content | MedCPT (title) | Dense search (MedCPT, HyDE) | AP       |  18 |  -8.514 |  -13.959 |    -3.627 | 2/18       | 0.004 |    0.051 |
| CLEF content | MedCPT (title) | BM25 (title)                | R@100    |  18 |  13.723 |    2.755 |    25.967 | 10/18      | 0.035 |    0.243 |
| CLEF content | MedCPT (title) | BM25 (title)                | R@1000   |  18 |  31.069 |   18.164 |    44.892 | 15/18      | 0     |    0.001 |
| CLEF content | MedCPT (title) | BM25 (title)                | R@5000   |  18 |  23.142 |   11.812 |    34.916 | 12/18      | 0.001 |    0.023 |
| CLEF content | MedCPT (title) | BM25 (title)                | R@50000  |  18 |  14.621 |    5.549 |    26.084 | 10/18      | 0.003 |    0.041 |
| CLEF content | MedCPT (title) | BM25 (title)                | AP       |  18 |   2.559 |    0.8   |     4.49  | 13/18      | 0.012 |    0.112 |
