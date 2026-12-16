# Section 6 with the title query and one threshold per model (20 intervention test reviews, K = 50,000)

Thresholds (val Boolean scores, macro rule): 0.8B 0.2713 / 0.2280 / 0.2578, 9B 0.2225

## Searches

- Boolean searches: 41,996 records, 937 abstract-level and 510 content-level includes.
- Dense search retrieves 19,308 of them (46%), with 926 of the 937 abstract-level includes (98.8%) and 504 of the 510 content-level includes (98.8%).
- Candidates outside the Boolean searches: 980,692; Subtask 1 includes among them: abstract level 296, content level 112.
- Subtask 1 includes: abstract level 1,315 (1,222 among the candidates, 82 in neither search), content level 658 (616, 36).

## Venn regions (totals over the 20 reviews; 0.8B mean over seeds)

| region              |   records |   s1_abs |   s1_content |
|:--------------------|----------:|---------:|-------------:|
| B only              |   22688   |     11   |          6   |
| B&D, no model       |   12419.7 |     45   |          9.7 |
| B&D, 0.8B only      |    1961.3 |     44   |          3.3 |
| B&D, 9B only        |     831   |     42.7 |         24.7 |
| B&D, 0.8B and 9B    |    4096   |    794.3 |        466.3 |
| D only, no model    |  938452   |     37   |         10.3 |
| D only, 0.8B only   |   22036.7 |     12   |          0.7 |
| D only, 9B only     |    9035.3 |     24   |          8   |
| D only, 0.8B and 9B |   11167.7 |    223   |         93   |

## Selection at the threshold

| | 0.8B | 9B |
|---|---|---|
| Records selected | 39,262 | 25,130 |
| per review | 1,963 | 1,256 |
| fewer than the Boolean searches, % | 6.5 | 40.2 |
| reviews with more selected records than Boolean records | 10 / 20 | 12 / 20 |
| Abstract-level includes selected | 1,073.3 | 1,084.0 |
| more than the Boolean searches (937), % | 14.5 | 15.7 |
| Sensitivity, Subtask 1 abstract level (macro) | 85.0 | 86.1 |
| Sensitivity, Subtask 1 content level (macro, 18 reviews) | 93.5 | 94.9 |
| Sensitivity, includes of the Boolean search (macro) | 93.0 | 93.1 |

## Rankings against the order of the dense search (MedCPT, title), abstract level, points

Macro values: BM25 (title) 23.0 / 42.5 / 58.0 / 75.4 / 6.2; BM25 (hyde) 33.2 / 59.5 / 75.7 / 84.1 / 17.8; Dense search (MedCPT, HyDE) 39.0 / 66.7 / 84.5 / 93.2 / 17.5; MedCPT (title) 27.1 / 56.8 / 76.1 / 93.6 / 9.4 (R@100 / R@1k / R@5k / R@50k / MAP); PicoJev on the title pool: 0.8B 59.0 / 80.7 / 89.4 / 93.6 / 43.1; 9B 62.4 / 84.9 / 91.3 / 93.6 / 51.7

| family                                             | a                           | metric   |   n |     diff |   ci_low |   ci_high |   better |   worse |      p |   p_holm |
|:---------------------------------------------------|:----------------------------|:---------|----:|---------:|---------:|----------:|---------:|--------:|-------:|---------:|
| BM25 (title) - dense search (title)                | BM25 (title)                | R@100    |  20 |  -4.0475 | -11.0559 |    3.3093 |        4 |      12 | 0.3006 |   0.3006 |
| BM25 (title) - dense search (title)                | BM25 (title)                | R@1000   |  20 | -14.3605 | -23.6513 |   -5.0233 |        3 |      16 | 0.008  |   0.016  |
| BM25 (title) - dense search (title)                | BM25 (title)                | R@5000   |  20 | -18.0869 | -27.9352 |   -8.6616 |        4 |      13 | 0.0021 |   0.0063 |
| BM25 (title) - dense search (title)                | BM25 (title)                | R@50000  |  20 | -18.1977 | -27.6131 |   -9.8093 |        0 |      15 | 0      |   0.0002 |
| BM25 (title) - dense search (title)                | BM25 (title)                | AP       |  20 |  -3.2421 |  -5.2717 |   -1.4918 |        5 |      15 | 0.0013 |   0.0054 |
| BM25 (hyde) - dense search (title)                 | BM25 (hyde)                 | R@100    |  20 |   6.1548 |  -2.7809 |   15.3543 |       11 |       6 | 0.2023 |   0.6068 |
| BM25 (hyde) - dense search (title)                 | BM25 (hyde)                 | R@1000   |  20 |   2.6605 |  -7.1455 |   13.4602 |       10 |       8 | 0.6303 |   1      |
| BM25 (hyde) - dense search (title)                 | BM25 (hyde)                 | R@5000   |  20 |  -0.4756 |  -8.3107 |    7.526  |        8 |       9 | 0.9103 |   1      |
| BM25 (hyde) - dense search (title)                 | BM25 (hyde)                 | R@50000  |  20 |  -9.4974 | -15.0727 |   -4.8986 |        1 |      15 | 0.0001 |   0.0006 |
| BM25 (hyde) - dense search (title)                 | BM25 (hyde)                 | AP       |  20 |   8.3954 |   3.673  |   13.5406 |       15 |       5 | 0.0027 |   0.011  |
| Dense search (MedCPT, HyDE) - dense search (title) | Dense search (MedCPT, HyDE) | R@100    |  20 |  11.9129 |   4.3552 |   19.7924 |       14 |       4 | 0.0067 |   0.0333 |
| Dense search (MedCPT, HyDE) - dense search (title) | Dense search (MedCPT, HyDE) | R@1000   |  20 |   9.8793 |   1.0159 |   19.3726 |       12 |       6 | 0.0481 |   0.0962 |
| Dense search (MedCPT, HyDE) - dense search (title) | Dense search (MedCPT, HyDE) | R@5000   |  20 |   8.4169 |   2.4104 |   15.1735 |       11 |       4 | 0.0185 |   0.0556 |
| Dense search (MedCPT, HyDE) - dense search (title) | Dense search (MedCPT, HyDE) | R@50000  |  20 |  -0.3919 |  -1.6615 |    0.848  |        3 |       6 | 0.566  |   0.566  |
| Dense search (MedCPT, HyDE) - dense search (title) | Dense search (MedCPT, HyDE) | AP       |  20 |   8.121  |   2.8752 |   14.1834 |       16 |       4 | 0.0068 |   0.0333 |
| PicoJev - dense search (title)                     | 0.8B                        | R@100    |  20 |  31.9286 |  23.6472 |   40.5036 |       19 |       0 | 0      |   0.0001 |
| PicoJev - dense search (title)                     | 0.8B                        | R@1000   |  20 |  23.9033 |  15.5204 |   33.1584 |       17 |       0 | 0      |   0.0001 |
| PicoJev - dense search (title)                     | 0.8B                        | R@5000   |  20 |  13.2404 |   8.3591 |   18.5331 |       16 |       0 | 0      |   0.0001 |
| PicoJev - dense search (title)                     | 0.8B                        | AP       |  20 |  33.6935 |  26.9755 |   40.6805 |       20 |       0 | 0      |   0.0001 |
| PicoJev - dense search (title)                     | 9B                          | R@100    |  20 |  35.3234 |  25.2286 |   44.9532 |       18 |       1 | 0      |   0.0001 |
| PicoJev - dense search (title)                     | 9B                          | R@1000   |  20 |  28.0634 |  18.9913 |   37.4814 |       17 |       0 | 0      |   0.0001 |
| PicoJev - dense search (title)                     | 9B                          | R@5000   |  20 |  15.1633 |   9.6935 |   20.8709 |       16 |       0 | 0      |   0.0001 |
| PicoJev - dense search (title)                     | 9B                          | AP       |  20 |  42.2582 |  35.6033 |   48.9891 |       20 |       0 | 0      |   0.0001 |

Example record PMID 22307571 (CD007867): rank 6029 of the dense search; 0.8B s1: rank 27, p 0.974; 0.8B s2: rank 27, p 0.958; 0.8B s3: rank 20, p 0.976; 9B: rank 11, p 0.993
