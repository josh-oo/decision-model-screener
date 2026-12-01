# Search without a Boolean query, continued-adapter models, 20 test reviews, K = 50,000

Macro over reviews (0.8B: per seed, then mean of 3 seeds). CLEF qrels, unjudged = not relevant. Thresholds: val rule (95% of pooled val abstract-level includes; dense: unretrieved = missed).

Thresholds: 0.8B dense 0.3152, 0.2525, 0.2832, Boolean 0.3289, 0.2731, 0.3114; 9B dense 0.2506, Boolean 0.3075

| | 0.8B Boolean | 0.8B dense | 9B Boolean | 9B dense |
|---|---|---|---|---|
| Sensitivity abs | 92.0 | 91.6 | 91.0 | 92.0 |
| Sensitivity content | 96.8 | 97.0 | 98.5 | 98.6 |
| Records read | 300 | 1,313 | 220 | 919 |
| Read, in Boolean set / other | 300 / -- | 285 / 1,029 | 220 / -- | 232 / 686 |
| Includes retrieved abs / content | | 98.3 / 99.9 | | 98.3 / 99.9 |

## 0.8B

- dense - Boolean sensitivity abs per review (seed mean): better 4, worse 3, equal 13; mean -0.4 (range -6.7 to +1.3)
- Reads for 95% abs, median over 18 reviews: dense 945 (judged only 157), Boolean 158
- Records read with the Boolean search also read with the dense search (pooled): 91.7%
- Cochrane-listed unjudged records read: 240 of 294 (91 of 106 included-study reports); share of the unjudged records read: 1.2%

## 9B

- dense - Boolean sensitivity abs per review (seed mean): better 5, worse 2, equal 13; mean +1.0 (range -4.3 to +13.3)
- Reads for 95% abs, median over 18 reviews: dense 424 (judged only 116), Boolean 119
- Records read with the Boolean search also read with the dense search (pooled): 95.5%
- Cochrane-listed unjudged records read: 246 of 294 (95 of 106 included-study reports); share of the unjudged records read: 1.8%

9B fewer dense reads for 95% than the 0.8B (seed mean) on 10 of 18 reviews

## Venn regions (totals over the 20 reviews; 0.8B mean over seeds)

| region              |   records |   includes |   listed |   listed_included |
|:--------------------|----------:|-----------:|---------:|------------------:|
| B only              |     21940 |         18 |        0 |                 0 |
| B&D, no model       |     13530 |         43 |        0 |                 0 |
| B&D, 0.8B only      |      1882 |         51 |        0 |                 0 |
| B&D, 9B only        |       832 |         51 |        0 |                 0 |
| B&D, 0.8B and 9B    |      3812 |        774 |        0 |                 0 |
| D only, no model    |    953326 |          0 |       35 |                10 |
| D only, 0.8B only   |     12891 |          0 |       13 |                 1 |
| D only, 9B only     |      6046 |          0 |       19 |                 5 |
| D only, 0.8B and 9B |      7681 |          0 |      227 |                90 |

Totals: B 41,996 (937 incl.), D 1,000,000, read behind the 9B 18,371, behind the 0.8B 26,265; listed 294
9B speed: 34.0 rec/s per GPU over 1,000,000 records
