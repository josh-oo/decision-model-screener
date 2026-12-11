# Search without a Boolean query: Llama HyDE -> MedCPT top 50,000 -> 0.8B (seeds (1, 2, 3))_cont

Macro over reviews with an abstract-level include, mean over seeds (min-max over seeds in per_review.csv). Sensitivity against the CLEF qrels (Boolean set only; unjudged = not relevant). Threshold: highest P with pooled abstract-level sensitivity >= target on val (LORO on val, all 17 val reviews for test), fitted separately for the dense and the Boolean setting.

## test, target 90% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.3 / 99.9 | 100 / 100 |
| Sensitivity at threshold, abs / content | 91.1 / 96.7 | 90.2 / 96.4 |
| Records kept per review (mean) | 1,211 (936 unjudged) | 279 of 2,100 |
| Reads for 95% abs recall, median over reviews | 945 (judged only 157) | 158 |

## val, target 90% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.7 / 99.2 | 100 / 100 |
| Sensitivity at threshold, abs / content | 89.4 / 92.6 | 89.6 / 93.3 |
| Records kept per review (mean) | 1,411 (1,057 unjudged) | 349 of 1,639 |
| Reads for 95% abs recall, median over reviews | 337 (judged only 60) | 49 |

## test, target 95% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.3 / 99.9 | 100 / 100 |
| Sensitivity at threshold, abs / content | 92.8 / 97.2 | 93.1 / 97.2 |
| Records kept per review (mean) | 1,592 (1,284 unjudged) | 327 of 2,100 |
| Reads for 95% abs recall, median over reviews | 945 (judged only 157) | 158 |

## val, target 95% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.7 / 99.2 | 100 / 100 |
| Sensitivity at threshold, abs / content | 94.8 / 99.0 | 94.0 / 97.6 |
| Records kept per review (mean) | 1,735 (1,354 unjudged) | 400 of 1,639 |
| Reads for 95% abs recall, median over reviews | 337 (judged only 60) | 49 |

