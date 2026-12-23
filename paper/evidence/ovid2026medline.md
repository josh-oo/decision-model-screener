# ovid2026medline

Source: Ovid MEDLINE 2026 Database Guide, Wolters Kluwer Health (https://ospguides.ovid.com/medline.htm), "last updated
December 01, 2026"; sections Fields, Advanced Searching and Stopwords. Retrieved 2026-12-23 (sha256 of the page
f8cd8d565c82699b825ff176387246ef2b2cbbeba913fed691e6affd1c9c60bf). Line breaks and spacing of the web page normalized.

## Supports (our text)

- latex/sections/appendix.tex: "We replay each query on the current PubMed records: MeSH terms, publication types and dates
  are searched on PubMed, and words, phrases and proximity are matched on the record text by the rules of the Ovid MEDLINE guide~\citep{ovid2026medline}, because PubMed does not support all of Ovid's operators." The guide supports the
  rules, as implemented in release/boolean_replay.py. Not from the guide: the statement about PubMed; that a hyphen
  separates two words; ":" as a truncation sign (one query, CD006468: "random:.tw.").

## Excerpts (verbatim)

Title page (version):

> Database guide last
>
> updated December 01, 2026
>
> Copyright 2026,
>
> Wolters Kluwer Health

Fields, default fields (.mp.):

> Default Fields for Unqualified Searches (MP): Searching for a term without specifying a
>
> field in Advanced search, or specifying .mp., defaults to the following ‘multi-purpose’ (.mp.) fields for this database: ti,bt,ab,ot,nm,hw,fx,kf,ox,px,rx,ui,sy,ux,mx.

Fields, Subject Heading Word (HW):

> The Subject Heading Word (HW) index allows you to
>
> retrieve every -->MeSH subject headings --> and -->Publication
>
> Type --> that include a particular word. Do this by searching a single
>
> word in the Subject Heading Word (HW) field.

Fields, Keyword Heading Word (KF):

> The Keyword Heading Word (KF) index allows you to retrieve every Keyword Heading assigned by authors that include a particular word.

Fields, Keyword Heading (KW) [Phrase Indexed]:

> The Keyword Heading (KW) field contains the Keyword Headings assigned by authors. Keyword Headings are the author keywords. To retrieve every Keyword Heading that includes a particular word, search for the word in the Keyword Heading Word (KF) field.

Fields, Other Abstract (OA):

> The Other Abstract (OA) field can include the Collaborating Partner, a brief abstract, Copyright and Language of the Other Abstract. The OA field is indexed in the Abstract (AB) field, and contains all searchable words from the Other Abstract.

Fields, Text Word (TW):

> The Text Word (TW) index in Ovid MEDLINE® includes Title (TI) and Abstract (AB).

Advanced Searching, Adjacency (ADJ):

> The Adjacent operator ( ADJ ) retrieves records with search terms next to each other in that specific order. You do not need to separate search terms manually by inserting ADJ between them, because when you separate terms with a space on the command line, Ovid automatically searches for the terms adjacent to one another. For example, the search blood pressure is identical to the search blood adj pressure .

Advanced Searching, Defined Adjacency (ADJn):

> The defined adjacency operator ( ADJn ) retrieves records that contain search terms within a specified number ( n-1 ) of words from each other in any order (stop-words included). To use the adjacency operator, separate your search terms with ADJ and a number from 1 to 99 as explained below:
>
> ADJ1 Next to each other, in any order
>
> ADJ2 Next to each other, in any order, up to 1 word in between
>
> ADJ3 Next to each other, in any order, up to 2 words in between
>
> ADJ99 Next to each other, in any order, up to 98 words in between
>
> For example, the search physician adj5 relationship retrieves records that contain the words physician and relationship with a maximum of four words in between in either direction. This particular search retrieves records containing such phrases as physician patient relationship, patient physician relationship, or relationship between cancer patient and physician .

Advanced Searching, Unlimited Truncation ($):

> Unlimited truncation retrieves all possible suffix variations of the root word indicated. To apply unlimited truncation to a term, type the root word or phrase followed by either of the truncation characters: $ (dollar sign) or * (asterisk). For example, in the truncated search disease* , Ovid retrieves the word disease as well as the words diseases, diseased , and more.

Advanced Searching, Mandated Wildcard (#):

> Searching with a mandated wildcard retrieves all possible variations of a word in which the wildcard is present in the specified place. You can use it at the end of a term to limit results to only those that contain the word plus the mandated character. For example, the search dog# retrieves results that contain the word dogs , but not those that contain the word dog , effectively limiting results to only those that contain the plural form of the word. The mandated wild card character (#) is also useful for retrieving specialized plural forms of a word. For example, the search wom#n retrieves results that contain both woman and women . You can use multiple wild cards in a single query word.

Advanced Searching, Optional Wildcard (?):

> The optional wild card character ( ? ) can be used within or at the end of a search term to substitute for one or no characters. This wild card is useful for retrieving documents with British and American word variants since it specifies that you want retrieval whether or not the extra character is present. For example, the optional wild card search colo?r retrieves results that contain the words color or colour . You can use multiple wild cards in a single query word.

Stopwords:

> The Ovid search engine applies so called "run-time stopword processing".
>
> This means the search engine on the fly ignores the stopwords: and, as, for, from, is, of, that, the, this, to, was, were.
>
> Therefore a search: at risk for diabetes.ti will also find: at risk of diabetes. The distance of one word in between is kept, but the stopword "for" is ignored.
