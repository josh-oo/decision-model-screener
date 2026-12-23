"""Why did a review's Boolean search miss a record? Replays the CLEF TAR 2019 Boolean queries (Ovid MEDLINE syntax)
on PubMed and explains, per record, why the query did not retrieve it (paper, appendix "Dense search", paragraph
"Includes outside the Boolean search").

  python boolean_replay.py                      # all 378 Subtask 1 includes outside the Boolean searches
  python boolean_replay.py --records my.tsv     # any TSV with columns review, pmid

Needs the CLEF TAR repository in data/raw/clef_tar (see README, "CLEF TAR") and internet access to NCBI E-utilities
and the NLM MeSH SPARQL endpoint. Set NCBI_API_KEY for 10 instead of 3 requests per second. Everything downloaded is
cached in data/raw/boolean_replay/, so a second run makes no requests. The first run downloads the text of about 41,600
records and makes about 1,000 small requests.

Method. Each query is parsed into a tree. AND / OR / NOT are evaluated locally on the review's universe: its CLEF Boolean
set (the topic's Pids) plus the records to explain. The leaves of the tree are of two kinds:

- Free text (words, phrases, adjN) is matched here on the PubMed record text, by the rules of the Ovid MEDLINE database
  guide (https://ospguides.ovid.com/medline.htm, read 2026-12-23). PubMed has no ? and # wildcards and no wildcards in
  proximity searches, so these parts cannot be translated exactly. $ * : any number of characters; ? none or one; # exactly
  one; "a adj b" next to each other in this order; "a adjN b" at most N-1 words in between, in any order; the guide's
  stop words match any word at their position. Fields: ab = abstract (with section labels) and other abstract; tw = ti
  and ab; kf = words of a keyword; kw = the whole keyword; hw = words of MeSH headings and publication types; mp = all of
  these, original title, substance names and supplementary concepts. Our
  assumptions: a hyphen separates two words, and ":" truncates like $.
- MeSH headings, .pt, .sh, .fs, .xs and the entry-date limit are run on PubMed, on the universe posted to the history
  server: exp X/ -> "X"[mh] OR "D"[pa] for every pharmacological action D in X's subtree; X/ -> "X"[mh:noexp];
  X/ae,po -> "X/adverse effects"[mh:noexp] ...; publication types written as headings -> [pt]; .pt -> [pt]; .sh -> [mh:noexp]; .fs, .xs -> [sh]. Current
  names of headings and subheading codes, and which headings are publication types, are looked up in MeSH and PubMed.

Failure mode per record:
- "wording": the replayed query rejects the record; `lines` names the query lines (concept blocks) that reject it;
- "indexed after the search": the query retrieves it today, but it was completed for MEDLINE after the end of the
  query's entry-date (ed) limit, so it was not in the database when the review was searched (the CLEF Boolean sets
  hold no record completed after that date);
- "retrieved by the replay": retrieved today and indexed before the search; not explained by the query (changes to
  MeSH or PubMed since the search).

Outputs (runs/boolean_replay/): validation.csv (share of each CLEF Boolean set the replay retrieves), records.csv.
"""
import hashlib, json, os, re, time, unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import pandas as pd
import requests

from screener import data

HERE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("SCREENER_DATA", HERE / "data"))
RUNS = Path(os.environ.get("SCREENER_RUNS", HERE / "runs"))
TAR = DATA / "raw/clef_tar/2019-TAR"
TOPICS = TAR / "Task2/Testing/Intervention/topics"
CACHE = DATA / "raw/boolean_replay"
OUT = RUNS / "boolean_replay"
EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
KEY = os.environ.get("NCBI_API_KEY")

PUBMED = {"pt": "pt", "sh": "mh:noexp", "fs": "sh", "xs": "sh"}  # Ovid fields run on PubMed
TEXT = {"ti": ["ti"], "ab": ["ab", "oab"], "tw": ["ti", "ab", "oab"], "kf": ["kw"], "kw": ["kw_phrase"],
        "hw": ["mesh", "pt"], "mp": ["ti", "ab", "oab", "kw", "mesh", "pt", "other"]}  # Ovid field -> record fields
# Ovid MEDLINE database guide, "Stopwords": "the search engine on the fly ignores the stopwords: and, as, for, from, is, of,
# that, the, this, to, was, were. [...] The distance of one word in between is kept"
STOP = set("and, as, for, from, is, of, that, the, this, to, was, were".split(", "))


# ---------------------------------------------------------------- E-utilities with a disk cache
def _get(endpoint, params, post=False, cache=True):
    params = {**params, "db": "pubmed"}
    k = hashlib.sha1(json.dumps([endpoint, sorted(params.items())]).encode()).hexdigest()
    f = CACHE / f"{k}.txt"
    if f.exists() and cache and endpoint != "epost":
        return f.read_text()
    for attempt in range(6):
        time.sleep(0.11 if KEY else 0.35)
        try:
            p = {**params, **({"api_key": KEY} if KEY else {})}
            r = requests.post(EU + endpoint + ".fcgi", data=p, timeout=120) if post else \
                requests.get(EU + endpoint + ".fcgi", params=p, timeout=120)
            if r.status_code == 200 and "API rate limit" not in r.text:
                if cache and endpoint != "epost":
                    f.write_text(r.text)
                return r.text
        except requests.RequestException:
            pass
        time.sleep(2 ** attempt)
    raise RuntimeError(f"E-utilities failed: {endpoint} {params.get('term', '')[:200]}")


class Universe:
    """A PMID set on the history server; leaf queries are run as '#k AND (leaf)'."""

    def __init__(self, pmids):
        self.pmids = sorted(pmids)
        self.warnings = []
        self.webenv = None  # posted when the first answer is not cached

    def post(self):
        x = ET.fromstring(_get("epost", {"id": ",".join(self.pmids)}, post=True))
        self.webenv, self.qk = x.findtext("WebEnv"), x.findtext("QueryKey")

    def search(self, term):
        # cache by (sorted universe, term): the WebEnv changes between runs
        k = hashlib.sha1(("\n".join(self.pmids) + "\n" + term).encode()).hexdigest()
        f = CACHE / f"u_{k}.json"
        if f.exists():
            r = json.loads(f.read_text())
        else:
            if self.webenv is None:
                self.post()
            for attempt in range(6):
                time.sleep(0.11 if KEY else 0.35)
                try:
                    resp = requests.post(EU + "esearch.fcgi", timeout=180, data={
                        "db": "pubmed", "term": f"#{self.qk} AND ({term})", "WebEnv": self.webenv,
                        "usehistory": "y", "retmax": 9999, "retmode": "json", **({"api_key": KEY} if KEY else {})})
                    r = resp.json()["esearchresult"]
                except (requests.RequestException, ValueError, KeyError):
                    time.sleep(2 ** attempt)
                    continue
                msgs = " ".join((r.get("warninglist") or {}).get("outputmessages") or [])
                if "Wrong subquery" in msgs or "Unable to obtain" in msgs:
                    self.post()  # history session expired
                    continue
                if "ERROR" in r or r.get("errorlist") or "count" not in r:
                    time.sleep(2 ** attempt)
                    continue
                break
            else:
                raise RuntimeError(f"esearch failed for {term[:200]}")
            assert int(r["count"]) <= len(self.pmids)
            f.write_text(json.dumps(r))
        w = r.get("warninglist") or {}
        if w.get("quotedphrasesnotfound") or w.get("phrasesignored"):
            self.warnings.append((term, w))
        return set(r.get("idlist", []))


# ---------------------------------------------------------------- MeSH (NLM's data, nothing listed by hand)
def translation(term):
    """How PubMed reads a search term"""
    r = json.loads(_get("esearch", {"term": term, "retmax": 0, "retmode": "json"}))["esearchresult"]
    return r.get("querytranslation", "")


def subheading(code):
    """Two-letter subheading code -> name, e.g. ae -> adverse effects"""
    m = re.fullmatch(r'"([^"]+)"\[MeSH Subheading\]', translation(f"{code}[sh]"))
    assert m, f"unknown subheading {code}"
    return m[1]


def current_heading(name):
    """Current heading for a name that is no MeSH term (any more); None if there is none"""
    m = re.fullmatch(r'"([^"]+)"\[MeSH Terms:noexp\]', translation(f"{name}[mh:noexp]"))
    if m:  # renamed since the search
        return m[1]
    f = CACHE / f"m_{hashlib.sha1(('meshsparql' + name).encode()).hexdigest()}.json"
    if not f.exists():  # Ovid names without commas
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        r = requests.get("https://id.nlm.nih.gov/mesh/sparql", timeout=180, params={"format": "JSON", "query":
            f"""PREFIX meshv: <http://id.nlm.nih.gov/mesh/vocab#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?label FROM <http://id.nlm.nih.gov/mesh> WHERE {{
 ?d a meshv:TopicalDescriptor . ?d rdfs:label ?label .
 FILTER(replace(lcase(str(?label)), "[^a-z0-9]", "") = "{key}") }}"""})
        r.raise_for_status()
        f.write_text(r.text)
    hits = [b["label"]["value"] for b in json.loads(f.read_text())["results"]["bindings"]]
    return hits[0] if hits else None


def sparql(name, body):
    f = CACHE / f"mesh_{name}.json"
    if not f.exists():
        q = "PREFIX meshv: <http://id.nlm.nih.gov/mesh/vocab#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n" + body
        rows = []
        while True:  # the endpoint returns at most 1,000 rows per request
            r = requests.get("https://id.nlm.nih.gov/mesh/sparql", timeout=120,
                                params={"query": q, "format": "JSON", "limit": 1000, "offset": len(rows)})
            r.raise_for_status()
            page = r.json()["results"]["bindings"]
            rows += page
            if len(page) < 1000:
                break
        f.write_text(json.dumps(rows))
    return [(b["label"]["value"], b["t"]["value"].rsplit("/", 1)[1]) for b in json.loads(f.read_text())]


def descriptors(names):
    """MeSH heading or entry term, lower case -> (heading, tree numbers), from NCBI E-utilities (database mesh)"""
    names = sorted(names)
    f = CACHE / f"mesh_entries_{hashlib.sha1('|'.join(names).encode()).hexdigest()}.json"
    if not f.exists():
        post = lambda ep, **d: requests.post(EU + ep, data=dict(db="mesh", retmode="json", **d), timeout=60).json()
        ids = post("esearch.fcgi", term=" OR ".join(f'"{n}"[MESH]' for n in names), retmax=1000)["esearchresult"]["idlist"]
        f.write_text(json.dumps(post("esummary.fcgi", id=",".join(ids))["result"]))
    res = json.loads(f.read_text())
    ds = [res[u] for u in res["uids"] if res[u]["ds_recordtype"] == "descriptor"]
    entry = lambda d: (d["ds_meshterms"][0], [x["treenum"] for x in d["ds_idxlinks"]])
    out = {t.lower(): entry(d) for d in ds for t in d["ds_meshterms"]}
    return {**out, **{d["ds_meshterms"][0].lower(): entry(d) for d in ds}}  # a heading wins over an entry term


HEADING = {}  # name in the queries, lower case -> (heading, is publication type, pharmacological actions in its subtree)


def load_headings(trees):
    """Resolves every heading of the queries. Publication types are the headings of MeSH branch V. Pharmacological actions:
    the descriptors in the heading's subtree (itself included) that are used as such. PubMed's [mh] explosion leaves out
    records that carry such a descriptor only as a pharmacological action (e.g. prednisolone -> Glucocorticoids under
    Adrenal Cortex Hormones); CLEF's sets contain them."""
    names = {clean(x) for t in trees for x in mesh_leaves(t)}
    found = descriptors(names)
    current = {n: current_heading(n) for n in sorted(names - set(found))}
    unknown = sorted(n for n, c in current.items() if not c)
    if unknown:
        print("not in MeSH, retrieves nothing:", unknown)
        HEADING.update({n: None for n in unknown})
        current = {n: c for n, c in current.items() if c}
    if current:
        again = descriptors({c.lower() for c in current.values()})
        found.update({n: again[c.lower()] for n, c in current.items()})
        print("resolved to the current heading:", {n: found[n][0] for n in current})
    actions = sparql("pa_actions", """SELECT DISTINCT ?label ?t FROM <http://id.nlm.nih.gov/mesh> WHERE {
 ?x meshv:pharmacologicalAction ?d . ?d rdfs:label ?label . ?d meshv:treeNumber ?t } ORDER BY ?label ?t""")
    for n in names - set(unknown):
        heading, numbers = found[n]
        below = sorted({l for l, t in actions if any(t == r or t.startswith(r + ".") for r in numbers)})
        HEADING[n] = heading, all(r.startswith("V") for r in numbers), below


def clean(x):
    return x[1].strip().strip('"').lower()


def mesh_leaves(x):
    if x[0] == "mesh":
        return [x]
    if x[0] in ("or", "and"):
        return [z for y in x[1] for z in mesh_leaves(y)]
    return mesh_leaves(x[1]) + mesh_leaves(x[2]) if x[0] == "not" else []


# ---------------------------------------------------------------- Ovid parser
TOK = re.compile(r'\s*(?:(?P<lp>\()|(?P<rp>\))|"(?P<q>[^"]*)"|(?P<field>\.(?:[a-z]{2})(?:,[a-z]{2})*\.?)(?=[\s)]|$)'
                 r'|(?P<slash>/(?:[a-z]{2}(?:,\s*[a-z]{2})*)?)|(?P<word>[^\s()"/.]+))')


def tokenize(s):
    out, i = [], 0
    while i < len(s):
        m = TOK.match(s, i)
        if not m or m.end() == i:
            if s[i:].strip() == "":
                break
            raise ValueError(f"cannot tokenize at {s[i:]!r}")
        i = m.end()
        k = m.lastgroup
        v = m.group(k)
        if k == "word":
            lw = v.lower()
            if lw in ("or", "and", "not"):
                out.append(("op", lw))
            elif re.fullmatch(r"adj\d*", lw):
                out.append(("adj", int(lw[3:]) if lw[3:] else 0))
            elif lw == "exp":
                out.append(("exp", None))
            elif v.isdigit():
                out.append(("ref", int(v)))
            else:
                out.append(("w", v))
        elif k == "q":
            out.append(("w", v))
        elif k == "field":
            out.append(("field", tuple(v.strip(".").split(","))))
        elif k == "slash":
            out.append(("slash", tuple(x.strip() for x in v[1:].split(",") if x.strip())))
        else:
            out.append((k, None))
    return out


class P:
    def __init__(self, toks):
        self.t, self.i = toks, 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else (None, None)

    def eat(self):
        self.i += 1
        return self.t[self.i - 1]

    def expr(self):  # or-level
        xs = [self.andx()]
        while self.peek() == ("op", "or"):
            self.eat()
            xs.append(self.andx())
        return xs[0] if len(xs) == 1 else ("or", xs)

    def andx(self):  # and / not, left to right
        x = self.adjx()
        while self.peek()[0] == "op" and self.peek()[1] in ("and", "not"):
            op = self.eat()[1]
            y = self.adjx()
            x = ("and", [x, y]) if op == "and" else ("not", x, y)
        return x

    def adjx(self):
        x = self.prim()
        while self.peek()[0] == "adj":
            n = self.eat()[1]
            x = ("adj", n, x, self.prim())
        return x

    def prim(self):
        k, v = self.peek()
        if k == "lp":
            self.eat()
            x = self.expr()
            assert self.eat()[0] == "rp"
            if self.peek()[0] == "field":
                x = setfield(x, self.eat()[1])
            return x
        if k == "ref":
            self.eat()
            return ("ref", v)
        exp = False
        if k == "exp":
            self.eat()
            exp = True
        words = []
        while self.peek()[0] == "w":
            words.append(self.eat()[1])
        if not words:
            raise ValueError(f"unexpected token {self.peek()}")
        k, v = self.peek()
        if k == "slash":
            self.eat()
            return ("mesh", " ".join(words), exp, v)
        assert not exp
        f = None
        if k == "field":
            self.eat()
            f = v
        return ("term", " ".join(words), f)


def setfield(x, f):
    if x[0] == "term":
        return x if x[2] else ("term", x[1], f)
    if x[0] in ("or", "and"):
        return (x[0], [setfield(y, f) for y in x[1]])
    if x[0] == "not":
        return ("not", setfield(x[1], f), setfield(x[2], f))
    if x[0] == "adj":
        return ("adj", x[1], setfield(x[2], f), setfield(x[3], f))
    return x


def parse_query(text):
    """Ovid query text -> {line number: tree}, last line number."""
    lines = [l.strip() for l in text.strip().splitlines() if l.strip()]
    tree = {}
    for n, l in enumerate(lines, 1):
        l = re.sub(r"\s*\[[^\]]*\]\s*$", "", l)
        m = re.match(r'limit (\d+) to ed\s*=\s*"(\d{8})-(\d{8})"', l)
        if m:
            d = lambda s: f"{s[:4]}/{s[4:6]}/{s[6:]}"
            tree[n] = ("and", [("ref", int(m[1])), ("date", d(m[2]), d(m[3]))])
            continue
        m = re.match(r"limit (\d+) to \(humans and clinical trial/all\)", l)
        if m:
            tree[n] = ("and", [("ref", int(m[1])), ("mesh", "humans", False, ()), ("term", "clinical trial", ("pt",))])
            continue
        m = re.match(r"(or|and)/(\d+)-(\d+)$", l)
        if m:
            tree[n] = (m[1], [("ref", i) for i in range(int(m[2]), int(m[3]) + 1)])
            continue
        p = P(tokenize(l))
        tree[n] = p.expr()
        assert p.i == len(p.t), f"line {n}: trailing tokens {p.t[p.i:]}"
    return tree, len(lines)


# ---------------------------------------------------------------- record text
def parse(article):
    txt = lambda path: ["".join(e.itertext()) for e in article.findall(path)]
    labelled = lambda path: [" ".join(f"{e.get('Label') or ''} {''.join(e.itertext())}" for e in article.findall(path))]
    c = "MedlineCitation/"
    return dict(pmid=article.findtext(c + "PMID"), ti=txt(c + "Article/ArticleTitle"),
                ab=labelled(c + "Article/Abstract/AbstractText"), oab=labelled(c + "OtherAbstract/AbstractText"),
                kw=txt(c + "KeywordList/Keyword"),
                pt=txt(c + "Article/PublicationTypeList/PublicationType"),
                mesh=txt(c + "MeshHeadingList/MeshHeading/DescriptorName")
                + txt(c + "MeshHeadingList/MeshHeading/QualifierName"),
                other=txt(c + "Article/VernacularTitle") + txt(c + "ChemicalList/Chemical/NameOfSubstance")
                + txt(c + "SupplMeshList/SupplMeshName"))


def texts(pmids):
    """Searchable text of the records, by field; downloaded once into records.jsonl."""
    f = CACHE / "records.jsonl"
    have = {r["pmid"]: r for r in map(json.loads, f.open())} if f.exists() else {}
    todo = sorted(set(pmids) - set(have))
    if todo:
        print(f"downloading {len(todo):,} records from PubMed", flush=True)
    with f.open("a") as out:
        for i in range(0, len(todo), 200):
            xml = _get("efetch", {"id": ",".join(todo[i:i + 200]), "retmode": "xml"}, post=True, cache=False)
            for r in map(parse, ET.fromstring(xml).findall("PubmedArticle")):
                have[r["pmid"]] = r
                out.write(json.dumps(r) + "\n")
    return have


# ---------------------------------------------------------------- word matching
def words(s, wild=""):
    s = "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))
    return re.findall(rf"(?:[^\W_]|[{re.escape(wild)}])+" if wild else r"[^\W_]+", s)


class Index:
    """word -> {(pmid, field, segment): positions}"""

    def __init__(self, records):
        self.post, self.memo, self.end = defaultdict(lambda: defaultdict(list)), {}, {}
        for r in records:
            for field in ("ti", "ab", "oab", "kw", "mesh", "other", "pt"):
                for s, seg in enumerate(r[field]):
                    self.end[r["pmid"], field, s] = len(words(seg)) - 1
                    for i, w in enumerate(words(seg)):
                        self.post[w][r["pmid"], field, s].append(i)

    def word(self, pattern):
        if pattern not in self.memo:
            rx = re.compile("".join({"*": r"\w*", "?": r"\w?", "#": r"\w"}.get(c, re.escape(c)) for c in pattern))
            out = self.memo[pattern] = defaultdict(set)
            for w in ([pattern] if pattern.isalnum() else [w for w in self.post if rx.fullmatch(w)]):
                for k, pos in self.post.get(w, {}).items():
                    out[k] |= {(i, i) for i in pos}
        return self.memo[pattern]

    def spans(self, x):
        """{(pmid, field, segment): {(first word, last word)}} of a term / or / adj subtree"""
        if x[0] == "term":
            fields = {f for t in (x[2] or ("mp",)) for f in TEXT[t]}
            ws = words(x[1].replace("$", "*").replace(":", "*"), wild="*?#")
            keep = [i for i, w in enumerate(ws) if w not in STOP]  # a stop word matches any word at its position
            assert keep and keep[0] == 0 and keep[-1] == len(ws) - 1, f"stop word at the edge of {x[1]}"
            out = self.word(ws[0])
            for a, b in zip(keep, keep[1:]):
                out = join(out, self.word(ws[b]), 0, b - a)
            full = {k: {s for s in v if s == (0, self.end[k])} for k, v in out.items()
                    if k[1] == "kw" and "kw_phrase" in fields}  # .kw: the whole keyword
            return {**{k: v for k, v in out.items() if k[1] in fields}, **{k: v for k, v in full.items() if v}}
        if x[0] == "or":
            out = defaultdict(set)
            for y in x[1]:
                for k, v in self.spans(y).items():
                    out[k] |= v
            return out
        if x[0] == "adj":
            return join(self.spans(x[2]), self.spans(x[3]), x[1])
        raise ValueError(x)


def join(a, b, n, gap=1):
    """n = 0: b starts `gap` words after a ends; n > 0: Ovid adjN, any order"""
    out = {}
    for k in a.keys() & b.keys():
        if n == 0:
            s = {(p[0], q[1]) for p in a[k] for q in b[k] if q[0] - p[1] == gap}
        else:
            s = {(p[0], q[1]) for p in a[k] for q in b[k] if 1 <= q[0] - p[1] <= n} | \
                {(q[0], p[1]) for p in a[k] for q in b[k] if 1 <= p[0] - q[1] <= n}
        if s:
            out[k] = s
    return out


def is_text(x):
    if x[0] == "term":
        return set(x[2] or ("mp",)) <= set(TEXT)
    return x[0] == "adj"


# ---------------------------------------------------------------- PubMed queries of the other leaves
def leaf_q(x):
    if x[0] == "date":
        return f'"{x[1]}"[edat] : "{x[2]}"[edat]'
    if x[0] == "term":
        assert set(x[2]) <= set(PUBMED), f"text and PubMed fields mixed: {x}"
        w = x[1].replace("$", "*").replace(":", "*").lower()
        return " OR ".join(f'"{subheading(w) if f in ("fs", "xs") and len(w) == 2 else w}"[{PUBMED[f]}]' for f in x[2])
    if HEADING[clean(x)] is None:
        return None
    heading, is_pubtype, actions = HEADING[clean(x)]
    if is_pubtype:
        return f'"{heading}"[pt]'
    tag = "mh" if x[2] else "mh:noexp"
    if x[3]:
        return " OR ".join(f'"{heading}/{subheading(s)}"[{tag}]' for s in x[3])
    if x[2]:  # explode
        return " OR ".join([f'"{heading}"[mh]'] + [f'"{d}"[pa]' for d in actions])
    return f'"{heading}"[{tag}]'


# ---------------------------------------------------------------- local evaluation
class Evaluator:
    def __init__(self, tree, U, index):
        self.tree, self.U, self.index, self.memo = tree, U, index, {}

    def leafset(self, x):
        key = repr(x)
        if key not in self.memo:
            if is_text(x):
                self.memo[key] = {k[0] for k in self.index.spans(x)}
            else:
                q = leaf_q(x)
                self.memo[key] = self.U.search(q) if q else set()
        return self.memo[key]

    def ev(self, x):
        k = x[0]
        if k == "ref":
            return self.ev(self.tree[x[1]])
        if k == "or":
            return set().union(*[self.ev(y) for y in x[1]])
        if k == "and":
            s = self.ev(x[1][0])
            for y in x[1][1:]:
                s = s & self.ev(y)
            return s
        if k == "not":
            return self.ev(x[1]) - self.ev(x[2])
        return self.leafset(x)

    def explain(self, x, p, line):
        """Blocks (line numbers) that reject record p; x is the subtree of `line`."""
        k = x[0]
        if k == "ref":
            return self.explain(self.tree[x[1]], p, x[1])
        if k == "and":
            return [b for y in x[1] if p not in self.ev(y) for b in self.explain(y, p, line)]
        if k == "not":
            if p not in self.ev(x[1]):
                return self.explain(x[1], p, line)
            return [("NOT", line)]
        if k == "date":
            return [("date", line)]
        first = self.tree[x[1][0][1]] if k == "or" and x[1][0][0] == "ref" else None
        only_refs = lambda y: y[0] == "ref" or (y[0] == "and" and all(only_refs(z) for z in y[1]))
        if first is not None and first[0] == "and" and only_refs(first):
            # an OR of complete search paths (e.g. efficacy OR adverse events): explain the first, main path
            return self.explain(x[1][0], p, x[1][0][1])
        return [("block", line)]


# ---------------------------------------------------------------- PubMed record facts for the missed records
def facts(pmids):
    out = {}
    pm = sorted(pmids)
    for i in range(0, len(pm), 200):
        x = ET.fromstring(_get("efetch", {"id": ",".join(pm[i:i + 200]), "retmode": "xml"}, post=True))
        for a in x.findall("PubmedArticle"):
            mc = a.find("MedlineCitation")
            pid = mc.findtext("PMID")
            dc = mc.find("DateCompleted")
            ent = [h for h in a.findall("PubmedData/History/PubMedPubDate") if h.get("PubStatus") == "entrez"]
            ymd = lambda e: f"{e.findtext('Year')}/{int(e.findtext('Month')):02d}/{int(e.findtext('Day')):02d}" if e is not None else None
            out[pid] = dict(status=mc.get("Status"), indexing=mc.get("IndexingMethod"),
                            completed=ymd(dc), entrez=ymd(ent[0]) if ent else None,
                            has_abstract=mc.find("Article/Abstract") is not None,
                            n_mesh=len(mc.findall("MeshHeadingList/MeshHeading")),
                            pubtypes="; ".join(t.text for t in mc.findall("Article/PublicationTypeList/PublicationType")))
    return out


def topic(rid):
    t = (TOPICS / rid).read_text()
    q = t.split("Query:", 1)[1].split("Pids:", 1)[0]
    pids = re.findall(r"\d+", t.split("Pids:", 1)[1])
    return q, pids


def end_date(query):
    m = re.search(r'ed\s*=\s*"\d{8}-(\d{8})"', query)
    return f"{m[1][:4]}/{m[1][4:6]}/{m[1][6:]}" if m else None


def missed_includes():
    """Abstract-level includes of the Subtask 1 test labels that are not in the review's Boolean set (Subtask 2)."""
    subtask1 = lambda level: {k for k, v in data.qrels(
        TAR / f"Task1/Testing/Intervention/qrels/task1.test.{level}.intervention.2019.qrels").items() if v}
    boolean = set(data.qrels(TAR / "Task2/Testing/Intervention/qrels/full.test.intervention.abs.2019.qrels"))
    content = subtask1("content")
    return pd.DataFrame([dict(review=r, pmid=p, level="content" if (r, p) in content else "abstract")
                         for r, p in sorted(subtask1("abs") - boolean)])


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", help="TSV with columns review, pmid (default: the missed Subtask 1 includes)")
    args = ap.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    recs = pd.read_csv(args.records, sep="\t", dtype={"pmid": str}) if args.records else missed_includes()
    topics = {rid: topic(rid) for rid in sorted(p.name for p in TOPICS.iterdir() if p.name.startswith("CD"))}
    T = texts({p for _, pids in topics.values() for p in pids} | set(recs[recs.review.isin(topics)].pmid))
    load_headings([t for q, _ in topics.values() for t in parse_query(q)[0].values()])
    val, rows = [], []
    for rid, (q, pids) in topics.items():  # validate on every topic
        tree, last = parse_query(q)
        miss = sorted(set(recs[recs.review == rid].pmid) - set(pids))
        U = Universe(set(pids) | set(miss))
        ev = Evaluator(tree, U, Index([T[p] for p in U.pmids if p in T]))
        final = ev.ev(("ref", last))
        val.append(dict(review=rid, clef=len(pids), retrieved=len(final & set(pids)),
                        recall=round(len(final & set(pids)) / len(pids), 4)))
        print(f"{rid}: replay retrieves {val[-1]['recall']:.1%} of the CLEF Boolean set; {len(miss)} records to explain",
              flush=True)
        for p in miss:
            lines = [] if p in final else sorted({l for _, l in ev.explain(("ref", last), p, last)})
            rows.append(dict(review=rid, pmid=p, retrieved=p in final, lines=";".join(map(str, lines)),
                             end=end_date(q)))
    v, m = pd.DataFrame(val), pd.DataFrame(rows)
    f = pd.DataFrame([dict(pmid=k, **x) for k, x in facts(set(m.pmid)).items()])
    m = m.merge(f, on="pmid", how="left")
    late = m.completed.notna() & (m.completed > m.end)
    m["mode"] = ["wording" if not r else "indexed after the search" if l else "retrieved by the replay"
                 for r, l in zip(m.retrieved, late)]
    m = recs.merge(m, on=["review", "pmid"], how="right")
    v.to_csv(OUT / "validation.csv", index=False)
    m.to_csv(OUT / "records.csv", index=False)
    print(f"\nreplay retrieves {v.retrieved.sum() / v.clef.sum():.1%} of the CLEF Boolean sets "
          f"({v.retrieved.sum():,} of {v.clef.sum():,}); reviews below 97%: {v[v.recall < 0.97].review.tolist()}")
    print(m["mode"].value_counts().to_string())


if __name__ == "__main__":
    main()
