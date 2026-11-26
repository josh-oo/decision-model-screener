# Evidence for citations

Rule (user, 2026-11-25): every work cited in the paper has a file here, `<bibkey>.md`, that holds the evidence for
each claim we cite it for. The evidence is an **excerpt from the original source**: the relevant sentences, copied
verbatim, with the context they need. No summary, no paraphrase, no edits; mark an omission inside a quote only if
it cannot be avoided, and prefer quoting the full passage.

Format of each file:

```
# <bibkey>

Source: <paper/version, which part (abstract, section, table, page; for code: file, commit, lines)>. Retrieved <date>.

## Supports (our text)

- <file>.tex: "<our sentence that cites it>"

## Excerpts (verbatim)

<location>:

> <verbatim text>
```

- Add or update the file in the same edit that adds the citation or changes the cited claim.
- Quote the original source (the paper, the dataset record, the code). A secondary page is not evidence; if only an
  abstract was available, say "abstract" in Source, and read the full text when the claim goes beyond the abstract.
- Short excerpts only: no full texts or PDFs here (AGENTS.md "Data").

## Status (2026-11-25)

Every key cited in the .tex files has a file here, and every citing sentence is listed in its "Supports" section
with verbatim excerpts. Sentences the source does not fully support are marked `VERDICT: PARTLY | NOT SUPPORTED |
NO ACCESS` under their bullet; list them with `grep -n "VERDICT:" *.md`. Each needs a rewording of our sentence (or,
for NO ACCESS, reading the full text) before submission.

Check: every key in `grep -oh "cite[pt]\?{[^}]*}" ../*.tex` needs `<key>.md` here, with our sentence in "Supports".
