# Equal reading budget: Boolean, dense and union pools ranked by PicoJev (20 intervention test reviews)

Pools, totals over the 20 reviews (Subtask 1 includes; an include outside a pool cannot be found in it):

|         |   records |   abstract-level includes |   content-level includes |
|:--------|----------:|--------------------------:|-------------------------:|
| boolean |     41996 |                       937 |                      510 |
| dense   |   1000000 |                      1222 |                      616 |
| union   |   1022688 |                      1233 |                      622 |

All Subtask 1 includes: 1,315 abstract level, 658 content level. Records in both pools: 19,308. Boolean search per review: median 1,268, range 61 to 9,160 records.

Scores of the records in both pools, dense file against Boolean file (per run, over reviews): mean absolute difference 0.8B s1 0.0015, 0.8B s2 0.0013, 0.8B s3 0.0016, 9B 0.0011; largest 0.8B s1 0.051, 0.8B s2 0.038, 0.8B s3 0.058, 9B 0.143; Spearman per review at least 0.9986.

Recall of the Subtask 1 includes (abs, all records) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    54.4 |    64.1 |    69   |     70   |     70   |    54.8 |     68.3 |                            937   |                                            18.1 | 20 / 20                 |
| 0.8B     | dense   |    58.6 |    71.3 |    77.7 |     82.7 |     86   |    59   |     80.7 |                           1057.7 |                                            20   | 20 / 20                 |
| 0.8B     | union   |    58.6 |    71   |    77.6 |     82.8 |     86.2 |    59   |     80.7 |                           1058.3 |                                            20.2 | 20 / 20                 |
| 9B       | boolean |    56.2 |    65   |    69.3 |     70   |     70   |    57.9 |     68.9 |                            937   |                                            13.9 | 20 / 20                 |
| 9B       | dense   |    64.5 |    74.6 |    80.4 |     84.2 |     88   |    62.4 |     84.9 |                           1068   |                                             5.5 | 20 / 20                 |
| 9B       | union   |    64.6 |    74.7 |    80.5 |     84.5 |     88.4 |    62.3 |     85.1 |                           1072   |                                             5.5 | 20 / 20                 |

Recall of the Subtask 1 includes (content, all records) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    73.5 |    79.3 |    81.8 |     82.5 |     82.5 |    72.7 |     81.5 |                            510   |                                             6.5 | 18 / 18                 |
| 0.8B     | dense   |    78.9 |    87.3 |    90.6 |     92.4 |     93.7 |    77.8 |     89.9 |                            557.7 |                                             5.6 | 17 / 18                 |
| 0.8B     | union   |    78.9 |    87.3 |    90.4 |     92.4 |     93.7 |    77.8 |     90   |                            557.7 |                                             5.7 | 18 / 18                 |
| 9B       | boolean |    77.1 |    80.2 |    82   |     82.5 |     82.5 |    77.6 |     82   |                            510   |                                             4.3 | 18 / 18                 |
| 9B       | dense   |    87.4 |    91.1 |    93.2 |     94.5 |     95   |    85.5 |     93.2 |                            581   |                                             2.9 | 17 / 18                 |
| 9B       | union   |    87.4 |    90.9 |    92.9 |     94.5 |     95.2 |    85.5 |     93.3 |                            582   |                                             3.5 | 18 / 18                 |

Recall of the Subtask 1 includes (abs, without the training records of the final models) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    56.1 |    66.1 |    71.1 |     72.1 |     72.1 |    56   |     70.4 |                            937   |                                            18.1 | 20 / 20                 |
| 0.8B     | dense   |    60   |    72.4 |    78.7 |     83.6 |     86.8 |    60   |     81.9 |                           1017   |                                            23   | 20 / 20                 |
| 0.8B     | union   |    59.9 |    72.2 |    78.7 |     83.7 |     87   |    59.9 |     81.9 |                           1018.3 |                                            23.2 | 20 / 20                 |
| 9B       | boolean |    57.9 |    67   |    71.4 |     72.1 |     72.1 |    59.1 |     71   |                            937   |                                            13.9 | 20 / 20                 |
| 9B       | dense   |    65.6 |    75.3 |    81.2 |     84.8 |     88.4 |    63.3 |     85.6 |                           1021   |                                             5.5 | 20 / 20                 |
| 9B       | union   |    65.8 |    75.3 |    81.3 |     85   |     88.7 |    63.3 |     85.8 |                           1023   |                                             5.5 | 20 / 20                 |

Recall of the Subtask 1 includes (content, without the training records of the final models) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    74.7 |    80.6 |    83.2 |     83.9 |     83.9 |    73.7 |     82.8 |                            510   |                                             6.5 | 18 / 18                 |
| 0.8B     | dense   |    79.1 |    87.5 |    90.9 |     92.4 |     93.8 |    78   |     90.1 |                            535.7 |                                             5.2 | 17 / 18                 |
| 0.8B     | union   |    79.1 |    87.5 |    90.9 |     92.4 |     93.9 |    78   |     90.2 |                            535.7 |                                             6.1 | 18 / 18                 |
| 9B       | boolean |    78.4 |    81.6 |    83.4 |     83.9 |     83.9 |    78.5 |     83.4 |                            510   |                                             4.3 | 18 / 18                 |
| 9B       | dense   |    87.5 |    91.2 |    93.4 |     94.5 |     95   |    85.7 |     93.4 |                            557   |                                             4.1 | 17 / 18                 |
| 9B       | union   |    87.5 |    91.1 |    93.3 |     94.5 |     95.2 |    85.7 |     93.5 |                            558   |                                             4.1 | 18 / 18                 |

Paired differences in recall, abs, all records (95% bootstrap CI over reviews, two-sided randomization test, Holm over the 18 tests of the table):

| system   | comparison      | budget   |   n |    diff |   ci_low |   ci_high |   better |   worse |      p |   p_holm |
|:---------|:----------------|:---------|----:|--------:|---------:|----------:|---------:|--------:|-------:|---------:|
| 0.8B     | dense - boolean | R@25%    |  20 |  7.2    |   0.341  |   14.2    |       11 |       7 | 0.0658 |   0.527  |
| 0.8B     | dense - boolean | R@50%    |  20 |  8.68   |   1.11   |   16.2    |       10 |       8 | 0.0429 |   0.429  |
| 0.8B     | dense - boolean | R@100%   |  20 | 12.8    |   5.62   |   19.8    |       14 |       4 | 0.0033 |   0.0516 |
| 0.8B     | union - boolean | R@25%    |  20 |  6.94   |   0.151  |   13.9    |       11 |       7 | 0.0732 |   0.527  |
| 0.8B     | union - boolean | R@50%    |  20 |  8.62   |   1.04   |   16.1    |       10 |       8 | 0.0447 |   0.429  |
| 0.8B     | union - boolean | R@100%   |  20 | 12.8    |   5.68   |   19.9    |       14 |       4 | 0.0032 |   0.0516 |
| 0.8B     | union - dense   | R@25%    |  20 | -0.264  |  -0.666  |   -0.0177 |        0 |       4 | 0.125  |   0.75   |
| 0.8B     | union - dense   | R@50%    |  20 | -0.0667 |  -0.2    |    0      |        0 |       1 | 1      |   1      |
| 0.8B     | union - dense   | R@100%   |  20 |  0.0696 |  -0.0183 |    0.19   |        3 |       1 | 0.25   |   1      |
| 9B       | dense - boolean | R@25%    |  20 |  9.65   |   2.61   |   16.7    |       10 |       7 | 0.0188 |   0.226  |
| 9B       | dense - boolean | R@50%    |  20 | 11.1    |   3.26   |   18.8    |       12 |       5 | 0.0148 |   0.208  |
| 9B       | dense - boolean | R@100%   |  20 | 14.2    |   6.7    |   21.5    |       13 |       5 | 0.0022 |   0.0377 |
| 9B       | union - boolean | R@25%    |  20 |  9.7    |   2.56   |   16.9    |       10 |       7 | 0.0199 |   0.226  |
| 9B       | union - boolean | R@50%    |  20 | 11.2    |   3.24   |   18.9    |       12 |       5 | 0.015  |   0.208  |
| 9B       | union - boolean | R@100%   |  20 | 14.5    |   6.94   |   21.8    |       13 |       5 | 0.0021 |   0.0369 |
| 9B       | union - dense   | R@25%    |  20 |  0.0502 |  -0.231  |    0.405  |        1 |       2 | 1      |   1      |
| 9B       | union - dense   | R@50%    |  20 |  0.0605 |  -0.2    |    0.405  |        1 |       2 | 1      |   1      |
| 9B       | union - dense   | R@100%   |  20 |  0.276  |   0.0235 |    0.617  |        4 |       0 | 0.125  |   0.75   |

Paired differences in recall, content, all records (95% bootstrap CI over reviews, two-sided randomization test, Holm over the 18 tests of the table):

| system   | comparison      | budget   |   n |   diff |   ci_low |   ci_high |   better |   worse |      p |   p_holm |
|:---------|:----------------|:---------|----:|-------:|---------:|----------:|---------:|--------:|-------:|---------:|
| 0.8B     | dense - boolean | R@25%    |  18 |  7.97  |    2.01  |    14.5   |       11 |       3 | 0.0238 |   0.286  |
| 0.8B     | dense - boolean | R@50%    |  18 |  8.83  |    0.906 |    16.3   |       12 |       2 | 0.0449 |   0.359  |
| 0.8B     | dense - boolean | R@100%   |  18 |  9.9   |    1.62  |    17.7   |       12 |       1 | 0.0325 |   0.325  |
| 0.8B     | union - boolean | R@25%    |  18 |  7.97  |    2.01  |    14.5   |       11 |       3 | 0.0238 |   0.286  |
| 0.8B     | union - boolean | R@50%    |  18 |  8.6   |    0.737 |    16.1   |       12 |       2 | 0.0488 |   0.359  |
| 0.8B     | union - boolean | R@100%   |  18 |  9.9   |    1.62  |    17.7   |       12 |       1 | 0.0325 |   0.325  |
| 0.8B     | union - dense   | R@25%    |  18 |  0     |    0     |     0     |        0 |       0 | 1      |   1      |
| 0.8B     | union - dense   | R@50%    |  18 | -0.232 |   -0.694 |     0     |        0 |       1 | 1      |   1      |
| 0.8B     | union - dense   | R@100%   |  18 |  0     |    0     |     0     |        0 |       0 | 1      |   1      |
| 9B       | dense - boolean | R@25%    |  18 | 10.8   |    4.69  |    17.5   |       12 |       2 | 0.0038 |   0.0605 |
| 9B       | dense - boolean | R@50%    |  18 | 11.3   |    4.27  |    18.5   |       13 |       1 | 0.0076 |   0.106  |
| 9B       | dense - boolean | R@100%   |  18 | 12     |    5.26  |    19     |       13 |       1 | 0.0032 |   0.0571 |
| 9B       | union - boolean | R@25%    |  18 | 10.7   |    4.36  |    17.4   |       12 |       2 | 0.0054 |   0.0806 |
| 9B       | union - boolean | R@50%    |  18 | 10.9   |    4.1   |    17.9   |       13 |       1 | 0.0076 |   0.106  |
| 9B       | union - boolean | R@100%   |  18 | 12     |    5.28  |    19     |       13 |       1 | 0.0032 |   0.0571 |
| 9B       | union - dense   | R@25%    |  18 | -0.163 |   -0.473 |     0     |        0 |       2 | 0.5    |   1      |
| 9B       | union - dense   | R@50%    |  18 | -0.347 |   -1.04  |     0     |        0 |       1 | 1      |   1      |
| 9B       | union - dense   | R@100%   |  18 |  0.017 |    0     |     0.051 |        1 |       0 | 1      |   1      |

