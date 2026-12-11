# Error analysis, 31 test reviews (frozen models, cached scores)

Abstract-level includes: 1682 (882 also content-level).

Missed by the 9B (below its val-fitted threshold 0.2225): 120 (17 content-level); below threshold for all three sizes: 46 (9 content-level).
Of the 9B misses, Jev also below 0.5: 119; without abstract: 13 (all includes without abstract: 69).

False positives in the top 1% of all three sizes: 222.

## Misses per review (9B)

| review_id   |   missed |   content |   includes |
|:------------|---------:|----------:|-----------:|
| CD012069    |       38 |         7 |        320 |
| CD012551    |       15 |         0 |         68 |
| CD009069    |       14 |         0 |         78 |
| CD006468    |       11 |         0 |         52 |
| CD012661    |       11 |         2 |        192 |
| CD011977    |        7 |         7 |         49 |
| CD011686    |        7 |         0 |         64 |
| CD012233    |        5 |         0 |         43 |
| CD011787    |        3 |         0 |        111 |
| CD010558    |        2 |         0 |         37 |
| CD011571    |        1 |         0 |         15 |
| CD008874    |        1 |         0 |        118 |
| CD009642    |        1 |         1 |         62 |
| CD007867    |        1 |         0 |         17 |
| CD010753    |        1 |         0 |         29 |
| CD012164    |        1 |         0 |          7 |
| CD012669    |        1 |         0 |         71 |

## Cochrane reference list of each record (by PMID; CLEF-era versions, CD011686 and CD012768 left out)

|                           |   all includes (abs) |   9B misses |   9B misses, content |   top-1% false pos |
|:--------------------------|---------------------:|------------:|---------------------:|-------------------:|
| (not listed)              |                  914 |          67 |                   10 |                167 |
| additionalReferences      |                    2 |           1 |                    0 |                 24 |
| awaitingAssessmentStudies |                    0 |           0 |                    0 |                  9 |
| excluded                  |                  443 |          45 |                    0 |                  2 |
| included                  |                  323 |           7 |                    7 |                 17 |
| ongoingStudies            |                    0 |           0 |                    0 |                  3 |
