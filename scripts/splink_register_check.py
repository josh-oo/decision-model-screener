"""Probabilistic record linkage (Splink, Fellegi-Sunter) of PubMed records kept by the register check to the Meerkat
register, as an independent check of the rule-based linking in gepa_pubmed_search.py (cmd_registry).

Splink's m/u parameters are estimated on all kept records (P >= 0.5 among the 200,000 screened) against all Meerkat
reports; link probabilities are reported for the 30 records listed in the register-check report (kept, not linked to
Meerkat by our rules, trial words, highest P).

  python scripts/splink_register_check.py fields   # bibliographic fields of the kept records from the local baseline
  python scripts/splink_register_check.py link     # train the model, predict for the 30, write the results
"""
import gzip, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import gepa_pubmed_search as g  # noqa: E402

KEPT_FIELDS = g.PROC / "kept_fields.jsonl"
MISSES = ROOT / "reports" / "register_check" / "possible_misses.json"
OUT = ROOT / "results" / "gepa_pubmed" / "splink"
N_LIST = 30


def kept_pmids():
    import gepa_criteria as gc
    crit = gc.chash(g.CRITERIA.read_text().strip())
    p = {r["id"][5:]: r["p"] for f in sorted((g.RUNOUT / "screen").glob("**/scores.jsonl"))
         for r in map(json.loads, open(f)) if r["criteria"] == crit}
    rows = [json.loads(l) for l in open(g.PROC / "query__top200000.jsonl")]
    return {r["pmid"] for r in rows if p[r["pmid"]] >= 0.5}


_WANT = set()


def _scan(name):
    text = gzip.open(g.SRC / name).read().decode("utf-8")
    out = []
    for art in text.split("<PubmedArticle>")[1:]:
        own = art.split("<ReferenceList", 1)[0]
        pmid = re.search(r"<PMID[^>]*>(\d+)</PMID>", own).group(1)
        if pmid not in _WANT:
            continue
        dois = sorted({g.norm_doi(d) for d in re.findall(r'(?:EIdType|IdType)="doi"[^>]*>([^<]+)<', own)})
        title, vtitle, issns, year, vol, page, au, _ = g._art_fields(own)
        out.append({"pmid": pmid, "title": html.unescape(title), "vtitle": html.unescape(vtitle),
                    "issns": sorted(issns), "year": year, "vol": vol, "page": page, "au": au, "dois": dois})
    return out


def cmd_fields():
    import multiprocessing as mp
    _WANT.update(kept_pmids())
    files = sorted(Path(f).name for f in g.glob.glob(str(g.SRC / "pubmed26n*.xml.gz")))
    print(f"{len(_WANT)} kept PMIDs, {len(files)} files", flush=True)
    got = {}
    with mp.get_context("fork").Pool(48) as pool:
        for i, rows in enumerate(pool.imap_unordered(_scan, files, chunksize=4)):
            for r in rows:
                got[r["pmid"]] = r          # later files (updates of the same PMID) are rare; keep any one
            if i % 200 == 0:
                print(f"  {i}/{len(files)}", flush=True)
    with open(KEPT_FIELDS, "w") as f:
        for r in got.values():
            f.write(json.dumps(r) + "\n")
    print(f"wrote {len(got)} records ({len(_WANT) - len(got)} not found)")


def tables():
    """Left: kept PubMed records, one row per title (article title, vernacular title). Right: Meerkat reports, one
    row per title (title, original title). Columns compared by the model."""
    import sqlite3
    import pandas as pd
    left = []
    for r in map(json.loads, open(KEPT_FIELDS)):
        for k, t in (("t", r["title"]), ("v", r["vtitle"])):
            if g.norm_title(t):
                left.append({"unique_id": f"{r['pmid']}_{k}", "rec": r["pmid"], "title": g.norm_title(t),
                             "words": sorted(g.title_words(t)), "doi": r["dois"][0] if r["dois"] else None,
                             "year": r["year"], "au": r["au"] or None, "vol": r["vol"] or None,
                             "page": r["page"] or None, "issn": r["issns"][0] if r["issns"] else None})
    db = sqlite3.connect(f"file:{g.DATA / 'meerkat.db'}?mode=ro", uri=True)
    reps, _ = g.registry_index(db)
    right = []
    for rid, r in reps.items():
        for k, t in (("t", r["title"]), ("o", r["otitle"])):
            if g.norm_title(t) or k == "t":       # a report without title keeps one row (DOI, bibliographic data)
                right.append({"unique_id": f"{rid}_{k}", "rec": str(rid), "title": g.norm_title(t) or None,
                              "words": sorted(g.title_words(t)), "doi": r["doi"] or None, "year": r["year"],
                              "au": r["au"] or None, "vol": r["vol"] or None, "page": r["page"] or None,
                              "issn": r["issn"] or None})
    L, R = pd.DataFrame(left), pd.DataFrame(right)
    for d in (L, R):
        d["year"] = d["year"].astype("Int64")
    return L, R, reps


def settings():
    import splink.comparison_level_library as cll
    import splink.comparison_library as cl
    from splink import SettingsCreator, block_on
    title = cl.CustomComparison(output_column_name="title", comparison_levels=[
        cll.NullLevel("title"), cll.ExactMatchLevel("title"),
        cll.ArrayIntersectLevel("words", 6), cll.JaroWinklerLevel("title", 0.92),
        cll.ArrayIntersectLevel("words", 3), cll.ElseLevel()])
    year = cl.CustomComparison(output_column_name="year", comparison_levels=[
        cll.NullLevel("year"), cll.ExactMatchLevel("year"), cll.AbsoluteDifferenceLevel("year", 1),
        cll.ElseLevel()])
    return SettingsCreator(
        link_type="link_only", unique_id_column_name="unique_id",
        comparisons=[cl.ExactMatch("doi"), title, cl.JaroWinklerAtThresholds("au", [0.95, 0.88]), year,
                     cl.ExactMatch("vol"), cl.ExactMatch("page"), cl.ExactMatch("issn")],
        blocking_rules_to_generate_predictions=[block_on("doi"), block_on("title"), block_on("au", "page"),
                                                block_on("issn", "vol"), block_on("au", "year"),
                                                "l.words[1] = r.words[1] and l.year = r.year"],
        retain_intermediate_calculation_columns=True)


def pair_ids(pr):
    """PMID and Meerkat report of each predicted pair (Splink orders the two datasets by name, so check the side)."""
    pm = pr["source_dataset_l"] == "pubmed"
    left, right = pr["unique_id_l"].str.split("_").str[0], pr["unique_id_r"].str.split("_").str[0]
    pr["pmid"] = left.where(pm, right)
    pr["report"] = right.where(pm, left).astype(int)
    return pr


def cmd_link():
    import pandas as pd
    from splink import Linker, block_on
    from splink.backends.duckdb import DuckDBAPI
    L, R, reps = tables()
    print(f"left {len(L)} rows, right {len(R)} rows", flush=True)
    api = DuckDBAPI()
    linker = Linker([api.register(L, dataset_display_name="pubmed"), api.register(R, dataset_display_name="meerkat")],
                    settings())
    linker.training.estimate_probability_two_random_records_match([block_on("doi"), block_on("title")], recall=0.7)
    linker.training.estimate_u_using_random_sampling(max_pairs=2e7, seed=1)
    for br in [block_on("doi"), block_on("title"), block_on("au", "page")]:
        linker.training.estimate_parameters_using_expectation_maximisation(br)
    OUT.mkdir(parents=True, exist_ok=True)
    linker.misc.save_model_to_json(str(OUT / "model.json"), overwrite=True)
    linker.visualisations.match_weights_chart().save(str(OUT / "match_weights.html"))

    # sanity check on all kept records: agreement with the rule-based links (blocked prediction)
    reg = [json.loads(l) for l in open(g.PROC / "registry.jsonl")]
    rule = {}
    for r in reg:
        for q in r["pmids"]:
            rule.setdefault(q, set()).add(r["report"])
    pk = linker.inference.predict(threshold_match_probability=0.5).as_pandas_dataframe()
    pk = pair_ids(pk)
    sp = pk.groupby("pmid")["report"].apply(set).to_dict()
    kept = set(L.rec)
    a = {"kept": len(kept), "rule_linked": sum(q in rule for q in kept), "splink_linked": sum(q in sp for q in kept),
         "both": sum(q in rule and q in sp for q in kept),
         "rule_only": sum(q in rule and q not in sp for q in kept),
         "splink_only": sum(q in sp and q not in rule for q in kept),
         "both_same_report": sum(bool(rule[q] & sp[q]) for q in kept if q in rule and q in sp)}
    print("kept-set agreement (Splink P >= 0.5):", json.dumps(a), flush=True)
    (OUT / "kept_agreement.json").write_text(json.dumps(a, indent=1))
    pd.DataFrame([{"pmid": q, "title": L[L.rec == q].title.iloc[0], "reports": sorted(sp[q]),
                   "meerkat_title": reps[min(sp[q])]["title"]} for q in kept if q in sp and q not in rule]
                 ).to_csv(OUT / "kept_splink_only.csv", index=False)
    how = {}
    for r in reg:
        for lv in reversed(g.LEVELS):
            for q in r.get("links", {}).get(lv, []):
                how[q] = lv
    pd.DataFrame([{"pmid": q, "rule_level": how.get(q, ""), "title": L[L.rec == q].title.iloc[0],
                   "reports": sorted(rule[q]), "meerkat_title": reps[min(rule[q])]["title"]}
                  for q in kept if q in rule and q not in sp]).to_csv(OUT / "kept_rule_only.csv", index=False)

    # the 30 listed records against every Meerkat row (no blocking: all pairs are scored)
    listed = [r for r in json.load(open(MISSES)) if r["trial"]][:N_LIST]
    ids = {r["pmid"] for r in listed}
    L30 = L[L.rec.isin(ids)]
    assert set(L30.rec) == ids, ids - set(L30.rec)
    s = json.load(open(OUT / "model.json"))
    s["blocking_rules_to_generate_predictions"] = ["1=1"]
    api2 = DuckDBAPI()
    lk = Linker([api2.register(L30, dataset_display_name="pubmed"), api2.register(R, dataset_display_name="meerkat")], s)
    pr = lk.inference.predict().as_pandas_dataframe()        # every pair, to show the closest report
    pr = pair_ids(pr)
    best = pr.sort_values("match_probability", ascending=False).groupby("pmid").head(3)
    best.to_csv(OUT / "listed30_top3_pairs.csv", index=False)
    studies = {}
    import sqlite3
    db = sqlite3.connect(f"file:{g.DATA / 'meerkat.db'}?mode=ro", uri=True)
    for sid, rid in db.execute("select CRGStudyID, CRGReportID from tblStudyReport"):
        studies.setdefault(rid, []).append(sid)
    rows = []
    for i, r in enumerate(listed, 1):
        b = pr[pr.pmid == r["pmid"]].sort_values("match_probability", ascending=False)
        top = b.iloc[0] if len(b) else None
        rows.append({"rank": i, "pmid": r["pmid"], "p_include": r["p"], "title": r["title"],
                     "splink_match_probability": round(float(top.match_probability), 4) if top is not None else 0.0,
                     "meerkat_report": int(top.report) if top is not None else None,
                     "meerkat_studies": studies.get(int(top.report), []) if top is not None else [],
                     "meerkat_title": reps[int(top.report)]["title"] if top is not None else "",
                     "match_weight": round(float(top.match_weight), 2) if top is not None else None,
                     "gamma": {c: int(top[f"gamma_{c}"]) for c in ("doi", "title", "au", "year", "vol", "page", "issn")}
                     if top is not None else {}})
    df = pd.DataFrame(rows)
    df.to_csv(OUT / "listed30.csv", index=False)
    pd.set_option("display.width", 250, "display.max_colwidth", 70)
    print(df[["rank", "pmid", "splink_match_probability", "meerkat_report", "meerkat_studies", "title",
              "meerkat_title"]].to_string(index=False))
    for t in (0.5, 0.9):
        print(f"P(match) >= {t}: {(df.splink_match_probability >= t).sum()} of {len(df)}")


if __name__ == "__main__":
    {"fields": cmd_fields, "link": cmd_link}[sys.argv[1]]()
