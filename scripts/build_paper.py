"""Write paper/dobara_whitepaper.md from paper/template.md. Every figure comes from the CSV files.

--pdf also writes the .tex and .pdf. That needs pandoc and tectonic. Without it, the script says
whether the committed .pdf was made from the current text.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

import charts
from common import BUILD, QUOTED_TABLES, ROOT, index, load, month_name
from wording import DECLINE, STATUS, lower, reading, span, thousands

PAPER = ROOT / "paper"
NAME = "dobara_whitepaper"


def grid(head, rows, right=(), widths=None):
    """widths are relative. Pandoc reads them from the number of dashes when a line is long."""
    rule = ["-" * w + ":" * (h in right) for h, w in zip(head, widths or [3] * len(head))]
    return "\n".join("| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in (head, rule, *rows))


def tables(result):
    sources = index(load("sources"), "source_id")
    found = {p["finding_id"]: (p, s["metric"]) for v in result["services"].values() for s in v["series"] for p in s["points"]}
    said = lambda fid: reading(found[fid][0], found[fid][1]["kind"])
    label = lambda c: f"{c['service']}: {lower(found[c['to_finding']][1]['label'])}"
    when = lambda c: f"{month_name(found[c['from_finding']][0]['as_of'])} to {month_name(found[c['to_finding']][0]['as_of'])}"
    every = [c for s in result["services"].values() for c in s["comparisons"]]
    para = lambda c: "; ".join(f"{found[c[k]][0]['source_id']}, {found[c[k]][0]['para_no']}" for k in ("from_finding", "to_finding"))
    why = Counter(c["decline_code"] for c in every if c["decline_code"])
    return {
        "services": grid(["Service", "Audits", "Years ending", "Pairs compared", "Pairs declined"],
                         [[n, len(s["audits"]), f"{s['first_year']} to {s['last_year']}" if len(s["audits"]) > 1 else s["last_year"],
                           sum(c["comparability_verdict"] == "COMPARABLE" for c in s["comparisons"]), sum(c["comparability_verdict"] != "COMPARABLE" for c in s["comparisons"])]
                          for n, s in sorted(result["services"].items())], ("Audits", "Pairs compared", "Pairs declined")),
        "persistent": grid(["Gap", "Readings", "Time", "Status", "Source and paragraph"],
                           [[label(c), when(c), span(c["months"]), STATUS[c["status"]], para(c)] for c in result["persistent"] if c["two_audits"]], widths=(34, 24, 14, 14, 26)),
        "counts": grid(["What was counted", "Earlier", "Later", "Dates"], [[label(c), said(c["from_finding"]), said(c["to_finding"]), when(c)] for c in every if c["status"] == "PARTIAL_PROGRESS"], widths=(40, 20, 20, 32)),
        "declined": grid(["Reason", "Pairs"], [[DECLINE[k][0].upper() + DECLINE[k][1:], n] for k, n in why.most_common()], ("Pairs",)),
        "sources": "\n".join(f"- `{i}`: [{s['title']}](<{s['url'].replace(' ', '%20')}>)" for i, s in sources.items()),
    }


def values(result):
    """Every name the template may use."""
    out = {k: v for k, v in result["totals"].items() if isinstance(v, int)} | result["totals"]["speech_acts"] | {"as_of": result["as_of"]}
    for table, key in QUOTED_TABLES.items():
        out |= {f"{rid}.{field}": value for rid, row in index(load(table), key).items() for field, value in row.items()}
    out |= {k: thousands(v) for k, v in out.items() if k.endswith((".available", ".required")) and v}
    first = next(c for c in result["persistent"] if c["two_audits"])
    label = index(load("metrics"), "metric_id")[first["metric_id"]]["label"]
    rows = index(load("findings"), "finding_id")
    out["accepted"] = out["comparisons"] - out["declined"]
    out["longest"] = f"{span(first['months'])} ({first['service']}, {lower(label)})"
    out["assam_rise"] = int(rows["AS26-ST"]["available"]) - int(rows["AS18-ST"]["available"])
    out |= {f"table:{k}": v for k, v in tables(result).items()}
    out |= {f"chart:{k}": f"![{re.search('aria-label=.([^\"]+)', v)[1]}](../build/charts/{k}.svg)" for k, v in charts.build(result).items()}
    return out


def fill(template, names):
    return re.sub(r"\{\{(.+?)\}\}", lambda m: str(names[m[1]]), template)


def tikz(svg):
    """Redraw one of our own SVG charts in TikZ, so the .tex file needs no image files."""
    root, colours = ET.fromstring(re.sub(r' xmlns="[^"]+"', "", svg)), {v.strip("#"): "db" + k.strip("-") for k, v in charts.FIXED.items()}
    colour = lambda e, key: colours.get((e.get(key) or "").strip("#"))
    tex = lambda s: re.sub(r"([%&#_$])", r"\\\1", s)
    k = 430 / float(root.get("width"))
    out = [r"\begin{center}\begin{tikzpicture}[x=%.4fpt,y=-%.4fpt]" % (k, k)]
    for e in root.iter():
        n = lambda key: float(e.get(key))
        if e.tag == "line":
            out.append(rf"\draw[{colour(e, 'stroke')},line width=.6pt] ({n('x1')},{n('y1')})--({n('x2')},{n('y2')});")
        elif e.tag == "circle":
            out.append(rf"\fill[{colour(e, 'fill')}] ({n('cx')},{n('cy')}) circle (2pt);")
        elif e.tag == "text":
            side = {"start": "base west", "end": "base east", "middle": "base"}[e.get("text-anchor")]
            words = rf"\textbf{{{tex(e.text)}}}" if e.get("font-weight") else tex(e.text)
            out.append(rf"\node[anchor={side},inner sep=0,text={colour(e, 'fill')},font=\fontsize{{7.2}}{{8}}\selectfont] at ({n('x')},{n('y')}) {{{words}}};")
        elif e.tag == "path" and e.get("d"):
            x, y, w = map(float, re.match(r"M([\d.]+) ([\d.]+)h([\d.]+)", e.get("d")).groups())
            out.append(rf"\fill[{colour(e, 'fill')}] ({x},{y}) rectangle ({x + w + 4:.1f},{y + 16});")
    return "\n".join(out + [r"\end{tikzpicture}\end{center}"])


def stamp(text, made):
    return hashlib.sha256("".join([text, *made.values()]).encode()).hexdigest() + "\n"


def main(argv):
    result = json.loads((BUILD / "analysis.json").read_text(encoding="utf-8"))
    text = fill((PAPER / "template.md").read_text(encoding="utf-8"), values(result))
    made = {k: charts.fixed(v) for k, v in charts.build(result).items()}
    (PAPER / f"{NAME}.md").write_text(text, encoding="utf-8")
    mark = PAPER / "pdf_made_from.sha256"
    if "--pdf" in argv:
        head = r"\usepackage{tikz}\usepackage{etoolbox}\AtBeginEnvironment{longtable}{\footnotesize}" + "".join(
            rf"\definecolor{{db{k.strip('-')}}}{{HTML}}{{{v.strip('#').upper()}}}" for k, v in charts.FIXED.items())
        body = re.sub(r"!\[[^\]]*\]\(\.\./build/charts/(.+?)\.svg\)", lambda m: f"\n```{{=latex}}\n{tikz(made[m[1]])}\n```\n", text)
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "head.tex").write_text(head)
            subprocess.run(["pandoc", "-f", "markdown", "-t", "latex", "-s", "-H", f"{tmp}/head.tex", "-V", "geometry:a4paper,margin=24mm", "-V", "colorlinks=true",
                            "-V", "fontsize=10pt", "-o", str(PAPER / f"{NAME}.tex")], input=body, text=True, check=True)
        subprocess.run(["tectonic", "-X", "compile", "--outdir", str(PAPER), str(PAPER / f"{NAME}.tex")], check=True)
        mark.write_text(stamp(text, made))
    current = mark.exists() and mark.read_text() == stamp(text, made)
    print("paper: Markdown written," + (" PDF matches it" if current else " PDF is older than the text. Run: python3 scripts/build_paper.py --pdf"))
    return 0 if current else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
