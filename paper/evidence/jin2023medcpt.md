# jin2023medcpt

Source: Jin et al., Bioinformatics 39(11) btad651, 2023: published abstract (Europe PMC record PMC10627406); architecture passages from the preprint arXiv:2307.00589v2 PDF, Section 4 (MedCPT architecture) and Figure 1 caption (the Europe PMC full-text XML returned HTTP 500). Retrieved 2026-11-25.

## Supports (our text)

- related_work.tex: "A model cheap enough to score all of PubMed for any review question, combined with dense biomedical retrieval~\citep{jin2023medcpt}, removes the dependence on the query."
- evaluation.tex: "BM25 with the review title as query; the MedCPT cross-encoder and bi-encoder~\citep{jin2023medcpt}, zero-shot; monoT5-3B~\citep{nogueira2020monot5} and the LGAR pipeline~\citep{jaumann2025lgar} from its released code; the proprietary decision model Jev~\citep{almeida2026jev} (version \texttt{jev-1.14-20261014}), zero-shot with the same criteria; the untuned OneJev models~\citep{onejev2026}; and the official CLEF TAR 2019 runs~\citep{kanoulas2019clef}, of which runs that use the review's own labels during screening are reported separately."

- method.tex: "The MedCPT article encoder~\citep{jin2023medcpt} embeds the hypothetical study, and we search all
  39{,}994{,}988 records of the 2026 PubMed baseline, which we embedded with the same encoder, by exact inner product."
  (Supported by the Section 4 excerpt: a document encoder whose articles "can be encoded offline", matched to the
  query by nearest neighbor search. Our use of the article encoder for the HyDE text, instead of the query encoder, is
  our choice; the record count and the exact search are ours, FINDINGS entry 30.)
- evaluation.tex (2026-12-01): "The criteria are too long to be the query themselves: the MedCPT query encoder~\citep{jin2023medcpt} takes queries of up to 64 tokens, while the criteria of the validation reviews have 264 to 1{,}296 (median 442)." (64: model card code example below; the paper PDF could not be text-extracted here, so the limit is not verified from the paper. Criteria lengths: our count with the released tokenizer.)
- (2026-12-11) the sentences of the section "Screening without a Boolean query" moved unchanged from latex/sections/evaluation.tex to latex/sections/search.tex (own section "Screening beyond the Boolean query").

## Excerpts (verbatim)

Abstract (Bioinformatics, Europe PMC):

> In response, we introduce MedCPT, a first-of-its-kind Contrastively Pre-trained Transformer model for zero-shot semantic IR in biomedicine.

> To train MedCPT, we collected an unprecedented scale of 255 million user click logs from PubMed. With such data, we use contrastive learning to train a pair of closely integrated retriever and re-ranker.

arXiv:2307.00589v2, Section 4, MedCPT architecture:

> MedCPT includes a first-stage retriever and a second-stage re-ranker. The retriever includes a query encoder (QEnc in Figure 1) and a document encoder (DEnc). This bi-encoder architecture is scalable because millions of articles can be encoded offline, and only one encoding computation for the query and a nearest neighbor search are required during real-time inference. The re-ranker is a cross-encoder (CrossEnc) that is computationally more expensive but also more accurate due to the cross-attention computation between query and article tokens.

arXiv:2307.00589v2, Figure 1 caption:

> MedCPT achieves state-of-the-art performance on various biomedical information retrieval tasks under zero-shot settings

arXiv:2307.00589v2, Section 1 (dense retrieval):

> Recent progress in IR and deep learning has shown that dense retrievers, which encode and match queries and documents as dense vectors, can perform better semantic retrieval than traditional sparse (lexical) retrievers such as BM25

Model card, https://huggingface.co/ncbi/MedCPT-Query-Encoder, section "Case 1. Using the MedCPT Query Encoder", code example (retrieved 2026-12-01):

> # tokenize the queries
> encoded = tokenizer(
>     queries, 
>     truncation=True, 
>     padding=True, 
>     return_tensors='pt', 
>     max_length=64,

Model card, section "MedCPT Introduction":

> Please note that the released version is slightly different from the version reported in the paper.
