# kanoulas2019clef

Source: Kanoulas, Li, Azzopardi, Spijker, CLEF 2019 TAR overview, CEUR-WS Vol-2380 paper_250 (PDF, https://ceur-ws.org/Vol-2380/paper_250.pdf): abstract, Sections 2.2, 2.3, 3.2, 4, 5, 6, Tables 2, 6, 9-12, Figs. 1-12. Retrieved 2026-11-25.

## Supports (our text)

- evaluation.tex: "We evaluate on the intervention reviews of CLEF TAR 2019 Task~2~\citep{kanoulas2019clef}."
- evaluation.tex: "the official CLEF TAR 2019 runs~\citep{kanoulas2019clef}"
- evaluation.tex (Labels paragraph, no citation): abstract level vs content level; see the excerpt on Included/Excluded references
- (planned) evaluation-landscape table in the paper
- appendix.tex (app:synergy, 2026-12-14): "We also report MAP, for their runs over the order in which the records were screened with the two start records first; CLEF TAR scores its active-learning submissions by average precision as well~\citep{kanoulas2019clef}." Supported by Section 4 (Subtask 2 measures: Average Precision) and Section 5 (runs include "continuous active learning"; box plots of Average Precision "for each one of the participants' runs"); excerpts below. Counting the start records first is our convention, not from the source.
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning~\citep{cormack2014evaluation,vandeschoot2021asreview} and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text is listed below.
- introduction.tex: "We evaluate them on the intervention reviews of CLEF TAR 2019~\citep{kanoulas2019clef}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- related_work.tex: "The CLEF eHealth TAR tasks provide reviews with the records of their Boolean searches and labels at two levels, the abstract screening decision and final inclusion~\citep{kanoulas2017clef,kanoulas2018clef,kanoulas2019clef}; the 2019 edition adds intervention, prognosis and qualitative reviews to diagnostic test accuracy reviews."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- evaluation.tex: "\section{Experimental Setup} \label{sec:setup} \paragraph{Benchmark.} We evaluate on the intervention reviews of CLEF TAR 2019 Task~2~\citep{kanoulas2019clef}."
- evaluation.tex: "BM25 with the review title as query; the MedCPT cross-encoder and bi-encoder~\citep{jin2023medcpt}, zero-shot; monoT5-3B~\citep{nogueira2020monot5} and the LGAR pipeline~\citep{jaumann2025lgar} from its released code; the proprietary decision model Jev~\citep{almeida2026jev} (version \texttt{jev-1.14-20261014}), zero-shot with the same criteria; the untuned OneJev models~\citep{onejev2026}; and the official CLEF TAR 2019 runs~\citep{kanoulas2019clef}, of which runs that use the review's own labels during screening are reported separately."
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning, first evaluated for legal e-discovery~\citep{cormack2014evaluation} and then for systematic reviews~\citep{vandeschoot2021asreview}, and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.

- method.tex: "CLEF TAR provides them for its benchmark reviews: besides its test reviews, CLEF TAR 2019 Task~2 gives participants a development set of 72 diagnostic test accuracy reviews from the 2017 and 2018 editions and 20 intervention reviews~\citep{kanoulas2019clef}." (excerpt: Section 2.2, Topics)

- methods.tex (2026-12-04): "Besides its 31 test reviews, CLEF TAR 2019 Task~2 releases a development set of 92 reviews with abstract-level and content-level decisions~\citep{kanoulas2019clef}." Cited once per section (user); it also covers "The CLEF TAR reviews are themselves Cochrane reviews" in the Cochrane paragraph of the same subsection (citation removed there; since 2026-12-04 the Cochrane paragraph comes first, in training order).
- intro.tex (2026-12-04, no citation of its own): "We call these \emph{abstract-level} decisions, and the decisions made after reading the full text \emph{content-level} decisions, following CLEF TAR." Covered by the citation of CLEF TAR 2019 later in the same paragraph; see the excerpt on Included/Excluded references.
- (2026-12-04, duplicate citations removed, user) evaluation.tex: citation kept only in the Benchmark paragraph; removed as duplicates from "a metric of the CLEF TAR evaluation" (MAP) and "the official CLEF TAR 2019 runs".
- evaluation.tex (2026-12-04, user asked to check the claim): "Two of them, mean average precision (MAP) and work saved over sampling (WSS@95\%)~\citep{cohen2006reducing}, are among the official measures of CLEF TAR 2019." Supported by Section 4 (Subtask 2 list: Average Precision; WSS @r) and the WSS95 column of the results tables (excerpts below). No citation of kanoulas2019clef at this sentence: cited once in the Benchmark paragraph of the same section. TNR@95% is not a CLEF TAR measure.
- evaluation.tex (2026-12-08, replaces the sentence above; no citation of its own, the Benchmark paragraph cites the overview): "We compute three metrics per review and macro-average them over reviews: MAP and work saved over sampling (WSS@95\%)~\citep{cohen2006reducing}, both official measures of CLEF TAR 2019, and TNR@95\%, which LGAR~\citep{jaumann2025lgar} adds on this benchmark." "Official measures" supported by Section 4 as above.

- latex/sections/related_work.tex (2026-12-08): "CLEF TAR 2019 also posed the search without a Boolean query as its Subtask~1: given the review's title and parts of its protocol, systems rank all of PubMed. It received no runs~\citep{kanoulas2019clef}." Supported by Section 3.1 (input: title, parts of the protocol, the PubMed database; output: a ranked list of PubMed articles) and Section 5 ("For Subtask 1, we received no runs."); excerpts at the end of this file.

- latex/sections/evaluation.tex (2026-12-08, no citation of its own, refers to the related-work paragraph): "We test this on the 20 intervention test reviews, in the setting of CLEF TAR 2019 Subtask~1 (No Boolean Search), which received no runs at the lab (\S\ref{sec:related})." Same excerpts (Sections 3.1 and 5).
- (2026-12-11) latex/sections/evaluation.tex, Metrics: "We evaluate screening mainly as ranking, as CLEF TAR does~\citep{kanoulas2019clef}: a reviewer reads the records of a review in the order of $p(\text{include})$." Supported by Section 3.2 ("participants are asked to rank the set of abstracts"; excerpts below).
- (2026-12-11) latex/sections/search.tex, Labels: "First, the test labels of Subtask~1~\citep{kanoulas2019clef} list the includes of each review whether or not its Boolean search retrieved them: for the 20 reviews, the 937 abstract-level includes of the Boolean searches and 378 further ones (content level: 510 and 148)."
- (2026-12-11, no citation of its own; the Benchmark paragraph cites the overview) latex/sections/evaluation.tex, labels: "Content-level decisions are made on the full texts, which CLEF TAR does not release, and full-text screening is out of our scope, ..." VERDICT: PARTLY. The overview describes the release as PMIDs with relevance labels at two levels (excerpts below: "the total number of PMID's released"; "participants are asked to rank the set of abstracts"); it does not state in so many words that no full texts are released. Checked against the released files (topics with PMIDs, qrels), which hold no full texts.
  - VERDICT: PARTLY. The overview says how relevance labels are built (Section 2.3, below) but not that the Subtask 1 files go beyond the Boolean search. That part and the counts rest on the label files themselves (excerpt "Subtask 1 test label files" at the end of this file; counts by scripts/subtask1_labels.py, FINDINGS 68): none of the 378 further includes is a record of the Boolean search.
- (2026-12-11) the section "Screening without a Boolean query" moved unchanged from latex/sections/evaluation.tex to latex/sections/search.tex (own section "Screening beyond the Boolean query"); the Subtask 1 sentence listed above for evaluation.tex is now there.

## Evaluation datasets and metrics (verbatim)

Abstract (p. 1):

> Task 1 focused on retrieving relevant studies from PubMed without the use of a Boolean query, while Task 2 focused on the efficient and effective ranking of studies during the abstract and title screening phase of conducting a systematic review. In the 2019 lab we also expanded upon the type of systematics reviews considered. Hence, beyond Diagnostic Test Accuracy reviews, we also included Intervention, Prognosis, and Qualitative systematic reviews. We constructed a benchmark collection of 31 reviews published by Cochrane, and the corresponding relevant and irrelevant articles found by the original Boolean query.

Section 2.2, Topics (pp. 3-4):

> To construct the benchmark collection, the organizers of the task used 8 Diagnostic Test Accuracy, 20 Intervention, 1 Prognosis, and 2 Qualitative systematic reviews already conducted by Cochrane researchers. These reviews can be found in the Cochrane Library. 72 DTA systematic reviews used in the 2017 and 2018 versions of the lab [?,?,?,?], as well as 20 different Intervention reviews were also collected and made available to the participants as a development set. The 123 systematic review in both the development and test can be found in Tables 1, 2, 3, and 4.

(Footnote marker 4 after "Cochrane Library" omitted; the footnote text and a page break fall between "Intervention" and "reviews were" in the PDF.)

Section 2.3, Relevance Labels (p. 6):

> The union of Included and Excluded references are the studies that were screened at a Title and Abstract level and were considered for further examination at a full content level. These constituted the relevant documents at the abstract level, while the Included references constituted the relevant documents at the full content level.

Section 2.3 (p. 7):

> Studies that were returned by the Boolean query but were not relevant based on the above process, were considered irrelevant. Those are studies that were excluded at the abstract and title screening phase.

> The average percentage of relevant abstract in the training set is 6.5% of the total number of PMID’s released, and in the test set 8.9%, while at the content level the average percentage is 2.6% in the training set, and 3.9% in the test set.

Section 3.2, Subtask 2: Title and Abstract Screening (p. 8):

> Given the results of the Boolean Search from the first stage of the systematic review process as the starting point, participants are asked to rank the set of abstracts. The task has two goals: (i) to produce an the efficient ordering of the documents, such that all of the relevant abstracts are retrieved as early as possible, and (ii) to identify a subset which contains all or as many of the relevant abstracts for the least effort (i.e. total number of abstracts to be assessed).

> As in subtask 1 participants are asked to submit: (a) a ranked linked of the PubMed articles in the given set, and (b) a threshold over this ranked list.

Section 4, Evaluation (p. 9):

> For the purposes of the 2018 lab, we consider the problem as a ranking problem - that is, to rank the set of documents associated with the topic in decreasing order of relevance.

> For the evaluation of the two runs we employ a number of standard IR measures, along with measures that have been developed for the particular task of technology assisted reviews [?,?]. A list of the used measures can be seen below:

> – Subtask 2
> 1. Average Precision
> 2. Recall @ k % of top ranked abstracts, with k in [5, 10, 20, 30]
> 3. Work Saved over Sampling at recall r, WSS @r = (TN + FN )/N(1 −r) [?]
> 4. Reliability = loss_r + loss_e [?], with loss_r = (1−r)^2, where r is the recall at the threshold, and loss_e = (n/(R + 100)∗100/N)^2, where n is the number of returned documents by the system up to the threshold, N is the size of the collection, and R the number of relevant documents.
> 5. Recall @ threshold

(Extraction note: sub/superscripts in item 4 were flattened by the PDF extractor and are written here as loss_r, loss_e, ^2.)

Section 5, Results (p. 10):

> For Subtask 1, we received no runs. For Subtask 2, we received 36 runs from the three teams. The three teams used a variety of ranking methods including traditional BM25, interactive BM25, continuous active learning, relevance feedback, as well as a variety of stopping criteria to provide a threshold on the ranking.

> The results on a selected subset of metrics on DTA, Intervention, Prognosis, and Qualitative studies, on abstract-level relevance, are shown in Tables 9, 7, 11, 12, respectively. Figures 1, 2, 3, and 4 shows the box plots for Average Precision against the abstract level labels for each one of the participants’ runs in Subtask 2, with the Mean Average Precision denoted by a blue dashed line in the box plot.

Tables 6 and 10 (captions and headers, pp. 15-17):

> Table 6. Statistics of topics in the test set of the Intervention studies.
> Topic # total PMIDs # abs rel # doc rel % abs rel % doc rel

> Table 10. Intervention studies with abstract-level QRELs
> Run L_Rel MAP R@5% R@10% R@20% R@30% WSS95 WSS100 Rely R@k k

Section 6, Conclusions (p. 10):

> The CLEF e-Health TAR has now constructed a benchmark collection of 80 Diagnostic Test Accuracy, 40 Intervention, 1 Prognosis, and 2 Qualitative systematic reviews

> (e) In our effort to allow iterative algorithms, e.g. active learning algorithms, to be submitted, we handed the test sets’ relevant judgments directly to the participants, which is rather unusual for this type of evaluation exercises.

- method.tex: "The CLEF TAR reviews are themselves Cochrane reviews~\citep{kanoulas2019clef}, so the pretraining reviews match the screened ones in domain and in how their criteria are written."
  - Supported by Section 2.2 ("reviews already conducted by Cochrane researchers. These reviews can be found in the Cochrane Library") and the abstract ("31 reviews published by Cochrane"). The second half of our sentence is our inference, not from the source.
- introduction.tex: "We evaluate them on the 31 test reviews of CLEF TAR 2019~\citep{kanoulas2019clef}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.
- introduction.tex: "We fine-tune open decision models~\citep{onejev2026} of 0.8B, 4B and 9B parameters in this way for \emph{zero-shot} screening, without any label of the review they screen, and evaluate them on the 31 test reviews of CLEF TAR 2019~\citep{kanoulas2019clef}."
- related_work.tex: "The CLEF eHealth TAR tasks provide them, together with final inclusion, for the records of each review's Boolean search~\citep{kanoulas2017clef,kanoulas2018clef,kanoulas2019clef}; the 2019 edition offers 92 development and 31 test reviews, all from Cochrane, and adds intervention, prognosis and qualitative reviews to diagnostic test accuracy reviews."
- evaluation.tex (2026-12-01): "Mean average precision (MAP), a metric of the CLEF TAR evaluation~\citep{kanoulas2019clef}" and "Work saved over sampling (WSS@95\%)~\citep{cohen2006reducing}, also a CLEF TAR metric" (MAP and WSS95 in the metric list and results table excerpts; TNR@95% is not a CLEF TAR 2019 metric).


## Excerpts (verbatim)

Abstract (p. 1) (shared benchmark, ranking task, review types added in 2019, Boolean query records):

> The CLEF 2019 e-Health TAR Lab accommodated two tasks. Task 1 focused on retrieving relevant studies from PubMed without the use of a Boolean query, while Task 2 focused on the efficient and effective ranking of studies during the abstract and title screening phase of conducting a systematic review. In the 2019 lab we also expanded upon the type of systematics reviews considered. Hence, beyond Diagnostic Test Accuracy reviews, we also included Intervention, Prognosis, and Qualitative systematic reviews. We constructed a benchmark collection of 31 reviews published by Cochrane, and the corresponding relevant and irrelevant articles found by the original Boolean query.

Section 2.2, Topics (pp. 3-4) (intervention reviews):

> To construct the benchmark collection, the organizers of the task used 8 Diagnostic Test Accuracy, 20 Intervention, 1 Prognosis, and 2 Qualitative systematic reviews already conducted by Cochrane researchers.

Section 2.3, Relevance Labels (p. 6) (two label levels):

> The union of Included and Excluded references are the studies that were screened at a Title and Abstract level and were considered for further examination at a full content level. These constituted the relevant documents at the abstract level, while the Included references constituted the relevant documents at the full content level.

Section 3.2, Subtask 2: Title and Abstract Screening (p. 8) (ranking):

> Given the results of the Boolean Search from the first stage of the systematic review process as the starting point, participants are asked to rank the set of abstracts.

Section 3.1, Subtask 1: No Boolean Search (pp. 7-8) (search without a Boolean query; added 2026-12-08, text extracted from the PDF):

> Prior to constructing a Boolean Query researchers have to design and write a systematic review protocol that in detail defines what constitutes a relevant study for their review. In this experimental task of the TAR lab, participants are provided with the relevant pieces of a protocol, in an attempt to complete search effectively and efficiently by-passing the construction of the Boolean query.
>
> In particular, for each systematic review that needs to be conducted (also referred to as topic in the IR terminology), participants are provided with the following input data:
> 1. topic ID;
> 2. the title of the review written by Cochrane experts;
> 3. parts of the protocol;
> 4. the PubMed database, provided by the National Center for Biotechnology Information (NCBI), part of the U.S. National Library of Medicine (NLM).
>
> For each one of these topics participants are asked to submit: (a) a ranked linked of PubMed articles, and (b) a threshold over this ranked list.

Section 5, Results (p. 10) (no Subtask 1 runs):

> The 2019 task received submissions from 3 teams, all from Europe, including one team from The Netherlands (UvA), one team from the UK (Sheffield), and one team from Italy (UNIPD). For Subtask 1, we received no runs. For Subtask 2, we received 36 runs from the three teams.

Subtask 1 test label files (added 2026-12-11). Source: github.com/CLEF-TAR/tar, commit dbc13d02bb3e2f8ebc90e62ff47f5eb591e5ca20, `2019-TAR/Task1/Testing/Intervention/qrels/task1.test.abs.intervention.2019.qrels` (1,315 lines, 20 topics, every line with relevance 1) and `task1.test.content.intervention.2019.qrels` (658 lines, 18 topics, every line with relevance 1); added by the organisers in commit 3752cce5 (2019-05-14, "test data added"). Retrieved 2026-12-11; local copy in data/raw/clef_tar_2019_task1_official/. First lines of the abstract-level file:

> CD000996     0  1615177      1  
> CD000996     0  22684355     1  
> CD000996     0  16434174     1  
