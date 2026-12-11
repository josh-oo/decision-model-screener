# Dense search in the metrics of Lagopoulos & Tsoumakas (2020)

Macro means over reviews. Recall in %. AP over the full 50k list; AP@5000 over the top 5000. last_rel: rank of the last relevant found (mean over reviews). Labels: official CLEF TAR 2019 Task 1 qrels (abs, content; positives only, not limited to the Boolean set, FINDINGS 68) and L&T's updated 2020 content-level qrels.

## Their 16 intervention test reviews

| labels       | ranking        |   R@100 |   R@1000 |   R@5000 |   R@50000 |    AP |   AP@5000 |   last_rel |   n |
|:-------------|:---------------|--------:|---------:|---------:|----------:|------:|----------:|-----------:|----:|
| CLEF abs     | MedCPT         |    33.9 |     63.8 |     83.8 |      92.8 | 0.161 |     0.16  |      20997 |  16 |
| CLEF abs     | 0.8B (3 seeds) |    55.5 |     79.2 |     89.7 |      92.8 | 0.427 |     0.427 |      10164 |  16 |
| CLEF abs     | 9B             |    59.6 |     83.6 |     91.1 |      92.8 | 0.504 |     0.504 |       7512 |  16 |
| CLEF content | MedCPT         |    51.7 |     78.9 |     91.5 |      96.6 | 0.162 |     0.161 |       8873 |  16 |
| CLEF content | 0.8B (3 seeds) |    75.4 |     89.7 |     95.1 |      96.6 | 0.464 |     0.464 |       5984 |  16 |
| CLEF content | 9B             |    84.2 |     92.8 |     95.9 |      96.6 | 0.597 |     0.596 |       4344 |  16 |
| L&T 2020     | MedCPT         |    52.6 |     81.8 |     93.7 |      99.1 | 0.187 |     0.186 |       8976 |  16 |
| L&T 2020     | 0.8B (3 seeds) |    79   |     92.7 |     98.1 |      99.1 | 0.536 |     0.536 |       3077 |  16 |
| L&T 2020     | 9B             |    87.6 |     95.8 |     98.9 |      99.1 | 0.677 |     0.677 |       2227 |  16 |

## All 20 intervention test reviews (L&T 2020 labels exist for 19)

| labels       | ranking        |   R@100 |   R@1000 |   R@5000 |   R@50000 |    AP |   AP@5000 |   last_rel |   n |
|:-------------|:---------------|--------:|---------:|---------:|----------:|------:|----------:|-----------:|----:|
| CLEF abs     | MedCPT         |    39   |     66.7 |     84.5 |      93.2 | 0.175 |     0.174 |      20450 |  20 |
| CLEF abs     | 0.8B (3 seeds) |    58.3 |     81   |     90.4 |      93.2 | 0.424 |     0.424 |       8893 |  20 |
| CLEF abs     | 9B             |    62.1 |     84.9 |     91.4 |      93.2 | 0.509 |     0.509 |       6679 |  20 |
| CLEF content | MedCPT         |    55.2 |     81.2 |     92.4 |      97   | 0.159 |     0.158 |       7914 |  18 |
| CLEF content | 0.8B (3 seeds) |    78.1 |     90.8 |     95.7 |      97   | 0.506 |     0.506 |       5320 |  18 |
| CLEF content | 9B             |    85.9 |     93.6 |     96.4 |      97   | 0.641 |     0.641 |       3862 |  18 |
| L&T 2020     | MedCPT         |    56   |     83.8 |     94.4 |      99.2 | 0.181 |     0.18  |       8006 |  18 |
| L&T 2020     | 0.8B (3 seeds) |    81.3 |     93.5 |     98.3 |      99.2 | 0.57  |     0.57  |       2736 |  18 |
| L&T 2020     | 9B             |    89   |     96.3 |     99   |      99.2 | 0.713 |     0.713 |       1980 |  18 |

## Their numbers (paper, test set; 26 reviews of 4 types unless stated; labels L&T 2020)

| System | R@100 | R@5000 | MAP | last_rel |
|---|---|---|---|---|
| Initial retrieval (Elasticsearch, title + objective), Table 3 | | 50.57 | 0.0405 | 50218 |
| Inter-review ranker, Table 3 | | 55.73 | 0.049 | 18325 |
| Intra-review ranker (uses review's own labels), Table 3 | | 72.35 | 0.0985 | 5638 |
| Hybrid (Sent2Vec), Table 8 | 18.81 | 73.27 | 0.0970 | |
| AUTO-TAR, Table 8 | | 70.37 | 0.0933 | |
| PubMed, Table 8 | | 31.40 | 0.0155 | |
| Intervention row, Table 4 (split not stated): primary / inter / intra | | 64.03 / 64.60 / 82.30 | 0.0417 / 0.0480 / 0.0923 | |
