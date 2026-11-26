"""Register check report (PDF): search strategy, results with figures, screening prompt, records not in the register.

  python -I reports/register_check/make_pdf.py reports/register_check/REGISTER_CHECK_<date>.pdf
Needs reportlab and pillow (not in .venv; use a separate venv). Run make_figures.py first.
"""
import json, sys
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent
OUT = Path(sys.argv[1])

FONT = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("Sans", FONT + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Bold", FONT + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Sans-Oblique", FONT + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Oblique", boldItalic="Sans-Bold")

INK, MUTED, ACCENT = colors.HexColor("#1d2733"), colors.HexColor("#5b6675"), colors.HexColor("#1f5f8b")
RULE, BAND = colors.HexColor("#c9d3de"), colors.HexColor("#eef3f7")


def style(name, **kw):
    base = dict(fontName="Sans", textColor=INK, fontSize=9.5, leading=13.5)
    base.update(kw)
    return ParagraphStyle(name, **base)


H1 = style("h1", fontName="Sans-Bold", fontSize=17, leading=21, spaceAfter=3)
SUB = style("sub", textColor=MUTED, fontSize=9, leading=12, spaceAfter=8)
H2 = style("h2", fontName="Sans-Bold", textColor=ACCENT, fontSize=12, leading=15, spaceBefore=10, spaceAfter=5)
BODY = style("body", spaceAfter=5)
BUL = style("bul", leftIndent=12, bulletIndent=2, spaceAfter=3)
CAP = style("cap", fontName="Sans-Oblique", textColor=MUTED, fontSize=8, leading=10.5, spaceBefore=2, spaceAfter=8)
CELL = style("cell", fontSize=8.2, leading=10.4)
CELLB = style("cellb", fontName="Sans-Bold", fontSize=8.2, leading=10.4)
PROMPT = style("prompt", fontSize=8.6, leading=12, spaceAfter=5)
LABEL = style("label", fontName="Sans-Bold", textColor=ACCENT, fontSize=8, leading=11, spaceAfter=2)


def P(t, s=BODY):
    return Paragraph(t, s)


def link(pmid):
    return f'<link href="https://pubmed.ncbi.nlm.nih.gov/{pmid}/" color="#1f5f8b"><u>{pmid}</u></link>'


def figure(path, width):
    from PIL import Image as PILImage
    w, h = PILImage.open(path).size
    return Image(str(path), width=width, height=width * h / w)


def boxed(flowables, width):
    t = Table([[flowables]], colWidths=[width])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), BAND), ("BOX", (0, 0), (-1, -1), 0.6, RULE),
                           ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    return t


s = json.loads((REPO / "results/gepa_pubmed/summary.json").read_text())
scr = s["screened"]
misses = json.loads((HERE / "possible_misses.json").read_text())
trial_misses = [r for r in misses if r["trial"]]
criteria = (REPO / "gepa/criteria/psychosis_gepa-pilot_0.8b-kd_sonnet-5.5.txt").read_text().strip()
W = A4[0] - 36 * mm

total = s["dense_query"]["n_valid"]
story = [P("PubMed check of the Meerkat register", H1),
         P("Cochrane Schizophrenia Group · 24 November 2026", SUB),
         P("Summary", H2),
         P("<b>Search strategy.</b> <b>Step 1, retrieval:</b> a semantic search model (MedCPT) compared one query "
           "sentence, <i>Randomised controlled trials of interventions for people with schizophrenia or other "
           f"psychotic disorders</i>, with all {total:,} PubMed records entered up to 13 January 2025 (the date of "
           "the last Meerkat entry) and ranked them by similarity. "
           f"<b>Step 2, screening:</b> the {scr['n']:,} most similar records were read by an AI screening model, "
           "which applied the selection criteria in section 2 to the title and abstract of each record and gave it "
           "a probability of inclusion P. Records with P ≥ 0.5 are kept.", BODY),
         P(f"<b>Why {scr['n']:,} records.</b> Step 1 ranks every PubMed record, so a cut-off is needed before "
           f"screening. We chose {scr['n']:,} (0.5% of PubMed) to keep the screening time at under an hour on our "
           f"two GPUs. A larger cut-off finds more: the top {scr['n']:,} contain "
           f"{scr['study_recall_in_candidates']:.0f}% of the Meerkat studies with a PubMed report, the top "
           f"1,000,000 would contain {s['dense_query']['study_recall_at_k']['1000000']:.0f}%.", BODY),
         P("Results", H2)]
for b in [
    f"<b>{s['findable_studies']:,}</b> of the {s['studies']:,} Meerkat studies have at least one report we could "
    f"locate in PubMed; the percentages below refer to these.",
    f"Step 1: the {scr['n']:,} screened records contain <b>{scr['studies_in_candidates']:,}</b> of them "
    f"({scr['study_recall_in_candidates']:.0f}%).",
    f"Step 2: the model kept <b>{scr['kept_p>=0.5']:,}</b> records, covering <b>{scr['studies_kept']:,}</b> "
    f"Meerkat studies ({scr['study_recall_kept']:.0f}%).",
    f"<b>{len(misses):,}</b> kept records could not be linked to any Meerkat report (section 3)."]:
    story.append(Paragraph(b, BUL, bulletText="•"))

story += [KeepTogether([
    P("1. Records and Meerkat studies at each step", H2),
    figure(HERE / "fig_flow.png", W * 0.92),
    P("Figure 1. Left: PubMed records at each step. Right: Meerkat studies covered at each step (a study counts "
      "when at least one of its reports is among the records); percentages refer to the "
      f"{s['findable_studies']:,} Meerkat studies with a report in PubMed.", CAP)])]

lost1 = s["findable_studies"] - scr["studies_in_candidates"]
lost2 = scr["studies_in_candidates"] - scr["studies_kept"]
story += [KeepTogether([
    P("Why Meerkat studies were missed", H2),
    P(f"Of the {s['findable_studies']:,} Meerkat studies with a report in PubMed, {lost1:,} were not among the "
      f"{scr['n']:,} retrieved records (step 1) and {lost2:,} were retrieved but given P &lt; 0.5 (step 2). "
      "<b>The main cause is that Meerkat's scope is wider than the selection criteria</b>, which ask for "
      "randomised trials in people with a psychotic disorder. Over-represented among the missed studies are:", BODY)]
    + [Paragraph(b, BUL, bulletText="•") for b in [
        "controlled trials that are not randomised (tagged CCT in Meerkat): 38% of the studies missed in step 1 and "
        "30% of those missed in step 2, against 17% and 14% of all studies at these steps;",
        "trials of antipsychotic side effects (e.g. tardive dyskinesia, parkinsonism), often without "
        "schizophrenia in the title: 10% of the studies missed in step 1, against 3% overall;",
        "mixed populations (serious mental illness, healthy volunteers, staff, carers) and older drug trials "
        "(1950s–1970s) that do not describe randomisation: only 26% of the studies missed in step 2 mention "
        "randomisation, against 62% of the kept ones;",
        "records with a title but no abstract: 40% of the studies missed in step 2, against 13% of all retrieved."]])]

story += [PageBreak(), P("2. Prompt used for screening", H2),
          P("The screening model receives the selection criteria and one record at a time and answers a yes/no "
            "question. P is the model's probability for <i>yes</i>.", BODY)]
crit = [P("SELECTION CRITERIA", LABEL)]
for line in criteria.splitlines():
    head, _, rest = line.partition(":")
    crit.append(P(f"<b>{escape(head)}:</b>{escape(rest)}", PROMPT))
crit += [Spacer(1, 3), P("QUESTION", LABEL),
         P("The record should be included in the systematic review: it meets all inclusion criteria and none of the "
           "exclusion criteria.", PROMPT),
         P("RECORD", LABEL), P("{ title, abstract } of one PubMed record (title only when there is no abstract)",
                                 PROMPT),
         P("OPTIONS", LABEL), P("A. yes &nbsp;&nbsp; B. no", PROMPT)]
story.append(boxed(crit, W))

story += [PageBreak(), P("3. Kept records not linked to Meerkat", H2),
          P(f"{len(misses):,} of the {scr['kept_p>=0.5']:,} kept records could not be linked to a Meerkat report by "
            f"PubMed ID, DOI, title, bibliographic data (journal, volume, first page, first author), a near-identical "
            f"title (also the original-language title) or a near-identical abstract. {len(trial_misses):,} of them "
            "mention a trial in title or abstract. The table lists the 30 with the highest P among those. They are "
            "candidates: some are further reports of studies that are in Meerkat under another title, or not "
            "randomised trials.", BODY), Spacer(1, 3)]
rows = [[P("#", CELLB), P("PMID", CELLB), P("Year", CELLB), P("P", CELLB), P("Title", CELLB)]]
for i, r in enumerate(trial_misses[:30], 1):
    rows.append([P(str(i), CELL), P(link(r["pmid"]), CELL), P(str(r["year"]), CELL), P(f"{r['p']:.3f}", CELL),
                 P(escape(r["title"]), CELL)])
t = Table(rows, colWidths=[9 * mm, 20 * mm, 12 * mm, 13 * mm, W - 54 * mm], repeatRows=1)
t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 4),
                       ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3),
                       ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
                       ("BACKGROUND", (0, 0), (-1, 0), BAND), ("LINEBELOW", (0, 0), (-1, 0), 0.8, ACCENT)]))
n_sim = sum(1 for r in misses if r.get("meerkat_similarity", 0) >= 0.8)
story += [t, P(f"The full list ({len(misses):,} records) is in the spreadsheet possible_misses.csv, with a PubMed "
               "link and, for each record, the most similar Meerkat report title (same publication year ± 1) with its "
               f"study ID. For {n_sim:,} records this title is very similar (≥ 80% of the title words shared), "
               "e.g. PMID 23932664, a 10-year follow-up of the OPUS trial (Meerkat study 4097): these are probably "
               "further reports "
               "of studies already in Meerkat.", CAP)]


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Sans", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "PubMed check of the Meerkat register · 24 Nov 2026")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


doc = SimpleDocTemplate(str(OUT), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm,
                        bottomMargin=17 * mm, title="PubMed check of the Meerkat register")
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print("wrote", OUT)
