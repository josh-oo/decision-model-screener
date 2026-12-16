"""Replay the CLEF TAR 2019 Boolean queries (Ovid MEDLINE syntax) on PubMed to explain why includes of a review were
not in its Boolean search (appendix app:cochrane-lists).

Records explained (since 2026-12-14, user: Subtask 1 labels throughout Section 6): the abstract-level includes of the
CLEF TAR 2019 Subtask 1 test labels (data/raw/clef_tar_2019_task1_official/) that are among the review's top 50,000
dense candidates and not in its CLEF Boolean set (294 records, FINDINGS 68). Before, the records were the dense
candidates on the review's Cochrane reference lists (results/dense_search/unjudged_cochrane.csv); those outputs are in
results/boolean_replay/reference_lists/ (FINDINGS 54).

  .venv/bin/python scripts/boolean_replay.py

Method. Each test review's Ovid query (data/raw/tar2019/test/topics/<id>) is parsed into a tree. Every leaf (a MeSH
heading, a field-tagged word or phrase, a proximity pair, the entry-date limit) is translated to PubMed syntax and run
with E-utilities on a universe U posted to the history server: the review's CLEF Boolean set (the topic's Pids) plus
the records to explain. AND / OR / NOT / limit are then evaluated locally on the returned sets. So the replay needs one
request per leaf and review, never a full PubMed search.

Translation (Ovid -> PubMed): exp X/ -> "X"[mh] OR "D"[pa] for every pharmacological action D in X's subtree; X/ -> "X"[mh:noexp]; X/ae,po -> "X/adverse effects"[mh:noexp] ...;
.ti -> [ti]; .ab, .tw, .ti,ab -> [tiab] (PubMed has no abstract-only field); .kf, .kw -> [ot]; .mp -> [tw];
.hw -> [mh]; .pt -> [pt]; .sh -> [mh:noexp]; .fs, .xs -> [sh]; a adjN b -> "a b"[tiab:~N-1] (Ovid adjN = within N-1
words, any order); a adj b -> "a b" phrase; $ -> *; ? and # -> spelled-out variants (VARIANTS). Approximations,
counted in the output: proximity with a wildcard -> a AND b (PubMed ignores proximity with wildcards); truncation of
fewer than 4 letters -> spelled-out forms (PubMed drops the wildcard). PubMed's indexing is today's, not that of the
search date: this is one of the failure modes we report.

Validation: per review, the share of the CLEF Boolean set the replayed query retrieves.
Outputs (results/boolean_replay/): validation.csv, missed.csv (one row per explained record), report.md.
Cache: data/raw/boolean_replay/ (every raw E-utilities response, keyed by request).
"""
import hashlib, json, os, re, sys, time
import xml.etree.ElementTree as ET
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
TOPICS = ROOT / "data/raw/tar2019/test/topics"
CACHE = ROOT / "data/raw/boolean_replay"
# DENSE_POOL=title (2026-12-16): candidates of the dense search with the review title as query (the paper's pipeline since
# then; FINDINGS 87), outputs in results/boolean_replay/title/. Default: the HyDE pool (FINDINGS 73).
POOL = os.environ.get("DENSE_POOL", "hyde")
OUT = ROOT / "results/boolean_replay" / ("title" if POOL == "title" else "")
DENSE = ROOT / "runs/final/0.8B_cochrane_lr0.0001_dta_cont_seed1" / ("vllm_dense_title" if POOL == "title" else "vllm_dense")  # top 50,000 per review, model-independent
EU = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
KEY = None
for line in open(ROOT / ".env"):
    if line.startswith("NCBI_API_KEY="):
        KEY = line.split("=", 1)[1].strip().strip('"')

FIELDS = {"ti": "ti", "ab": "tiab", "tw": "tiab", "kf": "ot", "kw": "ot", "mp": "tw", "hw": "mh", "pt": "pt",
          "sh": "mh:noexp", "fs": "sh", "xs": "sh"}
SUBS = {"ae": "adverse effects", "po": "poisoning", "to": "toxicity", "al": "analogs and derivatives",
        "de": "drug effects", "dt": "drug therapy", "pa": "pathology", "su": "surgery", "co": "complications",
        "tu": "therapeutic use", "th": "therapy"}
VARIANTS = {  # Ovid ? (0 or 1 character) and # (exactly 1) spelled out
    "aleuk?emic": ["aleukemic", "aleukaemic"], "an?emia": ["anemia", "anaemia"],
    "capsulor?hexis": ["capsulorhexis", "capsulorrhexis"], "compl#mentary": ["complementary", "complimentary"],
    "fe?d*": ["fed*", "feed*"], "group?": ["group", "groups"], "h?pocalor*": ["hypocalor*", "hipocalor*"],
    "humo?r*": ["humor*", "humour*"], "leuk?emi*": ["leukemi*", "leukaemi*"],
    "non-leuk?emic": ["non-leukemic", "non-leukaemic"], "nonleuk?emic": ["nonleukemic", "nonleukaemic"],
    "pha?oemulsif*": ["phacoemulsif*", "phakoemulsif*"], "randomi#ed": ["randomized", "randomised"],
    "randomi?ed": ["randomized", "randomised"], "thrombocytop?eni*": ["thrombocytopeni*", "thrombocytopaeni*"],
    "thrombop?en*": ["thrombopen*", "thrombopaen*"], "utili?ation": ["utilization", "utilisation"]}
SHORT = {  # truncation of < 4 letters (PubMed drops the wildcard)
    "boy*": ["boy", "boys"], "iol*": ["iol", "iols"], "ill*": ["ill", "illness", "illnesses"], "cpp*": ["cpp", "cpps"],
    "tca*": ["tca", "tcas"], "hpv*": ["hpv"], "pen*": ["pen", "pens"], "aid*": ["aid", "aids"], "r*": []}
STATS = {"prox_and": 0, "short": 0}


# ---------------------------------------------------------------- E-utilities with a disk cache
def _get(endpoint, params, post=False):
    params = {**params, "db": "pubmed"}
    k = hashlib.sha1(json.dumps([endpoint, sorted(params.items())]).encode()).hexdigest()
    f = CACHE / f"{k}.txt"
    if f.exists() and endpoint != "epost":
        return f.read_text()
    for attempt in range(6):
        time.sleep(0.11)
        try:
            p = {**params, "api_key": KEY}
            r = requests.post(EU + endpoint + ".fcgi", data=p, timeout=120) if post else \
                requests.get(EU + endpoint + ".fcgi", params=p, timeout=120)
            if r.status_code == 200 and "API rate limit" not in r.text:
                if endpoint != "epost":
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
        self.post()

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
            for attempt in range(6):
                time.sleep(0.11)
                try:
                    resp = requests.post(EU + "esearch.fcgi", timeout=180, data={
                        "db": "pubmed", "term": f"#{self.qk} AND ({term})", "WebEnv": self.webenv,
                        "usehistory": "y", "retmax": 9999, "retmode": "json", "api_key": KEY})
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


# ---------------------------------------------------------------- MeSH name resolution (Ovid names without commas)
MESH = {}


PUBTYPES = {"randomized controlled trial", "letter", "editorial", "news", "historical article", "comment",
            "case report", "case reports", "clinical trial", "meta-analysis", "observational study",
            "controlled clinical trial"}
RENAMED = {"human": "Humans", "intensive care": "Critical Care",
           "randomized controlled trials": "Randomized Controlled Trials as Topic"}


def mesh_name(name):
    name = name.strip().strip('"')
    if name.lower() in RENAMED:
        return RENAMED[name.lower()]
    if name.lower() in MESH:
        return MESH[name.lower()]
    txt = _get("esearch", {"term": f'"{name}"[mh:noexp]', "retmax": 0, "retmode": "json"})
    r = json.loads(txt)["esearchresult"]
    res = name
    if (r.get("warninglist") or {}).get("quotedphrasesnotfound"):
        # renamed since the search: PubMed maps the old name (an entry term) when unquoted
        t2 = json.loads(_get("esearch", {"term": f"{name}[mh:noexp]", "retmax": 0, "retmode": "json"}))["esearchresult"]
        m = re.fullmatch(r'"([^"]+)"\[MeSH Terms:noexp\]', t2.get("querytranslation", ""))
        if m and int(t2.get("count", 0)) > 0:
            MESH[name.lower()] = m[1]
            return m[1]
        key = re.sub(r"[^a-z0-9]", "", name.lower())
        k = hashlib.sha1(("meshsparql" + name).encode()).hexdigest()
        f = CACHE / f"m_{k}.json"
        if not f.exists():
            q = f"""PREFIX meshv: <http://id.nlm.nih.gov/mesh/vocab#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?label FROM <http://id.nlm.nih.gov/mesh> WHERE {{
 ?d a meshv:TopicalDescriptor . ?d rdfs:label ?label .
 FILTER(replace(lcase(str(?label)), "[^a-z0-9]", "") = "{key}") }}"""
            time.sleep(0.2)
            r = requests.get("https://id.nlm.nih.gov/mesh/sparql", params={"query": q, "format": "JSON"}, timeout=180)
            r.raise_for_status()
            f.write_text(r.text)
        hits = [b["label"]["value"] for b in json.loads(f.read_text())["results"]["bindings"]]
        res = hits[0] if hits else None
    MESH[name.lower()] = res
    return res


def pa_descendants(name):
    """Descriptors in the subtree of `name` (itself included) that are used as pharmacological actions (current
    MeSH, NLM SPARQL endpoint). PubMed's [mh] explosion leaves out records that carry such a descriptor only as a
    pharmacological action (e.g. prednisolone -> Glucocorticoids under Adrenal Cortex Hormones); CLEF's sets contain them."""
    k = hashlib.sha1(("pa" + name).encode()).hexdigest()
    f = CACHE / f"pa_{k}.json"
    if not f.exists():
        q = f"""PREFIX meshv: <http://id.nlm.nih.gov/mesh/vocab#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT DISTINCT ?label FROM <http://id.nlm.nih.gov/mesh> WHERE {{
 ?top rdfs:label "{name}"@en . ?top meshv:treeNumber ?tt . ?t meshv:parentTreeNumber* ?tt .
 ?d meshv:treeNumber ?t . ?d rdfs:label ?label . FILTER EXISTS {{ ?x meshv:pharmacologicalAction ?d }} }}"""
        time.sleep(0.2)
        r = requests.get("https://id.nlm.nih.gov/mesh/sparql", params={"query": q, "format": "JSON", "limit": 1000},
                         timeout=120)
        r.raise_for_status()
        f.write_text(r.text)
    return sorted({b["label"]["value"] for b in json.loads(f.read_text())["results"]["bindings"]})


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


# ---------------------------------------------------------------- PubMed rendering of leaves
def words_of(text):
    """Ovid term -> list of PubMed strings (spelled-out variants)."""
    t = text.replace("$", "*").replace(":", "*").lower()
    if " " in t:  # phrase: spell out word by word
        out = [""]
        for w in t.split():
            out = [(o + " " + v).strip() for o in out for v in words_of(w)]
        return out
    if t in VARIANTS:
        return VARIANTS[t]
    if t in SHORT:
        STATS["short"] += 1
        return SHORT[t]
    if re.search(r"[?#]", t):
        raise ValueError(f"no variants for {text}")
    return [t]


def has_wild(s):
    return "*" in s


def term_q(text, fields):
    fields = fields or ("mp",)
    out = []
    for w in words_of(text):
        for f in fields:
            ww = SUBS.get(w, w) if f in ("fs", "xs") else w
            out.append(f'"{ww}"[{FIELDS[f]}]')
    return " OR ".join(out) if out else None


def side(x):
    """Operand of a proximity operator -> list of (phrase, fields); nested 'adj' (no N) builds phrases."""
    if x[0] == "term":
        return [(w, x[2]) for w in words_of(x[1])]
    if x[0] == "or":
        return [s for y in x[1] for s in side(y)]
    if x[0] == "adj" and x[1] == 0:
        return [(a + " " + b, fa) for a, fa in side(x[2]) for b, _ in side(x[3])]
    if x[0] == "adj":
        return [("\x00" + leaf_q(x), x[2][2] if x[2][0] == "term" else None)]  # pre-rendered sub-query
    raise ValueError(f"unsupported proximity operand {x}")


def leaf_q(x):
    """PubMed query of a leaf subtree (term, mesh, adj)."""
    if x[0] == "term":
        return term_q(x[1], x[2])
    if x[0] == "mesh":
        if x[1].strip('"').lower() in PUBTYPES and not x[3]:
            return f'"{x[1].strip(chr(34)).lower()}"[pt]'
        name = mesh_name(x[1])
        if name is None:
            return None
        tag = "mh" if x[2] else "mh:noexp"
        if x[2] and not x[3]:  # explode: also the pharmacological actions in the heading's subtree
            return " OR ".join([f'"{name}"[mh]'] + [f'"{d}"[pa]' for d in pa_descendants(name)])
        if x[3]:
            return " OR ".join(f'"{name}/{SUBS[s]}"[{tag}]' for s in x[3])
        return f'"{name}"[{tag}]'
    if x[0] == "adj":
        n, a, b = x[1], side(x[2]), side(x[3])
        parts = []
        for pa, fa in a:
            for pb, fb in b:
                fields = fa or fb or ("mp",)
                if pa.startswith("\x00") or pb.startswith("\x00"):
                    qa = pa[1:] if pa.startswith("\x00") else " OR ".join(f'"{pa}"[{FIELDS[f]}]' for f in fields)
                    qb = pb[1:] if pb.startswith("\x00") else " OR ".join(f'"{pb}"[{FIELDS[f]}]' for f in fields)
                    parts.append(f"(({qa}) AND ({qb}))")
                    STATS["prox_and"] += 1
                elif n == 0:
                    parts.append(" OR ".join(f'"{pa} {pb}"[{FIELDS[f]}]' for f in fields))
                elif has_wild(pa) or has_wild(pb) or len(pa.split()) > 1 or len(pb.split()) > 1:
                    # PubMed proximity takes no wildcards (and we keep it to single words): superset by AND
                    parts.append("(" + " OR ".join(f'("{pa}"[{FIELDS[f]}] AND "{pb}"[{FIELDS[f]}])'
                                                   for f in fields) + ")")
                    STATS["prox_and"] += 1
                else:
                    tags = sorted({"tiab" if FIELDS[f] in ("tiab", "tw") else FIELDS[f] for f in fields})
                    parts.append(" OR ".join(f'"{pa} {pb}"[{t}:~{max(n - 1, 0)}]' for t in tags))
        return " OR ".join(f"({p})" for p in parts)
    raise ValueError(x)


# ---------------------------------------------------------------- local evaluation
class Evaluator:
    def __init__(self, tree, U):
        self.tree, self.U, self.memo, self.textonly = tree, U, {}, False

    def leafset(self, x):
        if x[0] == "date":
            q = f'"{x[1]}"[edat] : "{x[2]}"[edat]'
        else:
            if self.textonly and (x[0] == "mesh" or (x[0] == "term" and set(x[2] or ()) & {"pt", "sh", "fs", "xs", "hw"})):
                return set()
            q = leaf_q(x)
            if q is None:
                return set()
            if self.textonly and x[0] == "term" and "mp" in (x[2] or ()):
                q = q.replace("[tw]", "[tiab]")
        key = (self.textonly, q)
        if key not in self.memo:
            self.memo[key] = self.U.search(q)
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


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    u = pd.read_csv(ROOT / "results/dense_search/unjudged_cochrane.csv", dtype={"pmid": str})
    u = u[u.split == "test"]  # only to mark which records are also on the reference lists
    s1 = {}
    for lvl in ("abs", "content"):
        for line in open(ROOT / f"data/raw/clef_tar_2019_task1_official/task1.test.{lvl}.intervention.2019.qrels"):
            t, _, pmid, y = line.split()
            if y == "1":
                s1.setdefault((lvl, t), set()).add(pmid)
    only = sys.argv[1:]
    val, rows, warn = [], [], []
    reviews = sorted(p.name for p in TOPICS.iterdir() if p.name.startswith("CD"))
    intervention = set(pd.read_csv(ROOT / "results/dense_search/cont_per_review.csv").review)
    for rid in reviews:
        if rid not in intervention or (only and rid not in only):
            continue
        q, pids = topic(rid)
        tree, last = parse_query(q)
        dense = pd.read_json(DENSE / f"dense_test_{rid}_scores.jsonl", lines=True).record_id.str.removeprefix("pmid:")
        assert len(dense) == 50_000
        miss = sorted((s1.get(("abs", rid), set()) & set(dense)) - set(pids))
        U = Universe(set(pids) | set(miss))
        ev = Evaluator(tree, U)
        final = ev.ev(("ref", last))
        nodate = ev.ev(tree[last][1][0]) if tree[last][0] == "and" and tree[last][1][1][0] == "date" else final
        ev.textonly = True
        final_text = ev.ev(("ref", last))
        ev.textonly = False
        val.append(dict(review=rid, lines=last, clef=len(pids), retrieved_clef=len(final & set(pids)),
                        recall=len(final & set(pids)) / len(pids), missed=len(miss),
                        missed_matched=len(final & set(miss))))
        print(f"{rid}: {last} lines, CLEF {len(pids)}, replay recall {val[-1]['recall']:.3f}, "
              f"missed {len(miss)}, of which matched now {val[-1]['missed_matched']}", flush=True)
        for p in miss:
            blocks = [] if p in final else ev.explain(("ref", last), p, last)
            rows.append(dict(review=rid, pmid=p, content_include=p in s1.get(("content", rid), set()),
                             matched_now=p in final, matched_nodate=p in nodate,
                             matched_textonly=p in final_text,
                             blocks=";".join(f"{k}:{l}" for k, l in sorted(set(blocks), key=lambda b: b[1]))))
        warn += [(rid, t, w) for t, w in U.warnings]
    v = pd.DataFrame(val)
    m = pd.DataFrame(rows)
    f = facts(set(m.pmid))
    m = m.join(pd.DataFrame([dict(pmid=k, **x) for k, x in f.items()]).set_index("pmid"), on="pmid")
    m = m.merge(u[["review", "pmid", "group", "study", "title"]].drop_duplicates(["review", "pmid"]), on=["review", "pmid"], how="left")
    m["listed"] = m.group.notna()
    if not only:
        v.to_csv(OUT / "validation.csv", index=False)
        m.to_csv(OUT / "missed.csv", index=False)
        with open(OUT / "warnings.txt", "w") as fh:
            for rid, t, w in warn:
                fh.write(f"{rid}\t{t}\t{json.dumps(w)}\n")
    print(v.to_string(index=False))
    print(STATS, "warnings:", len(warn))
    print("unresolved MeSH:", [k for k, x in MESH.items() if x is None])


if __name__ == "__main__":
    main()
