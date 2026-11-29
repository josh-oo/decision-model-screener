# 9B robustness row: search without a Boolean query, test (20 reviews)

Macro over the 20 test reviews (0.8B: mean of 3 seeds). CLEF qrels, unjudged = irrelevant. Cut: 95% pooled abstract-level sensitivity on the model's val Boolean-set scores ('Boolean-fitted'); entry 43's dense-fitted cut for the 0.8B in brackets. Reads for 95%: median over reviews where the candidates hold >= 95% of the abstract-level includes.

| | 0.8B, 50k | 9B, 50k | 9B, 100k |
|---|---|---|---|
| Includes retrieved, abs / content | 98.3 / 99.9 | 98.3 / 99.9 | 99.0 / 100.0 |
| Sensitivity, abs / content (Boolean-fitted cut) | 90.4 / 96.8 [91.4 / 96.9] | 92.6 / 98.4 | 93.3 / 98.4 |
| Records kept per review (unjudged) | 1,283 (1,003) [1,437] | 999 (765) | 1,253 (1,012) |
| Same model on the Boolean set: sensitivity abs / content, kept | 91.0 / 96.8, 308 | 93.5 / 98.4, 248 | same |
| Reads for 95% abs, median (judged only) [Boolean set] | 1,053 (167) [172], 18 reviews | 366 (116) [118], 18 | 385 (116) [118], 18 |

Cuts: 9B 0.2480; 0.8B Boolean-fitted 0.2789, 0.2672, 0.3021.
