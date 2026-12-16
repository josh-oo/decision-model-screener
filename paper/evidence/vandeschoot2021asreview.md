# vandeschoot2021asreview

Source: van de Schoot et al., Nature Machine Intelligence 3, 2021, abstract (via Semantic Scholar). Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "from the team behind the active-learning tool ASReview~\citep{vandeschoot2021asreview}" (team overlap: authors de Bruin, van de Schoot, Ma, Ferdinands appear on both; dataset hosted at github.com/asreview/synergy-dataset)
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- introduction.tex: "active learning~\citep{cormack2014evaluation,vandeschoot2021asreview}"
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text below.
- (planned) evaluation-landscape table in the paper
- introduction.tex: "Automating it has been studied for two decades, as citation classification~\citep{cohen2006reducing}, active learning, first evaluated for legal e-discovery~\citep{cormack2014evaluation} and then for systematic reviews~\citep{vandeschoot2021asreview}, and ranking on shared benchmarks~\citep{kanoulas2019clef,wang2022neural}."
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- method.tex: "The largest open collection of screening decisions, SYNERGY+~\citep{vanderkuil2026synergyplus}, an extension of SYNERGY~\citep{debruin2023synergy} from the team behind the active-learning tool ASReview~\citep{vandeschoot2021asreview}, does not match our task."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- introduction.tex: "This is the setting of the LLM rankers above, and it differs from active learning, where the model is retrained on the labels the reviewer assigns while screening the same review~\citep{vandeschoot2021asreview}." (excerpt: "The user’s binary label ... is subsequently used to train a new model, after which a new record is presented to the user.")
  - OBSOLETE 2026-11-30: introduction rewritten (motivation only, related work moved out). Current text below.
- introduction.tex: "Bio-SIEVE and \citet{chan2025comprehensive} train screening models on such Cochrane-derived labels~\citep{robinson2023biosieve}; active learning instead uses a few labels of the review being screened~\citep{vandeschoot2021asreview}."
  - OBSOLETE 2026-11-30 (second rewrite): introduction shortened, cost numbers dropped. Current text below.

- appendix.tex (app:synergy, 2026-12-03): "ASReview LAB~\citep{vandeschoot2021asreview} with a support vector machine on three text representations (...), started from one random included and one random excluded record and retrained on every label it reveals" (excerpt: "The user’s binary label ... is subsequently used to train a new model, after which a new record is presented to the user.")
- (2026-12-11) latex/sections/related_work.tex, "Trained screening models": "Active learning trains a model on the labels that the reviewer assigns while screening the same review~\citep{vandeschoot2021asreview}, a different setting from ours (Appendix~\ref{app:synergy})."
  (excerpt: "The user’s binary label ... is subsequently used to train a new model, after which a new record is presented to the user.")
- (2026-12-16) the sentence moved from "Trained screening models" to "Datasets", after SYNERGY+, as a relative clause: "..., which trains a model on the labels that the reviewer assigns while screening the same review~\citep{vandeschoot2021asreview}, a different setting from ours (Appendix~\ref{app:synergy})." Same support as the 2026-12-11 entry.
- (2026-12-16, later) related_work.tex, "Datasets": cited for active learning in "Its authors evaluate it only with active learning~\citep{vandeschoot2021asreview}, which is not the focus of this work."; the description ("fits a model to the labels of the review being screened") is now in "Zero-shot screening", without a second citation. The 2026-12-16 entry above is obsolete.

## Excerpts (verbatim)

Abstract:

> We therefore developed an open source machine learning-aided pipeline applying active learning: ASReview. We demonstrate by means of simulation studies that active learning can yield far more efficient reviewing than manual reviewing while providing high quality.

## Evaluation datasets and metrics (verbatim)

Source for this section: open-access full text on nature.com (https://www.nature.com/articles/s42256-020-00287-7): sections Simulation study (Datasets, Performance metrics, Results), Fig. 2 caption, default model paragraph, reference 15. Retrieved 2026-11-25.

Simulation study:

> To evaluate the performance of ASReview on a labelled dataset, users can employ the simulation mode. As an example, we ran simulations based on four labelled datasets with version 0.7.2 of ASReview.

Datasets:

> First, we analysed the performance for a study systematically describing studies that performed viral metagenomic next-generation sequencing in common livestock such as cattle, small ruminants, poultry and pigs44.

> After deduplication this led to 2,481 studies obtained in the initial search, of which 120 were inclusions (4.84%).

> A second simulation study was performed on the results for a systematic review of studies on fault prediction in software engineering45. Studies were obtained from ACM Digital Library, IEEExplore and the ISI Web of Science. Furthermore, a snowballing strategy and a manual search were conducted, accumulating to 8,911 publications of which 104 were included in the systematic review (1.2%).

> A third simulation study was performed on a review of longitudinal studies that applied unsupervised machine learning techniques to longitudinal data of self-reported symptoms of the post-traumatic stress assessed after trauma exposure46,47; 5,782 studies were obtained by searching Pubmed, Embase, PsychInfo and Scopus and through a snowballing strategy in which both the references and the citation of the included papers were screened. Thirty-eight studies were included in the review (0.66%).

> A fourth simulation study was performed on the results for a systematic review on the efficacy of angiotensin-converting enzyme inhibitors, from a study collecting various systematic review datasets from the medical sciences15. The collection is a subset of 2,544 publications from the TREC 2004 Genomics Track document corpus48. This is a static subset from all MEDLINE records from 1994 through 2003, which allows for replicability of results. Forty-one publications were included in the review (1.6%).

Reference 15:

> Cohen, A. M., Hersh, W. R., Peterson, K. & Yen, P.-Y. Reducing workload in systematic review preparation using automated citation classification. J. Am. Med. Inform. Assoc. 13, 206–219 (2006).

Performance metrics:

> We evaluated the four datasets using three performance metrics. We first assess the work saved over sampling (WSS), which is the percentage reduction in the number of records needed to screen achieved by using active learning instead of screening records at random; WSS is measured at a given level of recall of relevant records, for example 95%, indicating the work reduction in screening effort at the cost of failing to detect 5% of the relevant records. For some researchers it is essential that all relevant literature on the topic is retrieved; this entails that the recall should be 100% (that is, WSS@100%). We also propose the amount of relevant references found after having screened the first 10% of the records (RRF10%).

Results:

> For every dataset, 15 runs were performed with one random inclusion and one random exclusion (see Fig. 2). The classical review performance with randomly found inclusions is shown by the dashed line. The average work saved over sampling at 95% recall for ASReview is 83% and ranges from 67% to 92%. Hence, 95% of the eligible studies will be found after screening between only 8% to 33% of the studies. Furthermore, the number of relevant abstracts found after reading 10% of the abstracts ranges from 70% to 100%.

Fig. 2 caption:

> Fig. 2: Simulation results.

> a–d, Results of the simulation study for the results for a study systematically review studies that performed viral metagenomic next-generation sequencing in common livestock (a), results for a systematic review of studies on fault prediction in software engineering (b), results for longitudinal studies that applied unsupervised machine learning techniques on longitudinal data of self-reported symptoms of posttraumatic stress assessed after trauma exposure (c), and results for a systematic review on the efficacy of angiotensin-converting enzyme inhibitors (d). Fiteen runs (shown with separate lines) were performed for every dataset, with only one random inclusion and one random exclusion.

Default model:

> The software has a simple yet extensible default model: a naive Bayes classifier, TF–IDF feature extraction, a dynamic resampling balance strategy31 and certainty-based sampling17,32 for the query strategy.

> The user’s binary label (1 for relevant versus 0 for irrelevant) is subsequently used to train a new model, after which a new record is presented to the user.
