# CLEF TAR 2019 Subtask 1 test labels, 20 intervention reviews

Official files (CLEF-TAR/tar) identical to the copies in the Lagopoulos fork: True.

Subtask 1 files hold positives only. `extra` = Subtask 1 includes that are not Subtask 2 includes; `ours` = our reference-list matches among the dense candidates outside the Boolean search (content level: section Included studies).

| | abstract level | content level |
|---|---|---|
| Subtask 1 includes | 1,315 | 658 |
| Subtask 2 includes (Boolean search) | 937 | 510 |
| Subtask 2 includes that are Subtask 1 includes | 937 | 510 |
| extra | 378 | 148 |
| extra inside the Boolean search | 0 | 0 |
| extra among the 50,000 dense candidates | 294 | 111 |
| ours | 294 | 106 |
| ours that are extra | 267 | 100 |
| extra among the dense candidates, not ours | 27 | 11 |

## PicoJev order against MedCPT order of the same 50,000 candidates (macro over reviews, %)

Difference with 95% bootstrap CI over reviews (10,000 resamples), paired randomization test, Holm over the 16 tests.

| labels       | system   | metric   |   n |   medcpt |   value |   diff |   ci_low |   ci_high | better   |    p |   p_holm |
|:-------------|:---------|:---------|----:|---------:|--------:|-------:|---------:|----------:|:---------|-----:|---------:|
| CLEF abs     | 0.8B     | R@100    |  20 |    38.97 |   58.27 |  19.3  |    13.55 |     24.81 | 18/20    | 0    |     0    |
| CLEF abs     | 0.8B     | R@1000   |  20 |    66.69 |   80.95 |  14.26 |     9.22 |     19.46 | 16/20    | 0    |     0    |
| CLEF abs     | 0.8B     | R@5000   |  20 |    84.55 |   90.38 |   5.84 |     2.69 |      9.26 | 12/20    | 0    |     0.01 |
| CLEF abs     | 0.8B     | AP       |  20 |    17.52 |   42.4  |  24.87 |    17.35 |     32.22 | 19/20    | 0    |     0    |
| CLEF abs     | 9B       | R@100    |  20 |    38.97 |   62.11 |  23.14 |    17.32 |     29.07 | 19/20    | 0    |     0    |
| CLEF abs     | 9B       | R@1000   |  20 |    66.69 |   84.9  |  18.21 |    13.24 |     23.34 | 18/20    | 0    |     0    |
| CLEF abs     | 9B       | R@5000   |  20 |    84.55 |   91.38 |   6.83 |     3.44 |     10.62 | 11/20    | 0    |     0.01 |
| CLEF abs     | 9B       | AP       |  20 |    17.52 |   50.93 |  33.41 |    26.82 |     40.05 | 20/20    | 0    |     0    |
| CLEF content | 0.8B     | R@100    |  18 |    55.19 |   78.13 |  22.94 |    15.09 |     30.89 | 15/18    | 0    |     0    |
| CLEF content | 0.8B     | R@1000   |  18 |    81.23 |   90.83 |   9.6  |     4.07 |     16.27 | 9/18     | 0    |     0.01 |
| CLEF content | 0.8B     | R@5000   |  18 |    92.43 |   95.68 |   3.25 |     0.26 |      6.79 | 7/18     | 0.07 |     0.07 |
| CLEF content | 0.8B     | AP       |  18 |    15.86 |   50.64 |  34.79 |    24.28 |     45.95 | 18/18    | 0    |     0    |
| CLEF content | 9B       | R@100    |  18 |    55.19 |   85.92 |  30.73 |    21.22 |     40.47 | 16/18    | 0    |     0    |
| CLEF content | 9B       | R@1000   |  18 |    81.23 |   93.64 |  12.41 |     5.76 |     20.02 | 10/18    | 0    |     0.01 |
| CLEF content | 9B       | R@5000   |  18 |    92.43 |   96.35 |   3.92 |     0.89 |      7.48 | 7/18     | 0.03 |     0.06 |
| CLEF content | 9B       | AP       |  18 |    15.86 |   64.13 |  48.28 |    37.94 |     58.77 | 18/18    | 0    |     0    |
