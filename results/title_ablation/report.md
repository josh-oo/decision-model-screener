# Review title + criteria vs criteria only

Written by scripts/title_ablation_report.py (cached vLLM scores).

## Macro means (%)

| split   | size   | input                      |   seeds |   MAP abs |   TNR@95% abs |   WSS@95% abs |   MAP content |   TNR@95% content |   WSS@95% content |
|:--------|:-------|:---------------------------|--------:|----------:|--------------:|--------------:|--------------:|------------------:|------------------:|
| val     | 0.8B   | criteria (paper)           |       3 |      60.2 |          85.3 |          76.6 |          56   |              91.6 |              84   |
| val     | 0.8B   | title + criteria           |       3 |      64.4 |          87.7 |          78.7 |          61.2 |              92.8 |              85.1 |
| val     | 0.8B   | title model, criteria only |       3 |      62.3 |          86.6 |          77.8 |          59.3 |              92   |              84.4 |
| val     | 0.8B   | title model, title only    |       1 |      42.7 |          75.8 |          67.4 |          41.3 |              82.3 |              74.9 |
| val     | 0.8B   | paper model, title as text |       3 |      63   |          87   |          78.2 |          59.1 |              92.4 |              84.8 |
| val     | 4B     | criteria (paper)           |       1 |      67   |          90.7 |          81.5 |          68.8 |              95.8 |              88   |
| val     | 4B     | title + criteria           |       1 |      70.2 |          89.4 |          80.3 |          69.8 |              95.4 |              87.6 |
| val     | 4B     | title model, criteria only |       1 |      67.6 |          90.3 |          81.1 |          65.5 |              95.1 |              87.3 |
| val     | 4B     | title model, title only    |       1 |      52   |          80.4 |          71.7 |          51.5 |              88.4 |              80.8 |
| val     | 9B     | criteria (paper)           |       1 |      69.2 |          92.7 |          83.4 |          68.2 |              96.2 |              88.3 |
| val     | 9B     | title + criteria           |       1 |      69.8 |          90.2 |          81   |          68.4 |              96   |              88.1 |
| val     | 9B     | title model, criteria only |       1 |      69.1 |          91.4 |          82.2 |          68.5 |              96   |              88.1 |
| val     | 9B     | title model, title only    |       1 |      53.8 |          80.7 |          71.9 |          53.5 |              88   |              80.4 |
| test    | 0.8B   | criteria (paper)           |       3 |      53.6 |          81.9 |          73.2 |          50.4 |              89.3 |              82   |
| test    | 0.8B   | title + criteria           |       3 |      55.2 |          82.5 |          73.7 |          53.2 |              90.9 |              83.5 |
| test    | 4B     | criteria (paper)           |       1 |      58.6 |          85.5 |          76.5 |          58.5 |              91.3 |              84   |
| test    | 4B     | title + criteria           |       1 |      60.3 |          86.1 |          77.1 |          59.4 |              91   |              83.7 |
| test    | 9B     | criteria (paper)           |       1 |      60.7 |          85.5 |          76.6 |          59.4 |              92   |              84.6 |
| test    | 9B     | title + criteria           |       1 |      60.4 |          86.1 |          77.1 |          61   |              92   |              84.6 |

## Paired, variant minus the paper model (criteria only), 95% bootstrap CI over reviews

| split   | size   | input                      | level    | metric   |    A |    B |   A-B |   CI low |   CI high | A>B   |
|:--------|:-------|:---------------------------|:---------|:---------|-----:|-----:|------:|---------:|----------:|:------|
| val     | 0.8B   | title + criteria           | abstract | MAP      | 64.4 | 60.2 |   4.2 |      1   |       8.1 | 10/17 |
| val     | 0.8B   | title + criteria           | abstract | WSS@95%  | 78.7 | 76.6 |   2.1 |     -1.4 |       6.1 | 11/17 |
| val     | 0.8B   | title + criteria           | final    | MAP      | 61.2 | 56   |   5.2 |      1.7 |       9.7 | 10/16 |
| val     | 0.8B   | title + criteria           | final    | WSS@95%  | 85.1 | 84   |   1.1 |     -0.1 |       2.3 | 12/16 |
| val     | 0.8B   | title model, criteria only | abstract | MAP      | 62.3 | 60.2 |   2.1 |     -0.6 |       6.6 | 11/17 |
| val     | 0.8B   | title model, criteria only | abstract | WSS@95%  | 77.8 | 76.6 |   1.1 |     -0.1 |       2.4 | 10/17 |
| val     | 0.8B   | title model, criteria only | final    | MAP      | 59.3 | 56   |   3.3 |      0.1 |       8   | 10/16 |
| val     | 0.8B   | title model, criteria only | final    | WSS@95%  | 84.4 | 84   |   0.4 |     -0.5 |       1.3 | 8/16  |
| val     | 0.8B   | title model, title only    | abstract | MAP      | 42.7 | 60.2 | -17.5 |    -27.2 |      -7.5 | 2/17  |
| val     | 0.8B   | title model, title only    | abstract | WSS@95%  | 67.4 | 76.6 |  -9.3 |    -15.9 |      -2   | 2/17  |
| val     | 0.8B   | title model, title only    | final    | MAP      | 41.3 | 56   | -14.7 |    -26.7 |      -2.4 | 3/16  |
| val     | 0.8B   | title model, title only    | final    | WSS@95%  | 74.9 | 84   |  -9   |    -16.1 |      -2.8 | 2/16  |
| val     | 0.8B   | paper model, title as text | abstract | MAP      | 63   | 60.2 |   2.8 |      0.6 |       5.2 | 11/17 |
| val     | 0.8B   | paper model, title as text | abstract | WSS@95%  | 78.2 | 76.6 |   1.5 |     -1.6 |       5.4 | 9/17  |
| val     | 0.8B   | paper model, title as text | final    | MAP      | 59.1 | 56   |   3.1 |      0.7 |       5.7 | 12/16 |
| val     | 0.8B   | paper model, title as text | final    | WSS@95%  | 84.8 | 84   |   0.8 |      0   |       1.6 | 9/16  |
| val     | 4B     | title + criteria           | abstract | MAP      | 70.2 | 67   |   3.3 |     -0.4 |       7.1 | 9/17  |
| val     | 4B     | title + criteria           | abstract | WSS@95%  | 80.3 | 81.5 |  -1.2 |     -3.1 |       0.8 | 5/17  |
| val     | 4B     | title + criteria           | final    | MAP      | 69.8 | 68.8 |   1   |     -1.6 |       3.5 | 6/16  |
| val     | 4B     | title + criteria           | final    | WSS@95%  | 87.6 | 88   |  -0.4 |     -1.5 |       0.5 | 6/16  |
| val     | 4B     | title model, criteria only | abstract | MAP      | 67.6 | 67   |   0.7 |     -2.6 |       3.9 | 8/17  |
| val     | 4B     | title model, criteria only | abstract | WSS@95%  | 81.1 | 81.5 |  -0.4 |     -1.9 |       1.1 | 5/17  |
| val     | 4B     | title model, criteria only | final    | MAP      | 65.5 | 68.8 |  -3.2 |     -7.9 |       1.3 | 5/16  |
| val     | 4B     | title model, criteria only | final    | WSS@95%  | 87.3 | 88   |  -0.7 |     -1.9 |       0.3 | 5/16  |
| val     | 4B     | title model, title only    | abstract | MAP      | 52   | 67   | -15   |    -24.3 |      -6.4 | 4/17  |
| val     | 4B     | title model, title only    | abstract | WSS@95%  | 71.7 | 81.5 |  -9.8 |    -14.8 |      -5.1 | 1/17  |
| val     | 4B     | title model, title only    | final    | MAP      | 51.5 | 68.8 | -17.3 |    -28.5 |      -7.2 | 4/16  |
| val     | 4B     | title model, title only    | final    | WSS@95%  | 80.8 | 88   |  -7.2 |    -13.3 |      -2.3 | 2/16  |
| val     | 9B     | title + criteria           | abstract | MAP      | 69.8 | 69.2 |   0.6 |     -1.8 |       2.9 | 8/17  |
| val     | 9B     | title + criteria           | abstract | WSS@95%  | 81   | 83.4 |  -2.4 |     -5.2 |      -0   | 5/17  |
| val     | 9B     | title + criteria           | final    | MAP      | 68.4 | 68.2 |   0.2 |     -3.5 |       3.7 | 9/16  |
| val     | 9B     | title + criteria           | final    | WSS@95%  | 88.1 | 88.3 |  -0.2 |     -1.2 |       0.5 | 9/16  |
| val     | 9B     | title model, criteria only | abstract | MAP      | 69.1 | 69.2 |  -0   |     -2.4 |       2   | 8/17  |
| val     | 9B     | title model, criteria only | abstract | WSS@95%  | 82.2 | 83.4 |  -1.2 |     -2.7 |       0.2 | 6/17  |
| val     | 9B     | title model, criteria only | final    | MAP      | 68.5 | 68.2 |   0.2 |     -3.1 |       3   | 8/16  |
| val     | 9B     | title model, criteria only | final    | WSS@95%  | 88.1 | 88.3 |  -0.2 |     -0.9 |       0.4 | 9/16  |
| val     | 9B     | title model, title only    | abstract | MAP      | 53.8 | 69.2 | -15.3 |    -23.8 |      -7.7 | 3/17  |
| val     | 9B     | title model, title only    | abstract | WSS@95%  | 71.9 | 83.4 | -11.5 |    -18.8 |      -5.3 | 2/17  |
| val     | 9B     | title model, title only    | final    | MAP      | 53.5 | 68.2 | -14.7 |    -24.4 |      -6.2 | 4/16  |
| val     | 9B     | title model, title only    | final    | WSS@95%  | 80.4 | 88.3 |  -8   |    -14.5 |      -2.8 | 1/16  |
| test    | 0.8B   | title + criteria           | abstract | MAP      | 55.2 | 53.6 |   1.6 |     -0.5 |       4.2 | 19/31 |
| test    | 0.8B   | title + criteria           | abstract | WSS@95%  | 73.7 | 73.2 |   0.5 |     -0.9 |       2.2 | 15/31 |
| test    | 0.8B   | title + criteria           | final    | MAP      | 53.2 | 50.4 |   2.8 |      0.2 |       5.7 | 20/28 |
| test    | 0.8B   | title + criteria           | final    | WSS@95%  | 83.5 | 82   |   1.5 |      0.1 |       3.1 | 16/28 |
| test    | 4B     | title + criteria           | abstract | MAP      | 60.3 | 58.6 |   1.7 |     -0.4 |       4.3 | 17/31 |
| test    | 4B     | title + criteria           | abstract | WSS@95%  | 77.1 | 76.5 |   0.6 |     -1.4 |       2.7 | 11/31 |
| test    | 4B     | title + criteria           | final    | MAP      | 59.4 | 58.5 |   0.8 |     -0.8 |       2.8 | 13/28 |
| test    | 4B     | title + criteria           | final    | WSS@95%  | 83.7 | 84   |  -0.4 |     -1.5 |       0.7 | 10/28 |
| test    | 9B     | title + criteria           | abstract | MAP      | 60.4 | 60.7 |  -0.4 |     -2.1 |       1.3 | 18/31 |
| test    | 9B     | title + criteria           | abstract | WSS@95%  | 77.1 | 76.6 |   0.6 |     -0.5 |       1.6 | 18/31 |
| test    | 9B     | title + criteria           | final    | MAP      | 61   | 59.4 |   1.6 |     -0.9 |       5.2 | 18/28 |
| test    | 9B     | title + criteria           | final    | WSS@95%  | 84.6 | 84.6 |  -0   |     -0.8 |       0.7 | 13/28 |
