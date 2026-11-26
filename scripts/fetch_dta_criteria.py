"""Criteria of CLEF TAR 2019 development-set DTA topics that are missing from data/processed/cochrane_criteria.jsonl.

Same source and parsing as notebooks/data/CochraneDatasetParser.ipynb (cells 18-19): the Cochrane Library /full page,
criteria = the methods section "Criteria for considering studies for this review" (scripts/fulltext_criteria.py);
if the page shows only the abstract (no access), the abstract's "Selection criteria" (criteria_source = "abstract").
The unversioned DOI is requested; the page's citation_doi says which version was served (as for the other topics,
the current version, not necessarily the one CLEF used). Pages cached in data/raw/cochrane_full/ (shared cache).
Output: data/processed/cochrane_criteria_dta_extra.jsonl (same schema; the main file is not touched) and a list of
failures. Polite: one request every 2 s.
  python scripts/fetch_dta_criteria.py [CD... ...]   # default: the 11 topics below
  python scripts/fetch_dta_criteria.py --pmc         # parse saved PMC article pages (see below)

--pmc: where the Cochrane page gives only the abstract, the free PMC copy of the same review version has the full
methods. PMC article pages (https://pmc.ncbi.nlm.nih.gov/articles/PMC.../) saved as data/raw/cochrane_pmc/<CD>.html
(PMC asks browsers for a reCAPTCHA after a few scripted requests, so pages may have to be saved by hand) are parsed
with the same fulltext_criteria.cut() and replace the abstract criteria (criteria_source = "pmc_full"). Rows for
reviews in the main criteria file are written to the extra file too and take precedence in the stage-2 build.
"""
import json, re, sys, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fulltext_criteria as F  # noqa: E402

TOPICS = ["CD009925", "CD011548", "CD011549", "CD011975", "CD011984", "CD012019",   # 2018 training topics
          "CD011431", "CD012165", "CD012179", "CD012281", "CD012599"]                # 2018 test topics
FULL_DIR = ROOT / "data/raw/cochrane_full"
OUT = ROOT / "data/processed/cochrane_criteria_dta_extra.jsonl"
HEADERS = {"User-Agent": "Mozilla/5.0"}
PAUSE, RETRIES = 2.0, 2


def page_kind(lines):
    if F.cut(lines):
        return "full"
    if any(l == "### Selection criteria" for l in lines):
        return "abstract"
    return None


def section(lines, start, end_levels=("## ",)):
    i = next((i for i, l in enumerate(lines) if l == start), None)
    if i is None:
        return None
    j = next((j for j in range(i + 1, len(lines)) if lines[j].startswith(end_levels)), len(lines))
    return "\n".join(l for l in lines[i + 1:j] if l != "available in").strip() or None


def fetch(cd, session):
    """(html, kind, served_doi) or (None, reason, None)."""
    cached = sorted(FULL_DIR.glob(f"10_1002_14651858_{cd}_*.html")) + sorted(FULL_DIR.glob(f"10_1002_14651858_{cd}.html"))
    if cached:
        text = cached[-1].read_text(errors="replace")
    else:
        text, why = None, None
        for attempt in range(1 + RETRIES):
            try:
                r = session.get(f"https://www.cochranelibrary.com/cdsr/doi/10.1002/14651858.{cd}/full",
                                headers=HEADERS, timeout=60)
            except requests.RequestException as e:
                why = f"request error: {e!r}"; time.sleep(PAUSE * 5); continue
            time.sleep(PAUSE)
            if r.status_code != 200:
                why = f"HTTP {r.status_code}"; continue
            text = r.text
            if page_kind(F.to_lines_from_text(text, ".html")) == "full":
                break
        if text is None:
            return None, why, None
    m = re.search(r'name="citation_doi" content="([^"]+)"', text)
    doi = m.group(1) if m else None
    kind = page_kind(F.to_lines_from_text(text, ".html"))
    if kind is None:
        return None, "no criteria section on the page", doi
    if not cached:
        (FULL_DIR / (re.sub(r"[^a-zA-Z0-9]", "_", doi or f"10.1002/14651858.{cd}") + ".html")).write_text(text)
    return text, kind, doi


def extract(cd, doi, text, kind):
    lines = F.to_lines_from_text(text, ".html")
    title = re.search(r'name="citation_title" content="([^"]*)"', text)
    acc = re.search(r'accessStatus:"([^"]*)"', text)
    row = {"doi": doi, "review": cd, "title": title.group(1) if title else None,
           "access_status": acc.group(1) if acc else None, "criteria_source": kind,
           "abstract_selection_criteria": section(lines, "### Selection criteria", ("## ", "### "))}
    if kind == "full":
        row["objectives"], row["criteria"] = section(lines, "## Objectives"), F.cut(lines)
    else:
        row["objectives"] = section(lines, "### Objectives", ("## ", "### "))
        row["criteria"] = row["abstract_selection_criteria"]
    return row


PMC_DIR = ROOT / "data/raw/cochrane_pmc"
MAIN = ROOT / "data/processed/cochrane_criteria.jsonl"


def pmc(old):
    """Replace abstract criteria by the methods criteria of saved PMC pages."""
    main = {json.loads(l)["review"]: json.loads(l) for l in MAIN.open()}
    for p in sorted(PMC_DIR.glob("CD*.html")):
        cd, text = p.stem, p.read_text(errors="replace")
        if "Checking your browser" in text:
            print(f"{cd}: {p.name} is a reCAPTCHA page, not the article; save it again from the browser"); continue
        base = old.get(cd) or main.get(cd)
        if base is None:
            print(f"{cd}: not in any criteria file, skipped"); continue
        lines = F.to_lines_from_text(text, ".html")
        crit = F.cut(lines)
        doi = re.search(r'name="citation_doi" content="([^"]+)"', text)
        doi = doi.group(1) if doi else None
        if not crit:
            print(f"{cd}: no criteria section found in {p.name}"); continue
        if doi and base["doi"] and doi.lower() != base["doi"].lower():
            print(f"{cd}: PMC version {doi} differs from {base['doi']}, skipped"); continue
        old[cd] = base | {"criteria_source": "pmc_full", "criteria": crit, "pmc_doi": doi,
                          "objectives": section(lines, "## Objectives") or base.get("objectives")}
        print(f"{cd}: pmc_full, {doi}, {len(crit)} chars (was {len(base['criteria'] or '')})")
    return old


if __name__ == "__main__":
    FULL_DIR.mkdir(parents=True, exist_ok=True)
    old = {json.loads(l)["review"]: json.loads(l) for l in OUT.open()} if OUT.exists() else {}
    if sys.argv[1:] == ["--pmc"]:
        old = pmc(old)
        with OUT.open("w", encoding="utf-8") as f:
            for r in old.values():
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"{len(old)} rows in {OUT.relative_to(ROOT)}")
        sys.exit()
    todo = sys.argv[1:] or TOPICS
    session, failed = requests.Session(), {}
    for cd in todo:
        text, kind, doi = fetch(cd, session)
        if text is None:
            failed[cd] = kind
            print(f"{cd}: FAILED ({kind}; served {doi})", flush=True)
            continue
        old[cd] = extract(cd, doi, text, kind)
        r = old[cd]
        print(f"{cd}: {kind}, {doi}, access {r['access_status']}, {len(r['criteria'] or '')} chars - {r['title']}", flush=True)
    with OUT.open("w", encoding="utf-8") as f:
        for r in old.values():
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{len(old)} rows in {OUT.relative_to(ROOT)}; failed {len(failed)}: {failed}")
