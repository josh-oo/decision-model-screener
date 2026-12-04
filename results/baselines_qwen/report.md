# Zero-shot Qwen baselines

Written by scripts/baseline_report.py. Macro over reviews.

## val

| system                |   ('abstract', 'MAP') |   ('abstract', 'TNR@95%') |   ('abstract', 'WSS@95%') |   ('content', 'MAP') |   ('content', 'TNR@95%') |   ('content', 'WSS@95%') |   ('', 'rec/s') |
|:----------------------|----------------------:|--------------------------:|--------------------------:|---------------------:|-------------------------:|-------------------------:|----------------:|
| fine-tuned 0.8B       |                  60.2 |                      84.7 |                      76.1 |                 57.2 |                     92.2 |                     84.5 |           nan   |
| fine-tuned 4B         |                  67.1 |                      90.9 |                      81.7 |                 69.1 |                     95.9 |                     88.1 |           nan   |
| fine-tuned 9B         |                  69.3 |                      92.6 |                      83.3 |                 67.5 |                     96.1 |                     88.3 |           nan   |
| qwen3-reranker-0.6b   |                  32.3 |                      68.5 |                      61   |                 29.3 |                     73   |                     66   |           403.4 |
| qwen3.5-0.8b-prompted |                  16.1 |                      37.6 |                      31.4 |                 14.5 |                     36.7 |                     31   |           274.5 |
| untrained 0.8B        |                  20.2 |                      60.7 |                      53.4 |                 19.6 |                     62.4 |                     56   |           nan   |
| untrained 4B          |                  42.8 |                      78.8 |                      70.3 |                 43.4 |                     86.6 |                     79.1 |           nan   |
| untrained 9B          |                  54.7 |                      84.1 |                      75.3 |                 58.1 |                     92.1 |                     84.4 |           nan   |

Fine-tuned 0.8B minus baseline (val):

| level    | metric   |    A |    B |   A-B |   CI low |   CI high | A>B   | B_system              |
|:---------|:---------|-----:|-----:|------:|---------:|----------:|:------|:----------------------|
| abstract | MAP      | 60.2 | 32.3 |  27.9 |     19.5 |      36.5 | 16/17 | qwen3-reranker-0.6b   |
| abstract | TNR@95%  | 84.7 | 68.5 |  16.2 |      7.3 |      26.3 | 13/17 | qwen3-reranker-0.6b   |
| content  | MAP      | 57.2 | 29.3 |  27.9 |     18.4 |      37.3 | 14/16 | qwen3-reranker-0.6b   |
| content  | TNR@95%  | 92.2 | 73   |  19.2 |     10   |      29.2 | 14/16 | qwen3-reranker-0.6b   |
| abstract | MAP      | 60.2 | 16.1 |  44.1 |     35.2 |      52.5 | 17/17 | qwen3.5-0.8b-prompted |
| abstract | TNR@95%  | 84.7 | 37.6 |  47   |     35   |      58.7 | 17/17 | qwen3.5-0.8b-prompted |
| content  | MAP      | 57.2 | 14.5 |  42.6 |     30.5 |      55   | 15/16 | qwen3.5-0.8b-prompted |
| content  | TNR@95%  | 92.2 | 36.7 |  55.5 |     41   |      68.9 | 15/16 | qwen3.5-0.8b-prompted |

## test (31)

| system                |   ('abstract', 'MAP') |   ('abstract', 'TNR@95%') |   ('abstract', 'WSS@95%') |   ('content', 'MAP') |   ('content', 'TNR@95%') |   ('content', 'WSS@95%') |   ('', 'rec/s') |
|:----------------------|----------------------:|--------------------------:|--------------------------:|---------------------:|-------------------------:|-------------------------:|----------------:|
| fine-tuned 0.8B       |                  53.2 |                      81.4 |                      72.7 |                 50.9 |                     88.8 |                     81.6 |           nan   |
| fine-tuned 4B         |                  58.1 |                      85.7 |                      76.6 |                 58.4 |                     91.7 |                     84.3 |           nan   |
| fine-tuned 9B         |                  60.2 |                      86.1 |                      77.2 |                 59   |                     91.9 |                     84.6 |           nan   |
| qwen3-reranker-0.6b   |                  28   |                      66.3 |                      58.8 |                 21.8 |                     73.8 |                     67.1 |           417.7 |
| qwen3.5-0.8b-prompted |                  16.9 |                      36.5 |                      30.3 |                 13.2 |                     43.4 |                     37.6 |           281   |
| untrained 0.8B        |                  20.1 |                      52.5 |                      45.5 |                 14.7 |                     60.3 |                     53.9 |           nan   |
| untrained 4B          |                  42.6 |                      69   |                      61.2 |                 41.3 |                     82   |                     75.1 |           nan   |
| untrained 9B          |                  49.4 |                      76   |                      67.7 |                 50.1 |                     88.1 |                     80.9 |           nan   |

Fine-tuned 0.8B minus baseline (test (31)):

| level    | metric   |    A |    B |   A-B |   CI low |   CI high | A>B   | B_system              |
|:---------|:---------|-----:|-----:|------:|---------:|----------:|:------|:----------------------|
| abstract | MAP      | 53.2 | 28   |  25.2 |     20.3 |      30.1 | 31/31 | qwen3-reranker-0.6b   |
| abstract | TNR@95%  | 81.4 | 66.3 |  15   |     11   |      19.4 | 30/31 | qwen3-reranker-0.6b   |
| content  | MAP      | 50.9 | 21.8 |  29.1 |     21.7 |      36.9 | 26/28 | qwen3-reranker-0.6b   |
| content  | TNR@95%  | 88.8 | 73.8 |  15   |     10.8 |      19.5 | 27/28 | qwen3-reranker-0.6b   |
| abstract | MAP      | 53.2 | 16.9 |  36.3 |     29   |      44.2 | 31/31 | qwen3.5-0.8b-prompted |
| abstract | TNR@95%  | 81.4 | 36.5 |  44.9 |     37.6 |      51.8 | 31/31 | qwen3.5-0.8b-prompted |
| content  | MAP      | 50.9 | 13.2 |  37.7 |     28.9 |      46.8 | 27/28 | qwen3.5-0.8b-prompted |
| content  | TNR@95%  | 88.8 | 43.4 |  45.4 |     36.4 |      54.4 | 28/28 | qwen3.5-0.8b-prompted |
