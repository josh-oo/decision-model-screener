# kanoulas2018clef

Source: Kanoulas, Li, Azzopardi, Spijker, CLEF 2018 TAR overview, CEUR-WS Vol-2125 invited_paper_6 (PDF, https://ceur-ws.org/Vol-2125/invited_paper_6.pdf): abstract, Sections 2.2, 3.2, 3.3. Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "The CLEF eHealth TAR tasks provide reviews with the records of their Boolean searches and labels at two levels, the abstract screening decision and final inclusion~\citep{kanoulas2017clef,kanoulas2018clef,kanoulas2019clef}; the 2019 edition adds intervention, prognosis and qualitative reviews to diagnostic test accuracy reviews."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- method.tex: "CLEF TAR provides them for its benchmark reviews: we train on the 36 training topics of CLEF TAR 2018 Task~2~\citep{kanoulas2018clef} that have a criteria section on their Cochrane page."
  - OBSOLETE 2026-11-26: method.tex now cites kanoulas2019clef for the training data (the 2019 development set).
  - Note (not a verdict): the source gives 42 development (training) topics, all DTA and taken from the 2017 lab; "36 ... that have a criteria section on their Cochrane page" is our own filter and is not in the source.
- related_work.tex: "The CLEF eHealth TAR tasks provide them, together with final inclusion, for the records of each review's Boolean search~\citep{kanoulas2017clef,kanoulas2018clef,kanoulas2019clef}; the 2019 edition offers 92 development and 31 test reviews, all from Cochrane, and adds intervention, prognosis and qualitative reviews to diagnostic test accuracy reviews."

## Excerpts (verbatim)

Abstract (p. 1):

> The task had a focus on Diagnostic Test Accuracy (DTA) reviews, and consisted of two subtasks: 1) given a number of relevance criteria as described in a systematic review protocol, search a large medical database of article abstracts (PubMed) to find the studies to be included in the review, and 2) given the article abstracts retrieved by a carefully designed Boolean Query, prioritize them to reduce the effort required by experts to screen the abstracts for inclusion in the review.

Section 2.2, Subtask 2: Title and Abstract Screening (input data):

> 1. topic ID
> 2. the title of the review written by Cochrane experts;
> 3. the Boolean query manually constructed by Cochrane experts;
> 4. the set of PubMed Document Identifiers (PMID’s) returned by running the query in MEDLINE.

Section 3.2, Topics (training/development topics):

> Participants were provided with two sets of topics: (a) a development set, and (b) a test set. The development set consisted of 42 topics out of the 50 topics provided in the 2017 version of the lab.5 The 50 topics released in 2017 were re-examined by our Cochrane information specialist, and co-author of this paper, Rene Spijker, and 8 of them were found not reliable for training or testing purposes, and hence removed from the development set.

Footnote 5:

> For subtask 1, two topics, CD011548 and CD011984, were not provided to participants, resulting in 40 training topics.

Section 3.3, Relevance Labels:

> Excluded are the studies that in the abstract and title screening stage were considered relevant, but at the article screening phase were considered irrelevant to the study and hence excluded from it.

> The union of Included and Excluded references are the studies that were screened at a Title and Abstract level and were considered for further examination at a full content level. These constituted the relevant documents at the abstract level, while the Included references constituted the relevant documents at the full content level.

> Studies that were returned by the Boolean query but were not relevant based on the above process, were considered irrelevant. Those are studies that were excluded at the abstract and title screening phase.
