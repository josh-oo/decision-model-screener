# scells2017collection

Source: Scells et al., SIGIR 2017 (DOI 10.1145/3077136.3080707), author accepted version from Strathprints (https://strathprints.strath.ac.uk/62696/), full text: abstract, Sections 1, 3.2, 3.3. Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "\citet{scells2017collection} derive 94 topics from Cochrane reviews over about 26 million MEDLINE records, and \citet{wang2022seed} add the seed studies used to build the queries."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- related_work.tex: "We follow \citet{scells2017collection} in taking labels from the inclusion lists of Cochrane reviews, but use them as training data (3,436 reviews) rather than as an evaluation set, and evaluate on CLEF TAR 2019, which has abstract-level labels for intervention reviews and published results of recent LLM systems."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "\citet{scells2017collection} derive 94 topics from Cochrane reviews over about 26 million MEDLINE records, and \citet{wang2022seed} release a 40-topic collection that includes the seed studies used to build each query."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- related_work.tex: "We follow \citet{scells2017collection} in taking labels from the inclusion lists of Cochrane reviews, but use them as training data (4,980 reviews) rather than as an evaluation set"
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- related_work.tex: "Collections with more reviews take their labels from the reference lists of Cochrane reviews: \citet{scells2017collection} derive 94 topics this way, and \citet{chan2025comprehensive} more than 8,600 reviews."


## Excerpts (verbatim)

Abstract:

> This paper introduces a test collection for evaluating the effectiveness of different methods used to retrieve research studies for inclusion in systematic reviews.

> Our test collection consists of approximately 26 million research studies extracted from the freely available MEDLINE database, 94 review (query) topics extracted from Cochrane systematic reviews, and corresponding relevance assessments.

Section 3.2, Query Topics:

> We randomly selected a set of 93 systematic reviews published in the Cochrane initiative4 between January 2014 and January 2016. We then manually examined the search strategies of each systematic review and extracted the search strategy that the authors devised for searching MEDLINE.

(The "4" after "Cochrane initiative" is a footnote marker. 93 reviews give 94 topics in the abstract.)

Section 3.3, Relevance Assessments (labels from the reviews' reference lists):

> Relevance assessments were extracted from the systematic reviews themselves. Each systematic review contained a listing of the studies included and excluded as references.
