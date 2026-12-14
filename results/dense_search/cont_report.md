# Search without a Boolean query, continued-adapter models, 20 test reviews, K = 50,000

Macro over reviews (0.8B: per seed, then mean of 3 seeds). CLEF qrels, unjudged = not relevant. Thresholds: val rule (macro: val reviews keep 95% of their abstract-level includes on average; dense: unretrieved = missed).

Thresholds: 0.8B dense 0.2375, 0.2119, 0.2495, Boolean 0.2713, 0.2280, 0.2578; 9B dense 0.1963, Boolean 0.2225

| | 0.8B Boolean | 0.8B dense | 9B Boolean | 9B dense |
|---|---|---|---|---|
| Sensitivity abs | 93.1 | 92.8 | 93.8 | 93.2 |
| Sensitivity content | 97.2 | 97.2 | 98.7 | 98.6 |
| Records read | 327 | 1,592 | 259 | 1,125 |
| Read, in Boolean set / other | 327 / -- | 309 / 1,284 | 259 / -- | 257 / 868 |
| Includes retrieved abs / content | | 98.3 / 99.9 | | 98.3 / 99.9 |

## 0.8B

- dense - Boolean sensitivity abs per review (seed mean): better 3, worse 4, equal 13; mean -0.2 (range -3.4 to +1.5)
- Reads for 95% abs, median over 18 reviews: dense 945 (judged only 157), Boolean 158
- Records read with the Boolean search also read with the dense search (pooled): 91.3%
- Cochrane-listed unjudged records read: 247 of 294 (92 of 106 included-study reports); share of the unjudged records read: 1.0%

## 9B

- dense - Boolean sensitivity abs per review (seed mean): better 2, worse 4, equal 14; mean -0.6 (range -6.7 to +2.6)
- Reads for 95% abs, median over 18 reviews: dense 424 (judged only 116), Boolean 119
- Records read with the Boolean search also read with the dense search (pooled): 94.8%
- Cochrane-listed unjudged records read: 253 of 294 (96 of 106 included-study reports); share of the unjudged records read: 1.5%

9B fewer dense reads for 95% than the 0.8B (seed mean) on 10 of 18 reviews

## Venn regions (totals over the 20 reviews; 0.8B mean over seeds)

| region              |   records |   includes |   listed |   listed_included |   s1_abs |   s1_content |
|:--------------------|----------:|-----------:|---------:|------------------:|---------:|-------------:|
| B only              |     21940 |         18 |        0 |                 0 |       18 |            4 |
| B&D, no model       |     13014 |         38 |        0 |                 0 |       38 |           11 |
| B&D, 0.8B only      |      1904 |         36 |        0 |                 0 |       36 |            2 |
| B&D, 9B only        |       869 |         39 |        0 |                 0 |       39 |           23 |
| B&D, 0.8B and 9B    |      4269 |        806 |        0 |                 0 |      806 |          470 |
| D only, no model    |    946883 |          0 |       32 |                 9 |       36 |           10 |
| D only, 0.8B only   |     15700 |          0 |        9 |                 1 |       12 |            1 |
| D only, 9B only     |      7387 |          0 |       15 |                 4 |       16 |            5 |
| D only, 0.8B and 9B |      9974 |          0 |      238 |                92 |      230 |           95 |

Totals: B 41,996 (937 incl.), D 1,000,000, read behind the 9B 22,499, behind the 0.8B 31,847; listed 294
Subtask 1 includes (20 reviews): abs 1,315, in B 937, in D 1,213, in D - B 294, in neither 84; content in D - B 111, in neither 37
9B speed: 34.0 rec/s per GPU over 1,000,000 records
