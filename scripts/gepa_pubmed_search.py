"""Search all of PubMed for the psychosis review with the GEPA-optimized selection criteria (FINDINGS entry 32), like
the dense search + screening of entries 30-31: HyDE document from the criteria -> MedCPT dense retrieval over our
local embeddings of the PubMed 2026 baseline -> 0.8B decision model screens the top N with the same criteria.

  .venv/bin/python scripts/gepa_pubmed_search.py match                 # u6/u7 records -> PMIDs (local baseline)
  .venv/bin/python scripts/gepa_pubmed_search.py hyde --gen opus       # OpenRouter, cached
  .venv/bin/python scripts/gepa_pubmed_search.py search --gpu 0        # exact search over 40M (GPU)
  .venv/bin/python scripts/gepa_pubmed_search.py screen --gpu 0 --n 40000
  .venv/bin/python scripts/gepa_pubmed_search.py report

Labels: the cleaned u6 / u7 decisions (external/dspy/pure_dataset_u6.csv, pure_dataset_splits.csv); a record counts
as found when its PMID is in the list. Records are matched to PMIDs in the local baseline XML by DOI (DOIs of u7
from the raw export dataset_u7.csv, by title) or by normalized title (30+ characters); the article's own DOIs only
(ELocationID and its PubmedData ArticleIdList, not the reference list). Records not in the baseline (registries,
non-indexed journals, conference abstracts, records after the baseline) cannot be found by any PubMed search and are
reported separately.

Outputs: data/processed/gepa_pubmed/ (matches, texts; not committed), runs/gepa_pubmed/ (dense lists, scores; not
committed), results/gepa_pubmed/ (summary json).
"""
import argparse, glob, gzip, json, os, re, sys, time
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(ROOT / "external" / "OneJev")]

DATA = ROOT / "external" / "dspy"
SRC = ROOT / "data" / "raw" / "pubmed_baseline"
EMB = ROOT / "data" / "processed" / "pubmed_medcpt"
PROC = ROOT / "data" / "processed" / "gepa_pubmed"
RUNOUT = ROOT / "runs" / "gepa_pubmed"
OUT = ROOT / "results" / "gepa_pubmed"
CRITERIA = ROOT / "gepa" / "criteria" / "psychosis_gepa-pilot_0.8b-kd_sonnet-5.5.txt"


def norm_title(t):
    return re.sub(r"[^a-z0-9]+", " ", str(t or "").lower()).strip()


def norm_doi(d):
    d = "" if d is None or (isinstance(d, float) and np.isnan(d)) else str(d).strip().lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d)


# ---------- match ----------

def records():
    """u6 and u7 records with label, normalized title and DOI (u7 DOIs from the raw export, by title)."""
    u6 = pd.read_csv(DATA / "pure_dataset_u6.csv")
    u7 = pd.read_csv(DATA / "pure_dataset_splits.csv")
    raw7 = pd.read_csv(DATA / "dataset_u7.csv")
    doi7 = {}
    for t, d in zip(raw7.title, raw7.doi):
        if len(norm_title(t)) >= 30 and norm_doi(d):
            doi7.setdefault(norm_title(t), norm_doi(d))
    out = []
    for i, r in enumerate(u6.itertuples()):
        out.append({"id": f"u6:{i}", "update": "u6", "label": int(bool(r.label)), "title": r.title,
                    "nt": norm_title(r.title), "doi": norm_doi(r.doi)})
    for r in u7.itertuples():
        out.append({"id": f"u7:{r.paper_id}", "update": "u7", "label": int(bool(r.label)), "title": r.title,
                    "nt": norm_title(r.title), "doi": doi7.get(norm_title(r.title), "")})
    return out


_WANT = {}


def _init(dois, titles, pmids=frozenset()):
    _WANT["doi"], _WANT["title"], _WANT["pmid"] = dois, titles, pmids


TAG = re.compile(r"<[^>]+>")


def _scan(name):
    """(pmid, doi_hit, title_hit, own_title) for every article of one baseline file that matches a wanted DOI, title or
    PMID (own_title only for wanted PMIDs, to check them)."""
    text = gzip.open(SRC / name).read().decode("utf-8")
    hits = []
    for art in text.split("<PubmedArticle>")[1:]:
        own = art.split("<ReferenceList", 1)[0]
        pmid = re.search(r"<PMID[^>]*>(\d+)</PMID>", own).group(1)
        dois = {norm_doi(d) for d in re.findall(r'(?:EIdType|IdType)="doi"[^>]*>([^<]+)<', own)}
        m = re.search(r"<ArticleTitle[^>]*>(.*?)</ArticleTitle>", own, re.S)
        nt = norm_title(TAG.sub("", m.group(1))) if m else ""
        d = sorted(dois & _WANT["doi"])
        t = nt if nt in _WANT["title"] else ""
        own_t = nt if pmid in _WANT["pmid"] else None
        if d or t or own_t is not None:
            hits.append((pmid, d, t, own_t))
    return name, hits


def cmd_match(args):
    recs = records()
    dois = {r["doi"] for r in recs if r["doi"]}
    titles = {r["nt"] for r in recs if len(r["nt"]) >= 30}
    files = sorted(Path(f).name for f in glob.glob(str(SRC / "pubmed26n*.xml.gz")))
    print(f"{len(recs)} records, {len(dois)} DOIs, {len(titles)} titles; scanning {len(files)} baseline files", flush=True)
    by_doi, by_title = {}, {}
    t0 = time.time()
    with Pool(48, initializer=_init, initargs=(dois, titles)) as pool:
        for i, (name, hits) in enumerate(pool.imap_unordered(_scan, files)):
            for pmid, ds, t, _ in hits:
                for d in ds:
                    by_doi.setdefault(d, set()).add(pmid)
                if t:
                    by_title.setdefault(t, set()).add(pmid)
            if i % 200 == 0:
                print(f"  {i}/{len(files)} files, {time.time() - t0:.0f} s", flush=True)
    # Entrez date per PMID from the embedding files (same order as the baseline)
    wanted = set().union(*by_doi.values(), *by_title.values()) if (by_doi or by_title) else set()
    entrez = {}
    for f in sorted(glob.glob(str(EMB / "pubmed26n*.npz"))):
        z = np.load(f)
        for p, e in zip(z["pmid"], z["entrez"]):
            if str(p) in wanted:
                entrez[str(p)] = int(e)
    PROC.mkdir(parents=True, exist_ok=True)
    n = {"doi": 0, "title": 0, "none": 0}
    with open(PROC / "matches.jsonl", "w") as f:
        for r in recs:
            pm = sorted(by_doi.get(r["doi"], set())) if r["doi"] else []
            how = "doi" if pm else ""
            if not pm and len(r["nt"]) >= 30:
                pm = sorted(by_title.get(r["nt"], set()))
                how = "title" if pm else ""
            n[how or "none"] += 1
            f.write(json.dumps({"id": r["id"], "update": r["update"], "label": r["label"], "title": r["title"],
                                "pmids": pm, "how": how, "entrez": [entrez.get(p) for p in pm]}) + "\n")
    print(json.dumps(n), f"{time.time() - t0:.0f} s", flush=True)


def similar(a, b):
    """Same title up to punctuation, a translation note in brackets or small edits (word-set overlap >= 0.8)."""
    if not a or not b:
        return False
    if a == b or a in b or b in a:
        return True
    wa, wb = set(a.split()), set(b.split())
    return len(wa & wb) / max(len(wa), len(wb)) >= 0.8


# Registry linking: Meerkat reports -> PMIDs. Besides stored IDs, DOI and exact title, reports are linked by
# bibliographic data, a near-identical title (English or original-language) and a near-identical abstract, so that a
# PubMed record that is in the register under another title is not counted as a possible miss.
REG_STOP = set("the and for with from that this were have been their among versus into using than which are was its "
               "google translate translated author authors transl article".split())
LEVELS = ["stored", "doi", "title", "bib", "fuzzy_title", "abstract"]     # strongest first
SHINGLE, ABS_MIN_SHARED, ABS_MIN_FRAC = 5, 20, 0.5


def ascii_lower(t):
    import unicodedata
    return unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()


def title_words(t):
    """Content words of a title: ASCII, British -> American spelling, no stop words or translation notes."""
    t = re.sub(r"[^a-z0-9]+", " ", ascii_lower(t))
    t = re.sub(r"is(e|ed|es|ing|ation|ations)\b", r"iz\1", t)
    return frozenset(w for w in t.split() if len(w) > 2 and w not in REG_STOP)


def first_number(s):
    m = re.search(r"\d+", str(s or ""))
    return m.group(0).lstrip("0") if m else ""


def year_of(s):
    m = re.search(r"(?:18|19|20)\d\d", str(s or ""))
    return int(m.group(0)) if m else None


def surname(authors):
    """First author's surname from 'Link C // Smith A' or 'El Islam MF' (Meerkat) or a PubMed LastName ('el-Islam'),
    letters only ('elislam'); '' for a trial ID or an organisation."""
    a = str(authors or "").split("//")[0].strip().lstrip("=").split(",")[0].split()
    while len(a) > 1 and re.fullmatch(r"[A-Z]{1,4}\.?|[JS]r\.?|I+", a[-1]):        # trailing initials, Jr, III
        a = a[:-1]
    if not a or len(a) > 3 or any(re.search(r"\d", x) for x in a):
        return ""
    return re.sub(r"[^a-z]", "", ascii_lower("".join(a)))


def same_author(a, b):
    """Surnames agree (one may be cut short, e.g. a compound name given in part)."""
    return len(a) >= 2 and len(b) >= 2 and (a.startswith(b) or b.startswith(a))


def shingles(text):
    w = re.findall(r"[a-z0-9]+", ascii_lower(text))
    return np.unique(np.fromiter((hash(tuple(w[i:i + SHINGLE])) for i in range(len(w) - SHINGLE + 1)), np.int64,
                                 max(0, len(w) - SHINGLE + 1)))


def title_sim(a, b, strict=False):
    """Near-identical titles: word-set overlap >= 0.8 of the longer one, or (6+ words) >= 0.9 of the shorter one
    contained in the longer one (a subtitle or a 'report of a controlled study' added). strict (first authors
    differ): >= 0.9 of the longer one."""
    if len(a) < 4 or len(b) < 4:
        return False
    n = len(a & b)
    if strict:
        return n >= 0.9 * max(len(a), len(b))
    return n >= 0.8 * max(len(a), len(b)) or (min(len(a), len(b)) >= 6 and n >= 0.9 * min(len(a), len(b)))


_REG = {}          # set in the parent before the pool forks (large, read-only)


def _art_fields(own):
    """Title, vernacular title, ISSNs, publication year, volume, first page, first author's surname and abstract of
    one article (its own part, without the reference list)."""
    def g(pat, t=own):
        m = re.search(pat, t, re.S)
        return m.group(1) if m else ""
    title = TAG.sub("", g(r"<ArticleTitle[^>]*>(.*?)</ArticleTitle>"))
    vtitle = TAG.sub("", g(r"<VernacularTitle[^>]*>(.*?)</VernacularTitle>"))
    issns = {re.sub(r"[^0-9x]", "", i.lower()) for i in re.findall(r"<ISSN(?:Linking)?[^>]*>([^<]+)<", own)}
    year = year_of(g(r"<PubDate>(.*?)</PubDate>"))
    vol = first_number(g(r"<Volume>([^<]*)</Volume>"))
    page = first_number(g(r"<StartPage>([^<]*)</StartPage>") or g(r"<MedlinePgn>([^<]*)</MedlinePgn>"))
    first = g(r"<Author\b[^>]*>(.*?)</Author>")
    au = surname(g(r"<LastName>([^<]*)</LastName>", first) or g(r"<CollectiveName>([^<]*)<", first))
    abstract = " ".join(TAG.sub("", a) for a in re.findall(r"<AbstractText[^>]*>(.*?)</AbstractText>", own, re.S))
    return title, vtitle, issns, year, vol, page, au, abstract


def _scan_reg(name):
    """Links of one baseline file: (pmid, level, report ids, detail) per article that matches a register report, and
    the own title of every article whose PMID a report stores (to confirm it)."""
    import html
    R = _REG
    text = gzip.open(SRC / name).read().decode("utf-8")
    out, own_titles = [], {}
    for art in text.split("<PubmedArticle>")[1:]:
        own = art.split("<ReferenceList", 1)[0]
        pmid = re.search(r"<PMID[^>]*>(\d+)</PMID>", own).group(1)
        dois = {norm_doi(d) for d in re.findall(r'(?:EIdType|IdType)="doi"[^>]*>([^<]+)<', own)}
        title, vtitle, issns, year, vol, page, au, abstract = _art_fields(own)
        title, vtitle, abstract = html.unescape(title), html.unescape(vtitle), html.unescape(abstract)
        nts = {t for t in (norm_title(title), norm_title(vtitle)) if t}
        if pmid in R["claimed"]:
            own_titles[pmid] = (norm_title(title), norm_title(vtitle), year, page, au)
        for d in dois & R["doi"].keys():
            out.append((pmid, "doi", R["doi"][d]))
        for t in nts:
            if t in R["title"]:
                out.append((pmid, "title", R["title"][t]))
        ws = [w for w in (title_words(title), title_words(vtitle)) if w]
        rep = R["rep"]

        def au_differs(rid):
            return bool(au and rep[rid]["au"] and not same_author(au, rep[rid]["au"]))

        def yr_ok(rid, tol=1):
            y = rep[rid]["year"]
            return not (y and year) or abs(y - year) <= tol

        # bibliographic: ISSN + volume + first page with the same first author; or year +-1, first author and first page
        # with the same volume or a similar title (a letter on the same page as an article is not the article)
        bib = set()
        if vol and page:
            for i in issns:
                bib |= {r for r in R["ivp"].get((i, vol, page), ()) if same_author(au, rep[r]["au"])}
        if year and au and page:
            bib |= {r for r in R["yap"].get((year, au, page), ())
                    if rep[r]["vol"] == vol or any(len(w & rw) >= 0.5 * min(len(w), len(rw))
                                                   for w in ws for rw in rep[r]["w"] if rw)}
        if bib:
            out.append((pmid, "bib", sorted(bib)))
        # near-identical title (prefix filter: a title sharing >= 80% of this one's words contains one of its
        # rarest 20% + 1)
        fz = set()
        for w in ws:
            pre = sorted(w, key=lambda x: (R["df"].get(x, 0), x))[:int(0.2 * len(w)) + 1]
            cand = {r for x in pre for r in R["inv"].get(x, ())}
            fz |= {r for r in cand
                   if yr_ok(r) and any(title_sim(w, rw, strict=au_differs(r)) for rw in rep[r]["w"] if rw)}
        if fz:
            out.append((pmid, "fuzzy_title", sorted(fz)))
        # near-identical abstract: >= 50% of the shorter abstract's 5-word shingles shared (and >= 20 of them)
        if len(abstract) > 200:
            h = shingles(abstract)
            idx = np.searchsorted(R["sh_keys"], h)
            idx[idx == len(R["sh_keys"])] = 0
            hit = idx[R["sh_keys"][idx] == h]
            if len(hit) >= ABS_MIN_SHARED:
                cnt = {}
                for i in hit:
                    for r in R["sh_rids"][R["sh_start"][i]:R["sh_start"][i + 1]]:
                        cnt[r] = cnt.get(r, 0) + 1
                ab = sorted(int(r) for r, c in cnt.items() if c >= ABS_MIN_SHARED and yr_ok(r, 2) and not au_differs(r)
                            and c >= ABS_MIN_FRAC * min(len(h), rep[r]["n_sh"]))
                if ab:
                    out.append((pmid, "abstract", ab))
    return name, out, own_titles


def registry_index(db):
    """Meerkat reports with the fields used for linking, and the lookup tables for _scan_reg."""
    reps = {}
    for (rid, title, otitle, year, doi, pmid, trial, ptype, au, vol, pages, issn, abstract) in db.execute(
            "select CRGReportID, Title, OriginalTitle, Year, DOI, PMID, TrialRegistrationID, PublicationTypeID, "
            "Authors, Volume, Pages, ISBN, Abstract from tblReport"):
        reps[rid] = {"report": rid, "title": title or "", "otitle": otitle or "", "year": year_of(year),
                     "year_raw": year, "ptype": ptype, "doi": norm_doi(doi),
                     "claimed": set(re.findall(r"\d{4,9}", pmid or "")), "trial_ids": trial or "",
                     "au": surname(au), "vol": first_number(vol), "page": first_number(pages),
                     "issn": re.sub(r"[^0-9x]", "", str(issn or "").lower()) if re.fullmatch(
                         r"\s*\d{4}-?\d{3}[\dxX]\s*", str(issn or "")) else "",
                     "w": [title_words(title), title_words(otitle)],
                     "nt": [t for t in (norm_title(title), norm_title(otitle)) if len(t) >= 30],
                     "abstract": abstract or ""}
    for rid, ext in db.execute("select CRGReportID, ExternalID from tblReportExternalID "
                               "where upper(Description) in ('PMID','MEDLINE','PUBMED') and ExternalID glob '[0-9]*'"):
        if rid in reps:
            reps[rid]["claimed"].add(ext.strip())
    R = {"rep": {}, "doi": {}, "title": {}, "ivp": {}, "yap": {}, "inv": {}, "df": {}}
    for rid, r in reps.items():
        R["rep"][rid] = {"year": r["year"], "au": r["au"], "vol": r["vol"], "w": r["w"]}
        if r["doi"]:
            R["doi"].setdefault(r["doi"], []).append(rid)
        for t in r["nt"]:
            R["title"].setdefault(t, []).append(rid)
        if r["issn"] and r["vol"] and r["page"]:
            R["ivp"].setdefault((r["issn"], r["vol"], r["page"]), []).append(rid)
        if r["year"] and r["au"] and r["page"]:
            for d in (-1, 0, 1):
                R["yap"].setdefault((r["year"] + d, r["au"], r["page"]), []).append(rid)
        for x in r["w"][0] | r["w"][1]:
            R["inv"].setdefault(x, []).append(rid)
    R["df"] = {x: len(v) for x, v in R["inv"].items()}
    R["claimed"] = frozenset(p for r in reps.values() for p in r["claimed"])
    # abstract shingles -> reports (CSR arrays; shingles in > 50 reports are boilerplate and left out)
    keys, rids = [], []
    for rid, r in reps.items():
        h = shingles(r["abstract"]) if len(r["abstract"]) > 200 else np.zeros(0, np.int64)
        R["rep"][rid]["n_sh"] = len(h)
        keys.append(h)
        rids.append(np.full(len(h), rid, np.int64))
    keys, rids = np.concatenate(keys), np.concatenate(rids)
    o = np.argsort(keys, kind="stable")
    keys, rids = keys[o], rids[o]
    uk, start, cnt = np.unique(keys, return_index=True, return_counts=True)
    keep = cnt <= 50
    sel = np.concatenate([np.arange(s, s + c) for s, c in zip(start[keep], cnt[keep])])
    R["sh_keys"], R["sh_rids"] = uk[keep], rids[sel]
    R["sh_start"] = np.concatenate([[0], np.cumsum(cnt[keep])])
    return reps, R


def cmd_registry(args):
    """Reports of the Cochrane Schizophrenia Group register (external/dspy/meerkat.db, MeerKat) -> PMIDs in the local
    baseline, by the strongest of (LEVELS):
      stored       tblReport.PMID / tblReportExternalID PMID or MEDLINE, kept only if that PMID's baseline title (or
                   vernacular title) is similar to the report's title or original title, or its year, first page and
                   first author agree (old MEDLINE UIs and Embase IDs look like PMIDs)
      doi          same DOI
      title        same normalized title or original title (30+ characters)
      bib          ISSN + volume + first page + first author, or year +-1 + first author + first page (+ same volume or
                   half the title words shared)
      fuzzy_title  near-identical title or original title (title_sim; stricter if the first authors differ), year +-1
      abstract     >= 50% of the shorter abstract's 5-word shingles shared (>= 20), year +-2, same first author
                   (when both are known)
    Writes data/processed/gepa_pubmed/registry.jsonl, one line per report: "pmids" = PMIDs linked at any level, "how" =
    the strongest level, "links" = PMIDs per level."""
    import multiprocessing as mp
    import sqlite3
    db = sqlite3.connect(f"file:{DATA / 'meerkat.db'}?mode=ro", uri=True)
    reps, R = registry_index(db)
    studies = {}
    for sid, rid in db.execute("select CRGStudyID, CRGReportID from tblStudyReport"):
        studies.setdefault(rid, []).append(sid)
    _REG.update(R)
    files = sorted(Path(f).name for f in glob.glob(str(SRC / "pubmed26n*.xml.gz")))
    print(f"{len(reps)} reports, {len(R['doi'])} DOIs, {len(R['title'])} titles, {len(R['claimed'])} stored IDs, "
          f"{len(R['sh_keys'])} abstract shingles; scanning {len(files)} files", flush=True)
    links = {rid: {} for rid in reps}        # rid -> level -> set of PMIDs
    own = {}
    t0 = time.time()
    with mp.get_context("fork").Pool(48) as pool:        # fork: workers share _REG and the hash seed
        for i, (name, hits, ot) in enumerate(pool.imap_unordered(_scan_reg, files, chunksize=4)):
            own.update(ot)
            for pmid, level, rids in hits:
                for rid in rids:
                    links[rid].setdefault(level, set()).add(pmid)
            if i % 300 == 0:
                print(f"  {i}/{len(files)} files, {time.time() - t0:.0f} s", flush=True)
    n = {}
    PROC.mkdir(parents=True, exist_ok=True)
    with open(PROC / "registry.jsonl", "w") as f:
        for rid, r in reps.items():
            ok = set()
            for p in r["claimed"]:
                if p not in own:
                    continue
                t, vt, y, pg, au = own[p]
                rw = R["rep"][rid]["w"]
                if (any(similar(a, b) for a in r["nt"] or [norm_title(r["title"])] for b in (t, vt) if b)
                        or any(title_sim(title_words(b), w) for b in (t, vt) if b for w in rw if w)
                        or (y and r["year"] and abs(y - r["year"]) <= 1 and pg and pg == r["page"]
                            and same_author(au, r["au"]))):
                    ok.add(p)
            if ok:
                links[rid]["stored"] = ok
            lv = {k: sorted(v) for k, v in links[rid].items()}
            how = next((k for k in LEVELS if k in lv), "")
            n[how or "none"] = n.get(how or "none", 0) + 1
            f.write(json.dumps({"report": rid, "studies": studies.get(rid, []), "title": r["title"],
                                "year": r["year_raw"], "ptype": r["ptype"], "doi": r["doi"],
                                "trial_ids": r["trial_ids"],
                                "pmids": sorted(set().union(*lv.values())), "how": how, "links": lv,
                                "stored_not_confirmed": sorted(r["claimed"] - ok)}) + "\n")
    print(json.dumps(n), f"{time.time() - t0:.0f} s", flush=True)


def load_matches():
    return [json.loads(l) for l in open(PROC / "matches.jsonl")]


# ---------- HyDE, search, texts, screening, report ----------

ED_MAX = 20250113         # last DateEntered in the register (tblStudy): later PubMed records cannot be in it
TOPK = 1_000_000
QUERY_TEXT = "Randomised controlled trials of interventions for people with schizophrenia or other psychotic disorders"
HYDE_CACHE = ROOT / "data" / "raw" / "gepa_pubmed"


def hyde(gen):
    """One hypothetical included-study title + abstract from the optimized criteria, with the prompt, generators and
    settings of scripts/expansion_dense.py (entry 30). Cached with the raw response."""
    import requests
    import expansion_dense as ed
    path = HYDE_CACHE / f"hyde_{gen}.json"
    if path.exists():
        return json.loads(path.read_text())
    messages = [{"role": "user", "content": ed.PROMPT.format(criteria=CRITERIA.read_text().strip())}]
    body = {**ed.GENERATORS[gen], "messages": messages, "max_tokens": 2048, "temperature": 0, "usage": {"include": True}}
    r = requests.post(ed.URL, json=body, headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}"},
                      timeout=300)
    r.raise_for_status()
    resp = r.json()
    text = resp["choices"][0]["message"]["content"]
    m = re.search(r"Title:\s*(.+?)\s*\n+\s*Abstract:\s*(.+)", text, re.S)
    assert m, text[:300]
    out = {"title": m.group(1).strip(), "abstract": " ".join(m.group(2).split()), "criteria": CRITERIA.name,
           "messages": messages, "fetched": time.strftime("%F %T"), "response": resp}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, indent=1))
    return out


def cmd_hyde(args):
    h = hyde(args.gen)
    u = h["response"].get("usage", {})
    print(f"[{h['response'].get('model')}, {u.get('prompt_tokens')}+{u.get('completion_tokens')} tok, "
          f"${u.get('cost', 0):.4f}]\n{h['title']}\n{h['abstract']}")


def cmd_search(args):
    """Exact dot product over all baseline embeddings, Entrez date <= ED_MAX, top TOPK per query."""
    os.environ["CUDA_DEVICE_ORDER"] = "PCI_BUS_ID"
    os.environ["CUDA_VISIBLE_DEVICES"] = args.gpu
    import torch
    from transformers import AutoModel, AutoTokenizer
    import expansion_dense as ed
    qs = {}
    with torch.no_grad():
        tok = AutoTokenizer.from_pretrained(ed.MODELS / "MedCPT-Article-Encoder")
        m = AutoModel.from_pretrained(ed.MODELS / "MedCPT-Article-Encoder").cuda().eval()
        for gen in ed.GENERATORS:
            if (HYDE_CACHE / f"hyde_{gen}.json").exists():
                h = hyde(gen)
                e = tok([[h["title"], h["abstract"]]], truncation=True, max_length=512, return_tensors="pt").to("cuda")
                qs[f"hyde-{gen}"] = m(**e).last_hidden_state[:, 0, :].float()
        tok = AutoTokenizer.from_pretrained(ed.MODELS / "MedCPT-Query-Encoder")
        m = AutoModel.from_pretrained(ed.MODELS / "MedCPT-Query-Encoder").cuda().eval()
        e = tok([QUERY_TEXT], truncation=True, max_length=64, return_tensors="pt").to("cuda")
        qs["query"] = m(**e).last_hidden_state[:, 0, :].float()
    names = list(qs)
    Q = torch.cat([qs[n] for n in names]).half()
    scores, pmids = [], []
    for i, f in enumerate(sorted(glob.glob(str(EMB / "pubmed26n*.npz")))):
        z = np.load(f)
        sc = (Q @ torch.from_numpy(z["emb"]).cuda().T).float()
        sc[:, torch.from_numpy(z["entrez"]).cuda() > ED_MAX] = float("-inf")
        scores.append(sc)
        pmids.append(z["pmid"])
    S = torch.cat(scores, 1)
    pm = np.concatenate(pmids)
    RUNOUT.mkdir(parents=True, exist_ok=True)
    for qi, name in enumerate(names):
        n_valid = int(torch.isfinite(S[qi]).sum())
        v, idx = torch.topk(S[qi], min(TOPK, n_valid))
        np.savez(RUNOUT / f"{name}.npz", pmid=pm[idx.cpu().numpy()], score=v.cpu().numpy(), n_valid=n_valid)
        print(f"{name}: {n_valid} date-valid records, top {len(idx)} saved", flush=True)


def _parse(job):
    from screening import parse_pubmed_xml
    name, wanted = job
    found = parse_pubmed_xml(gzip.open(SRC / name).read())
    return {p: found[p] for p in wanted}


def cmd_texts(args):
    z = np.load(RUNOUT / f"{args.query}.npz")
    pmids = [str(p) for p in z["pmid"][:args.n]]
    want = set(int(p) for p in pmids)
    jobs = {}
    for f in sorted(glob.glob(str(EMB / "pubmed26n*.npz"))):
        hit = [str(p) for p in np.load(f)["pmid"] if int(p) in want]
        if hit:
            jobs[Path(f).name.replace(".npz", ".xml.gz")] = hit
    text = {}
    with Pool(32) as pool:
        for d in pool.imap_unordered(_parse, jobs.items()):
            text.update(d)
    out = PROC / f"{args.query}__top{args.n}.jsonl"
    with open(out, "w") as f:
        for i, p in enumerate(pmids):
            f.write(json.dumps({"pmid": p, "dense_rank": i + 1, "title": text[p]["title"],
                                "abstract": text[p]["abstract"]}) + "\n")
    print(f"wrote {out}: {sum(1 for p in pmids if text[p]['abstract'])} with abstract, "
          f"{sum(1 for p in pmids if not text[p]['abstract'])} title only")


def cmd_screen(args):
    """0.8B KD slot model (the scorer GEPA optimized the criteria for) with the optimized criteria, every record."""
    import gepa_criteria as gc
    # --start/--stop: a slice of the list, so two GPUs can share it; each slice has its own score file
    run = RUNOUT / "screen" if args.start == 0 else RUNOUT / "screen" / f"from{args.start}"
    run.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open(PROC / f"{args.query}__top{args.n}.jsonl")][args.start:args.stop or None]
    items = [{"id": f"pmid:{r['pmid']}", "label": 0, "record": gc.record_of(r["title"], r["abstract"])} for r in rows]
    scorer = gc.Scorer(run, "0.8b-kd", args.gpu, 32768)
    t0 = time.time()
    for i in range(0, len(items), 5000):                 # chunks, so the score cache on disk grows as it goes
        scorer.score(CRITERIA.read_text().strip(), items[i:i + 5000])
        print(f"  {min(i + 5000, len(items))}/{len(items)} scored, {time.time() - t0:.0f} s", flush=True)


def cmd_report(args):
    import gepa_criteria as gc
    reg = [json.loads(l) for l in open(PROC / "registry.jsonl")]
    study_pmids = {}
    for r in reg:
        for s in r["studies"]:
            study_pmids.setdefault(s, set()).update(r["pmids"])
    findable = {s: p for s, p in study_pmids.items() if p}
    pmid_studies = {}
    for s, ps in findable.items():
        for p in ps:
            pmid_studies.setdefault(p, set()).add(s)
    out = {"studies": len(study_pmids), "findable_studies": len(findable), "register_pmids": len(pmid_studies),
           "criteria": CRITERIA.name, "ed_max": ED_MAX}

    def curve(order, ks):
        found, res, k_i = set(), {}, 0
        for i, p in enumerate(order, 1):
            found |= pmid_studies.get(p, set())
            while k_i < len(ks) and i == ks[k_i]:
                res[ks[k_i]] = round(100 * len(found) / len(findable), 2)
                k_i += 1
        return res, len(found)

    ks = [1_000, 5_000, 10_000, 20_000, 50_000, 100_000, 200_000, 500_000, 1_000_000]
    for f in sorted(RUNOUT.glob("*.npz")):
        order = [str(p) for p in np.load(f)["pmid"]]
        res, n = curve(order, [k for k in ks if k <= len(order)])
        out[f"dense_{f.stem}"] = {"study_recall_at_k": res, "n_valid": int(np.load(f)["n_valid"])}
    score_files = sorted((RUNOUT / "screen").glob("**/scores.jsonl"))
    if score_files:
        crit = gc.chash(CRITERIA.read_text().strip())
        p = {r["id"][5:]: r["p"] for f in score_files for r in map(json.loads, open(f)) if r["criteria"] == crit}
        rows = [json.loads(l) for l in open(PROC / f"{args.query}__top{args.n}.jsonl")]
        assert all(r["pmid"] in p for r in rows), "screening incomplete"
        model_order = [r["pmid"] for r in sorted(rows, key=lambda r: (-p[r["pmid"]], r["dense_rank"]))]
        res, n_in = curve(model_order, [k for k in ks if k <= len(model_order)])
        kept = [q for q in model_order if p[q] >= 0.5]
        _, n_kept = curve(kept, [])
        out["screened"] = {"query": args.query, "n": len(rows), "studies_in_candidates": n_in,
                           "study_recall_in_candidates": round(100 * n_in / len(findable), 2),
                           "model_order_study_recall_at_k": res,
                           "kept_p>=0.5": len(kept), "studies_kept": n_kept,
                           "study_recall_kept": round(100 * n_kept / len(findable), 2),
                           "register_pmids_among_kept": sum(1 for q in kept if q in pmid_studies)}
        # possible misses: kept records not linked to any register report (with or without a study), at any level
        how = {}
        for r in reg:
            for lv in reversed(LEVELS):
                for q in r.get("links", {}).get(lv, []):
                    how[q] = lv                                  # strongest level wins
        kept_how = {}
        for q in kept:
            kept_how[how.get(q, "none")] = kept_how.get(how.get(q, "none"), 0) + 1
        out["screened"]["kept_by_link_level"] = kept_how
        by_pmid = {r["pmid"]: r for r in rows}
        miss = [q for q in kept if q not in how]
        trial = re.compile(r"random|controlled trial|placebo|double.blind|single.blind|\btrial\b", re.I)
        out["screened"]["possible_misses"] = len(miss)
        OUT.mkdir(parents=True, exist_ok=True)
        import csv
        with open(OUT / "possible_misses.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["pmid", "p", "dense_rank", "trial_words", "title"])
            for q in miss:
                r = by_pmid[q]
                is_trial = int(bool(trial.search(r["title"] + " " + r["abstract"])))
                w.writerow([q, round(p[q], 3), r["dense_rank"], is_trial, r["title"]])
        top_unreg = [(q, round(p[q], 3)) for q in model_order if q not in how][:200]
        with open(OUT / "top_not_in_register.csv", "w") as f:
            f.write("model_rank_among_unregistered,pmid,p,title\n")
            for i, (q, pp) in enumerate(top_unreg, 1):
                f.write(f'{i},{q},{pp},"{by_pmid[q]["title"].replace(chr(34), chr(39))}"\n')
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "summary.json").write_text(json.dumps(out, indent=2))
    print(json.dumps(out, indent=2))


# ---------- main ----------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["match", "registry", "hyde", "search", "texts", "screen", "report"])
    ap.add_argument("--gen", default="opus")
    ap.add_argument("--gpu", default="0")
    ap.add_argument("--query", default="hyde-opus", help="dense list to read, screen and report")
    ap.add_argument("--n", type=int, default=100_000, help="top-N dense candidates to read and screen")
    ap.add_argument("--start", type=int, default=0, help="screen: first list position (0-based) of this slice")
    ap.add_argument("--stop", type=int, default=0, help="screen: end of this slice (0 = end of the list)")
    args = ap.parse_args()
    from screening import ROOT as _  # noqa: F401  (loads .env: OPENROUTER_API_KEY)
    {"match": cmd_match, "registry": cmd_registry, "hyde": cmd_hyde, "search": cmd_search, "texts": cmd_texts,
     "screen": cmd_screen, "report": cmd_report}[args.cmd](args)


if __name__ == "__main__":
    main()
