"""The three charts, written as SVG by hand. No library. The same input always gives the same bytes.

On the site the colours are CSS variables, so the charts follow light and dark mode. The
files in build/charts/ carry fixed light colours, for the paper and for reuse.
"""
import json
from html import escape

from common import BUILD, index, load
from wording import OUTCOME, SPEECH, lower, span

FIXED = {"--bg": "#ffffff", "--ink": "#191919", "--soft": "#666666", "--line": "#e2e2e2", "--fill": "#257de0", "--warm": "#d9480f", "--track": "#dbe9fa"}
FONT = 'font-family="system-ui,-apple-system,Helvetica,Arial,sans-serif" font-size="13"'


def svg(width, height, label, parts):
    return (f'<svg class="chart" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-label="{escape(label)}" '
            f'xmlns="http://www.w3.org/2000/svg" {FONT}>' + "".join(parts) + "</svg>")


def text(x, y, words, anchor="start", fill="--ink", extra=""):
    return f'<text x="{x:g}" y="{y:g}" text-anchor="{anchor}" fill="var({fill})"{extra}>{escape(str(words))}</text>'


def legend(y, warm, cool):
    return [f'<line x1="0" y1="{y - 4}" x2="18" y2="{y - 4}" stroke="var(--warm)" stroke-width="2"/>', text(24, y, warm),
            f'<line x1="110" y1="{y - 4}" x2="128" y2="{y - 4}" stroke="var(--fill)" stroke-width="2"/>', text(134, y, cool)]


def when(ym):
    return int(ym[:4]) + (int(ym[5:7]) - 1) / 12


def timeline(result, metrics):
    """Each gap from the first reading to the latest. Longest first."""
    groups = [("Found in two separate audits", [c for c in result["persistent"] if c["two_audits"]]),
              ("Both years printed in one report", [c for c in result["persistent"] if not c["two_audits"]])]
    findings = index(load("findings"), "finding_id")
    first, last, left, right, row = 2002, 2026, 330, 690, 26
    x = lambda ym: left + (when(ym) - first) * (right - left) / (last - first)
    parts, y = [], 24
    height = 66 + sum(30 + row * len(rows) for _, rows in groups if rows)
    for year in range(first, last + 1, 4):
        at = x(f"{year}-01")
        parts += [f'<line x1="{at:g}" y1="22" x2="{at:g}" y2="{height - 34}" stroke="var(--line)"/>', text(at, 14, year, "middle", "--soft")]
    for title, rows in groups:
        if not rows:
            continue
        y += 26
        parts.append(text(0, y, title, extra=' font-weight="600"'))
        for c in rows:
            y += row
            a, b = findings[c["from_finding"]]["as_of"], findings[c["to_finding"]]["as_of"]
            worse = c["status"] == "REPEATED_WORSENED"
            colour, name = ("--warm" if worse else "--fill"), f"{c['service']}: {lower(metrics[c['metric_id']]['label'])}"
            tip = f"{name}, {a} to {b}, {span(c['months'])}{', got worse' if worse else ''}"
            parts.append(f'<g><title>{escape(tip)}</title><rect x="0" y="{y - 17:g}" width="780" height="{row}" fill="transparent"/>'
                         + text(0, y, name.replace("Andhra Pradesh and Telangana", "AP and Telangana"))
                         + f'<line x1="{x(a):.1f}" y1="{y - 4:g}" x2="{x(b):.1f}" y2="{y - 4:g}" stroke="var({colour})" stroke-width="2"/>'
                         + "".join(f'<circle cx="{x(d):.1f}" cy="{y - 4:g}" r="4.5" fill="var({colour})" stroke="var(--bg)" stroke-width="2"/>' for d in (a, b))
                         + text(780, y, f"{c['months'] / 12:.1f} years", "end") + "</g>")
        y += 4
    parts += legend(height - 10, "Got worse", "Reported again")
    return svg(780, height, f"Timeline of {len(result['persistent'])} gaps, from first to latest reading", parts)


def slope(result, metrics):
    """Percentages with the same definition at both dates. Lower is better for all of them."""
    points = {p["finding_id"]: p for s in result["services"].values() for x in s["series"] for p in x["points"]}
    rows = [(c, float(points[c["from_finding"]]["value"]), float(points[c["to_finding"]]["value"]))
            for s in result["services"].values() for c in s["comparisons"]
            if c["comparability_verdict"] == "COMPARABLE" and metrics[c["metric_id"]]["kind"] == "RATE"]
    assert all(metrics[c["metric_id"]]["better"] == "down" for c, _, _ in rows)
    y = lambda v: 330 - v * 2.9
    parts = [text(210, 20, "Earlier reading", "end", "--soft"), text(390, 20, "Later reading", "start", "--soft"),
             f'<line x1="220" y1="30" x2="220" y2="336" stroke="var(--line)"/><line x1="380" y1="30" x2="380" y2="336" stroke="var(--line)"/>']
    place = {}
    for side in (1, 2):  # keep labels at least 17 units apart
        floor = None
        for item in sorted(rows, key=lambda r: r[side]):
            at = y(item[side]) + 4
            at = at if floor is None else min(at, floor - 17)
            place[item[0]["comparison_id"], side], floor = at, at
    for c, a, b in rows:
        worse = c["status"] == "REPEATED_WORSENED"
        colour, key = "--warm" if worse else "--fill", c["comparison_id"]
        old, new = points[c["from_finding"]], points[c["to_finding"]]
        name = f"{c['service']}, {lower(metrics[c['metric_id']]['label'])}"
        parts.append(f'<g><title>{escape(name)}: {old["value"]}% in {old["as_of"]}, {new["value"]}% in {new["as_of"]}</title>'
                     f'<line x1="220" y1="{y(a):.1f}" x2="380" y2="{y(b):.1f}" stroke="var({colour})" stroke-width="2"/>'
                     + "".join(f'<circle cx="{cx}" cy="{y(v):.1f}" r="4.5" fill="var({colour})" stroke="var(--bg)" stroke-width="2"/>' for cx, v in ((220, a), (380, b)))
                     + text(208, place[key, 1], f"{old['value']}%  ({old['as_of'][:4]})", "end")
                     + text(392, place[key, 2], f"{new['value']}%  ({new['as_of'][:4]})  {name}") + "</g>")
    parts += legend(360, "Got worse", "Improved")
    return svg(780, 370, f"Before and after for {len(rows)} shortfall percentages", parts)


def replies(result):
    """How many replies of each kind, then what became of the promises."""
    every = [r for s in result["services"].values() for r in s["replies"]]
    promised = [r for r in every if r["speech_act"].startswith("PROMISE")]
    acts = [(SPEECH[k], sum(r["speech_act"] == k for r in every)) for k in SPEECH]
    after = [(OUTCOME[k], sum(r["outcome"] == k for r in promised)) for k in OUTCOME if k != "NOT_A_COMMITMENT"]
    widest = max(n for _, n in acts + after)
    parts, y = [], 0
    for title, rows in ((f"What governments told the auditor: {len(every)} entries", acts), (f"What became of the {len(promised)} promises", after)):
        y += 22
        parts.append(text(0, y, title, extra=' font-weight="600"'))
        for name, n in rows:
            y += 26
            size = 430 * n / widest
            r = min(4, size / 2)
            bar = f"M250 {y - 13}h{size - r:.1f}a{r:g} {r:g} 0 0 1 {r:g} {r:g}v{16 - 2 * r:g}a{r:g} {r:g} 0 0 1 -{r:g} {r:g}h-{size - r:.1f}z" if n else ""
            parts.append(f'<g><title>{escape(name)}: {n}</title>' + text(0, y, name) + f'<path d="{bar}" fill="var(--fill)"/>' + text(258 + size, y, n) + "</g>")
        y += 14
    return svg(740, y, "Replies by type, and what became of the promises", parts)


def fixed(chart):
    for name, colour in FIXED.items():
        chart = chart.replace(f"var({name})", colour)
    return chart.replace(FONT + ">", FONT + f'><rect width="100%" height="100%" fill="{FIXED["--bg"]}"/>', 1)


def build(result):
    metrics = index(load("metrics"), "metric_id")
    return {"unresolved-timeline": timeline(result, metrics), "before-after": slope(result, metrics), "reply-breakdown": replies(result)}


if __name__ == "__main__":
    out = BUILD / "charts"
    out.mkdir(parents=True, exist_ok=True)
    made = build(json.loads((BUILD / "analysis.json").read_text(encoding="utf-8")))
    for name, chart in made.items():
        (out / f"{name}.svg").write_text(fixed(chart) + "\n", encoding="utf-8")
    print(f"charts: {len(made)} SVG files")
