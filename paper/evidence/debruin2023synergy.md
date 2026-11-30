# debruin2023synergy

Source: De Bruin et al. 2023, DataverseNL record, description (DOI 10.34894/HE6NAQ). Retrieved 2026-11-25.

## Supports (our text)

- method.tex: "an extension of SYNERGY~\citep{debruin2023synergy} from the team behind the active-learning tool ASReview~\citep{vandeschoot2021asreview}"
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "Collections for classification-style screening include the drug-class reviews of \citet{cohen2006reducing} and SYNERGY~\citep{debruin2023synergy}."
  - OBSOLETE 2026-11-30: Datasets paragraph of related work restructured (number of reviews with abstract-level labels). Current text below.
- method.tex: "The largest open collection of screening decisions, SYNERGY+~\citep{vanderkuil2026synergyplus}, an extension of SYNERGY~\citep{debruin2023synergy} from the team behind the active-learning tool ASReview~\citep{vandeschoot2021asreview}, does not match our task."
  - OBSOLETE 2026-11-30: Cochrane pretraining shortened; text moved to related work / appendix or reworded. Current text below.
- related_work.tex: "Other collections are smaller or record only the final decision: the drug-class collection of \citet{cohen2006reducing} has 15 reviews, SYNERGY~\citep{debruin2023synergy} has 26, and its extension SYNERGY+ has 119 datasets from four research domains, more than half of which record only which studies were included after full-text reading~\citep{vanderkuil2026synergyplus}."


## Excerpts (verbatim)

Description:

> SYNERGY is a free and open dataset on study selection in systematic reviews, comprising 169,288 academic works from 26 systematic reviews. Only 2,834 (1.67%) of the academic works in the binary classified dataset are included in the systematic reviews. This makes the SYNERGY dataset a unique dataset for the development of information retrieval algorithms, especially for sparse labels.

Description (DataverseNL record, version 1.0, re-checked 2026-11-25), continued after the excerpt above:

> Due to the many available variables available per record (i.e. titles, abstracts, authors, references, topics), this dataset is useful for researchers in NLP, machine learning, network analysis, and more. In total, the dataset contains 82,668,134 trainable data points.
