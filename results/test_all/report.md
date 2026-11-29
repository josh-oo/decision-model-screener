# All 31 CLEF TAR 2019 Task 2 test reviews

Written by scripts/test_all_report.py. Macro over reviews; content level over the 28 reviews with content-level includes.

## Overall

| system            |   ('abstract', 'MAP') |   ('abstract', 'R@10%') |   ('abstract', 'TNR@95%') |   ('abstract', 'WSS@95%') |   ('content', 'MAP') |   ('content', 'R@10%') |   ('content', 'TNR@95%') |   ('content', 'WSS@95%') |   ('', 'rec/s') |
|:------------------|----------------------:|------------------------:|--------------------------:|--------------------------:|---------------------:|-----------------------:|-------------------------:|-------------------------:|----------------:|
| fine-tuned 0.8B   |                  53.2 |                    77   |                      81.4 |                      72.7 |                 50.9 |                   87.2 |                     88.8 |                     81.6 |             283 |
| fine-tuned 4B     |                  58.1 |                    79.6 |                      85.7 |                      76.6 |                 58.4 |                   90.9 |                     91.7 |                     84.3 |              57 |
| fine-tuned 9B     |                  60.2 |                    81.1 |                      86.1 |                      77.2 |                 59   |                   91   |                     91.9 |                     84.6 |              30 |
| untrained 0.8B    |                  20.1 |                    46.6 |                      52.5 |                      45.5 |                 14.7 |                   53.3 |                     60.3 |                     53.9 |             287 |
| untrained 4B      |                  42.6 |                    68.8 |                      69   |                      61.2 |                 41.3 |                   81.8 |                     82   |                     75.1 |              57 |
| untrained 9B      |                  49.4 |                    74.1 |                      76   |                      67.7 |                 50.1 |                   87.3 |                     88.1 |                     80.9 |              30 |
| Jev (API)         |                  50.1 |                    74.8 |                      73.9 |                      65.5 |                 54.2 |                   88.8 |                     87.9 |                     80.6 |             nan |
| LGAR (API)        |                  49.7 |                    76.2 |                      76.8 |                      68.9 |                 44.6 |                   89.7 |                     87.9 |                     80.9 |             nan |
| MedCPT bi-encoder |                  28.7 |                    57.8 |                      63.1 |                      55.9 |                 20.2 |                   65.7 |                     70.3 |                     63.9 |             nan |
| BM25              |                  18.4 |                    43.2 |                      38.3 |                      32   |                 13.4 |                   49   |                     50.8 |                     45   |             nan |

## By review type (reviews: Intervention 20/18, DTA 8/8, qualitative 2/1, prognosis 1/1, abstract/content)

| system            |   ('abstract', 'Intervention') |   ('abstract', 'DTA') |   ('abstract', 'qualitative') |   ('abstract', 'prognosis') |   ('content', 'Intervention') |   ('content', 'DTA') |   ('content', 'qualitative') |   ('content', 'prognosis') |
|:------------------|-------------------------------:|----------------------:|------------------------------:|----------------------------:|------------------------------:|---------------------:|-----------------------------:|---------------------------:|
| fine-tuned 0.8B   |                           59.1 |                  44.7 |                          25.5 |                        57.8 |                          58.1 |                 37.2 |                         38.4 |                       43.5 |
| fine-tuned 4B     |                           65.4 |                  46.4 |                          30.9 |                        60.1 |                          70.2 |                 34.9 |                         46.3 |                       47.7 |
| fine-tuned 9B     |                           68.2 |                  47.1 |                          29.9 |                        65.6 |                          70.8 |                 33.9 |                         55.5 |                       51.1 |
| untrained 0.8B    |                           20.7 |                  20.9 |                           7.5 |                        25.6 |                          15.9 |                 12.6 |                          9.3 |                       15.9 |
| untrained 4B      |                           45.9 |                  35.9 |                          24.9 |                        64.8 |                          49.9 |                 21.6 |                         35.8 |                       50.3 |
| untrained 9B      |                           54.1 |                  42.2 |                          26.2 |                        60.9 |                          58.6 |                 32.9 |                         39.2 |                       46.6 |
| Jev (API)         |                           53.8 |                  44.6 |                          29.7 |                        60.1 |                          62   |                 38.8 |                         42.3 |                       50.5 |
| LGAR (API)        |                           56.8 |                  35   |                          28.2 |                        67.9 |                          50.8 |                 30.5 |                         37.7 |                       52.6 |
| MedCPT bi-encoder |                           33.3 |                  21.3 |                          16.8 |                        19.2 |                          23.2 |                 14.6 |                         20.4 |                        9.9 |
| BM25              |                           22.3 |                  13.1 |                           5.8 |                         8.1 |                          17   |                  7.4 |                          5.4 |                        4.3 |

## Paired (95% bootstrap CI)

| level    | metric   |    A |    B |   A-B |   CI low |   CI high | A>B   | comparison                   |
|:---------|:---------|-----:|-----:|------:|---------:|----------:|:------|:-----------------------------|
| abstract | MAP      | 53.2 | 20.1 |  33.1 |     25.3 |      41.7 | 29/31 | fine-tuned - untrained 0.8B  |
| abstract | TNR@95%  | 81.4 | 52.5 |  28.9 |     22.7 |      35.8 | 31/31 | fine-tuned - untrained 0.8B  |
| content  | MAP      | 50.9 | 14.7 |  36.1 |     26.5 |      46.3 | 27/28 | fine-tuned - untrained 0.8B  |
| content  | TNR@95%  | 88.8 | 60.3 |  28.5 |     21   |      36.5 | 27/28 | fine-tuned - untrained 0.8B  |
| abstract | MAP      | 58.1 | 42.6 |  15.6 |     11.4 |      19.7 | 29/31 | fine-tuned - untrained 4B    |
| abstract | TNR@95%  | 85.7 | 69   |  16.6 |     11   |      23.2 | 30/31 | fine-tuned - untrained 4B    |
| content  | MAP      | 58.4 | 41.3 |  17.1 |     11.4 |      23.8 | 25/28 | fine-tuned - untrained 4B    |
| content  | TNR@95%  | 91.7 | 82   |   9.6 |      5.2 |      14.9 | 26/28 | fine-tuned - untrained 4B    |
| abstract | MAP      | 60.2 | 49.4 |  10.7 |      6.8 |      15.2 | 28/31 | fine-tuned - untrained 9B    |
| abstract | TNR@95%  | 86.1 | 76   |  10.1 |      5.5 |      15.8 | 27/31 | fine-tuned - untrained 9B    |
| content  | MAP      | 59   | 50.1 |   8.9 |      4.8 |      13.3 | 23/28 | fine-tuned - untrained 9B    |
| content  | TNR@95%  | 91.9 | 88.1 |   3.9 |      1.7 |       6.9 | 22/28 | fine-tuned - untrained 9B    |
| abstract | MAP      | 53.2 | 50.1 |   3.1 |     -1.4 |       7.9 | 20/31 | fine-tuned 0.8B - Jev (API)  |
| abstract | TNR@95%  | 81.4 | 73.9 |   7.5 |      2.8 |      12.2 | 24/31 | fine-tuned 0.8B - Jev (API)  |
| content  | MAP      | 50.9 | 54.2 |  -3.3 |     -9   |       2.6 | 10/28 | fine-tuned 0.8B - Jev (API)  |
| content  | TNR@95%  | 88.8 | 87.9 |   0.9 |     -2   |       4.2 | 14/28 | fine-tuned 0.8B - Jev (API)  |
| abstract | MAP      | 53.2 | 49.7 |   3.5 |     -1.4 |       8   | 19/31 | fine-tuned 0.8B - LGAR (API) |
| abstract | TNR@95%  | 81.4 | 76.8 |   4.6 |      0.2 |       9   | 20/31 | fine-tuned 0.8B - LGAR (API) |
| content  | MAP      | 50.9 | 44.6 |   6.3 |     -0.5 |      13   | 16/28 | fine-tuned 0.8B - LGAR (API) |
| content  | TNR@95%  | 88.8 | 87.9 |   0.9 |     -1.6 |       3.6 | 13/28 | fine-tuned 0.8B - LGAR (API) |
