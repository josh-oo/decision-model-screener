# cormack2014evaluation

Source: Cormack and Grossman, SIGIR 2014, pp. 153-162, authors' copy PDF (plg2.cs.uwaterloo.ca/~gvcormac/calstudy/study/sigir2014-cormackgrossman.pdf, as archived by the Wayback Machine on 2015-03-18; the original URL now returns 404): abstract, Sections 2-5, Tables 1, 5, 6. Domain: electronic discovery (legal), not systematic reviews. Retrieved 2026-11-25.

## Supports (our text)

- (planned) evaluation-landscape table in the paper
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning~\citep{cormack2014evaluation,vandeschoot2021asreview} and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
  - RESOLVED 2026-11-25 by rewording (was VERDICT: PARTLY: the paper evaluates active learning (CAL) for technology-assisted review in legal electronic discovery (TREC 2009 Legal Track and legal matters), not for screening in systematic reviews.)
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning, first evaluated for legal e-discovery~\citep{cormack2014evaluation} and then for systematic reviews~\citep{vandeschoot2021asreview}, and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.


## Excerpts (verbatim)

Title:

> Evaluation of Machine-Learning Protocols for Technology-Assisted Review in Electronic Discovery

Abstract (p. 153):

> Using a novel evaluation toolkit that simulates a human reviewer in the loop, we compare the effectiveness of three machine-learning protocols for technology-assisted review as used in document review for discovery in legal proceedings. Our comparison addresses a central question in the deployment of technology-assisted review: Should training documents be selected at random, or should they be selected using one or more non-random methods, such as keyword search or active learning?

Abstract (p. 153):

> The results show that entirely non-random training methods, in which the initial training documents are selected using a simple keyword search, and subsequent training documents are selected by active learning, require substantially and significantly less human review effort (P<0.01) to achieve any given level of recall, than passive learning, in which the machine-learning algorithm plays no role in the selection of training documents.

## Evaluation datasets and metrics (verbatim)

Abstract (p. 153):

> On eight review tasks – four derived from the TREC 2009 Legal Track and four derived from actual legal matters – recall was measured as a function of human review effort.

Section 3, Simulating Review (p. 154):

> Four review tasks, denoted Matters 201, 202, 203, and 207, were derived from Topics 201, 202, 203, and 207 of the TREC 2009 Legal Track Interactive Task – the same Topics that were used to evaluate Cormack and Mojdeh’s CAL efforts at TREC [7, 12]. Four other review tasks, denoted Matters A, B, C, and D, were derived from actual reviews conducted in the course of legal proceedings. Statistics for the collections are provided in Table 1, and the requests for production are shown in Table 2.

Table 1 (caption and header, p. 155):

> Matter Collection Size # Rel. Docs. Prevalence (%)
> Table 1: Collection statistics.

Section 3 (labels; p. 155):

> In contrast to the training standard, the gold standard represents ground truth. For the TREC-derived tasks, the gold standard consists of a stratified random sample, assessed by TREC using a two-stage adjudication process [12]. For the legal-matter-derived tasks, the gold standard consists of the documents produced to the requesting party, after a second-pass review and quality-assurance efforts.

Section 3 (metrics; pp. 155-156):

> Evaluation results are presented in two ways: as gain curves and as 75% recall-effort (“75% RE”) values. A gain curve plots recall as a function of the number of documents reviewed.

> For the purpose of quantitative comparison, we tabulate 75% RE for all protocols (see Tables 5 and 6 below).

Section 2, The TAR Process (p. 154):

> Gain is the number of relevant documents presented to the human during training and review, while cost is the total number of relevant and non-relevant documents presented to the human during training and review.

Section 4, TAR Protocols (model; p. 156):

> For the learning algorithm, we used the Sofia-ML implementation of Pegasos SVM, with the following parameters: “--iterations 2000000 --dimensionality 1100000.”

(Footnote marker 5 after "Pegasos SVM," omitted.)

> Our primary CAL implementation used, as the initial training set, 1,000 documents, randomly selected from the results of a search using the seed query. In each iteration, the training-set documents were coded according to the training standard, then used to train Sofia-ML, and hence to score the remaining documents in the collection.

Section 5, Primary Results (p. 157):

> 75% recall effort, shown in Table 5, illustrates the superiority of CAL over SPL, even when SPL is afforded the benefit of hindsight to choose the ideal training-set size. A simple sign test shows with statistical significance (P< 0.01) that CAL is superior to SPL according to 75% RE, and also according to recall effort for any other level of recall.

Table 5 and Table 6 captions (p. 158):

> Table 5: 75% Recall Effort for Primary Results (measured in terms of thousands of documents reviewed).

> Table 6: 75% Recall Effort for Primary and Supplemental Results (measured in terms of thousands of documents reviewed).
