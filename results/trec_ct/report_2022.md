# TREC CT 2022: decision models vs rerankers (judged pairs)

Written by scripts/trec_ct_report.py. Labels: TREC assessors (eligible / excluded / not relevant). Mean over topics; fine-tuned 0.8B and 0.6B = mean of 3 seeds. Rerankers: one row per fixed instruction [relevant / eligible], none selected.

|                                          |   AUROC eligible vs excluded |   AUROC relevant vs not |   NDCG@10 |   P@10 eligible |   topics (el. vs ex.) |
|:-----------------------------------------|-----------------------------:|------------------------:|----------:|----------------:|----------------------:|
| untrained 0.8B                           |                         66.2 |                    83   |      59.7 |            49.6 |                    50 |
| untrained 4B                             |                         83.1 |                    85.3 |      74.8 |            71.8 |                    50 |
| untrained 9B                             |                         84.3 |                    84.2 |      77.4 |            73.8 |                    50 |
| fine-tuned 0.8B                          |                         67.8 |                    86.8 |      65.9 |            57.5 |                    50 |
| fine-tuned 4B                            |                         82.7 |                    87.6 |      78.2 |            72.4 |                    50 |
| fine-tuned 9B                            |                         85.6 |                    88.3 |      80.6 |            76   |                    50 |
| fine-tuned+TREC 0.8B                     |                         79.7 |                    90.4 |      74.8 |            68.4 |                    50 |
| reranker zero-shot 0.6B [relevant]       |                         60   |                    86.3 |      60.1 |            48.6 |                    50 |
| reranker zero-shot 0.6B [eligible]       |                         60.8 |                    86.4 |      63   |            50.4 |                    50 |
| reranker zero-shot 4B [relevant]         |                         69.3 |                    89.7 |      74.7 |            64   |                    50 |
| reranker zero-shot 4B [eligible]         |                         71.5 |                    89.6 |      76   |            67.8 |                    50 |
| reranker zero-shot 8B [relevant]         |                         74   |                    90   |      76.6 |            69.2 |                    50 |
| reranker zero-shot 8B [eligible]         |                         76.7 |                    89.4 |      78.2 |            72   |                    50 |
| reranker fine-tuned 0.6B [relevant]      |                         64.1 |                    84.2 |      60.2 |            48.7 |                    50 |
| reranker fine-tuned 0.6B [eligible]      |                         65.2 |                    85.2 |      61.7 |            50.8 |                    50 |
| reranker fine-tuned 4B [relevant]        |                         74.6 |                    89.7 |      76.2 |            68.2 |                    50 |
| reranker fine-tuned 4B [eligible]        |                         76.5 |                    89.4 |      76.5 |            70.2 |                    50 |
| reranker fine-tuned 8B [relevant]        |                         76.4 |                    89.7 |      77.2 |            69.8 |                    50 |
| reranker fine-tuned 8B [eligible]        |                         77.6 |                    89.2 |      77.3 |            70.6 |                    50 |
| reranker fine-tuned+TREC 0.6B [relevant] |                         73.7 |                    87.8 |      69.3 |            63.2 |                    50 |
| reranker fine-tuned+TREC 0.6B [eligible] |                         75.1 |                    87   |      70.3 |            63.7 |                    50 |

## Paired (95% bootstrap CI over topics)

| A                                        | B                                        | metric                     |   A-B |   CI low |   CI high | A>B topics   |
|:-----------------------------------------|:-----------------------------------------|:---------------------------|------:|---------:|----------:|:-------------|
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [relevant]      | AUROC eligible vs excluded |   3.7 |      0.4 |       7.1 | 33/50        |
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [relevant]      | AUROC relevant vs not      |   2.7 |      1.3 |       3.9 | 40/50        |
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [relevant]      | NDCG@10                    |   5.8 |     -0.8 |      12.6 | 29/50        |
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [relevant]      | P@10 eligible              |   8.8 |      2.9 |      14.9 | 31/50        |
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [eligible]      | AUROC eligible vs excluded |   2.6 |     -0.6 |       6.1 | 32/50        |
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [eligible]      | AUROC relevant vs not      |   1.6 |      0.5 |       2.8 | 34/50        |
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [eligible]      | NDCG@10                    |   4.2 |     -2.5 |      10.9 | 28/50        |
| fine-tuned 0.8B                          | reranker fine-tuned 0.6B [eligible]      | P@10 eligible              |   6.7 |      0.5 |      12.9 | 31/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [relevant]        | AUROC eligible vs excluded |   8.2 |      5.5 |      10.7 | 43/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [relevant]        | AUROC relevant vs not      |  -2.1 |     -3.5 |      -0.8 | 16/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [relevant]        | NDCG@10                    |   2   |     -2.3 |       6.4 | 24/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [relevant]        | P@10 eligible              |   4.2 |     -0.8 |       9.2 | 19/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [eligible]        | AUROC eligible vs excluded |   6.3 |      3.8 |       8.6 | 39/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [eligible]        | AUROC relevant vs not      |  -1.8 |     -3.1 |      -0.4 | 17/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [eligible]        | NDCG@10                    |   1.7 |     -2.4 |       5.7 | 25/50        |
| fine-tuned 4B                            | reranker fine-tuned 4B [eligible]        | P@10 eligible              |   2.2 |     -2   |       6.6 | 19/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [relevant]        | AUROC eligible vs excluded |   9.2 |      7   |      11.6 | 43/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [relevant]        | AUROC relevant vs not      |  -1.4 |     -3   |       0.4 | 17/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [relevant]        | NDCG@10                    |   3.5 |     -0.2 |       7.4 | 24/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [relevant]        | P@10 eligible              |   6.2 |      1.8 |      11   | 21/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [eligible]        | AUROC eligible vs excluded |   8   |      5.9 |      10.4 | 44/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [eligible]        | AUROC relevant vs not      |  -0.8 |     -2.3 |       0.8 | 20/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [eligible]        | NDCG@10                    |   3.3 |     -0.1 |       7.1 | 25/50        |
| fine-tuned 9B                            | reranker fine-tuned 8B [eligible]        | P@10 eligible              |   5.4 |      1   |      10.2 | 22/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [relevant]       | AUROC eligible vs excluded |   6.2 |      2.1 |      10.6 | 32/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [relevant]       | AUROC relevant vs not      |  -3.3 |     -5.2 |      -1.4 | 16/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [relevant]       | NDCG@10                    |  -0.4 |     -6.8 |       5.7 | 25/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [relevant]       | P@10 eligible              |   1   |     -4.6 |       6.6 | 21/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [eligible]       | AUROC eligible vs excluded |   5.5 |      1.2 |      10   | 28/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [eligible]       | AUROC relevant vs not      |  -3.4 |     -5.4 |      -1.4 | 13/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [eligible]       | NDCG@10                    |  -3.3 |     -8.7 |       2.4 | 21/50        |
| untrained 0.8B                           | reranker zero-shot 0.6B [eligible]       | P@10 eligible              |  -0.8 |     -6.8 |       4.6 | 20/50        |
| untrained 4B                             | reranker zero-shot 4B [relevant]         | AUROC eligible vs excluded |  13.8 |     10.8 |      16.7 | 46/50        |
| untrained 4B                             | reranker zero-shot 4B [relevant]         | AUROC relevant vs not      |  -4.4 |     -6   |      -2.9 | 11/50        |
| untrained 4B                             | reranker zero-shot 4B [relevant]         | NDCG@10                    |   0.1 |     -5.2 |       5.8 | 29/50        |
| untrained 4B                             | reranker zero-shot 4B [relevant]         | P@10 eligible              |   7.8 |      2   |      13.2 | 25/50        |
| untrained 4B                             | reranker zero-shot 4B [eligible]         | AUROC eligible vs excluded |  11.6 |      9.1 |      14.3 | 45/50        |
| untrained 4B                             | reranker zero-shot 4B [eligible]         | AUROC relevant vs not      |  -4.3 |     -5.8 |      -2.9 | 8/50         |
| untrained 4B                             | reranker zero-shot 4B [eligible]         | NDCG@10                    |  -1.1 |     -5.4 |       3.1 | 25/50        |
| untrained 4B                             | reranker zero-shot 4B [eligible]         | P@10 eligible              |   4   |     -0.4 |       8.6 | 18/50        |
| untrained 9B                             | reranker zero-shot 8B [relevant]         | AUROC eligible vs excluded |  10.3 |      7.5 |      13.3 | 46/50        |
| untrained 9B                             | reranker zero-shot 8B [relevant]         | AUROC relevant vs not      |  -5.8 |     -7.9 |      -3.7 | 11/50        |
| untrained 9B                             | reranker zero-shot 8B [relevant]         | NDCG@10                    |   0.7 |     -4.3 |       5.8 | 27/50        |
| untrained 9B                             | reranker zero-shot 8B [relevant]         | P@10 eligible              |   4.6 |     -1.8 |      10.6 | 28/50        |
| untrained 9B                             | reranker zero-shot 8B [eligible]         | AUROC eligible vs excluded |   7.6 |      5.2 |      10   | 42/50        |
| untrained 9B                             | reranker zero-shot 8B [eligible]         | AUROC relevant vs not      |  -5.1 |     -6.8 |      -3.5 | 12/50        |
| untrained 9B                             | reranker zero-shot 8B [eligible]         | NDCG@10                    |  -0.8 |     -5.3 |       3.6 | 21/50        |
| untrained 9B                             | reranker zero-shot 8B [eligible]         | P@10 eligible              |   1.8 |     -3.2 |       7.4 | 21/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [relevant] | AUROC eligible vs excluded |   6   |      3   |       8.9 | 38/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [relevant] | AUROC relevant vs not      |   2.6 |      1.4 |       3.7 | 41/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [relevant] | NDCG@10                    |   5.5 |      1.5 |       9.4 | 32/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [relevant] | P@10 eligible              |   5.2 |      0.5 |       9.6 | 27/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [eligible] | AUROC eligible vs excluded |   4.6 |      1.4 |       7.5 | 37/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [eligible] | AUROC relevant vs not      |   3.4 |      2   |       4.7 | 42/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [eligible] | NDCG@10                    |   4.5 |      0.4 |       8.4 | 30/50        |
| fine-tuned+TREC 0.8B                     | reranker fine-tuned+TREC 0.6B [eligible] | P@10 eligible              |   4.7 |     -0.1 |       9.4 | 28/50        |
| fine-tuned+TREC 0.8B                     | fine-tuned 0.8B                          | AUROC eligible vs excluded |  11.9 |      8.7 |      14.9 | 42/50        |
| fine-tuned+TREC 0.8B                     | fine-tuned 0.8B                          | AUROC relevant vs not      |   3.6 |      2.2 |       5.1 | 45/50        |
| fine-tuned+TREC 0.8B                     | fine-tuned 0.8B                          | NDCG@10                    |   8.8 |      3   |      14.3 | 36/50        |
| fine-tuned+TREC 0.8B                     | fine-tuned 0.8B                          | P@10 eligible              |  10.9 |      5.1 |      16.5 | 36/50        |
| reranker fine-tuned+TREC 0.6B [relevant] | reranker fine-tuned 0.6B [relevant]      | AUROC eligible vs excluded |   9.6 |      7.6 |      11.9 | 46/50        |
| reranker fine-tuned+TREC 0.6B [relevant] | reranker fine-tuned 0.6B [relevant]      | AUROC relevant vs not      |   3.7 |      2.3 |       5.1 | 43/50        |
| reranker fine-tuned+TREC 0.6B [relevant] | reranker fine-tuned 0.6B [relevant]      | NDCG@10                    |   9.1 |      4.5 |      13.7 | 36/50        |
| reranker fine-tuned+TREC 0.6B [relevant] | reranker fine-tuned 0.6B [relevant]      | P@10 eligible              |  14.5 |      9.7 |      19.1 | 41/50        |
| reranker fine-tuned+TREC 0.6B [eligible] | reranker fine-tuned 0.6B [eligible]      | AUROC eligible vs excluded |   9.9 |      7.9 |      12.2 | 45/50        |
| reranker fine-tuned+TREC 0.6B [eligible] | reranker fine-tuned 0.6B [eligible]      | AUROC relevant vs not      |   1.8 |      0.6 |       3.1 | 30/50        |
| reranker fine-tuned+TREC 0.6B [eligible] | reranker fine-tuned 0.6B [eligible]      | NDCG@10                    |   8.6 |      3.5 |      13.3 | 36/50        |
| reranker fine-tuned+TREC 0.6B [eligible] | reranker fine-tuned 0.6B [eligible]      | P@10 eligible              |  12.9 |      8.1 |      17.4 | 39/50        |
