# clipa2020ranking

Source: Clipa and Di Nunzio, "A Study on Ranking Fusion Approaches for the Retrieval of Medical Publications", Information 11(2):103, 2020, DOI 10.3390/info11020103, MDPI HTML full text (https://www.mdpi.com/2078-2489/11/2/103/htm): Abstract, Sections 2.4 (Relevance Feedback, Bo1) and 3.1 (CLEF eHealth Datasets). Result tables are images and were not read. Retrieved 2026-12-08.

## Supports (our text)

- latex/sections/related_work.tex: "Two later studies used its topics. \citet{clipa2020ranking} compare the retrieval models of Terrier with query expansion, pseudo-relevance feedback and rank fusion on the 2018 and 2019 topics together."
- (2026-12-16; user: "Terrier" is not known to the reader) same sentence with "classical term-weighting retrieval models" instead of "the retrieval models of Terrier" (abstract: "state-of-the-art models and weighting schemes").
- (2026-12-16) latex/sections/related_work.tex: "Two later studies address this setting and search all of PubMed." (first version: "used its topics and, like us, search all of PubMed.") Supported by Section 3.1 ("T1 uses as dataset all the articles present on PUBMED"; "we downloaded all the articles on PUBMED Medline"). The technique list (query expansion, pseudo-relevance feedback, rank fusion) was cut from our sentence the same day (user: too detailed).
- (2026-12-16) latex/sections/related_work.tex: "Neither study involves an LLM-based screening model." For this study, supported by the Abstract (term-weighting models, query expansion, relevance feedback, word embeddings, rank fusion; no language model that reads a record and decides).

## Excerpts (verbatim)

Abstract:

> In this work, we compare and analyze a variety of approaches in the task of medical publication retrieval and, in particular, for the Technology Assisted Review (TAR) task. [...] In this paper, we use state-of-the-art models and weighting schemes with different types of preprocessing as well as query expansion (QE) and relevance feedback (RF) approaches in order to study the best combination for this particular task. We also tested word embeddings representation of documents and queries in addition to three different ranking fusion approaches to see if the merged runs perform better than the single models. In order to make our results reproducible, we have used the collection provided by the Conference and Labs Evaluation Forum (CLEF) eHealth tasks. Query expansion and relevance feedback greatly improve the performance while the fusion of different rankings does not perform well in this task.

(Omission: two sentences on the TAR task between "TAR) task." and "In this paper".)

Section 2.4 (Relevance Feedback; pseudo-relevance, Terrier's Bo1):

> For the runs with QE+RF, Terrier uses the Bo1 algorithm, proposed by Amati [30]. The model operation is similar to the simple one described for the pseudo relevance above, of which this algorithm is a variant: the algorithm extracts the most informative terms from the top-k documents retrieved as expanded query terms.

Section 3.1 (CLEF eHealth Datasets):

> In order to conduct our experiments we used the topics of the different subtasks of the CLEF e-Health main task: Technology Assisted Reviews in Empirical Medicine (http://clef-ehealth.org/) We chose subtask1 (T1) of the 2018 and 2019 tracks and the subtask2 (T2) of the 2017, 2018 and 2019 tracks. T1 uses as dataset all the articles present on PUBMED (https://www.ncbi.nlm.nih.gov/pubmed/) (title + abstract); T2's tracks are constructed upon the results of a boolean search on PUBMED for each topic. Thus, we differentiated between T1 and T2 by constructing different datasets. First, we merged the topics of the two T1 tracks, then we downloaded all the articles on PUBMED Medline, which can be done in different ways (https://www.ncbi.nlm.nih.gov/home/download/), and we used this dataset for the topics.
