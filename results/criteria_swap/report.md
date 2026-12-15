# Criteria swap, frozen PicoJev models, 17 val reviews

Macro over reviews, % (0.8B: mean of 3 seeds; random order: mean of 200 shuffles):

| level    | system       | variant   |   MAP |   R@10% |   WSS@95% |   TNR@95% |
|:---------|:-------------|:----------|------:|--------:|----------:|----------:|
| abstract | 0.8B         | nocrit    |   9.1 |    13.5 |      23.4 |      29.8 |
| abstract | 0.8B         | own       |  60.2 |    83.2 |      76.6 |      85.3 |
| abstract | 0.8B         | swap      |   5.4 |     2.8 |       6.6 |      12.1 |
| abstract | 4B           | nocrit    |  12.9 |    21.8 |      26   |      32.3 |
| abstract | 4B           | own       |  67   |    85.8 |      81.5 |      90.7 |
| abstract | 4B           | swap      |   6.7 |     5.3 |       8.4 |      14.1 |
| abstract | 9B           | nocrit    |  11.1 |    23.1 |      35.6 |      42.1 |
| abstract | 9B           | own       |  69.2 |    88.2 |      83.4 |      92.7 |
| abstract | 9B           | swap      |   4.8 |     3.1 |       6.1 |      11.5 |
| abstract | random order | own       |   6.4 |    10.4 |       7.6 |      13   |
| final    | 0.8B         | nocrit    |   6.8 |    15.3 |      29   |      35.1 |
| final    | 0.8B         | own       |  56   |    91.2 |      84   |      91.6 |
| final    | 0.8B         | swap      |   3.1 |     2.2 |       9.6 |      15.1 |
| final    | 4B           | nocrit    |  13.1 |    24.8 |      28.7 |      34.7 |
| final    | 4B           | own       |  68.8 |    96.7 |      88   |      95.8 |
| final    | 4B           | swap      |   4.3 |     3.6 |      11.1 |      16.7 |
| final    | 9B           | nocrit    |   7.4 |    24.6 |      38.7 |      44.7 |
| final    | 9B           | own       |  68.2 |    96.4 |      88.3 |      96.2 |
| final    | 9B           | swap      |   3.1 |     3   |       8.8 |      14.2 |
| final    | random order | own       |   4.6 |    10.4 |      10.9 |      16.2 |

Changed criteria minus own criteria, per review (95% bootstrap CI, two-sided randomization test, Holm over the 12 tests of a label level):

| level    | system   | variant   | metric   |   n |   diff |   ci_low |   ci_high |   worse |      p |   p_holm |
|:---------|:---------|:----------|:---------|----:|-------:|---------:|----------:|--------:|-------:|---------:|
| abstract | 0.8B     | swap      | MAP      |  17 |  -54.8 |    -64.6 |     -44   |      17 | 0      |   0.0004 |
| abstract | 0.8B     | swap      | WSS@95%  |  17 |  -70   |    -78.6 |     -59.7 |      17 | 0      |   0.0004 |
| abstract | 0.8B     | nocrit    | MAP      |  17 |  -51.1 |    -60   |     -41.5 |      17 | 0      |   0.0004 |
| abstract | 0.8B     | nocrit    | WSS@95%  |  17 |  -53.3 |    -62   |     -44.5 |      17 | 0      |   0.0004 |
| abstract | 4B       | swap      | MAP      |  17 |  -60.2 |    -68.3 |     -51.1 |      17 | 0      |   0.0004 |
| abstract | 4B       | swap      | WSS@95%  |  17 |  -73.1 |    -82.7 |     -61.3 |      17 | 0      |   0.0004 |
| abstract | 4B       | nocrit    | MAP      |  17 |  -54.1 |    -63.2 |     -43.9 |      16 | 0.0001 |   0.0004 |
| abstract | 4B       | nocrit    | WSS@95%  |  17 |  -55.5 |    -64.7 |     -46.6 |      17 | 0      |   0.0004 |
| abstract | 9B       | swap      | MAP      |  17 |  -64.3 |    -71.8 |     -56.1 |      17 | 0      |   0.0004 |
| abstract | 9B       | swap      | WSS@95%  |  17 |  -77.2 |    -84.9 |     -66.8 |      17 | 0      |   0.0004 |
| abstract | 9B       | nocrit    | MAP      |  17 |  -58.1 |    -65   |     -50.9 |      17 | 0      |   0.0004 |
| abstract | 9B       | nocrit    | WSS@95%  |  17 |  -47.8 |    -58.1 |     -37.9 |      17 | 0      |   0.0004 |
| final    | 0.8B     | swap      | MAP      |  16 |  -52.9 |    -64.6 |     -40.4 |      16 | 0      |   0.0004 |
| final    | 0.8B     | swap      | WSS@95%  |  16 |  -74.4 |    -82.2 |     -65.3 |      16 | 0      |   0.0004 |
| final    | 0.8B     | nocrit    | MAP      |  16 |  -49.2 |    -61   |     -36.7 |      16 | 0      |   0.0004 |
| final    | 0.8B     | nocrit    | WSS@95%  |  16 |  -55   |    -65.8 |     -43.8 |      16 | 0      |   0.0004 |
| final    | 4B       | swap      | MAP      |  16 |  -64.5 |    -73.6 |     -55.1 |      16 | 0      |   0.0004 |
| final    | 4B       | swap      | WSS@95%  |  16 |  -76.8 |    -86.7 |     -64.5 |      16 | 0      |   0.0004 |
| final    | 4B       | nocrit    | MAP      |  16 |  -55.7 |    -69   |     -38   |      15 | 0.0002 |   0.0004 |
| final    | 4B       | nocrit    | WSS@95%  |  16 |  -59.2 |    -69.8 |     -47.5 |      15 | 0.0001 |   0.0004 |
| final    | 9B       | swap      | MAP      |  16 |  -65.1 |    -74.7 |     -55.5 |      16 | 0      |   0.0004 |
| final    | 9B       | swap      | WSS@95%  |  16 |  -79.5 |    -88.4 |     -67.8 |      16 | 0      |   0.0004 |
| final    | 9B       | nocrit    | MAP      |  16 |  -60.8 |    -70.8 |     -51.3 |      16 | 0      |   0.0004 |
| final    | 9B       | nocrit    | WSS@95%  |  16 |  -49.6 |    -61   |     -37.6 |      16 | 0      |   0.0004 |

Scores (records pooled; Spearman with the own-criteria scores within a review, mean and range over reviews):

| model   | variant   |   mean_p |   share_above_05 |   mean_p_includes |   spearman_with_own |   spearman_min |   spearman_max |
|:--------|:----------|---------:|-----------------:|------------------:|--------------------:|---------------:|---------------:|
| 0.8B s1 | own       |    0.189 |           18.037 |             0.845 |               1     |          1     |          1     |
| 0.8B s1 | swap      |    0.002 |            0.036 |             0.001 |              -0.062 |         -0.588 |          0.561 |
| 0.8B s1 | nocrit    |    0.174 |            6.279 |             0.241 |               0.178 |         -0.22  |          0.595 |
| 0.8B s2 | own       |    0.176 |           16.067 |             0.816 |               1     |          1     |          1     |
| 0.8B s2 | swap      |    0.003 |            0.025 |             0.002 |              -0.034 |         -0.562 |          0.64  |
| 0.8B s2 | nocrit    |    0.097 |            0.825 |             0.151 |               0.183 |         -0.176 |          0.512 |
| 0.8B s3 | own       |    0.177 |           15.881 |             0.835 |               1     |          1     |          1     |
| 0.8B s3 | swap      |    0.002 |            0.054 |             0.001 |               0.002 |         -0.506 |          0.639 |
| 0.8B s3 | nocrit    |    0.1   |            0.621 |             0.164 |               0.188 |         -0.269 |          0.516 |
| 4B      | own       |    0.157 |           14.126 |             0.872 |               1     |          1     |          1     |
| 4B      | swap      |    0.001 |            0.018 |             0.001 |              -0.042 |         -0.472 |          0.37  |
| 4B      | nocrit    |    0.534 |           58.4   |             0.66  |               0.168 |         -0.155 |          0.566 |
| 9B      | own       |    0.123 |           10.682 |             0.864 |               1     |          1     |          1     |
| 9B      | swap      |    0.001 |            0.004 |             0.001 |               0.003 |         -0.399 |          0.529 |
| 9B      | nocrit    |    0.317 |           12.763 |             0.459 |               0.133 |         -0.521 |          0.533 |

