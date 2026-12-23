# Leakage check: dense search (Section 6) and SYNERGY+ (Appendix app:synergy)

Training records of the final models: 180,847 rows, 152,383 distinct PMIDs.

## Section 6: dense candidates of the 20 intervention test reviews

- Candidates: 1,000,000 (20 x 50,000), 19,308 inside the Boolean searches.
- Guard holds inside the Boolean searches: 0 of the Boolean-set records and 0 of the candidates inside them are training records.
- Candidates that are training records (all outside the Boolean searches): 15,101 (1.54% of the candidates outside); 8,641 of them with a positive training label; stage 1 Cochrane 14,660, stage 2 CLEF TAR 443.

| Subtask 1 includes | abstract level | content level |
|---|---|---|
| all | 1,315 | 658 |
| includes of the Boolean searches that are training records | 0 | 0 |
| outside the Boolean searches | 378 | 148 |
| of these, training records | 65 | 27 |
| of these, with a positive training label | 51 | 25 |
| outside the Boolean searches and among the candidates | 296 | 112 |
| of these, training records | 56 | 26 |

Per review (abstract level, among the candidates): includes outside the Boolean search / training records: CD006468 22/11, CD007867 14/1, CD009069 16/6, CD010038 11/1, CD010558 30/2, CD010753 4/1, CD011768 24/10, CD012069 79/24.

Training reviews that share the most of these includes with a test review:

| review   | train_review   | stage    |   shared_includes |
|:---------|:---------------|:---------|------------------:|
| CD012069 | CD009885       | cochrane |                24 |
| CD009069 | CD015364       | cochrane |                 6 |
| CD012069 | CD008223       | cochrane |                 5 |
| CD011768 | CD008959       | cochrane |                 4 |
| CD006468 | CD005134       | cochrane |                 3 |
| CD011768 | CD011504       | cochrane |                 2 |
| CD006468 | CD005258       | cochrane |                 2 |
| CD006468 | CD003747       | cochrane |                 2 |
| CD006468 | CD003295       | cochrane |                 1 |
| CD006468 | CD001367       | cochrane |                 1 |
| CD006468 | CD000119       | cochrane |                 1 |
| CD006468 | CD004982       | cochrane |                 1 |

Training labels of the 56 shared includes: {1: 44, 0: 12} (1 = positive in at least one training review); from 36 training reviews.

Table tab:subtask1 on all candidates and without the training records (macro over reviews, %):

| labels   | variant   | system   |   R@100 |   R@1000 |   R@5000 |   MAP |   n |
|:---------|:----------|:---------|--------:|---------:|---------:|------:|----:|
| abs      | all       | 0.8B     |    59   |     80.7 |     89.4 |  43.1 |  20 |
| abs      | all       | 9B       |    62.4 |     84.9 |     91.3 |  51.7 |  20 |
| abs      | all       | MedCPT   |    27.1 |     56.8 |     76.1 |   9.4 |  20 |
| abs      | clean     | 0.8B     |    59.7 |     81.4 |     89.6 |  44   |  20 |
| abs      | clean     | 9B       |    63.1 |     85.1 |     91.2 |  52.1 |  20 |
| abs      | clean     | MedCPT   |    27.7 |     57.3 |     76.9 |   9.6 |  20 |
| content  | all       | 0.8B     |    77.8 |     89.9 |     94.9 |  51.3 |  18 |
| content  | all       | 9B       |    85.5 |     93.2 |     95.8 |  64   |  18 |
| content  | all       | MedCPT   |    33.7 |     73.9 |     89.8 |   7.3 |  18 |
| content  | clean     | 0.8B     |    78   |     90.1 |     95   |  51.9 |  18 |
| content  | clean     | 9B       |    85.7 |     93.4 |     95.8 |  64.4 |  18 |
| content  | clean     | MedCPT   |    34.2 |     74.3 |     89.8 |   7.5 |  18 |

PicoJev order minus MedCPT order, abstract level (95% bootstrap CI over reviews, randomization test, Holm over the 16 tests of each variant):

| labels   | variant   | system   | metric   |   n |    diff |   ci_low |   ci_high |   p |   p_holm |
|:---------|:----------|:---------|:---------|----:|--------:|---------:|----------:|----:|---------:|
| abs      | all       | 0.8B     | R@100    |  20 | 31.9286 |  23.6472 |   40.5036 |   0 |   0.0001 |
| abs      | all       | 0.8B     | R@1000   |  20 | 23.9033 |  15.5204 |   33.1584 |   0 |   0.0002 |
| abs      | all       | 0.8B     | R@5000   |  20 | 13.2404 |   8.3591 |   18.5331 |   0 |   0.0002 |
| abs      | all       | 0.8B     | MAP      |  20 | 33.6935 |  26.9755 |   40.6805 |   0 |   0      |
| abs      | all       | 9B       | R@100    |  20 | 35.3234 |  25.2286 |   44.9532 |   0 |   0.0002 |
| abs      | all       | 9B       | R@1000   |  20 | 28.0634 |  18.9913 |   37.4814 |   0 |   0.0002 |
| abs      | all       | 9B       | R@5000   |  20 | 15.1633 |   9.6935 |   20.8709 |   0 |   0.0002 |
| abs      | all       | 9B       | MAP      |  20 | 42.2582 |  35.6032 |   48.9891 |   0 |   0      |
| abs      | clean     | 0.8B     | R@100    |  20 | 32.0087 |  23.7123 |   40.5375 |   0 |   0.0001 |
| abs      | clean     | 0.8B     | R@1000   |  20 | 24.1135 |  15.6941 |   33.3444 |   0 |   0.0002 |
| abs      | clean     | 0.8B     | R@5000   |  20 | 12.6735 |   7.9614 |   17.8275 |   0 |   0.0002 |
| abs      | clean     | 0.8B     | MAP      |  20 | 34.4574 |  27.5562 |   41.6313 |   0 |   0      |
| abs      | clean     | 9B       | R@100    |  20 | 35.3275 |  25.163  |   45.1268 |   0 |   0.0002 |
| abs      | clean     | 9B       | R@1000   |  20 | 27.7891 |  18.7766 |   37.3072 |   0 |   0.0002 |
| abs      | clean     | 9B       | R@5000   |  20 | 14.3339 |   8.9582 |   19.9591 |   0 |   0.0002 |
| abs      | clean     | 9B       | MAP      |  20 | 42.5058 |  35.8705 |   49.1952 |   0 |   0      |

Records selected at the fixed threshold, totals over the 20 reviews (0.8B: mean of 3 seeds). Boolean searches: 41,996 records, 937 abstract-level includes, no training record.

| | 0.8B | 9B |
|---|---|---|
| selected records | 39,261.7 | 25,130.0 |
| abstract-level includes among them | 1,073.3 | 1,084.0 |
| selected records, training records removed | 38,079.3 | 24,243.0 |
| abstract-level includes among them, training records removed | 1,030.7 | 1,039.0 |
| includes outside the Boolean search among the candidates | 296.0 | 296.0 |
| of these selected | 235.0 | 247.0 |
| ... that are positives in training | 44.0 | 44.0 |
| of these selected | 33.3 | 37.0 |
| ... that are only negatives in training | 12.0 | 12.0 |
| of these selected | 9.3 | 8.0 |

## Appendix app:synergy: 23 SYNERGY+ test reviews, the records of the ASReview runs

- Records: 33,001, content-level includes 597.
- Training records of the final models (PMID or normalized title): 215 (0.65%), 115 with a positive training label, 4 are includes of their SYNERGY+ review; in 14 reviews, most in Walker_2018 (78).
- Full test split (FINDINGS 57): 751 of 115,054 records.

Table tab:synergy on all records and without the training records (mean over the 23 reviews; ASReview: per review the median over 10 runs, with the two start records first):

| system                 |   MAP all |   MAP clean |   WSS all |   WSS clean |
|:-----------------------|----------:|------------:|----------:|------------:|
| OneJev-0.8B            |      11.7 |        11.2 |      33.6 |        33.7 |
| PicoJev-0.8B           |      37.3 |        37.2 |      64.3 |        64.5 |
| OneJev-4B              |      39   |        39.1 |      63.4 |        63.6 |
| PicoJev-4B             |      50.7 |        51   |      73.2 |        73.4 |
| OneJev-9B              |      42.5 |        43.1 |      69.2 |        69.5 |
| PicoJev-9B             |      51.3 |        51.6 |      78.4 |        78.5 |
| ASReview TF-IDF        |      36.1 |        35.8 |      65.2 |        65.4 |
| ASReview mxbai         |      39.1 |        38.9 |      72.1 |        72.2 |
| ASReview e5            |      35.6 |        35.3 |      65.3 |        65.5 |
| ASReview best of three |      40.7 |        40.5 |      74.4 |        74.5 |

PicoJev minus ASReview best of three (randomization test, Holm over the 6 tests of each variant):

| variant   | metric   | system       |     diff | better   |      p |   p_holm |
|:----------|:---------|:-------------|---------:|:---------|-------:|---------:|
| all       | MAP      | PicoJev-0.8B |  -3.4124 | 12/23    | 0.3511 |   0.7021 |
| all       | MAP      | PicoJev-4B   |   9.9546 | 16/23    | 0.0089 |   0.0447 |
| all       | MAP      | PicoJev-9B   |  10.5772 | 17/23    | 0.003  |   0.0177 |
| all       | WSS      | PicoJev-0.8B | -10.0958 | 8/23     | 0.0108 |   0.0447 |
| all       | WSS      | PicoJev-4B   |  -1.1955 | 14/23    | 0.7597 |   0.7597 |
| all       | WSS      | PicoJev-9B   |   3.9479 | 15/23    | 0.1404 |   0.4211 |
| clean     | MAP      | PicoJev-0.8B |  -3.2361 | 12/23    | 0.3766 |   0.7533 |
| clean     | MAP      | PicoJev-4B   |  10.5642 | 17/23    | 0.0076 |   0.0378 |
| clean     | MAP      | PicoJev-9B   |  11.1583 | 17/23    | 0.0026 |   0.0157 |
| clean     | WSS      | PicoJev-0.8B | -10.0841 | 8/23     | 0.0111 |   0.0442 |
| clean     | WSS      | PicoJev-4B   |  -1.1905 | 14/23    | 0.7607 |   0.7607 |
| clean     | WSS      | PicoJev-9B   |   3.9735 | 15/23    | 0.1379 |   0.4138 |

## Section 6, expert assessment: the 50,000 register candidates and the 50 records for the experts

| model        |   candidates |   cand_trained |   cand_trained_pos |   kept |   kept_trained |   kept_trained_pos |   list |   list_trained |   list_trained_pos |
|:-------------|-------------:|---------------:|-------------------:|-------:|---------------:|-------------------:|-------:|---------------:|-------------------:|
| PicoJev-0.8B |        50000 |           2103 |               1361 |   6383 |            716 |                528 |     30 |              1 |                  1 |
| PicoJev-9B   |        50000 |           2103 |               1361 |   6635 |            730 |                530 |     30 |              2 |                  1 |

Of the 50 records of the two lists together, 2 are training records (1 with a positive training label).

- pmid 19670055: cochrane CD012236 label 1
- pmid 10435771: cochrane CD009582 label 0
