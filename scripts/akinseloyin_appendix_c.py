"""Per-review results of Akinseloyin et al. 2024 (JAMIA, doi 10.1093/jamia/ocae166), Appendix C of the supplement
(Tables 9-12: "Scores for each SR topic in the <category> Category"), for the 31 CLEF TAR 2019 test reviews.

  .venv/bin/python scripts/akinseloyin_appendix_c.py
    reads  data/raw/akinseloyin2024qa/ocae166_supplementary_data.docx
    writes data/raw/akinseloyin2024qa/appendix_c.csv (review, category, variant, L_Rel, MAP, R@..., WSS@95, WSS@100;
           metrics as fractions, as published)

Docx quirks handled: the review id is only in the first row of its block (carried down); the BM25 row label is
auto-incremented by Word in later blocks ("BM26".."BM50", "BM32" ...) and is normalised to "BM25". Variant names are
kept as in the appendix; "Composite ReRank" = the paper's "Both_ReRank" (both re-ranking steps), checked below against
the "Average" column of Table 3 of the paper. Checks printed: rows per review and variant, category means vs Table 3.
"""
import re, zipfile
from pathlib import Path

import pandas as pd

D = Path(__file__).resolve().parent.parent / "data/raw/akinseloyin2024qa"
xml = zipfile.ZipFile(D / "ocae166_supplementary_data.docx").read("word/document.xml").decode()
body = xml[xml.find("<w:body>"):]


def text(x):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", re.sub(r"</w:p>", " ", x))).strip()


rows, category, in_c = [], None, False
for item in re.finditer(r"<w:tbl>.*?</w:tbl>|<w:p[ >].*?</w:p>", body, re.S):
    x = item.group(0)
    if not x.startswith("<w:tbl>"):
        t = text(x)
        if t.startswith("Appendix C"):
            in_c = True
        elif t.startswith("Appendix D"):
            break
        m = re.search(r"Scores for each SR topic in the (\w+) Category", t)
        if in_c and m:
            category = m.group(1)
        continue
    if not in_c:
        continue
    cells = [[text(c) for c in re.findall(r"<w:tc>.*?</w:tc>", r, re.S)]
             for r in re.findall(r"<w:tr[ >].*?</w:tr>", x, re.S)]
    header, review = cells[0], None
    assert header[:2] == ["Topic", "Models"], header
    for c in cells[1:]:
        review = c[0] or review
        variant = "BM25" if re.fullmatch(r"BM\d+", c[1]) else c[1]
        rows.append({"review": review, "category": category, "variant": variant,
                     **{h: float(v) for h, v in zip(header[2:], c[2:])}})

df = pd.DataFrame(rows)
df.to_csv(D / "appendix_c.csv", index=False)

print(df.groupby("category").review.nunique().to_string(), "\n")
cnt = df.groupby(["review", "variant"]).size()
print("duplicate (review, variant):", cnt[cnt > 1].to_dict())
per_variant = df.groupby("variant").review.nunique()
print("reviews per variant:\n" + per_variant.to_string(), "\n")
missing = {v: sorted(set(df.review) - set(df[df.variant == v].review)) for v in per_variant.index if per_variant[v] < 31}
print("missing reviews per variant:", missing, "\n")

# Table 3 of the paper ("Average" = mean over all 31 SRs): MAP, WSS@95%
TABLE3 = {"GPT QA Soft No ReRank": (0.352, 0.471), "GPT QA Hard No ReRank": (0.306, 0.450),
          "GPT QA Soft Composite ReRank": (0.396, 0.585), "GPT QA Hard Composite ReRank": (0.395, 0.577),
          "GPT QA Soft Criteria ReRank": (0.385, 0.522), "GPT QA Soft Question ReRank": (0.379, 0.492)}
for v, (m, w) in TABLE3.items():
    s = df[df.variant == v]
    print(f"{v:32s} n={s.review.nunique():2d}  MAP {s.MAP.mean():.3f} (Table 3 {m})  WSS@95 {s['WSS@95'].mean():.3f} "
          f"(Table 3 {w})")
