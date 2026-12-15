# Leakage check: dense search (Section 6) and SYNERGY+ (Appendix app:synergy)

Training records of the final models: 180,847 rows, 152,383 distinct PMIDs.

## Section 6: dense candidates of the 20 intervention test reviews

- Candidates: 1,000,000 (20 x 50,000), 20,056 inside the Boolean searches.
- Guard holds inside the Boolean searches: 0 of the Boolean-set records and 0 of the candidates inside them are training records.
- Candidates that are training records (all outside the Boolean searches): 50,708 (5.17% of the candidates outside); 33,139 of them with a positive training label; stage 1 Cochrane 49,906, stage 2 CLEF TAR 835.

| Subtask 1 includes | abstract level | content level |
|---|---|---|
| all | 1,315 | 658 |
| includes of the Boolean searches that are training records | 0 | 0 |
| outside the Boolean searches | 378 | 148 |
| of these, training records | 65 | 27 |
| of these, with a positive training label | 51 | 25 |
| outside the Boolean searches and among the candidates | 294 | 111 |
| of these, training records | 56 | 24 |

Per review (abstract level, among the candidates): includes outside the Boolean search / training records: CD006468 27/13, CD007867 14/1, CD009069 16/6, CD010038 12/2, CD010558 29/2, CD010753 4/1, CD011768 24/9, CD012069 75/22.

Training reviews that share the most of these includes with a test review:

| review   | train_review   | stage    |   shared_includes |
|:---------|:---------------|:---------|------------------:|
| CD012069 | CD009885       | cochrane |                22 |
| CD009069 | CD015364       | cochrane |                 6 |
| CD006468 | CD005134       | cochrane |                 4 |
| CD011768 | CD008959       | cochrane |                 4 |
| CD012069 | CD008223       | cochrane |                 4 |
| CD006468 | CD003747       | cochrane |                 3 |
| CD006468 | CD009447       | cochrane |                 2 |
| CD011768 | CD011504       | cochrane |                 2 |
| CD006468 | CD004982       | cochrane |                 1 |
| CD006468 | CD001367       | cochrane |                 1 |
| CD006468 | CD000119       | cochrane |                 1 |
| CD006468 | CD004179       | cochrane |                 1 |

Training labels of the 56 shared includes: {1: 44, 0: 12} (1 = positive in at least one training review); from 38 training reviews.

Table tab:subtask1 on all candidates and without the training records (macro over reviews, %):

| labels   | variant   | system   |   R@100 |   R@1000 |   R@5000 |   MAP |   n |
|:---------|:----------|:---------|--------:|---------:|---------:|------:|----:|
| abs      | all       | 0.8B     |    58.3 |     81   |     90.4 |  42.4 |  20 |
| abs      | all       | 9B       |    62.1 |     84.9 |     91.4 |  50.9 |  20 |
| abs      | all       | MedCPT   |    39   |     66.7 |     84.5 |  17.5 |  20 |
| abs      | clean     | 0.8B     |    59.2 |     82   |     90.8 |  43.4 |  20 |
| abs      | clean     | 9B       |    63   |     85.4 |     91.6 |  51.4 |  20 |
| abs      | clean     | MedCPT   |    40.6 |     68.3 |     85.2 |  18.5 |  20 |
| content  | all       | 0.8B     |    78.1 |     90.8 |     95.7 |  50.6 |  18 |
| content  | all       | 9B       |    85.9 |     93.6 |     96.4 |  64.1 |  18 |
| content  | all       | MedCPT   |    55.2 |     81.2 |     92.4 |  15.9 |  18 |
| content  | clean     | 0.8B     |    78.2 |     91.2 |     95.9 |  51.4 |  18 |
| content  | clean     | 9B       |    86.3 |     94.1 |     96.3 |  64.5 |  18 |
| content  | clean     | MedCPT   |    56.8 |     82.1 |     92.9 |  17.3 |  18 |

PicoJev order minus MedCPT order, abstract level (95% bootstrap CI over reviews, randomization test, Holm over the 16 tests of each variant):

| labels   | variant   | system   | metric   |   n |    diff |   ci_low |   ci_high |      p |   p_holm |
|:---------|:----------|:---------|:---------|----:|--------:|---------:|----------:|-------:|---------:|
| abs      | all       | 0.8B     | R@100    |  20 | 19.2994 |  13.5537 |   24.8139 | 0      |   0.0003 |
| abs      | all       | 0.8B     | R@1000   |  20 | 14.2562 |   9.2217 |   19.4648 | 0      |   0.0003 |
| abs      | all       | 0.8B     | R@5000   |  20 |  5.8362 |   2.6939 |    9.2608 | 0.0022 |   0.0098 |
| abs      | all       | 0.8B     | MAP      |  20 | 24.8737 |  17.3475 |   32.2222 | 0      |   0.0003 |
| abs      | all       | 9B       | R@100    |  20 | 23.1372 |  17.3151 |   29.0722 | 0      |   0.0003 |
| abs      | all       | 9B       | R@1000   |  20 | 18.209  |  13.2423 |   23.3373 | 0      |   0.0003 |
| abs      | all       | 9B       | R@5000   |  20 |  6.8345 |   3.4433 |   10.6159 | 0.0012 |   0.0071 |
| abs      | all       | 9B       | MAP      |  20 | 33.4077 |  26.8175 |   40.0457 | 0      |   0.0002 |
| abs      | clean     | 0.8B     | R@100    |  20 | 18.5729 |  12.501  |   24.4846 | 0      |   0.0003 |
| abs      | clean     | 0.8B     | R@1000   |  20 | 13.7444 |   8.9623 |   18.6015 | 0      |   0.0004 |
| abs      | clean     | 0.8B     | R@5000   |  20 |  5.5673 |   2.544  |    8.8049 | 0.0024 |   0.0098 |
| abs      | clean     | 0.8B     | MAP      |  20 | 24.8999 |  17.4955 |   32.061  | 0      |   0.0003 |
| abs      | clean     | 9B       | R@100    |  20 | 22.4222 |  16.4387 |   28.6429 | 0      |   0.0003 |
| abs      | clean     | 9B       | R@1000   |  20 | 17.108  |  12.3764 |   21.9414 | 0      |   0.0003 |
| abs      | clean     | 9B       | R@5000   |  20 |  6.3449 |   3.1652 |    9.9305 | 0.0012 |   0.0071 |
| abs      | clean     | 9B       | MAP      |  20 | 32.9276 |  26.7432 |   39.1629 | 0      |   0.0002 |

Records selected at the fixed threshold, totals over the 20 reviews (0.8B: mean of 3 seeds). Boolean searches: 41,996 records, 937 abstract-level includes, no training record.

| | 0.8B | 9B |
|---|---|---|
| selected records | 31,847.0 | 22,499.0 |
| abstract-level includes among them | 1,084.3 | 1,091.0 |
| selected records, training records removed | 30,097.0 | 21,334.0 |
| abstract-level includes among them, training records removed | 1,040.7 | 1,048.0 |
| includes outside the Boolean search among the candidates | 294.0 | 294.0 |
| of these selected | 242.3 | 246.0 |
| ... that are positives in training | 44.0 | 44.0 |
| of these selected | 34.3 | 35.0 |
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
| all       | MAP      | PicoJev-0.8B |  -3.4124 | 12/23    | 0.3502 |   0.7004 |
| all       | MAP      | PicoJev-4B   |   9.9546 | 16/23    | 0.0086 |   0.043  |
| all       | MAP      | PicoJev-9B   |  10.5772 | 17/23    | 0.0027 |   0.0164 |
| all       | WSS      | PicoJev-0.8B | -10.0958 | 8/23     | 0.0105 |   0.043  |
| all       | WSS      | PicoJev-4B   |  -1.1955 | 14/23    | 0.7576 |   0.7576 |
| all       | WSS      | PicoJev-9B   |   3.9479 | 15/23    | 0.1381 |   0.4144 |
| clean     | MAP      | PicoJev-0.8B |  -3.2361 | 12/23    | 0.3754 |   0.7508 |
| clean     | MAP      | PicoJev-4B   |  10.5642 | 17/23    | 0.007  |   0.0348 |
| clean     | MAP      | PicoJev-9B   |  11.1583 | 17/23    | 0.0024 |   0.0143 |
| clean     | WSS      | PicoJev-0.8B | -10.0841 | 8/23     | 0.0107 |   0.0428 |
| clean     | WSS      | PicoJev-4B   |  -1.1905 | 14/23    | 0.7586 |   0.7586 |
| clean     | WSS      | PicoJev-9B   |   3.9735 | 15/23    | 0.1355 |   0.4064 |

## Section 6, expert assessment: the 50,000 register candidates and the 50 records for the experts

| model        |   candidates |   cand_trained |   cand_trained_pos |   kept |   kept_trained |   kept_trained_pos |   list |   list_trained |   list_trained_pos |
|:-------------|-------------:|---------------:|-------------------:|-------:|---------------:|-------------------:|-------:|---------------:|-------------------:|
| PicoJev-0.8B |        50000 |           2103 |               1361 |   6383 |            716 |                528 |     30 |              1 |                  1 |
| PicoJev-9B   |        50000 |           2103 |               1361 |   6635 |            730 |                530 |     30 |              2 |                  1 |

Of the 50 records of the two lists together, 2 are training records (1 with a positive training label).

- pmid 19670055: cochrane CD012236 label 1
- pmid 10435771: cochrane CD009582 label 0
