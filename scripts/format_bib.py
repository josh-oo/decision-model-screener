"""Rewrite a .bib file in the layout of a Zotero BibTeX export.

Usage: python scripts/format_bib.py [paper/latex/custom.bib] [--check]

Citation keys, entry order and % comments between entries are kept. No metadata is looked up or invented.
Per entry: tab-indented `field = {value},` lines in Zotero's field order, authors as "Last, First", months as BibTeX
macros, page ranges with "--", bare DOIs, and capitals protected in titles. Running it twice changes nothing.
--check writes nothing and exits with 1 if the file is not formatted.
"""
import argparse
import re
import sys
from pathlib import Path

ORDER = ("title shorttitle volume copyright isbn issn url doi abstract language number urldate journal booktitle "
         "publisher author editor month year note howpublished eprint archiveprefix primaryclass keywords series "
         "address pages").split()
CASE = {"archiveprefix": "archivePrefix", "primaryclass": "primaryClass"}
# publisher extras that Zotero does not export and the ACL style does not print
DROP = {"numpages", "articleno", "location"}
# electronic article numbers: Zotero stores them as pages
ARTICLE_NUMBER = ("article-number", "elocation-id")
MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
# names with only a first capital, which the style would lowercase in article titles
PROPER_NAMES = {"Jev", "Qwen"}


def read_value(s, i):
    """Read one field value at s[i]; return (value, position after it)."""
    if s[i] not in '{"':
        m = re.compile(r"[^\s,}]+").match(s, i)
        return m[0], m.end()
    quoted, depth, j = s[i] == '"', 0, i + 1
    while True:
        c = s[j]
        if c == "\\":
            j += 1
        elif depth == 0 and c == ('"' if quoted else "}"):
            return s[i + 1:j], j + 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        j += 1


def parse(s):
    """Yield ("text", str) for what stands between entries and ("entry", type, key, fields)."""
    entry = re.compile(r"^[ \t]*@(\w+)\s*\{\s*([^,\s]+)\s*,", re.M)
    pos = 0
    while m := entry.search(s, pos):
        yield "text", s[pos:m.start()]
        i, fields = m.end(), {}
        while True:
            i = re.compile(r"[\s,]*").match(s, i).end()
            if s[i] == "}":
                break
            f = re.compile(r"([\w-]+)\s*=\s*").match(s, i)
            if not f:
                sys.exit(f"{m[2]}: cannot parse at {s[i:i + 60]!r}")
            name = f[1].lower()
            if name in fields:
                sys.exit(f"{m[2]}: field {name} appears twice")
            fields[name], i = read_value(s, f.end())
            if not re.compile(r"\s*[,}]").match(s, i):
                sys.exit(f"{m[2]}: unexpected text after field {name}")
        yield "entry", m[1].lower(), m[2], fields
        pos = i + 1
    yield "text", s[pos:]


def last_first(name):
    """Rens van de Schoot -> van de Schoot, Rens; names with a comma or in braces stay."""
    parts = name.split()
    if "," in name or "{" in name or len(parts) < 2:
        return name
    k = len(parts) - 1
    while k > 1 and parts[k - 1].islower():
        k -= 1
    return " ".join(parts[k:]) + ", " + " ".join(parts[:k])


def protect_capitals(title):
    """Brace words with a capital after the first letter (GPT, PubMed) unless they already are in braces."""
    out, depth = [], 0
    for token in re.findall(r"\\.|[{}]|\w+|[^\w{}\\]+", title):
        depth += (token == "{") - (token == "}")
        inner_capital = token[0].isalnum() and token[1:] != token[1:].lower()
        out.append("{%s}" % token if depth == 0 and (inner_capital or token in PROPER_NAMES) else token)
    return "".join(out)


def clean(name, value):
    if name == "abstract":
        value = re.sub(r"</?(?:em|strong|i|b|p|sub|sup|br)\s*/?>", "", value)
    value = " ".join(value.split())
    if name in ("abstract", "title", "booktitle", "journal", "publisher", "keywords"):
        value = re.sub(r"(?<!\\)([%&#])", r"\\\1", value)
    if name in ("author", "editor"):
        value = " and ".join(last_first(n) for n in value.split(" and "))
    elif name == "title":
        value = protect_capitals(value)
    elif name == "booktitle":  # {A}ssociation -> Association; the style never changes the case here
        value = re.sub(r"\{([A-Z])\}(?=[a-z])", r"\1", value)
    elif name == "pages":
        value = re.sub(r"^(\w+)\s*[-–—]+\s*(\w+)$", r"\1--\2", value)
    elif name == "doi":
        value = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", value)
    elif name == "month":
        value = MONTHS[int(value) - 1] if value.isdigit() else value.lower()[:3]
    return value


def format_entry(kind, key, fields):
    fields = dict(fields)
    for n in ARTICLE_NUMBER:
        if n in fields:
            number = fields.pop(n)
            if not fields.get("doi", "").endswith("/" + number):  # medRxiv repeats the DOI here
                fields.setdefault("pages", number)
    if fields.get("eprint", "").startswith("http"):  # link to the publisher's PDF, not an eprint id
        del fields["eprint"]
    names = [n for n in fields if n not in DROP]
    names.sort(key=lambda n: ORDER.index(n) if n in ORDER else len(ORDER))
    lines = [f"@{kind}{{{key},"]
    for n in names:
        v = clean(n, fields[n])
        lines.append(f"\t{CASE.get(n, n)} = {v if n == 'month' else '{' + v + '}'},")
    return "\n".join(lines + ["}"])


def format_bib(s):
    blocks, comment = [], ""
    for item in parse(s):
        if item[0] == "text":
            comment = item[1].strip()
        else:
            blocks.append((comment + "\n" if comment else "") + format_entry(*item[1:]))
    return "\n\n".join(blocks + ([comment] if comment else [])) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("bib", nargs="?", default="paper/latex/custom.bib")
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    path = Path(a.bib)
    old = path.read_text(encoding="utf-8")
    new = format_bib(old)
    if format_bib(new) != new:
        sys.exit("formatting is not stable, nothing written")
    if a.check:
        sys.exit(int(old != new))
    path.write_text(new, encoding="utf-8")
    print(f"{path}: {sum(i[0] == 'entry' for i in parse(new))} entries, {'changed' if old != new else 'unchanged'}")
