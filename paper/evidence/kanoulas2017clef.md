# kanoulas2017clef

Source: Kanoulas, Li, Azzopardi, Spijker, CLEF 2017 TAR overview, CEUR-WS Vol-1866 invited_paper_12 (PDF, https://ceur-ws.org/Vol-1866/invited_paper_12.pdf): abstract, Section 2 (Benchmark Collection). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "The CLEF eHealth TAR tasks provide reviews with the records of their Boolean searches and labels at two levels, the abstract screening decision and final inclusion~\citep{kanoulas2017clef,kanoulas2018clef,kanoulas2019clef}; the 2019 edition adds intervention, prognosis and qualitative reviews to diagnostic test accuracy reviews."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- related_work.tex: "The CLEF eHealth TAR tasks provide them, together with final inclusion, for the records of each review's Boolean search~\citep{kanoulas2017clef,kanoulas2018clef,kanoulas2019clef}; the 2019 edition offers 92 development and 31 test reviews, all from Cochrane, and adds intervention, prognosis and qualitative reviews to diagnostic test accuracy reviews."

## Excerpts (verbatim)

Abstract (p. 1):

> The CLEF 2017 e-Health Lab Task 2 focuses on the efficient and effective ranking of studies during the abstract and title screening phase of conducting Diagnostic Test Accuracy systematic reviews. We constructed a benchmark collection of fifty such reviews and the corresponding relevant and irrelevant articles found by the original Boolean query.

Section 2, Benchmark Collection (topics):

> For both sets, one topic file and two files of relevance judgments at abstract and document level respectively are constructed (qrel’s).

> For this task, we only considered the Boolean query constructed for the MEDLINE database, using the Wolters Kluwer Ovid interface. Then we submitted the constructed Boolean query to the OVID system5 and collected all the returned PubMed document identification numbers (PMID’s) which satisfied the date range constraint.

(The "5" after "OVID system" is a footnote marker.)

Section 2, Benchmark Collection (qrels):

> For the construction of the qrel files, we considered the reference section of the 50 systematic reviews. The references are split into three categories: Included, Exclude, and Additional. Included are the studies that are relevant to the systematic review. Excluded are the studies that in the abstract and title screening stage were considered relevant, but at the article screening phase were considered irrelevant to the study and hence excluded from it. Additional are additional references that do not impact the outcome of the study, and hence irrelevant to it. The included references were the relevant studies at the document-level qrels, while both the included and excluded references were considered relevant at the abstract-level qrels.

> Studies that were returned by the Boolean query but were not relevant based on the above process, were considered irrelevant. Those are studies that were excluded at the abstract and title screening phase.
