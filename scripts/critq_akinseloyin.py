"""Akinseloyin et al. (2024) questions as an ablation question set (user, 2026-12-02).

  python3 scripts/critq_akinseloyin.py

Source: Appendix A of their supplementary material (ocae166_supplementary_data.docx, Europe PMC supplementaryFiles of
PMC11339526), stored in data/raw/akinseloyin2024/. GPT-4-generated yes/no questions from the inclusion criteria of the
31 CLEF TAR 2019 test topics (= our test 20 + test_other 11); no val reviews. All questions are yes = include, so all
get type "include" (section "akinseloyin"). Questions split over several paragraphs in the docx are joined.
Writes results/critq/questions_akinseloyin_test.json and questions_akinseloyin_test_other.json.
"""
import html, json, re, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
x = zipfile.ZipFile(ROOT / "data/raw/akinseloyin2024/ocae166_supplementary_data.docx").read("word/document.xml").decode()
paras = [html.unescape(re.sub(r"<[^>]+>", "", p)).strip() for p in re.findall(r"<w:p[ >].*?</w:p>", x, flags=re.S)]
paras = paras[:next(i for i, p in enumerate(paras) if p.startswith("Appendix B"))]

Q, cur, buf, skip = {}, None, "", False
for p in paras:
    if re.fullmatch(r"CD\d{6}", p):
        cur, skip, buf = p, True, ""   # next paragraph = selection criteria
        Q[cur] = []
    elif cur is None or not p or p.startswith("Table") or p in ("Topic", "Selection Criteria", "Questions"):
        continue
    elif skip:
        skip = False
    else:
        buf = f"{buf} {p}".strip()
        if buf.endswith("?"):
            Q[cur].append(["include", "akinseloyin", buf])
            buf = ""
assert len(Q) == 31 and all(Q.values()), {k: len(v) for k, v in Q.items()}

about = ("Akinseloyin et al. 2024 (JAMIA, doi 10.1093/jamia/ocae166), supplementary Appendix A; GPT-4 questions from "
         "the inclusion criteria; all yes = include (scripts/critq_akinseloyin.py)")
for split in ("test", "test_other"):
    ids = json.loads((ROOT / f"runs/critq/criteria_{split}.json").read_text())
    assert set(ids) <= set(Q), set(ids) - set(Q)
    out = {"_about": about} | {r: Q[r] for r in sorted(ids)}
    (ROOT / f"results/critq/questions_akinseloyin_{split}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(split, len(ids), "reviews,", sum(len(Q[r]) for r in ids), "questions")
