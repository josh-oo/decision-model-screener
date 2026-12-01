# Search without a Boolean query: Llama HyDE -> MedCPT top 50,000 -> 0.8B (seeds (1, 2, 3))_cont

Macro over reviews with an abstract-level include, mean over seeds (min-max over seeds in per_review.csv). Sensitivity against the CLEF qrels (Boolean set only; unjudged = not relevant). Threshold: highest P with pooled abstract-level sensitivity >= target on val (LORO on val, all 17 val reviews for test), fitted separately for the dense and the Boolean setting.

## test, target 90% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.3 / 99.9 | 100 / 100 |
| Sensitivity at threshold, abs / content | 84.2 / 94.4 | 82.9 / 93.8 |
| Records kept per review (mean) | 553 (368 unjudged) | 184 of 2,100 |
| Reads for 95% abs recall, median over reviews | 945 (judged only 157) | 158 |

## val, target 90% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.7 / 99.2 | 100 / 100 |
| Sensitivity at threshold, abs / content | 86.2 / 91.7 | 87.1 / 92.3 |
| Records kept per review (mean) | 740 (487 unjudged) | 259 of 1,639 |
| Reads for 95% abs recall, median over reviews | 337 (judged only 60) | 49 |

## test, target 95% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.3 / 99.9 | 100 / 100 |
| Sensitivity at threshold, abs / content | 91.6 / 97.0 | 92.0 / 96.8 |
| Records kept per review (mean) | 1,313 (1,029 unjudged) | 300 of 2,100 |
| Reads for 95% abs recall, median over reviews | 945 (judged only 157) | 158 |

## val, target 95% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.7 / 99.2 | 100 / 100 |
| Sensitivity at threshold, abs / content | 89.7 / 92.6 | 90.6 / 93.3 |
| Records kept per review (mean) | 1,477 (1,126 unjudged) | 366 of 1,639 |
| Reads for 95% abs recall, median over reviews | 337 (judged only 60) | 49 |

