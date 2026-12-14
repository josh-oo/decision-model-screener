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
| Jev (API)                      |                  50.1 |                    74.8 |                      73.9 |                      65.5 |                 54.2 |                   88.8 |                     87.9 |                     80.6 |             nan |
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
| Jev (API)                      |                           53.8 |                  44.6 |                          29.7 |                        60.1 |                          62   |                 38.8 |                         42.3 |                       50.5 |
| LGAR (API)                     |                           56.8 |                  35   |                          28.2 |                        67.9 |                          50.8 |                 30.5 |                         37.7 |                       52.6 |
| monoT5-3B                      |                           37.2 |                  20.1 |                          14.2 |                        21.1 |                          27.4 |                 13.9 |                         21   |                       13.3 |
| MedCPT bi-encoder              |                           33.3 |                  21.3 |                          16.8 |                        19.2 |                          23.2 |                 14.6 |                         20.4 |                        9.9 |
| BM25                           |                           22.3 |                  13.1 |                           5.8 |                         8.1 |                          17   |                  7.4 |                          5.4 |                        4.3 |

## Paired (95% bootstrap CI; two-sided paired randomization p, Holm within each family)

| level    | metric   |    A |    B |   A-B |   CI low |   CI high | A>B   |       p | comparison                      | family   |   p Holm |
|:---------|:---------|-----:|-----:|------:|---------:|----------:|:------|--------:|:--------------------------------|:---------|---------:|
| abstract | MAP      | 53.6 | 20.1 |  33.5 |     25.7 |      42.1 | 30/31 | 1e-05   | fine-tuned - untrained 0.8B     | trained  |   0.0002 |
| abstract | TNR@95%  | 81.9 | 52.5 |  29.4 |     23.3 |      36.4 | 31/31 | 1e-05   | fine-tuned - untrained 0.8B     | trained  |   0.0002 |
| abstract | WSS@95%  | 73.2 | 45.5 |  27.6 |     22   |      34.1 | 31/31 | 1e-05   | fine-tuned - untrained 0.8B     | trained  |   0.0002 |
| content  | MAP      | 50.4 | 14.7 |  35.7 |     25.9 |      45.9 | 26/28 | 1e-05   | fine-tuned - untrained 0.8B     | trained  |   0.0002 |
| content  | TNR@95%  | 89.3 | 60.3 |  29   |     21.7 |      36.8 | 27/28 | 1e-05   | fine-tuned - untrained 0.8B     | trained  |   0.0002 |
| content  | WSS@95%  | 82   | 53.9 |  28.2 |     21.1 |      35.7 | 27/28 | 1e-05   | fine-tuned - untrained 0.8B     | trained  |   0.0002 |
| abstract | MAP      | 58.6 | 42.6 |  16.1 |     11.7 |      20.7 | 29/31 | 1e-05   | fine-tuned - untrained 4B       | trained  |   0.0002 |
| abstract | TNR@95%  | 85.5 | 69   |  16.5 |     10.9 |      23   | 29/31 | 1e-05   | fine-tuned - untrained 4B       | trained  |   0.0002 |
| abstract | WSS@95%  | 76.5 | 61.2 |  15.3 |     10.2 |      21.3 | 29/31 | 1e-05   | fine-tuned - untrained 4B       | trained  |   0.0002 |
| content  | MAP      | 58.5 | 41.3 |  17.3 |     11.6 |      23.8 | 25/28 | 1e-05   | fine-tuned - untrained 4B       | trained  |   0.0002 |
| content  | TNR@95%  | 91.3 | 82   |   9.3 |      5   |      14.5 | 26/28 | 1e-05   | fine-tuned - untrained 4B       | trained  |   0.0002 |
| content  | WSS@95%  | 84   | 75.1 |   9   |      4.8 |      13.9 | 26/28 | 1e-05   | fine-tuned - untrained 4B       | trained  |   0.0002 |
| abstract | MAP      | 60.7 | 49.4 |  11.3 |      7.3 |      16   | 30/31 | 1e-05   | fine-tuned - untrained 9B       | trained  |   0.0002 |
| abstract | TNR@95%  | 85.5 | 76   |   9.5 |      5   |      15   | 28/31 | 1e-05   | fine-tuned - untrained 9B       | trained  |   0.0002 |
| abstract | WSS@95%  | 76.6 | 67.7 |   8.9 |      4.7 |      14.2 | 28/31 | 1e-05   | fine-tuned - untrained 9B       | trained  |   0.0002 |
| content  | MAP      | 59.4 | 50.1 |   9.3 |      5.6 |      13.2 | 25/28 | 2e-05   | fine-tuned - untrained 9B       | trained  |   0.0002 |
| content  | TNR@95%  | 92   | 88.1 |   4   |      1.8 |       6.8 | 23/28 | 3e-05   | fine-tuned - untrained 9B       | trained  |   0.0002 |
| content  | WSS@95%  | 84.6 | 80.9 |   3.8 |      1.7 |       6.6 | 23/28 | 3e-05   | fine-tuned - untrained 9B       | trained  |   0.0002 |
| abstract | MAP      | 53.6 | 50.1 |   3.5 |     -0.9 |       8.4 | 20/31 | 0.155   | fine-tuned 0.8B - Jev (API)     | API      |   0.9341 |
| abstract | TNR@95%  | 81.9 | 73.9 |   8   |      3.3 |      12.9 | 20/31 | 0.00283 | fine-tuned 0.8B - Jev (API)     | API      |   0.0538 |
| abstract | WSS@95%  | 73.2 | 65.5 |   7.6 |      3.3 |      12.2 | 20/31 | 0.00232 | fine-tuned 0.8B - Jev (API)     | API      |   0.0464 |
| content  | MAP      | 50.4 | 54.2 |  -3.8 |     -9.1 |       1.7 | 9/28  | 0.19671 | fine-tuned 0.8B - Jev (API)     | API      |   0.9835 |
| content  | TNR@95%  | 89.3 | 87.9 |   1.4 |     -1.1 |       4.4 | 15/28 | 0.375   | fine-tuned 0.8B - Jev (API)     | API      |   1      |
| content  | WSS@95%  | 82   | 80.6 |   1.4 |     -0.9 |       4.3 | 15/28 | 0.35564 | fine-tuned 0.8B - Jev (API)     | API      |   1      |
| abstract | MAP      | 53.6 | 49.7 |   3.9 |     -1.2 |       8.6 | 20/31 | 0.13344 | fine-tuned 0.8B - LGAR (API)    | API      |   0.9341 |
| abstract | TNR@95%  | 81.9 | 76.8 |   5.1 |      0.4 |       9.9 | 19/31 | 0.05057 | fine-tuned 0.8B - LGAR (API)    | API      |   0.6068 |
| abstract | WSS@95%  | 73.2 | 68.9 |   4.3 |     -0.1 |       8.7 | 19/31 | 0.07042 | fine-tuned 0.8B - LGAR (API)    | API      |   0.7042 |
| content  | MAP      | 50.4 | 44.6 |   5.8 |     -1   |      12.5 | 17/28 | 0.1149  | fine-tuned 0.8B - LGAR (API)    | API      |   0.9192 |
| content  | TNR@95%  | 89.3 | 87.9 |   1.4 |     -1.3 |       4.3 | 15/28 | 0.35061 | fine-tuned 0.8B - LGAR (API)    | API      |   1      |
| content  | WSS@95%  | 82   | 80.9 |   1.1 |     -1.4 |       3.8 | 15/28 | 0.41655 | fine-tuned 0.8B - LGAR (API)    | API      |   1      |
| abstract | MAP      | 58.6 | 50.1 |   8.6 |      4.1 |      13.2 | 25/31 | 0.00051 | fine-tuned 4B - Jev (API)       | API      |   0.0122 |
| abstract | TNR@95%  | 85.5 | 73.9 |  11.6 |      6.6 |      16.8 | 29/31 | 6e-05   | fine-tuned 4B - Jev (API)       | API      |   0.002  |
| abstract | WSS@95%  | 76.5 | 65.5 |  11   |      6.4 |      15.8 | 29/31 | 5e-05   | fine-tuned 4B - Jev (API)       | API      |   0.0017 |
| content  | MAP      | 58.5 | 54.2 |   4.3 |     -0.1 |       8.9 | 17/28 | 0.07308 | fine-tuned 4B - Jev (API)       | API      |   0.7042 |
| content  | TNR@95%  | 91.3 | 87.9 |   3.4 |      0.8 |       7.1 | 20/28 | 0.012   | fine-tuned 4B - Jev (API)       | API      |   0.156  |
| content  | WSS@95%  | 84   | 80.6 |   3.4 |      0.8 |       7   | 20/28 | 0.007   | fine-tuned 4B - Jev (API)       | API      |   0.112  |
| abstract | MAP      | 58.6 | 49.7 |   8.9 |      4.3 |      13.3 | 27/31 | 0.00039 | fine-tuned 4B - LGAR (API)      | API      |   0.0101 |
| abstract | TNR@95%  | 85.5 | 76.8 |   8.7 |      4   |      13.5 | 24/31 | 0.001   | fine-tuned 4B - LGAR (API)      | API      |   0.022  |
| abstract | WSS@95%  | 76.5 | 68.9 |   7.6 |      3.5 |      11.9 | 24/31 | 0.00118 | fine-tuned 4B - LGAR (API)      | API      |   0.0248 |
| content  | MAP      | 58.5 | 44.6 |  14   |      8.1 |      20.3 | 21/28 | 0.00012 | fine-tuned 4B - LGAR (API)      | API      |   0.0035 |
| content  | TNR@95%  | 91.3 | 87.9 |   3.5 |      1   |       6.3 | 20/28 | 0.00873 | fine-tuned 4B - LGAR (API)      | API      |   0.1309 |
| content  | WSS@95%  | 84   | 80.9 |   3.1 |      0.9 |       5.7 | 20/28 | 0.00884 | fine-tuned 4B - LGAR (API)      | API      |   0.1309 |
| abstract | MAP      | 60.7 | 50.1 |  10.7 |      5.6 |      16   | 25/31 | 0.00016 | fine-tuned 9B - Jev (API)       | API      |   0.0043 |
| abstract | TNR@95%  | 85.5 | 73.9 |  11.6 |      6.6 |      16.7 | 25/31 | 0.0001  | fine-tuned 9B - Jev (API)       | API      |   0.003  |
| abstract | WSS@95%  | 76.6 | 65.5 |  11.1 |      6.4 |      15.8 | 25/31 | 6e-05   | fine-tuned 9B - Jev (API)       | API      |   0.002  |
| content  | MAP      | 59.4 | 54.2 |   5.1 |      0.2 |      10.3 | 18/28 | 0.05881 | fine-tuned 9B - Jev (API)       | API      |   0.6469 |
| content  | TNR@95%  | 92   | 87.9 |   4.1 |      1.4 |       8.1 | 21/28 | 0.00069 | fine-tuned 9B - Jev (API)       | API      |   0.0159 |
| content  | WSS@95%  | 84.6 | 80.6 |   4   |      1.3 |       8   | 21/28 | 0.00042 | fine-tuned 9B - Jev (API)       | API      |   0.0105 |
| abstract | MAP      | 60.7 | 49.7 |  11   |      7.3 |      15.2 | 29/31 | 1e-05   | fine-tuned 9B - LGAR (API)      | API      |   0.0004 |
| abstract | TNR@95%  | 85.5 | 76.8 |   8.7 |      4.8 |      12.9 | 25/31 | 6e-05   | fine-tuned 9B - LGAR (API)      | API      |   0.002  |
| abstract | WSS@95%  | 76.6 | 68.9 |   7.7 |      4.3 |      11.5 | 25/31 | 7e-05   | fine-tuned 9B - LGAR (API)      | API      |   0.0022 |
| content  | MAP      | 59.4 | 44.6 |  14.8 |      8.5 |      21.1 | 21/28 | 0.00013 | fine-tuned 9B - LGAR (API)      | API      |   0.0036 |
| content  | TNR@95%  | 92   | 87.9 |   4.1 |      1.5 |       7.4 | 19/28 | 0.00388 | fine-tuned 9B - LGAR (API)      | API      |   0.0698 |
| content  | WSS@95%  | 84.6 | 80.9 |   3.8 |      1.3 |       6.6 | 19/28 | 0.00392 | fine-tuned 9B - LGAR (API)      | API      |   0.0698 |
| abstract | MAP      | 58.6 | 53.6 |   5   |      3.2 |       7   | 24/31 | 2e-05   | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0002 |
| abstract | TNR@95%  | 85.5 | 81.9 |   3.6 |      1.7 |       5.5 | 27/31 | 0.00097 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0059 |
| abstract | WSS@95%  | 76.5 | 73.2 |   3.4 |      1.5 |       5.1 | 27/31 | 0.00121 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0059 |
| content  | MAP      | 58.5 | 50.4 |   8.1 |      3.4 |      12.5 | 22/28 | 0.00214 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0064 |
| content  | TNR@95%  | 91.3 | 89.3 |   2   |      0.9 |       3.4 | 22/28 | 0.00061 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0059 |
| content  | WSS@95%  | 84   | 82   |   2   |      0.9 |       3.3 | 22/28 | 0.00059 | fine-tuned 4B - fine-tuned 0.8B | size     |   0.0059 |
| abstract | MAP      | 60.7 | 53.6 |   7.1 |      4.3 |      10.4 | 25/31 | 2e-05   | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0002 |
| abstract | TNR@95%  | 85.5 | 81.9 |   3.6 |      1.6 |       6   | 24/31 | 0.00078 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0059 |
| abstract | WSS@95%  | 76.6 | 73.2 |   3.4 |      1.5 |       5.8 | 24/31 | 0.00073 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0059 |
| content  | MAP      | 59.4 | 50.4 |   9   |      4.3 |      13.4 | 22/28 | 0.00085 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0059 |
| content  | TNR@95%  | 92   | 89.3 |   2.7 |      1.1 |       4.6 | 21/28 | 0.00311 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0064 |
| content  | WSS@95%  | 84.6 | 82   |   2.6 |      1   |       4.5 | 21/28 | 0.00336 | fine-tuned 9B - fine-tuned 0.8B | size     |   0.0064 |

## GPU time for all 82,421 test records (measured seconds; US$ at 2.69 per GPU hour)

| system          |   runs |   seconds |   minutes |   records_per_s_pooled |   usd |   usd_per_1000_records |
|:----------------|-------:|----------:|----------:|-----------------------:|------:|-----------------------:|
| fine-tuned 0.8B |      3 |       289 |       4.8 |                  285.6 |  0.22 |                 0.0026 |
| fine-tuned 4B   |      1 |      1457 |      24.3 |                   56.6 |  1.09 |                 0.0132 |
| fine-tuned 9B   |      1 |      2631 |      43.9 |                   31.3 |  1.97 |                 0.0239 |

## Table markers (paired randomization test, Holm per column group)

| group        | level    | metric   | system          | vs                |   n |   A-B | A>B   |      p |   p Holm |
|:-------------|:---------|:---------|:----------------|:------------------|----:|------:|:------|-------:|---------:|
| All          | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |  31 |   3.5 | 20/31 | 0.155  |   0.9341 |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  31 |   8   | 20/31 | 0.0028 |   0.0538 |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  31 |   7.6 | 20/31 | 0.0023 |   0.0464 |
| All          | content  | MAP      | fine-tuned 0.8B | Jev (API)         |  28 |  -3.8 | 9/28  | 0.1967 |   0.9835 |
| All          | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  28 |   1.4 | 15/28 | 0.375  |   1      |
| All          | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  28 |   1.4 | 15/28 | 0.3556 |   1      |
| All          | abstract | MAP      | fine-tuned 0.8B | LGAR (API)        |  31 |   3.9 | 20/31 | 0.1334 |   0.9341 |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  31 |   5.1 | 19/31 | 0.0506 |   0.6068 |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  31 |   4.3 | 19/31 | 0.0704 |   0.7042 |
| All          | content  | MAP      | fine-tuned 0.8B | LGAR (API)        |  28 |   5.8 | 17/28 | 0.1149 |   0.9192 |
| All          | content  | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  28 |   1.4 | 15/28 | 0.3506 |   1      |
| All          | content  | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  28 |   1.1 | 15/28 | 0.4165 |   1      |
| All          | abstract | MAP      | fine-tuned 0.8B | monoT5-3B         |  31 |  22.8 | 29/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  31 |  19.1 | 28/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  31 |  17.6 | 28/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 0.8B | monoT5-3B         |  28 |  27.6 | 27/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  28 |  15.5 | 27/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  28 |  14.8 | 27/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  31 |  25   | 30/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  31 |  18.8 | 29/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  31 |  17.2 | 29/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  28 |  30.2 | 26/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  28 |  19   | 26/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  28 |  18.1 | 26/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 0.8B | BM25              |  31 |  35.2 | 31/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 0.8B | BM25              |  31 |  43.6 | 29/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 0.8B | BM25              |  31 |  41.1 | 29/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 0.8B | BM25              |  28 |  37   | 28/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 0.8B | BM25              |  28 |  38.5 | 28/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 0.8B | BM25              |  28 |  37   | 28/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 4B   | Jev (API)         |  31 |   8.6 | 25/31 | 0.0005 |   0.0122 |
| All          | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |  31 |  11.6 | 29/31 | 0.0001 |   0.002  |
| All          | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |  31 |  11   | 29/31 | 0      |   0.0017 |
| All          | content  | MAP      | fine-tuned 4B   | Jev (API)         |  28 |   4.3 | 17/28 | 0.0731 |   0.7042 |
| All          | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |  28 |   3.4 | 20/28 | 0.012  |   0.156  |
| All          | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |  28 |   3.4 | 20/28 | 0.007  |   0.112  |
| All          | abstract | MAP      | fine-tuned 4B   | LGAR (API)        |  31 |   8.9 | 27/31 | 0.0004 |   0.0101 |
| All          | abstract | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  31 |   8.7 | 24/31 | 0.001  |   0.022  |
| All          | abstract | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  31 |   7.6 | 24/31 | 0.0012 |   0.0248 |
| All          | content  | MAP      | fine-tuned 4B   | LGAR (API)        |  28 |  14   | 21/28 | 0.0001 |   0.0035 |
| All          | content  | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  28 |   3.5 | 20/28 | 0.0087 |   0.1309 |
| All          | content  | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  28 |   3.1 | 20/28 | 0.0088 |   0.1309 |
| All          | abstract | MAP      | fine-tuned 4B   | monoT5-3B         |  31 |  27.9 | 30/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  31 |  22.7 | 29/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  31 |  20.9 | 29/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 4B   | monoT5-3B         |  28 |  35.8 | 27/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  28 |  17.6 | 28/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  28 |  16.8 | 28/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  31 |  30   | 31/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  31 |  22.4 | 31/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  31 |  20.6 | 31/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  28 |  38.4 | 28/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  28 |  21.1 | 28/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  28 |  20.1 | 28/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 4B   | BM25              |  31 |  40.2 | 31/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 4B   | BM25              |  31 |  47.2 | 30/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 4B   | BM25              |  31 |  44.5 | 30/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 4B   | BM25              |  28 |  45.1 | 28/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 4B   | BM25              |  28 |  40.5 | 28/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 4B   | BM25              |  28 |  39   | 28/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 9B   | Jev (API)         |  31 |  10.7 | 25/31 | 0.0002 |   0.0043 |
| All          | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |  31 |  11.6 | 25/31 | 0.0001 |   0.003  |
| All          | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |  31 |  11.1 | 25/31 | 0.0001 |   0.002  |
| All          | content  | MAP      | fine-tuned 9B   | Jev (API)         |  28 |   5.1 | 18/28 | 0.0588 |   0.6469 |
| All          | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |  28 |   4.1 | 21/28 | 0.0007 |   0.0159 |
| All          | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |  28 |   4   | 21/28 | 0.0004 |   0.0105 |
| All          | abstract | MAP      | fine-tuned 9B   | LGAR (API)        |  31 |  11   | 29/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  31 |   8.7 | 25/31 | 0.0001 |   0.002  |
| All          | abstract | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  31 |   7.7 | 25/31 | 0.0001 |   0.0022 |
| All          | content  | MAP      | fine-tuned 9B   | LGAR (API)        |  28 |  14.8 | 21/28 | 0.0001 |   0.0036 |
| All          | content  | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  28 |   4.1 | 19/28 | 0.0039 |   0.0698 |
| All          | content  | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  28 |   3.8 | 19/28 | 0.0039 |   0.0698 |
| All          | abstract | MAP      | fine-tuned 9B   | monoT5-3B         |  31 |  30   | 31/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  31 |  22.7 | 30/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  31 |  21   | 30/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 9B   | monoT5-3B         |  28 |  36.6 | 27/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  28 |  18.3 | 28/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  28 |  17.4 | 28/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  31 |  32.1 | 31/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  31 |  22.4 | 31/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  31 |  20.7 | 31/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  28 |  39.2 | 28/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  28 |  21.8 | 28/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  28 |  20.8 | 28/28 | 0      |   0.0009 |
| All          | abstract | MAP      | fine-tuned 9B   | BM25              |  31 |  42.3 | 31/31 | 0      |   0.0009 |
| All          | abstract | TNR@95%  | fine-tuned 9B   | BM25              |  31 |  47.2 | 30/31 | 0      |   0.0009 |
| All          | abstract | WSS@95%  | fine-tuned 9B   | BM25              |  31 |  44.6 | 30/31 | 0      |   0.0009 |
| All          | content  | MAP      | fine-tuned 9B   | BM25              |  28 |  46   | 28/28 | 0      |   0.0009 |
| All          | content  | TNR@95%  | fine-tuned 9B   | BM25              |  28 |  41.2 | 28/28 | 0      |   0.0009 |
| All          | content  | WSS@95%  | fine-tuned 9B   | BM25              |  28 |  39.6 | 28/28 | 0      |   0.0009 |
| Intervention | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |  20 |   6   | 15/20 | 0.0696 |   0.8348 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  20 |   9.1 | 14/20 | 0.0171 |   0.2975 |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  20 |   8.7 | 14/20 | 0.0132 |   0.2646 |
| Intervention | content  | MAP      | fine-tuned 0.8B | Jev (API)         |  18 |  -3.7 | 5/18  | 0.278  |   1      |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |  18 |   0.1 | 9/18  | 0.9661 |   1      |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |  18 |   0.3 | 9/18  | 0.9482 |   1      |
| Intervention | abstract | MAP      | fine-tuned 0.8B | LGAR (API)        |  20 |   3   | 12/20 | 0.433  |   1      |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  20 |   5.2 | 12/20 | 0.1109 |   1      |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  20 |   4.5 | 12/20 | 0.1365 |   1      |
| Intervention | content  | MAP      | fine-tuned 0.8B | LGAR (API)        |  18 |   7.5 | 10/18 | 0.131  |   1      |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | LGAR (API)        |  18 |   0   | 8/18  | 0.9872 |   1      |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | LGAR (API)        |  18 |  -0.2 | 8/18  | 0.8834 |   1      |
| Intervention | abstract | MAP      | fine-tuned 0.8B | monoT5-3B         |  20 |  22.6 | 18/20 | 0      |   0.0026 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  20 |  18.8 | 17/20 | 0.0003 |   0.0088 |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  20 |  17.5 | 17/20 | 0.0003 |   0.0088 |
| Intervention | content  | MAP      | fine-tuned 0.8B | monoT5-3B         |  18 |  30.9 | 17/18 | 0      |   0.0011 |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | monoT5-3B         |  18 |  13.5 | 17/18 | 0.0001 |   0.0048 |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | monoT5-3B         |  18 |  12.9 | 17/18 | 0.0001 |   0.0049 |
| Intervention | abstract | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  20 |  26.5 | 19/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  20 |  19.3 | 19/20 | 0      |   0.0016 |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  20 |  17.9 | 19/20 | 0      |   0.0016 |
| Intervention | content  | MAP      | fine-tuned 0.8B | MedCPT bi-encoder |  18 |  35.1 | 17/18 | 0      |   0.0026 |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  18 |  17.1 | 17/18 | 0      |   0.0026 |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | MedCPT bi-encoder |  18 |  16.3 | 17/18 | 0      |   0.0026 |
| Intervention | abstract | MAP      | fine-tuned 0.8B | BM25              |  20 |  37.5 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 0.8B | BM25              |  20 |  42.4 | 18/20 | 0.0001 |   0.0037 |
| Intervention | abstract | WSS@95%  | fine-tuned 0.8B | BM25              |  20 |  39.8 | 18/20 | 0.0001 |   0.0037 |
| Intervention | content  | MAP      | fine-tuned 0.8B | BM25              |  18 |  41.3 | 18/18 | 0      |   0.0009 |
| Intervention | content  | TNR@95%  | fine-tuned 0.8B | BM25              |  18 |  40.4 | 18/18 | 0      |   0.0009 |
| Intervention | content  | WSS@95%  | fine-tuned 0.8B | BM25              |  18 |  38.9 | 18/18 | 0      |   0.0009 |
| Intervention | abstract | MAP      | fine-tuned 4B   | Jev (API)         |  20 |  12.8 | 19/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |  20 |  12.6 | 19/20 | 0.0021 |   0.0551 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |  20 |  11.9 | 19/20 | 0.0015 |   0.0459 |
| Intervention | content  | MAP      | fine-tuned 4B   | Jev (API)         |  18 |   8.4 | 12/18 | 0.0032 |   0.0706 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |  18 |   3.2 | 13/18 | 0.2076 |   1      |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |  18 |   3.2 | 13/18 | 0.1567 |   1      |
| Intervention | abstract | MAP      | fine-tuned 4B   | LGAR (API)        |  20 |   9.7 | 18/20 | 0.008  |   0.1684 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  20 |   8.8 | 14/20 | 0.0165 |   0.2975 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  20 |   7.8 | 14/20 | 0.0187 |   0.2982 |
| Intervention | content  | MAP      | fine-tuned 4B   | LGAR (API)        |  18 |  19.6 | 14/18 | 0.0006 |   0.0192 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | LGAR (API)        |  18 |   3.1 | 12/18 | 0.0293 |   0.4105 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | LGAR (API)        |  18 |   2.7 | 12/18 | 0.0297 |   0.4105 |
| Intervention | abstract | MAP      | fine-tuned 4B   | monoT5-3B         |  20 |  29.4 | 19/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  20 |  22.3 | 18/20 | 0.0001 |   0.0037 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  20 |  20.7 | 18/20 | 0.0001 |   0.0037 |
| Intervention | content  | MAP      | fine-tuned 4B   | monoT5-3B         |  18 |  43.1 | 18/18 | 0      |   0.0009 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | monoT5-3B         |  18 |  16.5 | 18/18 | 0      |   0.0009 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | monoT5-3B         |  18 |  15.9 | 18/18 | 0      |   0.0009 |
| Intervention | abstract | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  20 |  33.3 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  20 |  22.8 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  20 |  21.1 | 20/20 | 0      |   0.0009 |
| Intervention | content  | MAP      | fine-tuned 4B   | MedCPT bi-encoder |  18 |  47.2 | 18/18 | 0      |   0.0009 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | MedCPT bi-encoder |  18 |  20.1 | 18/18 | 0      |   0.0009 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | MedCPT bi-encoder |  18 |  19.3 | 18/18 | 0      |   0.0009 |
| Intervention | abstract | MAP      | fine-tuned 4B   | BM25              |  20 |  44.2 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 4B   | BM25              |  20 |  46   | 19/20 | 0.0001 |   0.0028 |
| Intervention | abstract | WSS@95%  | fine-tuned 4B   | BM25              |  20 |  43.1 | 19/20 | 0.0001 |   0.0028 |
| Intervention | content  | MAP      | fine-tuned 4B   | BM25              |  18 |  53.4 | 18/18 | 0      |   0.0009 |
| Intervention | content  | TNR@95%  | fine-tuned 4B   | BM25              |  18 |  43.4 | 18/18 | 0      |   0.0009 |
| Intervention | content  | WSS@95%  | fine-tuned 4B   | BM25              |  18 |  41.8 | 18/18 | 0      |   0.0009 |
| Intervention | abstract | MAP      | fine-tuned 9B   | Jev (API)         |  20 |  14.7 | 18/20 | 0      |   0.0011 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |  20 |  12.6 | 16/20 | 0.003  |   0.0699 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |  20 |  12.1 | 16/20 | 0.0024 |   0.0576 |
| Intervention | content  | MAP      | fine-tuned 9B   | Jev (API)         |  18 |   9.1 | 12/18 | 0.0014 |   0.044  |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |  18 |   4.5 | 13/18 | 0.0186 |   0.2982 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |  18 |   4.4 | 13/18 | 0.0145 |   0.2764 |
| Intervention | abstract | MAP      | fine-tuned 9B   | LGAR (API)        |  20 |  11.7 | 19/20 | 0      |   0.0026 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  20 |   8.8 | 15/20 | 0.002  |   0.0551 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  20 |   7.9 | 15/20 | 0.002  |   0.0551 |
| Intervention | content  | MAP      | fine-tuned 9B   | LGAR (API)        |  18 |  20.3 | 15/18 | 0.0001 |   0.0048 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | LGAR (API)        |  18 |   4.3 | 13/18 | 0.0016 |   0.0478 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | LGAR (API)        |  18 |   3.9 | 13/18 | 0.0016 |   0.0478 |
| Intervention | abstract | MAP      | fine-tuned 9B   | monoT5-3B         |  20 |  31.4 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  20 |  22.3 | 19/20 | 0.0001 |   0.0028 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  20 |  20.9 | 19/20 | 0.0001 |   0.0028 |
| Intervention | content  | MAP      | fine-tuned 9B   | monoT5-3B         |  18 |  43.7 | 18/18 | 0      |   0.0009 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | monoT5-3B         |  18 |  17.8 | 18/18 | 0      |   0.0009 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | monoT5-3B         |  18 |  17.1 | 18/18 | 0      |   0.0009 |
| Intervention | abstract | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  20 |  35.3 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  20 |  22.8 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  20 |  21.3 | 20/20 | 0      |   0.0009 |
| Intervention | content  | MAP      | fine-tuned 9B   | MedCPT bi-encoder |  18 |  47.9 | 18/18 | 0      |   0.0009 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | MedCPT bi-encoder |  18 |  21.4 | 18/18 | 0      |   0.0009 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | MedCPT bi-encoder |  18 |  20.5 | 18/18 | 0      |   0.0009 |
| Intervention | abstract | MAP      | fine-tuned 9B   | BM25              |  20 |  46.2 | 20/20 | 0      |   0.0009 |
| Intervention | abstract | TNR@95%  | fine-tuned 9B   | BM25              |  20 |  46   | 19/20 | 0.0001 |   0.0028 |
| Intervention | abstract | WSS@95%  | fine-tuned 9B   | BM25              |  20 |  43.3 | 19/20 | 0.0001 |   0.0028 |
| Intervention | content  | MAP      | fine-tuned 9B   | BM25              |  18 |  54.1 | 18/18 | 0      |   0.0009 |
| Intervention | content  | TNR@95%  | fine-tuned 9B   | BM25              |  18 |  44.7 | 18/18 | 0      |   0.0009 |
| Intervention | content  | WSS@95%  | fine-tuned 9B   | BM25              |  18 |  43   | 18/18 | 0      |   0.0009 |
| DTA          | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |   8 |   0.4 | 4/8   | 0.8906 |   1      |
| DTA          | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   8.6 | 5/8   | 0.1094 |   1      |
| DTA          | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   8.4 | 5/8   | 0.1094 |   1      |
| DTA          | content  | MAP      | fine-tuned 0.8B | Jev (API)         |   8 |  -3.4 | 4/8   | 0.6406 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   3.9 | 5/8   | 0.0625 |   1      |
| DTA          | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   8 |   3.6 | 5/8   | 0.0625 |   1      |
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
| DTA          | abstract | MAP      | fine-tuned 4B   | Jev (API)         |   8 |   1.4 | 4/8   | 0.7109 |   1      |
| DTA          | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |   8 |  10.1 | 7/8   | 0.0703 |   1      |
| DTA          | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |   8 |   9.6 | 7/8   | 0.0703 |   1      |
| DTA          | content  | MAP      | fine-tuned 4B   | Jev (API)         |   8 |  -4.1 | 4/8   | 0.3438 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |   8 |   4.3 | 6/8   | 0.0312 |   0.7188 |
| DTA          | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |   8 |   4   | 6/8   | 0.0312 |   0.7188 |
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
| DTA          | abstract | MAP      | fine-tuned 9B   | Jev (API)         |   8 |   4.1 | 5/8   | 0.4609 |   1      |
| DTA          | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |   8 |  10.3 | 7/8   | 0.0391 |   0.7422 |
| DTA          | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |   8 |   9.7 | 7/8   | 0.0547 |   0.9844 |
| DTA          | content  | MAP      | fine-tuned 9B   | Jev (API)         |   8 |  -3.9 | 5/8   | 0.4844 |   1      |
| DTA          | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |   8 |   3.7 | 6/8   | 0.0312 |   0.7188 |
| DTA          | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |   8 |   3.4 | 6/8   | 0.0312 |   0.7188 |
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
| qualitative  | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |   2 |  -4.9 | 1/2   | 1      |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   2 |  -4   | 0/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   2 |  -4   | 0/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 0.8B | Jev (API)         |   1 |  -4.4 | 0/1   | 1      |   1      |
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
| qualitative  | abstract | MAP      | fine-tuned 4B   | Jev (API)         |   2 |  -0.5 | 1/2   | 1      |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |   2 |   7.5 | 2/2   | 0.5    |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |   2 |   7.3 | 2/2   | 0.5    |   1      |
| qualitative  | content  | MAP      | fine-tuned 4B   | Jev (API)         |   1 |   3.3 | 1/1   | 1      |   1      |
| qualitative  | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |   1 |  -0.6 | 0/1   | 1      |   1      |
| qualitative  | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |   1 |  -0.6 | 0/1   | 1      |   1      |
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
| qualitative  | abstract | MAP      | fine-tuned 9B   | Jev (API)         |   2 |  -0.4 | 1/2   | 1      |   1      |
| qualitative  | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |   2 |   7.6 | 1/2   | 1      |   1      |
| qualitative  | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |   2 |   7.4 | 1/2   | 1      |   1      |
| qualitative  | content  | MAP      | fine-tuned 9B   | Jev (API)         |   1 |  12.6 | 1/1   | 1      |   1      |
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
| prognosis    | abstract | MAP      | fine-tuned 0.8B | Jev (API)         |   1 |  -2.8 | 0/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   4.5 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   4.3 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 0.8B | Jev (API)         |   1 |  -7.9 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   6.9 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 0.8B | Jev (API)         |   1 |   6.7 | 1/1   | 1      |   1      |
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
| prognosis    | abstract | MAP      | fine-tuned 4B   | Jev (API)         |   1 |   0.6 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 4B   | Jev (API)         |   1 |  10.8 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 4B   | Jev (API)         |   1 |  10.2 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 4B   | Jev (API)         |   1 |  -1.5 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 4B   | Jev (API)         |   1 |   4.9 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 4B   | Jev (API)         |   1 |   4.8 | 1/1   | 1      |   1      |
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
| prognosis    | abstract | MAP      | fine-tuned 9B   | Jev (API)         |   1 |   3.1 | 1/1   | 1      |   1      |
| prognosis    | abstract | TNR@95%  | fine-tuned 9B   | Jev (API)         |   1 |   9.1 | 1/1   | 1      |   1      |
| prognosis    | abstract | WSS@95%  | fine-tuned 9B   | Jev (API)         |   1 |   8.6 | 1/1   | 1      |   1      |
| prognosis    | content  | MAP      | fine-tuned 9B   | Jev (API)         |   1 |  -1.1 | 0/1   | 1      |   1      |
| prognosis    | content  | TNR@95%  | fine-tuned 9B   | Jev (API)         |   1 |   5.1 | 1/1   | 1      |   1      |
| prognosis    | content  | WSS@95%  | fine-tuned 9B   | Jev (API)         |   1 |   4.9 | 1/1   | 1      |   1      |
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