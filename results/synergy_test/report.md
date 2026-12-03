# SYNERGY+ test split (23 reviews; abstract labels: 12 reviews; final labels: 23)

Records per second (mean over reviews): {"base 0.8B": 292.3, "fine-tuned 0.8B": 291.6, "base 4B": 57.0, "fine-tuned 4B": 57.1, "base 9B": 31.3, "fine-tuned 9B": 31.3}

## Records: all

| system          |   MAP abs |   WSS@95% abs |   TNR@95% abs |   R@10% abs |   MAP final |   WSS@95% final |   TNR@95% final |   R@10% final |
|:----------------|----------:|--------------:|--------------:|------------:|------------:|----------------:|----------------:|--------------:|
| base 0.8B       |      24.9 |          19.4 |          27.7 |        21.5 |        11   |            24.8 |            30.7 |          35.4 |
| base 4B         |      44.1 |          37.1 |          47.4 |        41.2 |        37.2 |            60.9 |            68   |          68.2 |
| base 9B         |      47.4 |          38.8 |          49.6 |        45.5 |        40.2 |            67.3 |            74.7 |          72.3 |
| fine-tuned 0.8B |      43.9 |          42.7 |          54.5 |        40.4 |        33.8 |            60.1 |            67.1 |          68.2 |
| fine-tuned 4B   |      52.5 |          51.7 |          64.4 |        48   |        46.2 |            72.5 |            79.9 |          79.4 |
| fine-tuned 9B   |      54.2 |          54.6 |          67.8 |        51.6 |        47.6 |            75.6 |            83.1 |          80.6 |

## Records: no training papers

| system          |   MAP abs |   WSS@95% abs |   TNR@95% abs |   R@10% abs |   MAP final |   WSS@95% final |   TNR@95% final |   R@10% final |
|:----------------|----------:|--------------:|--------------:|------------:|------------:|----------------:|----------------:|--------------:|
| base 0.8B       |      24.8 |          19.4 |          27.7 |        21.5 |        10.8 |            24.9 |            30.7 |          35.5 |
| base 4B         |      44.1 |          37.1 |          47.3 |        41.2 |        37.1 |            61   |            68.1 |          68.4 |
| base 9B         |      47.5 |          38.8 |          49.5 |        45.6 |        40.6 |            67.6 |            75   |          72.7 |
| fine-tuned 0.8B |      43.8 |          42.7 |          54.5 |        40.3 |        33.6 |            60.1 |            67.2 |          68.2 |
| fine-tuned 4B   |      52.5 |          51.7 |          64.3 |        48   |        46.5 |            72.6 |            80   |          79.9 |
| fine-tuned 9B   |      54.2 |          54.6 |          67.8 |        51.6 |        47.8 |            75.7 |            83.2 |          81.3 |

Fine-tuned minus untrained (95% bootstrap CI over reviews):

| size   | records            | level    | metric   |    A |    B |   A-B |   CI low |   CI high | A>B   |
|:-------|:-------------------|:---------|:---------|-----:|-----:|------:|---------:|----------:|:------|
| 0.8B   | all                | abstract | MAP      | 43.9 | 24.9 |  19   |     12.7 |      25.2 | 12/12 |
| 0.8B   | all                | abstract | TNR@95%  | 54.5 | 27.7 |  26.8 |     20   |      34.3 | 12/12 |
| 0.8B   | all                | final    | MAP      | 33.8 | 11   |  22.8 |     16.3 |      30.1 | 23/23 |
| 0.8B   | all                | final    | TNR@95%  | 67.1 | 30.7 |  36.5 |     28.9 |      44.4 | 23/23 |
| 0.8B   | no training papers | abstract | MAP      | 43.8 | 24.8 |  19   |     12.7 |      25.3 | 12/12 |
| 0.8B   | no training papers | abstract | TNR@95%  | 54.5 | 27.7 |  26.8 |     20   |      34.3 | 12/12 |
| 0.8B   | no training papers | final    | MAP      | 33.6 | 10.8 |  22.9 |     16.3 |      30.2 | 23/23 |
| 0.8B   | no training papers | final    | TNR@95%  | 67.2 | 30.7 |  36.4 |     28.8 |      44.4 | 23/23 |
| 4B     | all                | abstract | MAP      | 52.5 | 44.1 |   8.4 |      3.2 |      14   | 10/12 |
| 4B     | all                | abstract | TNR@95%  | 64.4 | 47.4 |  17   |      8.5 |      25.8 | 11/12 |
| 4B     | all                | final    | MAP      | 46.2 | 37.2 |   9   |      4.3 |      14.1 | 17/23 |
| 4B     | all                | final    | TNR@95%  | 79.9 | 68   |  11.9 |      6.1 |      17.9 | 19/23 |
| 4B     | no training papers | abstract | MAP      | 52.5 | 44.1 |   8.4 |      3.2 |      14   | 10/12 |
| 4B     | no training papers | abstract | TNR@95%  | 64.3 | 47.3 |  17   |      8.5 |      25.8 | 11/12 |
| 4B     | no training papers | final    | MAP      | 46.5 | 37.1 |   9.4 |      4.9 |      14.2 | 17/23 |
| 4B     | no training papers | final    | TNR@95%  | 80   | 68.1 |  11.9 |      6.1 |      17.8 | 19/23 |
| 9B     | all                | abstract | MAP      | 54.2 | 47.4 |   6.8 |      2.9 |      10.8 | 10/12 |
| 9B     | all                | abstract | TNR@95%  | 67.8 | 49.6 |  18.3 |      9.4 |      27.3 | 10/12 |
| 9B     | all                | final    | MAP      | 47.6 | 40.2 |   7.4 |      3.7 |      11.2 | 18/23 |
| 9B     | all                | final    | TNR@95%  | 83.1 | 74.7 |   8.5 |      3   |      14.7 | 13/23 |
| 9B     | no training papers | abstract | MAP      | 54.2 | 47.5 |   6.8 |      2.8 |      10.8 | 10/12 |
| 9B     | no training papers | abstract | TNR@95%  | 67.8 | 49.5 |  18.3 |      9.4 |      27.3 | 10/12 |
| 9B     | no training papers | final    | MAP      | 47.8 | 40.6 |   7.2 |      3.6 |      11   | 18/23 |
| 9B     | no training papers | final    | TNR@95%  | 83.2 | 75   |   8.3 |      2.8 |      14.5 | 13/23 |
