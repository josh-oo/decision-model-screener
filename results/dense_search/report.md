# Search without a Boolean query: Llama HyDE -> MedCPT top 50,000 -> 0.8B (seeds (1, 2, 3))

Macro over reviews with an abstract-level include, mean over seeds (min-max over seeds in per_review.csv). Sensitivity against the CLEF qrels (Boolean set only; unjudged = not relevant). Threshold: highest P with pooled abstract-level sensitivity >= target on val (LORO on val, all 17 val reviews for test), fitted separately for the dense and the Boolean setting.

## test, target 90% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.3 / 99.9 | 100 / 100 |
| Sensitivity at threshold, abs / content | 85.2 / 95.2 | 84.3 / 95.1 |
| Records kept per review (mean) | 651 (445 unjudged) | 209 of 2,100 |
| Reads for 95% abs recall, median over reviews | 1,053 (judged only 167) | 172 |

## val, target 90% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.7 / 99.2 | 100 / 100 |
| Sensitivity at threshold, abs / content | 86.2 / 91.6 | 86.9 / 92.1 |
| Records kept per review (mean) | 823 (569 unjudged) | 260 of 1,639 |
| Reads for 95% abs recall, median over reviews | 412 (judged only 79) | 64 |

## test, target 95% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.3 / 99.9 | 100 / 100 |
| Sensitivity at threshold, abs / content | 91.4 / 96.9 | 91.0 / 96.8 |
| Records kept per review (mean) | 1,437 (1,144 unjudged) | 308 of 2,100 |
| Reads for 95% abs recall, median over reviews | 1,053 (judged only 167) | 172 |

## val, target 95% (3 seeds)

| | Dense (top 50k) | Boolean set |
|---|---|---|
| Retrieved includes, abs / content | 98.7 / 99.2 | 100 / 100 |
| Sensitivity at threshold, abs / content | 92.9 / 98.9 | 93.7 / 99.6 |
| Records kept per review (mean) | 1,559 (1,224 unjudged) | 350 of 1,639 |
| Reads for 95% abs recall, median over reviews | 412 (judged only 79) | 64 |

