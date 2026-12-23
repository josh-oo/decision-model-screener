"""Boolean replay with local word matching, compared with the former release script (FINDINGS 94).

  .venv/bin/python scripts/boolean_replay_regex.py

Former method: scripts/boolean_replay_pubmed.py (release/boolean_replay.py before 2026-12-23), every query part translated
to PubMed syntax. release/boolean_replay.py now is the last step below (ovid). Same queries, records and failure modes.
Free-text parts (words, phrases, adjN) are matched on the record text instead of on PubMed; MeSH headings, .pt, .sh, .fs,
.xs and the date limit still come from PubMed (cached answers in data/raw/boolean_replay/).

Ovid rules: * $ : = any number of characters, ? = 0 or 1, # = exactly 1; words are runs of letters and digits (a hyphen
separates words), case and accents ignored; "a adj b" = next to each other in this order; "a adjN b" = at most N-1
words in between, any order; both sides in the same field (and the same heading or keyword).
Rules follow the Ovid MEDLINE database guide (https://ospguides.ovid.com/medline.htm, read 2026-12-23), not the recall on
the CLEF sets; that recall is only the check. ab includes OtherAbstract; tw = ti, ab; the section
labels of structured abstracts are part of the abstract; kf = words of a keyword; kw =
the whole keyword; hw = words of MeSH headings and publication types; mp = all of these, original title, substances and
supplementary concepts; the guide's stop words match any word at their position.
Steps, one change each: old = the former release script; mesh_fix = MeSH headings in their official spelling for the
pharmacological-action lookup (the NLM endpoint is case-sensitive); pubmed_fields = also local matching, on the fields PubMed searches for the old script's tags, so
only the word matching changes; ovid = also the documented Ovid fields.

Record text: local PubMed baseline 2026 (data/raw/pubmed_baseline/), records not in it from E-utilities.
Outputs (results/boolean_replay/regex/): validation.csv, records.csv, leaves.csv (free-text leaves, old
against ovid).
"""
import gzip, json, re, sys, time, unicodedata
import xml.etree.ElementTree as ET
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "release"))
import boolean_replay_pubmed as br  # noqa: E402

br.TAR = ROOT / "release/data/raw/clef_tar/2019-TAR"
br.TOPICS = br.TAR / "Task2/Testing/Intervention/topics"
br.CACHE = ROOT / "data/raw/boolean_replay"
OLD = ROOT / "results/boolean_replay/subtask1_all"
OUT = ROOT / "results/boolean_replay/regex"
TEXT = ROOT / "data/processed/boolean_replay_text.jsonl"
BASELINE = ROOT / "data/raw/pubmed_baseline"

OVID = {"ti": ["ti"], "ab": ["ab", "oab"], "tw": ["ti", "ab", "oab"], "kf": ["kw"], "kw": ["kw_phrase"],
        "hw": ["mesh", "pt"], "mp": ["ti", "ab", "oab", "kw", "mesh", "pt", "other"]}
TIAB = ["ti", "ab", "oab", "kw"]  # what PubMed's [tiab] searches
CONFIGS = {  # Ovid field -> record fields
    "pubmed_fields": {**OVID, "ab": TIAB, "tw": TIAB, "kw": ["kw"], "hw": ["mesh"]},
    "ovid": OVID}
STOP = {"and", "as", "for", "from", "is", "of", "that", "the", "this", "to", "was", "were"}  # Ovid MEDLINE guide


# ---------------------------------------------------------------- record text
def parse(article):
    txt = lambda path: ["".join(e.itertext()) for e in article.findall(path)]
    labelled = lambda path: [" ".join(f"{e.get('Label') or ''} {''.join(e.itertext())}" for e in article.findall(path))]
    c = "MedlineCitation/"
    return dict(pmid=article.findtext(c + "PMID"), ti=txt(c + "Article/ArticleTitle"),
                ab=labelled(c + "Article/Abstract/AbstractText"), oab=labelled(c + "OtherAbstract/AbstractText"), kw=txt(c + "KeywordList/Keyword"),
                pt=txt(c + "Article/PublicationTypeList/PublicationType"),
                mesh=txt(c + "MeshHeadingList/MeshHeading/DescriptorName")
                + txt(c + "MeshHeadingList/MeshHeading/QualifierName"),
                other=txt(c + "Article/VernacularTitle") + txt(c + "ChemicalList/Chemical/NameOfSubstance")
                + txt(c + "SupplMeshList/SupplMeshName"))


def scan(path):
    out = {}
    for a in re.findall(rb"<PubmedArticle>.*?</PubmedArticle>", gzip.open(path).read(), re.S):
        if re.search(rb"<PMID[^>]*>(\d+)<", a)[1].decode() in WANT:  # the first PMID is the record's own
            r = parse(ET.fromstring(a))
            out[r["pmid"]] = r
    return out


def init(want):
    global WANT
    WANT = want


def texts(want):
    if not TEXT.exists():
        have = {}
        files = sorted(BASELINE.glob("*.xml.gz"))
        with Pool(40, init, (want,)) as p:
            for i, d in enumerate(p.imap(scan, files), 1):  # file order: later files override
                have.update(d)
                if i % 200 == 0:
                    print(f"  {i}/{len(files)} files, {len(have):,} of {len(want):,} records", flush=True)
        rest = sorted(want - set(have))
        print(f"{len(have):,} records from the baseline, {len(rest)} from E-utilities", flush=True)
        for i in range(0, len(rest), 200):
            x = ET.fromstring(br._get("efetch", {"id": ",".join(rest[i:i + 200]), "retmode": "xml"}, post=True))
            have.update({r["pmid"]: r for r in map(parse, x.findall("PubmedArticle"))})
        tmp = TEXT.with_suffix(".tmp")
        tmp.write_text("".join(json.dumps(r) + "\n" for r in have.values()))
        tmp.rename(TEXT)
    return {r["pmid"]: r for r in map(json.loads, TEXT.open())}


# ---------------------------------------------------------------- word matching
def words(s, wild=""):
    s = "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))
    return re.findall(rf"(?:[^\W_]|[{re.escape(wild)}])+" if wild else r"[^\W_]+", s)


class Index:
    """word -> {(pmid, field, segment): positions}"""

    def __init__(self, records):
        self.post, self.fields, self.memo, self.end = defaultdict(lambda: defaultdict(list)), OVID, {}, {}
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
            fields = {f for t in (x[2] or ("mp",)) for f in self.fields[t]}
            ws = words(x[1].replace("$", "*").replace(":", "*"), wild="*?#")
            keep = [i for i, w in enumerate(ws) if w not in STOP]  # a stop word matches any word at its position
            assert keep and keep[0] == 0 and keep[-1] == len(ws) - 1, f"stop word at the edge of {x[1]}"
            out = self.word(ws[0])
            for a, b in zip(keep, keep[1:]):
                out = join(out, self.word(ws[b]), 0, b - a)
            full = {k: {s for s in v if s == (0, self.end[k])} for k, v in out.items()
                    if k[1] == "kw" and "kw_phrase" in fields and "kw" not in fields}  # .kw: the whole keyword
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
        return set(x[2] or ("mp",)) <= set(OVID)
    return x[0] == "adj"


class Evaluator(br.Evaluator):
    def __init__(self, tree, U, index, fields):
        super().__init__(tree, U)
        self.index, self.fields = index, fields

    def leafset(self, x):
        if not is_text(x):
            return super().leafset(x)
        if repr(x) not in self.memo:
            self.index.fields = self.fields
            self.memo[repr(x)] = {k[0] for k in self.index.spans(x)}
        return self.memo[repr(x)]


class Universe(br.Universe):
    """Posts to the history server only when an answer is not cached."""

    def post(self):
        self.webenv = self.qk = None

    def search(self, term):
        k = br.hashlib.sha1(("\n".join(self.pmids) + "\n" + term).encode()).hexdigest()
        if self.webenv is None and not (br.CACHE / f"u_{k}.json").exists():
            super().post()
        return super().search(term)


PA = {}  # MeSH heading in the queries, lower case -> pharmacological actions in its subtree
_pa = br.pa_descendants


def pa_fixed(name):
    """The NLM endpoint is case-sensitive: 'ANTIDEPRESSIVE AGENTS' finds nothing in the release script."""
    return PA[name.lower()]


def sparql(name, body):
    f = br.CACHE / f"mesh_{name}.json"
    if not f.exists():
        q = "PREFIX meshv: <http://id.nlm.nih.gov/mesh/vocab#>\nPREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n" + body
        rows = []
        while True:  # the endpoint returns at most 1,000 rows per request
            r = br.requests.get("https://id.nlm.nih.gov/mesh/sparql", timeout=120,
                                params={"query": q, "format": "JSON", "limit": 1000, "offset": len(rows)})
            r.raise_for_status()
            page = r.json()["results"]["bindings"]
            rows += page
            if len(page) < 1000:
                break
        f.write_text(json.dumps(rows))
    return [(b["label"]["value"], b["t"]["value"].rsplit("/", 1)[1]) for b in json.loads(f.read_text())]


def tree_numbers(names):
    """MeSH heading -> tree numbers (NCBI E-utilities, database mesh)"""
    f = br.CACHE / f"mesh_trees_{br.hashlib.sha1('|'.join(names).encode()).hexdigest()}.json"
    if not f.exists():
        post = lambda ep, **d: br.requests.post(br.EU + ep, data=dict(db="mesh", retmode="json", **d), timeout=60).json()
        ids = post("esearch.fcgi", term=" OR ".join(f'"{n}"[MESH]' for n in names), retmax=1000)["esearchresult"]["idlist"]
        f.write_text(json.dumps(post("esummary.fcgi", id=",".join(ids))["result"]))
    res = json.loads(f.read_text())
    return {d["ds_meshterms"][0].lower(): [x["treenum"] for x in d["ds_idxlinks"]]
            for d in (res[u] for u in res["uids"]) if d["ds_recordtype"] == "descriptor"}


def load_pa(names):
    """Same answer as br.pa_descendants for the official spelling, from two bulk requests."""
    names = sorted({n.lower() for n in names})
    actions = sparql("pa_actions", """SELECT DISTINCT ?label ?t FROM <http://id.nlm.nih.gov/mesh> WHERE {
 ?x meshv:pharmacologicalAction ?d . ?d rdfs:label ?label . ?d meshv:treeNumber ?t } ORDER BY ?label ?t""")
    trees = tree_numbers(names)
    print("headings without a tree number:", sorted(set(names) - set(trees)))
    for n in names:
        PA[n] = sorted({l for l, t in actions if any(t == r or t.startswith(r + ".") for r in trees.get(n, []))})
    checked = 0
    for n, want in PA.items():  # non-empty single lookups of the release script (its empty ones may be the case error)
        for spelling in {n, *(k for k in {l for l, _ in actions} | set(br.MESH.values()) if k and k.lower() == n)}:
            f = br.CACHE / f"pa_{br.hashlib.sha1(('pa' + spelling).encode()).hexdigest()}.json"
            old = sorted({b["label"]["value"] for b in json.loads(f.read_text())["results"]["bindings"]}) if f.exists() else []
            if old:
                assert old == want, (n, old, want)
                checked += 1
    print(f"{len(names)} exploded headings, {sum(map(bool, PA.values()))} with pharmacological actions; "
          f"{checked} non-empty single lookups, all equal", flush=True)


def mesh_leaves(x):
    if x[0] == "mesh":
        return [x]
    if x[0] in ("or", "and"):
        return [z for y in x[1] for z in mesh_leaves(y)]
    return mesh_leaves(x[1]) + mesh_leaves(x[2]) if x[0] == "not" else []


def prefetch(rid, q, pool):
    """All PubMed / NLM requests of the case fix, one after the other (rate limit), before the parallel part."""
    tree, _ = br.parse_query(q)
    e = br.Evaluator(tree, Universe(pool))
    for x in {repr(y): y for t in tree.values() for y in mesh_leaves(t)}.values():
        for attempt in range(6):
            try:
                e.leafset(x)
                break
            except br.requests.RequestException:
                time.sleep(2 ** attempt)
        else:
            raise RuntimeError(f"{rid}: no answer for {x}")


def text_leaves(x):
    if x[0] in ("term", "adj"):
        return [x] if is_text(x) else []
    if x[0] in ("or", "and"):
        return [z for y in x[1] for z in text_leaves(y)]
    return text_leaves(x[1]) + text_leaves(x[2]) if x[0] == "not" else []


def review(job):
    rid, q, pids, miss, T = job
    tree, last = br.parse_query(q)
    clef, U, index = set(pids), Universe(set(pids) | set(miss)), Index(T.values())
    evs = {"old": br.Evaluator(tree, U), "mesh_fix": br.Evaluator(tree, U),
           **{c: Evaluator(tree, U, index, f) for c, f in CONFIGS.items()}}
    final = {}
    for c, e in evs.items():  # every leaf is evaluated and kept here, with or without the case fix
        br.pa_descendants = _pa if c == "old" else pa_fixed
        for t in tree.values():
            e.ev(t)
        final[c] = e.ev(("ref", last))
    val = dict(review=rid, clef=len(clef), no_text=len(set(U.pmids) - set(T)), **{c: len(f & clef) for c, f in final.items()})
    rows = []
    for p in miss:
        r = dict(review=rid, pmid=p)
        for c, e in evs.items():
            br.pa_descendants = _pa if c == "old" else pa_fixed
            r["retrieved_" + c] = p in final[c]
            r["lines_" + c] = "" if p in final[c] else ";".join(
                map(str, sorted({l for _, l in e.explain(("ref", last), p, last)})))
        rows.append(r)
    leaves = []
    for x in {repr(y): y for t in tree.values() for y in text_leaves(t)}.values():
        o, n = evs["old"].leafset(x), evs["ovid"].leafset(x)
        leaves.append(dict(review=rid, leaf=repr(x), old=len(o), new=len(n), only_old=len(o - n), only_new=len(n - o),
                           example_old=";".join(sorted(o - n)[:3]), example_new=";".join(sorted(n - o)[:3])))
    return val, rows, leaves


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    recs = br.missed_includes()
    topics = {p.name: br.topic(p.name) for p in sorted(br.TOPICS.iterdir()) if p.name.startswith("CD")}
    T = texts({p for _, pids in topics.values() for p in pids} | set(recs.pmid))
    jobs = []
    for rid, (q, pids) in topics.items():
        miss = sorted(set(recs[recs.review == rid].pmid) - set(pids))
        jobs.append((rid, q, pids, miss, {p: T[p] for p in set(pids) | set(miss) if p in T}))
    leaves = [x for q, _ in topics.values() for t in br.parse_query(q)[0].values() for x in mesh_leaves(t)]
    named = [(x, br.mesh_name(x[1])) for x in leaves if x[3] or x[1].strip('"').lower() not in br.PUBTYPES]
    load_pa({n for x, n in named if n and x[2] and not x[3]})
    for fix in (_pa, pa_fixed):
        br.pa_descendants = fix
        for rid, q, _, _, texts_ in jobs:
            prefetch(rid, q, set(texts_))
    print(f"requests done after {time.time() - t0:.0f} s", flush=True)
    with Pool(20) as pool:
        res = pool.map(review, jobs, chunksize=1)
    v = pd.DataFrame([r[0] for r in res])
    m = pd.DataFrame([x for r in res for x in r[1]])
    o = pd.read_csv(OLD / "records.csv", dtype={"pmid": str}, keep_default_na=False)
    m = o[["review", "pmid", "level", "end", "completed", "mode"]].rename(columns={"mode": "mode_published"}).merge(
        m, on=["review", "pmid"], how="outer", validate="1:1")
    late = (m.completed != "") & (m.completed > m.end)
    names = ["old", "mesh_fix", *CONFIGS]
    for c in names:
        m["mode_" + c] = ["wording" if not r else "indexed after the search" if l else "retrieved by the replay"
                          for r, l in zip(m["retrieved_" + c], late)]
    v.to_csv(OUT / "validation.csv", index=False)
    m.to_csv(OUT / "records.csv", index=False)
    pd.DataFrame([x for r in res for x in r[2]]).to_csv(OUT / "leaves.csv", index=False)
    print(v.to_string(index=False))
    print("old method equals the stored result:", (m.mode_old == m.mode_published).all(), "| records:", len(m))
    print(pd.DataFrame({c: {"clef recall %": round(100 * v[c].sum() / v.clef.sum(), 2),
                            "macro %": round(100 * (v[c] / v.clef).mean(), 2),
                            **m["mode_" + c].value_counts()} for c in names}).T.to_string())


if __name__ == "__main__":
    main()
