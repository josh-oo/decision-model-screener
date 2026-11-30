# marshall2020trialstreamer

Source: Marshall et al., JAMIA 27(12):1903-1912, 2020, open-access full text (Europe PMC PMC7727361, fullTextXML): abstract, Materials and Methods (Overview), Results (Database contents). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "Screening a whole database instead has so far been done for one fixed question, whether a record reports a randomised trial~\citep{thomas2021rct,marshall2020trialstreamer}."
  - OBSOLETE 2026-11-25: this sentence was reworded or the citation removed; current text below.
- related_work.tex: "Screening beyond a single review's search results has so far been done for one fixed question, whether a record reports a randomised trial~\citep{thomas2021rct,marshall2020trialstreamer}."
  - OBSOLETE 2026-11-30: paragraph "Search without a Boolean query" dropped; sentence reworded and moved, current text below.
- related_work.tex (\paragraph{Neural screening models}): "Screening outside a review's search has so far answered one fixed question, whether a record reports a randomised trial~\citep{thomas2021rct,marshall2020trialstreamer}."
  - OBSOLETE 2026-11-30: sentence dropped (user: RCT classification is a different task). No longer cited in the paper.


## Excerpts (verbatim)

Abstract, Objective:

> We describe the development and evaluation of a system to automatically find and categorize all new RCT reports.

Abstract, Materials and Methods:

> Trialstreamer continuously monitors PubMed and the World Health Organization International Clinical Trials Registry Platform, looking for new RCTs in humans using a validated classifier.

Materials and Methods, Overview:

> From these sources, we retrieve all research articles and study registrations indexed in PubMed or ICTRP. We then use a machine learning system to classify the study design of each record, as to whether it describes an RCT or not. Records classified as RCTs in humans are retained, and other study designs are discarded. This step should discard >95% of the source articles.

Results, Database contents:

> On June 6, 2020, there were 673 191 RCTs indexed in the Trialstreamer database; 22 363 of these RCTs had been published in the first 5 months of 2020 (compared with 1319 manually indexed in PubMed).
