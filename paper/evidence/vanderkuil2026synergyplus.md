# vanderkuil2026synergyplus

Source: van der Kuil et al. 2026, Zenodo preprint, abstract (DataCite, DOI 10.5281/zenodo.23687208); synergy-dataset README.md. Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "The largest open collection of screening decisions, SYNERGY+~\citep{vanderkuil2026synergyplus}, an extension of SYNERGY~\citep{debruin2023synergy}"
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- method.tex: "for more than half of its 119 datasets, SYNERGY+ records only which studies were included after full-text reading, and its reviews span four research domains." (the "more than half" count is our own, from the dataset's label fields: 54 of 119 datasets have title/abstract labels; see the repository README "Labels")
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- method.tex: "The largest open collection of screening decisions, SYNERGY+~\citep{vanderkuil2026synergyplus}, an extension of SYNERGY~\citep{debruin2023synergy} from the team behind the active-learning tool ASReview~\citep{vandeschoot2021asreview}, does not match our task."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "Its extension SYNERGY+, the largest open collection of screening decisions, spans four research domains, and for more than half of its 119 datasets it records only which studies were included after full-text reading~\citep{vanderkuil2026synergyplus}" (the "more than half" count is our own: 54 of 119 datasets have title/abstract labels, repository README "Labels")
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- related_work.tex: "Other collections are smaller or record only the final decision: the drug-class collection of \citet{cohen2006reducing} has 15 reviews, SYNERGY~\citep{debruin2023synergy} has 26, and its extension SYNERGY+ has 119 reviews from four research domains, more than half of which record only which studies were included after full-text reading~\citep{vanderkuil2026synergyplus}."
  - "119 reviews": the excerpt counts "119 SLR datasets", one dataset per systematic literature review (changed from "datasets" 2026-11-30).

- appendix.tex (app:synergy, 2026-12-03): "The authors of SYNERGY+~\citep{vanderkuil2026synergyplus} report screening results only for active learning: ASReview LAB~\citep{vandeschoot2021asreview} with a support vector machine on three text representations (TF-IDF, mxbai and multilingual-e5 embeddings), started from one random included and one random excluded record and retrained on every label it reveals, ten runs per review with different start records. They published the screening order of every run." ("only": the preprint's Results report no other screening model; "retrained on every label": see vandeschoot2021asreview)
- appendix.tex (app:synergy): "the 33{,}001 records that are open access with an abstract" (the filter of the synergy_dataset package that their simulations ran on; our count on the 23 test reviews; their simulation files give the same total_n_records per review)
- appendix.tex (app:synergy, revised 2026-12-03): "Their own code differs: it counts the start include as found but leaves it out of the number of includes that recall is divided by, so recall can exceed 100\% and a run reaches 95\% before it has found 95\% of the includes. Their paper cites \citet{cohen2006reducing} for the measure and gives no reason for the difference." (notebook cell 20 below; their total_n_relevant_records is the include count minus 1 on every test review, our check; text excerpt "Performance was evaluated using WSS@95 ... [12]", [12] = Cohen et al. 2006) and "Per review we take the median over their ten runs, as they do"
- appendix.tex tab:synergy caption: "the active-learning runs of \citet{vanderkuil2026synergyplus}"
- (2026-12-16) related_work.tex, "Datasets": "Its authors report screening results only for active learning, which trains a model on the labels that the reviewer assigns while screening the same review~\citep{vandeschoot2021asreview}, a different setting from ours (Appendix~\ref{app:synergy})." Same claim and same excerpts as the appendix.tex (app:synergy) entry above.
- (2026-12-16, later; after the user's rewrite) related_work.tex, "Datasets": "Its authors evaluate it only with active learning~\citep{vandeschoot2021asreview}, which is not the focus of this work." Supported by the "Learnability: ASReview LAB Simulations" excerpt (the only screening results in the preprint). No appendix pointer here (user). The 2026-12-16 entry above is obsolete.

## Excerpts (verbatim)

Abstract:

> Here we present SYNERGY+, a curated collection of 119 SLR datasets comprising 494,201 screened records across four research domains (Health Sciences, Social Sciences, Physical Sciences, and Life Sciences), in which every record was evaluated by at least one human domain expert.

Abstract:

> SYNERGY+ represents, to our knowledge, the largest and most methodologically rigorous benchmark for AI-assisted title and abstract screening to date, supporting applications spanning technology assisted SLRs, large language model evaluation, and evidence synthesis research.

README.md:

> SYNERGY+ is the new version of the [SYNERGY](https://github.com/asreview/synergy-dataset) dataset.

Full preprint (Zenodo record 23687208, file SYNERGY_plus.pdf, v1, 27 Oct 2026), section "Learnability: ASReview LAB Simulations", p. 12–13. Retrieved 2026-12-03 (line-break hyphens joined):

> To validate that the assembled datasets are suitable for training active learning-based citation screening models, we conducted simulations using ASReview LAB [30] across the 114 SLRs. Simulations were run under three ELAS (Electronic Learning ASsistant) model configurations, allowing us to assess robustness across different text representations: (1) ELAS-u4 (TF-IDF + support vector machine (SVM)), the default configuration and a widely used baseline in the active learning screening literature [43], (2) ELAS-h3 (mxbai + SVM), where mxbai is a dense embedding model that captures semantic similarity, and (3) ELAS-l2 (multilingual-e5 + SVM), where multilingual-e5 is a multilingual dense embedding model that captures semantic similarity across languages. Each simulation was initialized with one randomly selected included and one excluded record. The remaining records were then ranked by predicted relevance and reviewed iteratively until all included records had been identified. This procedure was repeated ten times per dataset using different random seeds to account for variability introduced by the random selection of the starting records [27].

> Performance was evaluated using WSS@95 (Work Saved over Sampling at 95% recall), which quantifies the proportion of records that need not be screened to achieve 95% recall relative to a random baseline [12]. In addition, Time to Recall at 95% (TTR@95) was used, which represents the proportion of the dataset that must be screened before 95% of included records are identified. The full simulation results are available on OSF [37].

References (p. 18):

> [12] Cohen, A. M., Hersh, W. R., Peterson, K. & Yen, P.-Y. Reducing workload in systematic review preparation using automated citation classification. Journal of the American Medical Informatics Association 13, 206–219 (2006).

Table 5 caption and rows (p. 15):

> Table 5: Summary of ASReview simulation performance across 114 SLRs. Values are per-dataset medians aggregated over ten random seeds. WSS@95: Work Saved over Sampling at 95% recall; TTR@95: Time to Recall at 95%.

> ELAS-u4 (TF-IDF + SVM) WSS@95 0.781 0.645–0.863 0.059 0.940 TTR@95 0.169 0.087–0.305 0.010 0.891
> ELAS-h3 WSS@95 0.801 0.662–0.880 0.151 0.942 TTR@95 0.149 0.070–0.288 0.008 0.799
> ELAS-l2 WSS@95 0.779 0.653–0.870 0.167 0.942 TTR@95 0.171 0.080–0.297 0.008 0.783

Data Records (p. 16):

> Abstracts are only included for the 168,969 records marked as open access in OpenAlex.

> The full ASReview LAB simulation output underlying Table 5 and Figures 7-9, and the data underlying Table 1, are available on the Open Science Framework at https://doi.org/10.17605/OSF.IO/F7EMH [37].

OSF F7EMH, paper_figures.ipynb, code cell 20 (metric computation; retrieved 2026-12-03):

> ```
>     cum_found = 1 + g["label"].cumsum().values  # +1 for the guaranteed positive prior
>     recall = cum_found / n_rel
>     screened = g["n_training_records"].values / n_total
>
>     hits = np.where(recall >= 0.95)[0]
>     ttr = float(screened[hits[0]]) if len(hits) else 1.0
>     wss = 0.95 - ttr
> ```

(same cell: `n_rel = g["total_n_relevant_records"].iloc[0]`; per dataset: `metrics_df.groupby(["dataset", "model"])[["wss95", "ttr95"]].median()`)

synergy_dataset 2.2 (PyPI), synergy_dataset/base.py, Dataset.iter docstring (the records their simulations use):

> For SYNERGY+, only open-access works with a valid abstract
> (>= 20 words or >= 100 characters) are yielded.
