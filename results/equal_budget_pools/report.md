# Equal reading budget: Boolean, dense and union pools ranked by PicoJev (20 intervention test reviews)

Pools, totals over the 20 reviews (Subtask 1 includes; an include outside a pool cannot be found in it):

|         |   records |   abstract-level includes |   content-level includes |
|:--------|----------:|--------------------------:|-------------------------:|
| boolean |     41996 |                       937 |                      510 |
| dense   |   1000000 |                      1213 |                      617 |
| union   |   1021940 |                      1231 |                      621 |

All Subtask 1 includes: 1,315 abstract level, 658 content level. Records in both pools: 20,056. Boolean search per review: median 1,268, range 61 to 9,160 records.

Scores of the records in both pools, dense file against Boolean file (per run, over reviews): mean absolute difference 0.8B s1 0.0013, 0.8B s2 0.0015, 0.8B s3 0.0014, 9B 0.0012; largest 0.8B s1 0.047, 0.8B s2 0.038, 0.8B s3 0.060, 9B 0.049; Spearman per review at least 0.9982.

Recall of the Subtask 1 includes (abs, all records) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    54.4 |    64.1 |    69   |     70   |     70   |    54.8 |     68.3 |                            937   |                                            18.1 | 20 / 20                 |
| 0.8B     | dense   |    58.3 |    70.9 |    77.7 |     82.8 |     86.4 |    58.3 |     81   |                           1090.7 |                                            19.7 | 20 / 20                 |
| 0.8B     | union   |    58.3 |    70.9 |    77.8 |     83.2 |     87.1 |    58.4 |     81.3 |                           1094   |                                            19.9 | 20 / 20                 |
| 9B       | boolean |    56.2 |    65   |    69.3 |     70   |     70   |    57.9 |     68.9 |                            937   |                                            13.9 | 20 / 20                 |
| 9B       | dense   |    64.2 |    73.3 |    80   |     85.2 |     88   |    62.1 |     84.9 |                           1096   |                                             5.5 | 20 / 20                 |
| 9B       | union   |    64.3 |    73.4 |    80.1 |     85.5 |     88.3 |    62.1 |     85.4 |                           1103   |                                             5.5 | 20 / 20                 |

Recall of the Subtask 1 includes (content, all records) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    73.5 |    79.3 |    81.8 |     82.5 |     82.5 |    72.7 |     81.5 |                              510 |                                             6.5 | 18 / 18                 |
| 0.8B     | dense   |    79.4 |    87.3 |    90.7 |     93.3 |     94.5 |    78.1 |     90.8 |                              580 |                                             6.5 | 18 / 18                 |
| 0.8B     | union   |    79.4 |    87.3 |    90.7 |     93.3 |     94.5 |    78.1 |     90.8 |                              579 |                                             6.5 | 18 / 18                 |
| 9B       | boolean |    77.1 |    80.2 |    82   |     82.5 |     82.5 |    77.6 |     82   |                              510 |                                             4.3 | 18 / 18                 |
| 9B       | dense   |    87.5 |    91.2 |    93.5 |     94.7 |     95.3 |    85.9 |     93.6 |                              590 |                                             3.5 | 18 / 18                 |
| 9B       | union   |    87.4 |    91.2 |    93.5 |     94.7 |     95.4 |    85.9 |     93.6 |                              593 |                                             3.5 | 18 / 18                 |

Recall of the Subtask 1 includes (abs, without the training records of the final models) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    56.1 |    66.1 |    71.1 |     72.1 |     72.1 |    56   |     70.4 |                            937   |                                            18.1 | 20 / 20                 |
| 0.8B     | dense   |    60   |    72.1 |    78.7 |     83.6 |     87   |    59.4 |     82.3 |                           1048.3 |                                            22.3 | 20 / 20                 |
| 0.8B     | union   |    59.9 |    72.1 |    78.9 |     84.1 |     87.7 |    59.5 |     82.6 |                           1052   |                                            22.6 | 20 / 20                 |
| 9B       | boolean |    57.9 |    67   |    71.4 |     72.1 |     72.1 |    59.1 |     71   |                            937   |                                            13.9 | 20 / 20                 |
| 9B       | dense   |    65.3 |    73.8 |    80.8 |     85.7 |     88.2 |    63.2 |     85.7 |                           1048   |                                             5.5 | 20 / 20                 |
| 9B       | union   |    65.2 |    74   |    80.8 |     86   |     88.8 |    63.2 |     86.1 |                           1055   |                                             5.5 | 20 / 20                 |

Recall of the Subtask 1 includes (content, without the training records of the final models) after reading n records from the top; n as a share of the review's Boolean search or absolute. Macro over reviews, %:

| system   | pool    |   R@10% |   R@25% |   R@50% |   R@100% |   R@200% |   R@100 |   R@1000 |   includes found at 100% (total) |   match95: median share of the Boolean workload | reviews that reach it   |
|:---------|:--------|--------:|--------:|--------:|---------:|---------:|--------:|---------:|---------------------------------:|------------------------------------------------:|:------------------------|
| 0.8B     | boolean |    74.7 |    80.6 |    83.2 |     83.9 |     83.9 |    73.7 |     82.8 |                            510   |                                             6.5 | 18 / 18                 |
| 0.8B     | dense   |    79.6 |    87.8 |    91.4 |     93.3 |     94.7 |    78.2 |     91.3 |                            559.7 |                                             7.1 | 18 / 18                 |
| 0.8B     | union   |    79.6 |    87.7 |    91   |     93.3 |     94.6 |    78.2 |     91.1 |                            558.3 |                                             7.1 | 18 / 18                 |
| 9B       | boolean |    78.4 |    81.6 |    83.4 |     83.9 |     83.9 |    78.5 |     83.4 |                            510   |                                             4.3 | 18 / 18                 |
| 9B       | dense   |    87.6 |    91.4 |    93.6 |     94.7 |     95.3 |    86.3 |     94.2 |                            568   |                                             4.1 | 18 / 18                 |
| 9B       | union   |    87.5 |    91.3 |    93.6 |     94.7 |     95.4 |    86.3 |     94.2 |                            571   |                                             4.1 | 18 / 18                 |

Paired differences in recall, abs, all records (95% bootstrap CI over reviews, two-sided randomization test, Holm over the 18 tests of the table):

| system   | comparison      | budget   |   n |    diff |   ci_low |   ci_high |   better |   worse |      p |   p_holm |
|:---------|:----------------|:---------|----:|--------:|---------:|----------:|---------:|--------:|-------:|---------:|
| 0.8B     | dense - boolean | R@25%    |  20 |  6.8    |  -0.831  |    14.3   |       12 |       6 | 0.107  |   0.757  |
| 0.8B     | dense - boolean | R@50%    |  20 |  8.65   |   0.593  |    16.4   |       10 |       8 | 0.0536 |   0.589  |
| 0.8B     | dense - boolean | R@100%   |  20 | 12.8    |   5.29   |    20.1   |       14 |       4 | 0.0049 |   0.0732 |
| 0.8B     | union - boolean | R@25%    |  20 |  6.79   |  -0.757  |    14.3   |       12 |       6 | 0.105  |   0.757  |
| 0.8B     | union - boolean | R@50%    |  20 |  8.8    |   0.859  |    16.6   |       10 |       8 | 0.0481 |   0.578  |
| 0.8B     | union - boolean | R@100%   |  20 | 13.2    |   5.85   |    20.3   |       14 |       4 | 0.0032 |   0.0512 |
| 0.8B     | union - dense   | R@25%    |  20 | -0.0024 |  -0.141  |     0.196 |        1 |       5 | 1      |   1      |
| 0.8B     | union - dense   | R@50%    |  20 |  0.159  |  -0.104  |     0.473 |        3 |       4 | 0.312  |   1      |
| 0.8B     | union - dense   | R@100%   |  20 |  0.403  |   0.0254 |     0.851 |        5 |       1 | 0.0946 |   0.757  |
| 9B       | dense - boolean | R@25%    |  20 |  8.26   |   0.0117 |    16.2   |       11 |       6 | 0.0701 |   0.683  |
| 9B       | dense - boolean | R@50%    |  20 | 10.7    |   2.42   |    18.5   |       12 |       6 | 0.0224 |   0.309  |
| 9B       | dense - boolean | R@100%   |  20 | 15.2    |   7.98   |    22.3   |       14 |       3 | 0.0011 |   0.0185 |
| 9B       | union - boolean | R@25%    |  20 |  8.4    |   0.0782 |    16.4   |       11 |       6 | 0.0683 |   0.683  |
| 9B       | union - boolean | R@50%    |  20 | 10.8    |   2.49   |    18.8   |       12 |       6 | 0.0221 |   0.309  |
| 9B       | union - boolean | R@100%   |  20 | 15.6    |   8.31   |    22.7   |       14 |       3 | 0.0009 |   0.0166 |
| 9B       | union - dense   | R@25%    |  20 |  0.139  |   0      |     0.417 |        1 |       0 | 1      |   1      |
| 9B       | union - dense   | R@50%    |  20 |  0.107  |  -0.118  |     0.44  |        2 |       1 | 0.75   |   1      |
| 9B       | union - dense   | R@100%   |  20 |  0.357  |   0.0667 |     0.746 |        4 |       0 | 0.124  |   0.757  |

Paired differences in recall, content, all records (95% bootstrap CI over reviews, two-sided randomization test, Holm over the 18 tests of the table):

| system   | comparison      | budget   |   n |    diff |   ci_low |   ci_high |   better |   worse |      p |   p_holm |
|:---------|:----------------|:---------|----:|--------:|---------:|----------:|---------:|--------:|-------:|---------:|
| 0.8B     | dense - boolean | R@25%    |  18 |  8.06   |    2.2   |    14.4   |       11 |       2 | 0.0201 |   0.201  |
| 0.8B     | dense - boolean | R@50%    |  18 |  8.93   |    1.73  |    16     |       12 |       2 | 0.0297 |   0.238  |
| 0.8B     | dense - boolean | R@100%   |  18 | 10.8    |    3.14  |    18.1   |       13 |       1 | 0.0142 |   0.17   |
| 0.8B     | union - boolean | R@25%    |  18 |  8.05   |    2.2   |    14.4   |       11 |       3 | 0.0203 |   0.201  |
| 0.8B     | union - boolean | R@50%    |  18 |  8.92   |    1.72  |    16     |       12 |       2 | 0.0299 |   0.238  |
| 0.8B     | union - boolean | R@100%   |  18 | 10.7    |    3.13  |    18.1   |       13 |       1 | 0.0143 |   0.17   |
| 0.8B     | union - dense   | R@25%    |  18 | -0.0057 |   -0.017 |     0     |        0 |       1 | 1      |   1      |
| 0.8B     | union - dense   | R@50%    |  18 | -0.0113 |   -0.034 |     0     |        0 |       1 | 1      |   1      |
| 0.8B     | union - dense   | R@100%   |  18 | -0.017  |   -0.051 |     0     |        0 |       1 | 1      |   1      |
| 9B       | dense - boolean | R@25%    |  18 | 11      |    4.87  |    17.6   |       12 |       2 | 0.0032 |   0.0527 |
| 9B       | dense - boolean | R@50%    |  18 | 11.5    |    4.81  |    18.6   |       13 |       1 | 0.0048 |   0.0666 |
| 9B       | dense - boolean | R@100%   |  18 | 12.1    |    5.4   |    19.1   |       13 |       1 | 0.0031 |   0.0527 |
| 9B       | union - boolean | R@25%    |  18 | 11      |    4.87  |    17.6   |       12 |       2 | 0.0032 |   0.0527 |
| 9B       | union - boolean | R@50%    |  18 | 11.5    |    4.83  |    18.7   |       13 |       1 | 0.0048 |   0.0666 |
| 9B       | union - boolean | R@100%   |  18 | 12.2    |    5.43  |    19.2   |       13 |       1 | 0.0029 |   0.0527 |
| 9B       | union - dense   | R@25%    |  18 |  0      |    0     |     0     |        0 |       0 | 1      |   1      |
| 9B       | union - dense   | R@50%    |  18 |  0.017  |    0     |     0.051 |        1 |       0 | 1      |   1      |
| 9B       | union - dense   | R@100%   |  18 |  0.051  |    0     |     0.153 |        1 |       0 | 1      |   1      |

