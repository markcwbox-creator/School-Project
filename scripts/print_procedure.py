"""Turns docs/12_Full_Procedure.md into a web page (for copying into Word or Google Docs) and a PDF.   Usage: python scripts/print_procedure.py            (procedure)
       python scripts/print_procedure.py materials  (materials); also: design, plan, review"""
import html, re, subprocess, sys, tempfile, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; SRC, NAME = {"materials": ("07_Materials_List", "Materials"), "design": ("21_Design_Document", "Design_Document"), "plan": ("22_Three_Day_Plan", "Three_Day_Plan"), "review": ("23_Review_List", "Review_List")}.get(sys.argv[-1], ("12_Full_Procedure", "Full_Procedure")); OUT = ROOT / "docs/print" / NAME; EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
STYLE = """@page{size:Letter;margin:.8in}@page wide{size:Letter landscape;margin:.35in}body{font-family:Arial,sans-serif;font-size:11pt;line-height:1.45;color:#111;margin:0}
h1{font-size:20pt;break-after:avoid}h2{font-size:14pt;margin:18pt 0 6pt;break-after:avoid}table{border-collapse:collapse;width:100%;margin:8pt 0;font-size:9.5pt}
th,td{border:1px solid #888;padding:4pt 5pt;text-align:left;vertical-align:top}th{background:#eee}tr{break-inside:avoid}li{margin:2pt 0}code{font-size:9pt;overflow-wrap:anywhere}p{overflow-wrap:anywhere}.break{break-before:page}thead{display:table-header-group}
.wide{page:wide;break-before:page}.wide table{font-size:5.6pt;line-height:1.25;table-layout:fixed;width:100%}.wide th,.wide td{padding:1.2pt 1.8pt;overflow-wrap:anywhere}.wide code{font-size:5.6pt}"""


def inline(t):
    t = html.escape(t, quote=False); keep = []
    t = re.sub(r"`([^`]+)`", lambda m: keep.append(m[1]) or f"\0{len(keep) - 1}\0", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t); t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t); t = re.sub(r"==(.+?)==", r"<mark>\1</mark>", t); t = re.sub(r"(https?://[^\s<]+[^\s<.,)])", r'<a href="\1">\1</a>', t)
    return re.sub(r"\0(\d+)\0", lambda m: f"<code>{keep[int(m[1])]}</code>", t)



def nested(block):
    """Numbered steps or bullets, with bullets one or two levels deep inside them."""
    tag = "ol" if block[0][0].isdigit() else "ul"; items, start = [], f' start="{block[0].split(".")[0]}"' if tag == "ol" else ""
    for l in block:
        if not l.startswith(" "): items.append([re.sub(r"^(\d+\. |- )", "", l), []])
        else: items[-1][1].append(l)
    trim = lambda b: [l[len(b[0]) - len(b[0].lstrip()):] for l in b]
    return f"<{tag}{start}>" + "".join(f"<li>{inline(t)}{nested(trim(sub)) if sub else ''}</li>" for t, sub in items) + f"</{tag}>"


L = (ROOT / f"docs/{SRC}.md").read_text(encoding="utf-8").split("\n"); out, i, first = [], 0, True
while i < len(L):
    s = L[i]
    if not s.strip(): i += 1
    elif s.strip().startswith("<!-- landscape start"):                                                  # the full run list prints on landscape pages, with set column widths
        w = re.search(r"widths=([\d.,]+)", s); out.append('<div class="wide">' + ("<style>" + "".join(f".wide th:nth-child({k}){{width:{x}%}}" for k, x in enumerate(w[1].split(","), 1)) + "</style>" if w else "")); i += 1
    elif s.strip() == "<!-- landscape end -->": out.append("</div>"); i += 1
    elif s.startswith("```"):                             # a diagram: printed exactly as typed
        j = L.index("```", i + 1); out.append('<pre style="font-size:8pt;line-height:1.25;break-inside:avoid">' + html.escape("\n".join(L[i + 1:j]), quote=False) + "</pre>"); i = j + 1
    elif m := re.match(r"(#+) (.*)", s):
        n = min(len(m[1]), 3); out.append(f'<h{n}{" class=break" if m[2] == "Procedure" else ""}>{inline(m[2])}</h{n}>'); i += 1
    elif s.startswith("|"):
        rows = []
        while i < len(L) and L[i].startswith("|"): rows.append([c.strip() for c in L[i].strip().strip("|").split("|")] if L[i].strip("| ") else []); i += 1
        row = lambda r, tag: "<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in r) + "</tr>"
        out.append("<table>" + ("<thead>" + row(rows[0], "th") + "</thead>" if any(rows[0]) else "") + "<tbody>" + "".join(row(r, "td") for r in rows[2:]) + "</tbody></table>")
    elif re.match(r"\d+\. |- ", s):
        block = []
        while i < len(L) and (re.match(r"\d+\. |- |\s+- ", L[i])): block.append(L[i]); i += 1
        out.append(nested(block))
    else: out.append(f"<p>{inline(s)}</p>"); i += 1
OUT.with_suffix(".html").write_text(f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{NAME.replace('_', ' ')}</title><style>{STYLE}</style></head><body>' + "\n".join(out) + "</body></html>\n", encoding="utf-8")
pdf = OUT.with_suffix(".pdf"); pdf.unlink(missing_ok=True)      # so an old PDF can never be mistaken for a new one
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as own:
    subprocess.run([EDGE, "--headless", "--disable-gpu", f"--user-data-dir={own}", "--no-first-run", "--no-pdf-header-footer", f"--print-to-pdf={pdf}", OUT.with_suffix(".html").as_uri()], capture_output=True, timeout=120)
    for _ in range(60):
        if pdf.exists(): break
        time.sleep(0.5)
assert pdf.exists(), "Edge did not make the PDF"; time.sleep(1); print("made", OUT.with_suffix(".html").name, pdf.name, pdf.stat().st_size // 1024, "KB")
