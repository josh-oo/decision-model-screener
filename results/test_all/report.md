# All 31 CLEF TAR 2019 Task 2 test reviews

Written by scripts/test_all_report.py. Macro over reviews; content level over the 28 reviews with content-level includes.

## Overall

| system                         |   ('abstract', 'MAP') |   ('abstract', 'R@10%') |   ('abstract', 'TNR@95%') |   ('abstract', 'WSS@95%') |   ('content', 'MAP') |   ('content', 'R@10%') |   ('content', 'TNR@95%') |   ('content', 'WSS@95%') |   ('', 'rec/s') |
|:-------------------------------|----------------------:|------------------------:|--------------------------:|--------------------------:|---------------------:|-----------------------:|-------------------------:|-------------------------:|----------------:|
| fine-tuned 0.8B                |                  53.6 |                    76.9 |                      81.9 |                      73.2 |                 50.4 |                   87.6 |                     89.3 |                     82   |             291 |
| fine-tuned 0.8B + review title |                  55.2 |                    78.1 |                      82.5 |                      73.7 |                 53.2 |                   88.8 |                     90.9 |                     83.5 |             219 |
| fine-tuned 4B                  |                  58.6 |                    80.4 |                      85.5 |                      76.5 |                 58.5 |                   91.3 |                     91.3 |                     84   |              57 |
| fine-tuned 9B                  |                  60.7 |                    78.9 |                      85.5 |                      76.6 |                 59.4 |                   91.1 |                     92   |                     84.6 |              32 |
| untrained 0.8B                 |                  20.1 |                    46.6 |                      52.5 |                      45.5 |                 14.7 |                   53.3 |                     60.3 |                     53.9 |             287 |
| untrained 4B                   |                  42.6 |                    68.8 |                      69   |                      61.2 |                 41.3 |                   81.8 |                     82   |                     75.1 |              57 |
| untrained 9B                   |                  49.4 |                    74.1 |                      76   |                      67.7 |                 50.1 |                   87.3 |                     88.1 |                     80.9 |              30 |
| Jev (API)                      |                  50   |                    74.7 |                      73.3 |                      64.9 |                 54.2 |                   88.8 |                     87.9 |                     80.6 |             nan |
| LGAR (API)                     |                  49.7 |                    76.2 |                      76.8 |                      68.9 |                 44.6 |                   89.7 |                     87.9 |                     80.9 |             nan |
| monoT5-3B                      |                  30.8 |                    59.7 |                      62.8 |                      55.6 |                 22.8 |                   70   |                     73.8 |                     67.2 |             nan |
| MedCPT bi-encoder              |                  28.7 |                    57.8 |                      63.1 |                      55.9 |                 20.2 |                   65.7 |                     70.3 |                     63.9 |             nan |
| BM25                           |                  18.4 |                    43.2 |                      38.3 |                      32   |                 13.4 |                   49   |                     50.8 |                     45   |             nan |

## By review type (reviews: Intervention 20/18, DTA 8/8, qualitative 2/1, prognosis 1/1, abstract/content)

| system                         |   ('abstract', 'Intervention') |   ('abstract', 'DTA') |   ('abstract', 'qualitative') |   ('abstract', 'prognosis') |   ('content', 'Intervention') |   ('content', 'DTA') |   ('content', 'qualitative') |   ('content', 'prognosis') |
|:-------------------------------|-------------------------------:|----------------------:|------------------------------:|----------------------------:|------------------------------:|---------------------:|-----------------------------:|---------------------------:|
| fine-tuned 0.8B                |                           59.8 |                  45   |                          24.8 |                        57.3 |                          58.3 |                 35.3 |                         37.8 |                       42.6 |
| fine-tuned 0.8B + review title |                           62.5 |                  44   |                          24.6 |                        60.3 |                          62.3 |                 34.9 |                         43.3 |                       44.9 |
| fine-tuned 4B                  |                           66.6 |                  45.9 |                          29.2 |                        60.7 |                          70.4 |                 34.7 |                         45.6 |                       49   |
| fine-tuned 9B                  |                           68.5 |                  48.7 |                          29.3 |                        63.2 |                          71.1 |                 34.9 |                         54.8 |                       49.4 |
| untrained 0.8B                 |                           20.7 |                  20.9 |                           7.5 |                        25.6 |                          15.9 |                 12.6 |                          9.3 |                       15.9 |
| untrained 4B                   |                           45.9 |                  35.9 |                          24.9 |                        64.8 |                          49.9 |                 21.6 |                         35.8 |                       50.3 |
| untrained 9B                   |                           54.1 |                  42.2 |                          26.2 |                        60.9 |                          58.6 |                 32.9 |                         39.2 |                       46.6 |
| Jev (API)                      |                           53.8 |                  44.3 |                          29.5 |                        60.2 |                          62   |                 38.6 |                         41.9 |                       50.8 |
| LGAR (API)                     |                           56.8 |                  35   |                          28.2 |                        67.9 |                          50.8 |                 30.5 |                         37.7 |                       52.6 |
| monoT5-3B                      |                           37.2 |                  20.1 |                          14.2 |                        21.1 |                          27.4 |                 13.9 |                         21   |                       13.3 |
| MedCPT bi-encoder              |                           33.3 |                  21.3 |                          16.8 |                        19.2 |                          23.2 |                 14.6 |                         20.4 |                        9.9 |
| BM25                           |                           22.3 |                  13.1 |                           5.8 |                         8.1 |                          17   |                  7.4 |                          5.4 |                        4.3 |

## Paired (95% bootstrap CI; two-sided paired randomization p, Holm within each family)

| level    | metric   |    A |    B |   A-B |   CI low |   CI high | A>B   |       p | comparison                      | family   |   p Holm |
|:---------|:---------|-----:|-----:|------:|---------:|----------:|:------|--------:|:--------------------------------|:---------|---------:|
| abstract | MAP      | 53.6 | 20.1 |  33.5 |     25.7 |      42.1 | 30/31 | 0       | fine-tuned - untrained 0.8B     | trained  |   0      |
| abstract | TNR@95%  | 81.9 | 52.5 |  29.4 |     23.3 |      36.4 | 31/31 | 0       | fine-tuned - untrained 0.8B     | trained  |   0      |
| abstract | WSS@95%  | 73.2 | 45.5 |  27.6 |     22   |      34.1 | 31/31 | 0       | fine-tuned - untrained 0.8B     | trained  |   0      |
| content  | MAP      | 50.4 | 14.7 |  35.7 |     25.9 |      45.9 | 26/28 | 0       | fine-tuned - untrained 0.8B     | trained  |   0      |
| content  | TNR@95%  | 89.3 | 60.3 |  29   |     21.7 |      36.8 | 27/28 | 0       | fine-tuned - untrained 0.8B     | trained  |   0      |
| content  | WSS@95%  | 82   | 53.9 |  28.2 |     21.1 |      35.7 | 27/28 | 0       | fine-tuned - untrained 0.8B     | trained  |   0      |
| abstract | MAP      | 58.6 | 42.6 |  16.1 |     11.7 |      20.7 | 29/31 | 0       | fine-tuned - untrained 4B       | trained  |   0      |
| abstract | TNR@95%  | 85.5 | 69   |  16.5 |     10.9 |      23   | 29/31 | 0       | fine-tuned - untrained 4B       | trained  |   0      |
| abstract | WSS@95%  | 76.5 | 61.2 |  15.3 |     10.2 |      21.3 | 29/31 | 0       | fine-tuned - untrained 4B       | trained  |   0      |
| content  | MAP      | 58.5 | 41.3 |  17.3 |     11.6 |      23.8 | 25/28 | 0       | fine-tuned - untrained 4B       | trained  |   0      |
| content  | TNR@95%  | 91.3 | 82   |   9.3 |      5   |      14.5 | 26/28 | 0       | fine-tuned - untrained 4B       | trained  |   0      |
| content  | WSS@95%  | 84   | 75.1 |   9   |      4.8 |      13.9 | 26/28 | 0       | fine-tuned - untrained 4B       | trained  |   0      |
| abstract | MAP      | 60.7 | 49.4 |  11.3 |      7.3 |      16   | 30/31 | 0       | fine-tuned - untrained 9B       | trained  |   0      |
| abstract | TNR@95%  | 85.5 | 76   |   9.5 |      5   |      15   | 28/31 | 1e-05   | fine-tuned - untrained 9B       | trained  |   0      |
| abstract | WSS@95%  | 76.6 | 67.7 |   8.9 |      4.7 |      14.2 | 28/31 | 1e-05   | fine-tuned - untrained 9B       | trained  |   0      |
| content  | MAP      | 59.4 | 50.1 |   9.3 |      5.6 |      13.2 | 25/28 | 3e-05   | fine-tuned - untrained 9B       | trained  |   0.0001 |
| content  | TNR@95%  | 92   | 88.1 |   4   |      1.8 |       6.8 | 23/28 | 3e-05   | fine-tuned - untrained 9B       | trained  |   0.0001 |
| content  | WSS@95%  | 84.6 | 80.9 |   3.8 |      1.7 |       6.6 | 23/28 | 3e-05   | fine-tuned - untrained 9B       | trained  |   0.0001 |
| abstract | MAP      | 53.6 | 50   |   3.6 |     -0.7 |       8.6 | 21/31 | 0.14217 | fine-tuned 0.8B - Jev (API)     | API      |   0.9405 |
| abstract | TNR@95%  | 81.9 | 73.3 |   8.6 |      3.6 |      13.7 | 20/31 | 0.00193 | fine-tuned 0.8B - Jev (API)     | API      |   0.0366 |
| abstract | WSS@95%  | 73.2 | 64.9 |   8.3 |      3.6 |      13   | 20/31 | 0.00149 | fine-tuned 0.8B - Jev (API)     | API      |   0.0297 |
| content  | MAP      | 50.4 | 54.2 |  -3.8 |     -9.2 |       1.8 | 9/28  | 0.20113 | fine-tuned 0.8B - Jev (API)     | API      |   1      |
| content  | TNR@95%  | 89.3 | 87.9 |   1.4 |     -1.1 |       4.4 | 15/28 | 0.37059 | fine-tuned 0.8B - Jev (API)     | API      |   1      |
| content  | WSS@95%  | 82   | 80.6 |   1.4 |     -0.9 |       4.4 | 15/28 | 0.35324 | fine-tuned 0.8B - Jev (API)     | API      |   1      |
| abstract | MAP      | 53.6 | 49.7 |   3.9 |     -1.1 |       8.6 | 20/31 | 0.13436 | fine-tuned 0.8B - LGAR (API)    | API      |   0.9405 |
| abstract | TNR@95%  | 81.9 | 76.8 |   5.1 |      0.3 |      10   | 19/31 | 0.05085 | fine-tuned 0.8B - LGAR (API)    | API      |   0.6101 |
| abstract | WSS@95%  | 73.2 | 68.9 |   4.3 |     -0.1 |       8.8 | 19/31 | 0.07069 | fine-tuned 0.8B - LGAR (API)    | API      |   0.6863 |
| content  | MAP      | 50.4 | 44.6 |   5.8 |     -1.2 |      12.6 | 17/28 | 0.11502 | fine-tuned 0.8B - LGAR (API)    | API      |   0.9202 |
| content  | TNR@95%  | 89.3 | 87.9 |   1.4 |     -1.3 |       4.3 | 15/28 | 0.35009 | fine-tuned 0.8B - LGAR (API)    | API      |   1      |
| content  | WSS@95%  | 82   | 80.9 |   1.1 |     -1.4 |       3.8 | 15/28 | 0.41638 | fine-tuned 0.8B - LGAR (API)    | API      |   1      |
| abstract | MAP      | 58.6 | 50   |   8.7 |      4.4 |      13.3 | 25/31 | 0.00037 | fine-tuned 4B - Jev (API)       | API      |   0.0091 |
| abstract | TNR@95%  | 85.5 | 73.3 |  12.2 |      7   |      17.6 | 29/31 | 5e-05   | fine-tuned 4B - Jev (API)       | API      |   0.0015 |
| abstract | WSS@95%  | 76.5 | 64.9 |  11.6 |      6.8 |      16.6 | 29/31 | 4e-05   | fine-tuned 4B - Jev (API)       | API      |   0.0013 |
| content  | MAP      | 58.5 | 54.2 |   4.3 |     -0   |       8.8 | 17/28 | 0.06863 | fine-tuned 4B - Jev (API)       | API      |   0.6863 |
| content  | TNR@95%  | 91.3 | 87.9 |   3.5 |      0.8 |       7.1 | 20/28 | 0.01085 | fine-tuned 4B - Jev (API)       | API      |   0.141  |
| content  | WSS@95%  | 84   | 80.6 |   3.4 |      0.9 |       7.1 | 20/28 | 0.00638 | fine-tuned 4B - Jev (API)       | API      |   0.102  |
| abstract | MAP      | 58.6 | 49.7 |   8.9 |      4.3 |      13.3 | 27/31 | 0.00052 | fine-tuned 4B - LGAR (API)      | API      |   0.0119 |
| abstract | TNR@95%  | 85.5 | 76.8 |   8.7 |      4   |      13.6 | 24/31 | 0.00104 | fine-tuned 4B - LGAR (API)      | API      |   0.0228 |
| abstract | WSS@95%  | 76.5 | 68.9 |   7.6 |      3.5 |      12.1 | 24/31 | 0.00125 | fine-tuned 4B - LGAR (API)      | API      |   0.0263 |
| content  | MAP      | 58.5 | 44.6 |  14   |      8.1 |      20.3 | 21/28 | 0.0001  | fine-tuned 4B - LGAR (API)      | API      |   0.0027 |
| content  | TNR@95%  | 91.3 | 87.9 |   3.5 |      1.1 |       6.2 | 20/28 | 0.00874 | fine-tuned 4B - LGAR (API)      | API      |   0.131  |
| content  | WSS@95%  | 84   | 80.9 |   3.1 |      1   |       5.7 | 20/28 | 0.00881 | fine-tuned 4B - LGAR (API)      | API      |   0.131  |
| abstract | MAP      | 60.7 | 50   |  10.8 |      5.8 |      16.3 | 25/31 | 9e-05   | fine-tuned 9B - Jev (API)       | API      |   0.0027 |
| abstract | TNR@95%  | 85.5 | 73.3 |  12.2 |      7   |      17.5 | 25/31 | 8e-05   | fine-tuned 9B - Jev (API)       | API      |   0.0024 |
| abstract | WSS@95%  | 76.6 | 64.9 |  11.7 |      6.7 |      16.6 | 25/31 | 6e-05   | fine-tuned 9B - Jev (API)       | API      |   0.002  |
| content  | MAP      | 59.4 | 54.2 |   5.2 |      0.2 |      10.3 | 18/28 | 0.05641 | fine-tuned 9B - Jev (API)       | API      |   0.6205 |
| content  | TNR@95%  | 92   | 87.9 |   4.2 |      1.4 |       8.2 | 21/28 | 0.00045 | fine-tuned 9B - Jev (API)       | API      |   0.0108 |
| content  | WSS@95%  | 84.6 | 80.6 |   4   |      1.4 |       8   | 21/28 | 0.00031 | fine-tuned 9B - Jev (API)       | API      |   0.008  |
| abstract | MAP      | 60.7 | 49.7 |  11   |      7.2 |      15.2 | 29/31 | 0       | fine-tuned 9B - LGAR (API)      | API      |   0      |
| abstract | TNR@95%  | 85.5 | 76.8 |   8.7 |      4.8 |      13   | 25/31 | 4e-05   | fine-tuned 9B - LGAR (API)      | API      |   0.0014 |
| abstract | WSS@95%  | 76.6 | 68.9 |   7.7 |      4.3 |      11.5 | 25/31 | 4e-05   | fine-tuned 9B - LGAR (API)      | API      |   0.0014 |
| content  | MAP      | 59.4 | 44.6 |  14.8 |      8.5 |      21.2 | 21/28 | 0.00013 | fine-tuned 9B - LGAR (API)      | API      |   0.0035 |
| content  | TNR@95%  | 92   | 87.9 |   4.1 |      1.6 |       7.3 | 19/28 | 0.004   | fine-tuned 9B - LGAR (API)      | API      |   0.0719 |
| content  | WSS@95%  | 84.6 | 80.9 |   3.8 |      1.4 |       6.5 | 19/28 | 0.00401 | fine-tuned 9B - LGAR (API)      | API      |   0.0719 |
| abstract | MAP      | 58.6 | 53.6 |   5   |      3.2 |       7   | 24/31 | 1e-05   | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0001 |
| abstract | TNR@95%  | 85.5 | 81.9 |   3.6 |      1.7 |       5.5 | 27/31 | 0.00087 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0056 |
| abstract | WSS@95%  | 76.5 | 73.2 |   3.4 |      1.5 |       5.1 | 27/31 | 0.00107 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0056 |
| content  | MAP      | 58.5 | 50.4 |   8.1 |      3.4 |      12.5 | 22/28 | 0.00216 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0065 |
| content  | TNR@95%  | 91.3 | 89.3 |   2   |      0.9 |       3.4 | 22/28 | 0.00052 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0052 |
| content  | WSS@95%  | 84   | 82   |   2   |      0.9 |       3.3 | 22/28 | 0.00052 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0052 |
| abstract | MAP      | 60.7 | 53.6 |   7.1 |      4.3 |      10.4 | 25/31 | 0       | fine-tuned 9B - fine-tuned 0.8B | size     |   0      |
| abstract | TNR@95%  | 85.5 | 81.9 |   3.6 |      1.6 |       6   | 24/31 | 0.00077 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0056 |
| abstract | WSS@95%  | 76.6 | 73.2 |   3.4 |      1.5 |       5.8 | 24/31 | 0.00073 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0056 |
| content  | MAP      | 59.4 | 50.4 |   9   |      4.3 |      13.4 | 22/28 | 0.0007  | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0056 |
| content  | TNR@95%  | 92   | 89.3 |   2.7 |      1.1 |       4.6 | 21/28 | 0.00297 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0065 |
| content  | WSS@95%  | 84.6 | 82   |   2.6 |      1   |       4.5 | 21/28 | 0.00311 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0065 |

## GPU time for all 82,421 test records (measured seconds; US$ at 2.69 per GPU hour)

| system          |   runs |   seconds |   minutes |   records_per_s_pooled |   usd |   usd_per_1000_records |
|:----------------|-------:|----------:|----------:|-----------------------:|------:|-----------------------:|
| fine-tuned 0.8B |      3 |       289 |       4.8 |                  285.6 |  0.22 |                 0.0026 |
| fine-tuned 4B   |      1 |      1457 |      24.3 |                   56.6 |  1.09 |                 0.0132 |
| fine-tuned 9B   |      1 |      2631 |      43.9 |                   31.3 |  1.97 |                 0.0239 |

## Table markers (paired randomization test, Holm per column group)

| group        | level    | metric   | system          | vs                |   n |   A-B | A>B   |      p |   p Holm |
|:-------------|:---------|:---------|:----------------|:------------------|----:|------:|:------|-------:|---------:|
| All          | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |  31 |   3.6 | 21/31 | 0.1422 |   0.9405 |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  31 |   8.6 | 20/31 | 0.0019 |   0.0366 |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  31 |   8.3 | 20/31 | 0.0015 |   0.0297 |
| All          | content  | MAP      | fine-tuned 0.8B | Jev (API)         |  28 |  -3.8 | 9/28  | 0.2011 |   1      |
| All          | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  28 |   1.4 | 15/28 | 0.3706 |   1      |
| All          | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  28 |   1.4 | 15/28 | 0.3532 |   1      |
| All          | abstract | MAP      | fine-tuned 0.8B | LGAR (API)        |  31 |   3.9 | 20/31 | 0.1344 |   0.9405 |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  31 |   5.1 | 19/31 | 0.0508 |   0.6101 |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  31 |   4.3 | 19/31 | 0.0707 |   0.6863 |
| All          | content  | MAP      | fine-tuned 0.8B | LGAR (API)        |  28 |   5.8 | 17/28 | 0.115  |   0.9202 |
| All          | content  | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  28 |   1.4 | 15/28 | 0.3501 |   1      |
| All          | content  | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  28 |   1.1 | 15/28 | 0.4164 |   1      |
| All          | abstract | MAP      | fine-tuned 0.8B | monoT5-3B         |  31 |  22.8 | 29/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  31 |  19.1 | 28/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  31 |  17.6 | 28/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 0.8B | monoT5-3B         |  28 |  27.6 | 27/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  28 |  15.5 | 27/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  28 |  14.8 | 27/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  31 |  25   | 30/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  31 |  18.8 | 29/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  31 |  17.2 | 29/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  28 |  30.2 | 26/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  28 |  19   | 26/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  28 |  18.1 | 26/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 0.8B | BM25              |  31 |  35.2 | 31/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | BM25              |  31 |  43.6 | 29/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | BM25              |  31 |  41.1 | 29/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 0.8B | BM25              |  28 |  37   | 28/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 0.8B | BM25              |  28 |  38.5 | 28/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 0.8B | BM25              |  28 |  37   | 28/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 4B   | Jev (API)         |  31 |   8.7 | 25/31 | 0.0004 |   0.0091 |
| All          | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |  31 |  12.2 | 29/31 | 0      |   0.0015 |
| All          | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |  31 |  11.6 | 29/31 | 0      |   0.0013 |
| All          | content  | MAP      | fine-tuned 4B   | Jev (API)         |  28 |   4.3 | 17/28 | 0.0686 |   0.6863 |
| All          | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |  28 |   3.5 | 20/28 | 0.0108 |   0.141  |
| All          | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |  28 |   3.4 | 20/28 | 0.0064 |   0.102  |
| All          | abstract | MAP      | fine-tuned 4B   | LGAR (API)        |  31 |   8.9 | 27/31 | 0.0005 |   0.0119 |
| All          | abstract | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  31 |   8.7 | 24/31 | 0.001  |   0.0228 |
| All          | abstract | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  31 |   7.6 | 24/31 | 0.0013 |   0.0263 |
| All          | content  | MAP      | fine-tuned 4B   | LGAR (API)        |  28 |  14   | 21/28 | 0.0001 |   0.0027 |
| All          | content  | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  28 |   3.5 | 20/28 | 0.0087 |   0.131  |
| All          | content  | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  28 |   3.1 | 20/28 | 0.0088 |   0.131  |
| All          | abstract | MAP      | fine-tuned 4B   | monoT5-3B         |  31 |  27.9 | 30/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  31 |  22.7 | 29/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  31 |  20.9 | 29/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 4B   | monoT5-3B         |  28 |  35.8 | 27/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  28 |  17.6 | 28/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  28 |  16.8 | 28/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  31 |  30   | 31/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  31 |  22.4 | 31/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  31 |  20.6 | 31/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  28 |  38.4 | 28/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  28 |  21.1 | 28/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  28 |  20.1 | 28/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 4B   | BM25              |  31 |  40.2 | 31/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 4B   | BM25              |  31 |  47.2 | 30/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 4B   | BM25              |  31 |  44.5 | 30/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 4B   | BM25              |  28 |  45.1 | 28/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 4B   | BM25              |  28 |  40.5 | 28/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 4B   | BM25              |  28 |  39   | 28/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 9B   | Jev (API)         |  31 |  10.8 | 25/31 | 0.0001 |   0.0027 |
| All          | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |  31 |  12.2 | 25/31 | 0.0001 |   0.0024 |
| All          | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |  31 |  11.7 | 25/31 | 0.0001 |   0.002  |
| All          | content  | MAP      | fine-tuned 9B   | Jev (API)         |  28 |   5.2 | 18/28 | 0.0564 |   0.6205 |
| All          | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |  28 |   4.2 | 21/28 | 0.0005 |   0.0108 |
| All          | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |  28 |   4   | 21/28 | 0.0003 |   0.008  |
| All          | abstract | MAP      | fine-tuned 9B   | LGAR (API)        |  31 |  11   | 29/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  31 |   8.7 | 25/31 | 0      |   0.0014 |
| All          | abstract | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  31 |   7.7 | 25/31 | 0      |   0.0014 |
| All          | content  | MAP      | fine-tuned 9B   | LGAR (API)        |  28 |  14.8 | 21/28 | 0.0001 |   0.0035 |
| All          | content  | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  28 |   4.1 | 19/28 | 0.004  |   0.0719 |
| All          | content  | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  28 |   3.8 | 19/28 | 0.004  |   0.0719 |
| All          | abstract | MAP      | fine-tuned 9B   | monoT5-3B         |  31 |  30   | 31/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  31 |  22.7 | 30/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  31 |  21   | 30/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 9B   | monoT5-3B         |  28 |  36.6 | 27/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  28 |  18.3 | 28/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  28 |  17.4 | 28/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  31 |  32.1 | 31/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  31 |  22.4 | 31/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  31 |  20.7 | 31/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  28 |  39.2 | 28/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  28 |  21.8 | 28/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  28 |  20.8 | 28/28 | 0      |   0      |
| All          | abstract | MAP      | fine-tuned 9B   | BM25              |  31 |  42.3 | 31/31 | 0      |   0      |
| All          | abstract | TNR@95%  | fine-tuned 9B   | BM25              |  31 |  47.2 | 30/31 | 0      |   0      |
| All          | abstract | WSS@95%  | fine-tuned 9B   | BM25              |  31 |  44.5 | 30/31 | 0      |   0      |
| All          | content  | MAP      | fine-tuned 9B   | BM25              |  28 |  46   | 28/28 | 0      |   0      |
| All          | content  | TNR@95%  | fine-tuned 9B   | BM25              |  28 |  41.2 | 28/28 | 0      |   0      |
| All          | content  | WSS@95%  | fine-tuned 9B   | BM25              |  28 |  39.6 | 28/28 | 0      |   0      |
| Intervention | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |  20 |   6   | 15/20 | 0.0678 |   0.8139 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  20 |  10   | 14/20 | 0.0111 |   0.211  |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  20 |   9.6 | 14/20 | 0.0089 |   0.1781 |
| Intervention | content  | MAP      | fine-tuned 0.8B | Jev (API)         |  18 |  -3.7 | 5/18  | 0.2778 |   1      |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  18 |   0.1 | 9/18  | 0.9709 |   1      |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  18 |   0.3 | 9/18  | 0.9529 |   1      |
| Intervention | abstract | MAP      | fine-tuned 0.8B | LGAR (API)        |  20 |   3   | 12/20 | 0.4303 |   1      |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  20 |   5.2 | 12/20 | 0.1097 |   1      |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  20 |   4.5 | 12/20 | 0.1356 |   1      |
| Intervention | content  | MAP      | fine-tuned 0.8B | LGAR (API)        |  18 |   7.5 | 10/18 | 0.1294 |   1      |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  18 |   0   | 8/18  | 0.9872 |   1      |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  18 |  -0.2 | 8/18  | 0.8832 |   1      |
| Intervention | abstract | MAP      | fine-tuned 0.8B | monoT5-3B         |  20 |  22.6 | 18/20 | 0      |   0.0012 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  20 |  18.8 | 17/20 | 0.0003 |   0.0101 |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  20 |  17.5 | 17/20 | 0.0003 |   0.0101 |
| Intervention | content  | MAP      | fine-tuned 0.8B | monoT5-3B         |  18 |  30.9 | 17/18 | 0      |   0.0013 |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  18 |  13.5 | 17/18 | 0.0002 |   0.0066 |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  18 |  12.9 | 17/18 | 0.0002 |   0.0067 |
| Intervention | abstract | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  20 |  26.5 | 19/20 | 0      |   0.0003 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  20 |  19.3 | 19/20 | 0      |   0.0004 |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  20 |  17.9 | 19/20 | 0      |   0.0004 |
| Intervention | content  | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  18 |  35.1 | 17/18 | 0      |   0.0016 |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  18 |  17.1 | 17/18 | 0.0001 |   0.0035 |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  18 |  16.3 | 17/18 | 0.0001 |   0.0035 |
| Intervention | abstract | MAP      | fine-tuned 0.8B | BM25              |  20 |  37.5 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | BM25              |  20 |  42.4 | 18/20 | 0      |   0.001  |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | BM25              |  20 |  39.8 | 18/20 | 0      |   0.001  |
| Intervention | content  | MAP      | fine-tuned 0.8B | BM25              |  18 |  41.3 | 18/18 | 0      |   0.0006 |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | BM25              |  18 |  40.4 | 18/18 | 0      |   0.0006 |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | BM25              |  18 |  38.9 | 18/18 | 0      |   0.0006 |
| Intervention | abstract | MAP      | fine-tuned 4B   | Jev (API)         |  20 |  12.8 | 19/20 | 0      |   0.0006 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |  20 |  13.6 | 19/20 | 0.0015 |   0.0444 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |  20 |  12.9 | 19/20 | 0.0012 |   0.0362 |
| Intervention | content  | MAP      | fine-tuned 4B   | Jev (API)         |  18 |   8.4 | 12/18 | 0.0028 |   0.0624 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |  18 |   3.2 | 13/18 | 0.2074 |   1      |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |  18 |   3.2 | 13/18 | 0.1575 |   1      |
| Intervention | abstract | MAP      | fine-tuned 4B   | LGAR (API)        |  20 |   9.7 | 18/20 | 0.0081 |   0.1699 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  20 |   8.8 | 14/20 | 0.0168 |   0.2683 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  20 |   7.8 | 14/20 | 0.019  |   0.2856 |
| Intervention | content  | MAP      | fine-tuned 4B   | LGAR (API)        |  18 |  19.6 | 14/18 | 0.0004 |   0.0137 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  18 |   3.1 | 12/18 | 0.0293 |   0.4106 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  18 |   2.7 | 12/18 | 0.0297 |   0.4106 |
| Intervention | abstract | MAP      | fine-tuned 4B   | monoT5-3B         |  20 |  29.4 | 19/20 | 0      |   0.0003 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  20 |  22.3 | 18/20 | 0      |   0.0015 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  20 |  20.7 | 18/20 | 0      |   0.0015 |
| Intervention | content  | MAP      | fine-tuned 4B   | monoT5-3B         |  18 |  43.1 | 18/18 | 0      |   0.0006 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  18 |  16.5 | 18/18 | 0      |   0.0006 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  18 |  15.9 | 18/18 | 0      |   0.0006 |
| Intervention | abstract | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  20 |  33.3 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  20 |  22.8 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  20 |  21.1 | 20/20 | 0      |   0.0002 |
| Intervention | content  | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  18 |  47.2 | 18/18 | 0      |   0.0006 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  18 |  20.1 | 18/18 | 0      |   0.0006 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  18 |  19.3 | 18/18 | 0      |   0.0006 |
| Intervention | abstract | MAP      | fine-tuned 4B   | BM25              |  20 |  44.2 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | BM25              |  20 |  45.9 | 19/20 | 0      |   0.0009 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | BM25              |  20 |  43.1 | 19/20 | 0      |   0.0009 |
| Intervention | content  | MAP      | fine-tuned 4B   | BM25              |  18 |  53.4 | 18/18 | 0      |   0.0006 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | BM25              |  18 |  43.4 | 18/18 | 0      |   0.0006 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | BM25              |  18 |  41.8 | 18/18 | 0      |   0.0006 |
| Intervention | abstract | MAP      | fine-tuned 9B   | Jev (API)         |  20 |  14.8 | 18/20 | 0      |   0.0006 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |  20 |  13.6 | 16/20 | 0.0021 |   0.0525 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |  20 |  13   | 16/20 | 0.0017 |   0.0461 |
| Intervention | content  | MAP      | fine-tuned 9B   | Jev (API)         |  18 |   9.1 | 12/18 | 0.0015 |   0.0444 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |  18 |   4.5 | 13/18 | 0.0146 |   0.248  |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |  18 |   4.4 | 13/18 | 0.0113 |   0.211  |
| Intervention | abstract | MAP      | fine-tuned 9B   | LGAR (API)        |  20 |  11.7 | 19/20 | 0.0001 |   0.0024 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  20 |   8.8 | 15/20 | 0.0021 |   0.0525 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  20 |   7.9 | 15/20 | 0.0021 |   0.0525 |
| Intervention | content  | MAP      | fine-tuned 9B   | LGAR (API)        |  18 |  20.3 | 15/18 | 0.0001 |   0.003  |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  18 |   4.3 | 13/18 | 0.0016 |   0.0461 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  18 |   3.9 | 13/18 | 0.0016 |   0.0461 |
| Intervention | abstract | MAP      | fine-tuned 9B   | monoT5-3B         |  20 |  31.4 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  20 |  22.3 | 19/20 | 0      |   0.0009 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  20 |  20.9 | 19/20 | 0      |   0.0009 |
| Intervention | content  | MAP      | fine-tuned 9B   | monoT5-3B         |  18 |  43.7 | 18/18 | 0      |   0.0006 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  18 |  17.8 | 18/18 | 0      |   0.0006 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  18 |  17.1 | 18/18 | 0      |   0.0006 |
| Intervention | abstract | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  20 |  35.3 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  20 |  22.8 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  20 |  21.3 | 20/20 | 0      |   0.0002 |
| Intervention | content  | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  18 |  47.9 | 18/18 | 0      |   0.0006 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  18 |  21.4 | 18/18 | 0      |   0.0006 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  18 |  20.5 | 18/18 | 0      |   0.0006 |
| Intervention | abstract | MAP      | fine-tuned 9B   | BM25              |  20 |  46.2 | 20/20 | 0      |   0.0002 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | BM25              |  20 |  46   | 19/20 | 0      |   0.0009 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | BM25              |  20 |  43.2 | 19/20 | 0      |   0.0009 |
| Intervention | content  | MAP      | fine-tuned 9B   | BM25              |  18 |  54.1 | 18/18 | 0      |   0.0006 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | BM25              |  18 |  44.7 | 18/18 | 0      |   0.0006 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | BM25              |  18 |  43   | 18/18 | 0      |   0.0006 |
| DTA          | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |   8 |   0.7 | 5/8   | 0.8516 |   1      |
| DTA          | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   8.6 | 5/8   | 0.1094 |   1      |
| DTA          | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   8.4 | 5/8   | 0.1094 |   1      |
| DTA          | content  | MAP      | fine-tuned 0.8B | Jev (API)         |   8 |  -3.3 | 4/8   | 0.6484 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   4   | 5/8   | 0.0625 |   1      |
| DTA          | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   3.8 | 5/8   | 0.0625 |   1      |
| DTA          | abstract | MAP      | fine-tuned 0.8B | LGAR (API)        |   8 |  10   | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |   8 |   9.2 | 7/8   | 0.0156 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |   8 |   7.8 | 7/8   | 0.0156 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 0.8B | LGAR (API)        |   8 |   4.8 | 6/8   | 0.5    |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |   8 |   5.6 | 7/8   | 0.0234 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |   8 |   5.2 | 7/8   | 0.0234 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 0.8B | monoT5-3B         |   8 |  24.8 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |   8 |  20.7 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |   8 |  18.3 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 0.8B | monoT5-3B         |   8 |  21.4 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |   8 |  19.2 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |   8 |  18   | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |   8 |  23.7 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   8 |  18.6 | 7/8   | 0.0156 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   8 |  16.3 | 7/8   | 0.0156 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |   8 |  20.8 | 7/8   | 0.0234 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   8 |  22.6 | 7/8   | 0.0156 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   8 |  21.3 | 7/8   | 0.0156 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 0.8B | BM25              |   8 |  31.8 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 0.8B | BM25              |   8 |  42.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 0.8B | BM25              |   8 |  39.9 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 0.8B | BM25              |   8 |  27.9 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 0.8B | BM25              |   8 |  28.9 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 0.8B | BM25              |   8 |  27.5 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 4B   | Jev (API)         |   8 |   1.6 | 4/8   | 0.7031 |   1      |
| DTA          | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |   8 |  10.1 | 7/8   | 0.0703 |   1      |
| DTA          | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |   8 |   9.7 | 7/8   | 0.0703 |   1      |
| DTA          | content  | MAP      | fine-tuned 4B   | Jev (API)         |   8 |  -3.9 | 4/8   | 0.3516 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |   8 |   4.4 | 6/8   | 0.0312 |   0.7188 |
| DTA          | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |   8 |   4.1 | 6/8   | 0.0312 |   0.7188 |
| DTA          | abstract | MAP      | fine-tuned 4B   | LGAR (API)        |   8 |  10.9 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 4B   | LGAR (API)        |   8 |  10.7 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 4B   | LGAR (API)        |   8 |   9.1 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 4B   | LGAR (API)        |   8 |   4.2 | 6/8   | 0.2031 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 4B   | LGAR (API)        |   8 |   6   | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 4B   | LGAR (API)        |   8 |   5.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 4B   | monoT5-3B         |   8 |  25.8 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 4B   | monoT5-3B         |   8 |  22.2 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 4B   | monoT5-3B         |   8 |  19.5 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 4B   | monoT5-3B         |   8 |  20.7 | 7/8   | 0.0156 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 4B   | monoT5-3B         |   8 |  19.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 4B   | monoT5-3B         |   8 |  18.4 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 4B   | MedCPT bi-encoder |   8 |  24.7 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |   8 |  20.1 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |   8 |  17.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 4B   | MedCPT bi-encoder |   8 |  20.1 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |   8 |  23   | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |   8 |  21.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 4B   | BM25              |   8 |  32.8 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 4B   | BM25              |   8 |  44.1 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 4B   | BM25              |   8 |  41.2 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 4B   | BM25              |   8 |  27.2 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 4B   | BM25              |   8 |  29.3 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 4B   | BM25              |   8 |  27.9 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 9B   | Jev (API)         |   8 |   4.4 | 5/8   | 0.4297 |   1      |
| DTA          | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |   8 |  10.3 | 7/8   | 0.0469 |   0.8906 |
| DTA          | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |   8 |   9.7 | 7/8   | 0.0703 |   1      |
| DTA          | content  | MAP      | fine-tuned 9B   | Jev (API)         |   8 |  -3.7 | 5/8   | 0.4922 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |   8 |   3.8 | 6/8   | 0.0312 |   0.7188 |
| DTA          | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |   8 |   3.5 | 6/8   | 0.0312 |   0.7188 |
| DTA          | abstract | MAP      | fine-tuned 9B   | LGAR (API)        |   8 |  13.7 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 9B   | LGAR (API)        |   8 |  10.9 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 9B   | LGAR (API)        |   8 |   9.2 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 9B   | LGAR (API)        |   8 |   4.4 | 5/8   | 0.4453 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 9B   | LGAR (API)        |   8 |   5.4 | 6/8   | 0.0859 |   1      |
| DTA          | content  | WSS@95%  | fine-tuned 9B   | LGAR (API)        |   8 |   4.9 | 6/8   | 0.0859 |   1      |
| DTA          | abstract | MAP      | fine-tuned 9B   | monoT5-3B         |   8 |  28.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 9B   | monoT5-3B         |   8 |  22.4 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 9B   | monoT5-3B         |   8 |  19.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 9B   | monoT5-3B         |   8 |  20.9 | 7/8   | 0.0156 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 9B   | monoT5-3B         |   8 |  19   | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 9B   | monoT5-3B         |   8 |  17.7 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 9B   | MedCPT bi-encoder |   8 |  27.5 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |   8 |  20.3 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |   8 |  17.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 9B   | MedCPT bi-encoder |   8 |  20.3 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |   8 |  22.4 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |   8 |  21   | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | MAP      | fine-tuned 9B   | BM25              |   8 |  35.6 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | TNR@95%  | fine-tuned 9B   | BM25              |   8 |  44.2 | 8/8   | 0.0078 |   0.7031 |
| DTA          | abstract | WSS@95%  | fine-tuned 9B   | BM25              |   8 |  41.2 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | MAP      | fine-tuned 9B   | BM25              |   8 |  27.4 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | TNR@95%  | fine-tuned 9B   | BM25              |   8 |  28.7 | 8/8   | 0.0078 |   0.7031 |
| DTA          | content  | WSS@95%  | fine-tuned 9B   | BM25              |   8 |  27.3 | 8/8   | 0.0078 |   0.7031 |
| qualitative  | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |   2 |  -4.8 | 1/2   | 1      |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   2 |  -3.9 | 0/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   2 |  -3.9 | 0/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 0.8B | Jev (API)         |   1 |  -4.1 | 0/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   1 |  -1.8 | 0/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   1 |  -1.8 | 0/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 0.8B | LGAR (API)        |   2 |  -3.5 | 0/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |   2 |  -6.7 | 0/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |   2 |  -6.6 | 0/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 0.8B | LGAR (API)        |   1 |   0.1 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |   1 |  -2.2 | 0/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |   1 |  -2.2 | 0/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 0.8B | monoT5-3B         |   2 |  10.5 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |   2 |  12.2 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |   2 |  12.1 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 0.8B | monoT5-3B         |   1 |  16.9 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |   1 |   2.6 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |   1 |   2.6 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |   2 |   7.9 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   2 |   7.6 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   2 |   7.5 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |   1 |  17.4 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   1 |   2.6 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   1 |   2.5 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 0.8B | BM25              |   2 |  18.9 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 0.8B | BM25              |   2 |  55.2 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 0.8B | BM25              |   2 |  54.5 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 0.8B | BM25              |   1 |  32.5 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 0.8B | BM25              |   1 |  51.4 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 0.8B | BM25              |   1 |  51.1 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 4B   | Jev (API)         |   2 |  -0.3 | 1/2   | 1      |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |   2 |   7.6 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |   2 |   7.5 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 4B   | Jev (API)         |   1 |   3.6 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |   1 |  -0.6 | 0/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |   1 |  -0.5 | 0/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 4B   | LGAR (API)        |   2 |   1   | 1/2   | 1      |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 4B   | LGAR (API)        |   2 |   4.8 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 4B   | LGAR (API)        |   2 |   4.7 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 4B   | LGAR (API)        |   1 |   7.8 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 4B   | LGAR (API)        |   1 |  -1   | 0/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 4B   | LGAR (API)        |   1 |  -1   | 0/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 4B   | monoT5-3B         |   2 |  15   | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 4B   | monoT5-3B         |   2 |  23.7 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 4B   | monoT5-3B         |   2 |  23.5 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 4B   | monoT5-3B         |   1 |  24.6 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 4B   | monoT5-3B         |   1 |   3.9 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 4B   | monoT5-3B         |   1 |   3.8 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 4B   | MedCPT bi-encoder |   2 |  12.3 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |   2 |  19.1 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |   2 |  18.8 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 4B   | MedCPT bi-encoder |   1 |  25.1 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |   1 |   3.8 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |   1 |   3.8 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 4B   | BM25              |   2 |  23.3 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 4B   | BM25              |   2 |  66.7 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 4B   | BM25              |   2 |  65.9 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 4B   | BM25              |   1 |  40.2 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 4B   | BM25              |   1 |  52.6 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 4B   | BM25              |   1 |  52.3 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 9B   | Jev (API)         |   2 |  -0.2 | 1/2   | 1      |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |   2 |   7.7 | 1/2   | 1      |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |   2 |   7.5 | 1/2   | 1      |   1      |
| qualitative  | content  | MAP      | fine-tuned 9B   | Jev (API)         |   1 |  12.9 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |   1 |   0.4 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |   1 |   0.4 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 9B   | LGAR (API)        |   2 |   1.1 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 9B   | LGAR (API)        |   2 |   4.9 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 9B   | LGAR (API)        |   2 |   4.8 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 9B   | LGAR (API)        |   1 |  17.1 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 9B   | LGAR (API)        |   1 |  -0.1 | 0/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 9B   | LGAR (API)        |   1 |  -0.1 | 0/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 9B   | monoT5-3B         |   2 |  15.1 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 9B   | monoT5-3B         |   2 |  23.9 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 9B   | monoT5-3B         |   2 |  23.5 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 9B   | monoT5-3B         |   1 |  33.8 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 9B   | monoT5-3B         |   1 |   4.8 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 9B   | monoT5-3B         |   1 |   4.8 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 9B   | MedCPT bi-encoder |   2 |  12.5 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |   2 |  19.2 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |   2 |  18.9 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 9B   | MedCPT bi-encoder |   1 |  34.4 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |   1 |   4.7 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |   1 |   4.7 | 1/1   | 1      |   1      |
| qualitative  | abstract | MAP      | fine-tuned 9B   | BM25              |   2 |  23.5 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 9B   | BM25              |   2 |  66.8 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 9B   | BM25              |   2 |  65.9 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 9B   | BM25              |   1 |  49.4 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 9B   | BM25              |   1 |  53.6 | 1/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 9B   | BM25              |   1 |  53.2 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |   1 |  -2.9 | 0/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   4.6 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   4.3 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 0.8B | Jev (API)         |   1 |  -8.2 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   7   | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   6.8 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 0.8B | LGAR (API)        |   1 | -10.6 | 0/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |   1 |  -7.6 | 0/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |   1 |  -7.1 | 0/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 0.8B | LGAR (API)        |   1 | -10   | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |   1 |  -3.4 | 0/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |   1 |  -3.3 | 0/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 0.8B | monoT5-3B         |   1 |  36.2 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |   1 |  26   | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |   1 |  24.5 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 0.8B | monoT5-3B         |   1 |  29.3 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |   1 |  36.4 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |   1 |  35.3 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |   1 |  38.1 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   1 |  33.6 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   1 |  31.7 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |   1 |  32.6 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   1 |  42.3 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |   1 |  41.1 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 0.8B | BM25              |   1 |  49.2 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 0.8B | BM25              |   1 |  52.9 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 0.8B | BM25              |   1 |  49.8 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 0.8B | BM25              |   1 |  38.3 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 0.8B | BM25              |   1 |  67.7 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 0.8B | BM25              |   1 |  65.8 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 4B   | Jev (API)         |   1 |   0.5 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |   1 |  10.8 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |   1 |  10.2 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 4B   | Jev (API)         |   1 |  -1.8 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |   1 |   5   | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |   1 |   4.9 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 4B   | LGAR (API)        |   1 |  -7.3 | 0/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 4B   | LGAR (API)        |   1 |  -1.3 | 0/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 4B   | LGAR (API)        |   1 |  -1.2 | 0/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 4B   | LGAR (API)        |   1 |  -3.6 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 4B   | LGAR (API)        |   1 |  -5.3 | 0/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 4B   | LGAR (API)        |   1 |  -5.2 | 0/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 4B   | monoT5-3B         |   1 |  39.6 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 4B   | monoT5-3B         |   1 |  32.3 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 4B   | monoT5-3B         |   1 |  30.4 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 4B   | monoT5-3B         |   1 |  35.7 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 4B   | monoT5-3B         |   1 |  34.4 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 4B   | monoT5-3B         |   1 |  33.4 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 4B   | MedCPT bi-encoder |   1 |  41.4 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |   1 |  39.8 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |   1 |  37.6 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 4B   | MedCPT bi-encoder |   1 |  39.1 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |   1 |  40.4 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |   1 |  39.2 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 4B   | BM25              |   1 |  52.6 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 4B   | BM25              |   1 |  59.1 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 4B   | BM25              |   1 |  55.7 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 4B   | BM25              |   1 |  44.7 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 4B   | BM25              |   1 |  65.8 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 4B   | BM25              |   1 |  63.9 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 9B   | Jev (API)         |   1 |   3   | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |   1 |   9.2 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |   1 |   8.7 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 9B   | Jev (API)         |   1 |  -1.4 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |   1 |   5.2 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |   1 |   5   | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 9B   | LGAR (API)        |   1 |  -4.8 | 0/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 9B   | LGAR (API)        |   1 |  -3   | 0/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 9B   | LGAR (API)        |   1 |  -2.8 | 0/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 9B   | LGAR (API)        |   1 |  -3.1 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 9B   | LGAR (API)        |   1 |  -5.2 | 0/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 9B   | LGAR (API)        |   1 |  -5   | 0/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 9B   | monoT5-3B         |   1 |  42.1 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 9B   | monoT5-3B         |   1 |  30.6 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 9B   | monoT5-3B         |   1 |  28.9 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 9B   | monoT5-3B         |   1 |  36.1 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 9B   | monoT5-3B         |   1 |  34.5 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 9B   | monoT5-3B         |   1 |  33.6 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 9B   | MedCPT bi-encoder |   1 |  43.9 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |   1 |  38.2 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |   1 |  36   | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 9B   | MedCPT bi-encoder |   1 |  39.5 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |   1 |  40.5 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |   1 |  39.4 | 1/1   | 1      |   1      |
| prognosis    | abstract | MAP      | fine-tuned 9B   | BM25              |   1 |  55.1 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 9B   | BM25              |   1 |  57.5 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 9B   | BM25              |   1 |  54.2 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 9B   | BM25              |   1 |  45.2 | 1/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 9B   | BM25              |   1 |  65.9 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 9B   | BM25              |   1 |  64   | 1/1   | 1      |   1      |

Figure 1 whisker 0.8B MAP abstract: 53.6 [45.1, 61.9] (n=31)
Figure 1 whisker 4B MAP abstract: 58.6 [50.0, 67.1] (n=31)
Figure 1 whisker 9B MAP abstract: 60.7 [52.5, 68.8] (n=31)
Figure 1 whisker 0.8B WSS@95% abstract: 73.2 [66.6, 79.1] (n=31)
Figure 1 whisker 4B WSS@95% abstract: 76.5 [70.1, 82.3] (n=31)
Figure 1 whisker 9B WSS@95% abstract: 76.6 [70.1, 82.5] (n=31)