# Probes: 0.8B hidden states -> 9B logit (0.8B_cochrane_lr0.0001_dta_seed1, val, LORO)

27,870 records, 17 reviews. Check: r(extracted 0.8B logit, vLLM 0.8B logit) = 0.9999

- probe layer12: alpha chosen per fold {10000.0: np.int64(16), 1000.0: np.int64(1)}
- probe layer18: alpha chosen per fold {1000.0: np.int64(9), 10000.0: np.int64(8)}
- probe final: alpha chosen per fold {10000.0: np.int64(17)}

## 1. Fidelity to the 9B

| score                       |   r pooled |   r per review (mean) |   AUC 9B-keeps-0.8B-drop @0.003 |   AUC 9B-keeps-0.8B-drop @0.01 |   AUC 9B-keeps-0.8B-drop @0.03 |
|:----------------------------|-----------:|----------------------:|--------------------------------:|-------------------------------:|-------------------------------:|
| 0.8B logit                  |      0.854 |                 0.822 |                           0.879 |                          0.903 |                          0.926 |
| 4B logit (pays the 4B)      |      0.956 |                 0.948 |                           0.978 |                          0.983 |                          0.987 |
| probe layer12 + 0.8B logit  |      0.824 |                 0.829 |                           0.839 |                          0.851 |                          0.87  |
| probe layer18 + 0.8B logit  |      0.854 |                 0.844 |                           0.869 |                          0.882 |                          0.898 |
| probe final + 0.8B logit    |      0.86  |                 0.849 |                           0.878 |                          0.889 |                          0.903 |
| probe all taps + 0.8B logit |      0.856 |                 0.847 |                           0.869 |                          0.88  |                          0.896 |

## 2. As a ranker (labels: abstract = CLEF abstract-level, final = content-level)

| ranker                      |   MAP abstract |   MAP final |   TNR@95% abstract |   TNR@95% final |
|:----------------------------|---------------:|------------:|-------------------:|----------------:|
| 0.8B logit                  |           61.1 |        58.7 |               85.8 |            91.3 |
| 4B logit (pays the 4B)      |           67.1 |        69.1 |               90.9 |            95.9 |
| probe layer12 + 0.8B logit  |           56.7 |        52.4 |               85.1 |            91.3 |
| probe layer18 + 0.8B logit  |           58.8 |        54.6 |               84.6 |            92.1 |
| probe final + 0.8B logit    |           60.2 |        57.4 |               84.5 |            91.3 |
| probe all taps + 0.8B logit |           57.4 |        53.4 |               84.3 |            91.2 |
| 9B logit (pays the 9B)      |           69.3 |        67.5 |               92.6 |            96.1 |

## 3. As a router (top f of each review -> 9B)

| router                      |   f to 9B |   abs includes routed (macro) |   MAP abstract |   MAP final |   TNR@95% abstract |   TNR@95% final |
|:----------------------------|----------:|------------------------------:|---------------:|------------:|-------------------:|----------------:|
| 0.8B logit                  |      0.05 |                         66.35 |          65.18 |       62.65 |              85.93 |           91.32 |
| 0.8B logit                  |      0.1  |                         82.76 |          67.32 |       65.7  |              86.27 |           91.6  |
| 0.8B logit                  |      0.15 |                         90.49 |          68.16 |       66.76 |              86.61 |           92.17 |
| 0.8B logit                  |      0.2  |                         95.08 |          68.71 |       67.12 |              87.18 |           92.57 |
| 0.8B logit                  |      0.3  |                         97.57 |          68.85 |       66.99 |              88.21 |           94.02 |
| probe layer12 + 0.8B logit  |      0.05 |                         60.29 |          62.44 |       59.7  |              85.32 |           91.32 |
| probe layer12 + 0.8B logit  |      0.1  |                         78.54 |          66.25 |       64.94 |              85.78 |           91.91 |
| probe layer12 + 0.8B logit  |      0.15 |                         89.6  |          67.93 |       66.21 |              86.44 |           92.23 |
| probe layer12 + 0.8B logit  |      0.2  |                         94.33 |          68.83 |       67.47 |              86.32 |           93.24 |
| probe layer12 + 0.8B logit  |      0.3  |                         97.19 |          69.07 |       67.54 |              87.53 |           94.44 |
| probe layer18 + 0.8B logit  |      0.05 |                         63.43 |          64.53 |       62.01 |              84.65 |           92.15 |
| probe layer18 + 0.8B logit  |      0.1  |                         79.99 |          67    |       66.03 |              85.43 |           93    |
| probe layer18 + 0.8B logit  |      0.15 |                         89.16 |          68.06 |       66.52 |              85.31 |           92.98 |
| probe layer18 + 0.8B logit  |      0.2  |                         92.65 |          68.29 |       67.11 |              85.86 |           93.64 |
| probe layer18 + 0.8B logit  |      0.3  |                         97.49 |          68.94 |       67.59 |              89.21 |           96.26 |
| probe final + 0.8B logit    |      0.05 |                         64.53 |          65.38 |       62.78 |              84.68 |           91.26 |
| probe final + 0.8B logit    |      0.1  |                         80.63 |          67.26 |       66.13 |              85.25 |           92.09 |
| probe final + 0.8B logit    |      0.15 |                         90.13 |          68.54 |       66.89 |              85.49 |           92.55 |
| probe final + 0.8B logit    |      0.2  |                         94.05 |          68.33 |       67.02 |              86.66 |           92.35 |
| probe final + 0.8B logit    |      0.3  |                         97.56 |          68.96 |       67.31 |              89.14 |           94.83 |
| probe all taps + 0.8B logit |      0.05 |                         63.48 |          64.41 |       62.37 |              84.28 |           91.15 |
| probe all taps + 0.8B logit |      0.1  |                         77.58 |          64.97 |       63.7  |              84.59 |           91.25 |
| probe all taps + 0.8B logit |      0.15 |                         90.77 |          68.23 |       66.82 |              85.97 |           92.59 |
| probe all taps + 0.8B logit |      0.2  |                         92.99 |          68.02 |       66.86 |              86.02 |           93.07 |
| probe all taps + 0.8B logit |      0.3  |                         97.26 |          68.74 |       67.33 |              88.8  |           94.5  |
