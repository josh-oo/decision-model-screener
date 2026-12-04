# PubMedQA (PQA-L test, 500 items) — transfer check

Written by scripts/pubmedqa_report.py. Reasoning-required setting, 3-option Choice, argmax prediction; labels: PubMedQA expert labels (276 yes / 169 no / 55 maybe). Fine-tuned 0.8B = mean of 3 seeds; 4B, 9B = seed 1. Scored once per model.

| system          | items                         |   n |   accuracy |   macro-F1 |   ECE |   Brier |   AUROC yes/no |   AUROC correct |   pred yes % |   pred no % |   pred maybe % |
|:----------------|:------------------------------|----:|-----------:|-----------:|------:|--------:|---------------:|----------------:|-------------:|------------:|---------------:|
| untrained 0.8B  | all 500                       | 500 |      67.2  |      51.15 |  4.82 |    0.44 |          88.08 |           75.25 |        60    |       31.8  |           8.2  |
| untrained 0.8B  | without 12 training abstracts | 488 |      67.62 |      51.57 |  4.53 |    0.44 |          88.08 |           75.03 |        59.63 |       32.38 |           7.99 |
| untrained 4B    | all 500                       | 500 |      72.6  |      61.58 |  5.67 |    0.38 |          95.12 |           77.31 |        52.6  |       28.6  |          18.8  |
| untrained 4B    | without 12 training abstracts | 488 |      73.16 |      62.13 |  6.23 |    0.38 |          95.15 |           77.44 |        52.46 |       29.1  |          18.44 |
| untrained 9B    | all 500                       | 500 |      72.2  |      61.78 |  5.76 |    0.37 |          95.85 |           79.81 |        48    |       32.4  |          19.6  |
| untrained 9B    | without 12 training abstracts | 488 |      72.75 |      62.33 |  6.06 |    0.36 |          95.89 |           80.14 |        47.75 |       32.79 |          19.47 |
| fine-tuned 0.8B | all 500                       | 500 |      62.4  |      39.69 |  9.81 |    0.51 |          83.01 |           68.86 |        84.47 |       13.73 |           1.8  |
| fine-tuned 0.8B | without 12 training abstracts | 488 |      62.23 |      39.71 |  9.8  |    0.51 |          82.97 |           69.4  |        84.15 |       14    |           1.84 |
| fine-tuned 4B   | all 500                       | 500 |      71.4  |      53.58 |  5.03 |    0.39 |          94.27 |           78.67 |        69.8  |       21.6  |           8.6  |
| fine-tuned 4B   | without 12 training abstracts | 488 |      71.72 |      53.97 |  4.9  |    0.38 |          94.39 |           78.95 |        69.47 |       22.13 |           8.4  |
| fine-tuned 9B   | all 500                       | 500 |      75.8  |      59.4  |  5.35 |    0.34 |          95.05 |           77.4  |        65    |       27.4  |           7.6  |
| fine-tuned 9B   | without 12 training abstracts | 488 |      76.02 |      59.71 |  4.85 |    0.34 |          95.04 |           77.82 |        64.75 |       27.87 |           7.38 |

## Paired (95% bootstrap CI over items)

| size   | metric       |   fine-tuned - untrained |   CI low |   CI high |
|:-------|:-------------|-------------------------:|---------:|----------:|
| 0.8B   | accuracy     |                    -4.8  |    -8.53 |     -1    |
| 0.8B   | AUROC yes/no |                    -5.07 |    -7.26 |     -2.97 |
| 4B     | accuracy     |                    -1.2  |    -4.61 |      2.2  |
| 4B     | AUROC yes/no |                    -0.85 |    -2.02 |      0.31 |
| 9B     | accuracy     |                     3.6  |     0.2  |      7    |
| 9B     | AUROC yes/no |                    -0.81 |    -1.71 |      0.03 |
