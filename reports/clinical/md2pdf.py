"""Markdown report -> PDF with embedded figures. Usage: python md2pdf.py REPORT.md REPORT.pdf (needs markdown, weasyprint)."""
import sys
from pathlib import Path
import markdown, weasyprint
src = Path(sys.argv[1]); out = Path(sys.argv[2])
import re
html = markdown.markdown(src.read_text(), extensions=["tables"])
html = re.sub(r'<p>(<img[^>]*>)</p>\s*<p>(<em>Figure.*?</em>)</p>', r'<div class="fig">\1<p>\2</p></div>', html, flags=re.S)
css = """
@page { size: A4; margin: 18mm 16mm; @bottom-center { content: counter(page); font-size: 8pt; color: #888; } }
body { font-family: 'DejaVu Sans', sans-serif; font-size: 9.5pt; line-height: 1.4; color: #111; }
h1 { font-size: 16pt; margin: 0 0 4pt; } h2 { font-size: 12.5pt; margin-top: 16pt; border-bottom: 1px solid #ddd; padding-bottom: 2pt; }
table { border-collapse: collapse; width: 100%; margin: 6pt 0; font-size: 7.8pt; page-break-inside: avoid; }
th, td { border: 1px solid #ccc; padding: 2.5pt 4pt; text-align: left; vertical-align: top; } th { background: #f1f1ef; }
img { max-width: 100%; max-height: 95mm; display: block; margin: 6pt auto 2pt; page-break-inside: avoid; }
.fig { page-break-inside: avoid; break-inside: avoid; } h2, h3, h4 { page-break-after: avoid; break-after: avoid; } h4 { font-size: 10pt; margin: 10pt 0 2pt; }
em { color: #444; } code { font-size: 8.5pt; background: #f4f4f2; padding: 0 2pt; }
li { margin-bottom: 2pt; }
"""
doc = f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{html}</body></html>"
weasyprint.HTML(string=doc, base_url=str(src.parent)).write_pdf(out)
