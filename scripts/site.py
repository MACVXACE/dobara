"""Build the static site in build/site/. Works from file://. No outside requests, and nothing needs JavaScript."""
import json
import re
import shutil
import tempfile
from collections import Counter
from html import escape
from pathlib import Path

import charts
import open_data
import toolkits
from common import BUILD, DATA, FRAGMENT, ROOT, SITE, index, load, month_name
from wording import CITATION, DECLINE, OUTCOME, OVERSIGHT, RULE, RULE_NOTES, SPEECH, STATUS, THEME, link, lower, reading, reference, span, step_text

CSS = """
:root{color-scheme:light;--bg:#fff;--ink:#191919;--soft:#666;--line:#e2e2e2;--fill:#257de0;--warm:#d9480f;--track:#dbe9fa;--panel:#f6f6f6;--mark:#ffe08a}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#191919;--ink:#efefef;--soft:#a6a6a6;--line:#383838;--fill:#338ced;--warm:#e8590c;--track:#22364d;--panel:#222;--mark:#6b5310}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
main,header,footer{max-width:62rem;margin:0 auto;padding:1.25rem}header a,.jump a{margin-right:1.1rem}
a{color:inherit;text-underline-offset:3px}h1{font-size:1.9rem;line-height:1.2;margin:1rem 0 .5rem}h2{font-size:1.3rem;margin:2.6rem 0 .5rem}h3{font-size:1.05rem;margin:2rem 0 .3rem}
p,li{max-width:44rem}.soft,footer{color:var(--soft);font-size:.9rem}.wrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}th,td{text-align:left;vertical-align:top;padding:.5rem .8rem .5rem 0;border-bottom:1px solid var(--line)}
th{font-size:.85rem;color:var(--soft);font-weight:600;vertical-align:bottom}td.n,th.n{text-align:right}td.n{white-space:nowrap}
.meter{display:block;width:9rem;height:8px;border-radius:4px;background:var(--track);margin:.3rem 0;overflow:hidden}.meter i{display:block;height:100%;background:var(--fill);border-radius:4px}
q{quotes:"“" "”"}blockquote{margin:.2rem 0;padding:0;font-size:.95rem;color:var(--soft);max-width:44rem}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(7.1rem,1fr));gap:1.2rem 1.3rem;margin:1.8rem 0;padding:0}.cards div{border-top:1px solid var(--line);padding-top:.5rem}
.cards dt{font-size:.85rem;color:var(--soft);line-height:1.35}.cards dd{margin:0;font-size:1.7rem;line-height:1.2}.cards div{display:flex;flex-direction:column-reverse;justify-content:flex-end}
.chart{display:block;height:auto;min-width:40rem;max-width:100%}
article{border-left:1px solid var(--line);padding:.1rem 0 .9rem 1rem}article h4{margin:0;font-size:.95rem}article.reply h4{font-weight:500}
.verdict{padding-left:1rem;border-left:3px solid var(--fill);margin:.2rem 0 1rem}.verdict.warm{border-color:var(--warm)}.verdict.none{border-color:var(--line)}
details summary{cursor:pointer}details{margin:.4rem 0}.proof summary,.soft summary{font-size:.9rem}.proof img{display:block;max-width:100%;height:auto;margin:.6rem 0;border:1px solid var(--line);background:#fff}
.context{font-size:.88rem;color:var(--soft);background:var(--panel);padding:.7rem 1rem;border-radius:6px;overflow-wrap:anywhere}mark{background:var(--mark);color:inherit}
code,pre{font-size:.82rem;overflow-wrap:anywhere;white-space:pre-wrap}pre{background:var(--panel);padding:.8rem 1rem;border-radius:6px}
form{display:flex;flex-wrap:wrap;gap:.8rem;margin:1rem 0}form label{font-size:.85rem;color:var(--soft)}select,input,button{display:block;font:inherit;color:var(--ink);background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:.35rem .5rem;max-width:100%}
.why{min-width:9.5rem}.js{display:none}.brief{display:none}
@media(max-width:44rem){.stack thead{display:none}.stack tr{display:block;border-bottom:1px solid var(--line);padding:.6rem 0}.stack td{display:block;border:0;padding:.1rem 0;text-align:left;white-space:normal}.stack td[data-l]:before{content:attr(data-l) ": ";color:var(--soft);font-size:.85rem}.stack td:first-child{font-weight:600}.stack td br{display:none}}
@media print{:root{--bg:#fff;--ink:#000;--soft:#444;--line:#bbb;--track:#ddd}@page{size:A4;margin:14mm}header,footer,main{display:none}main.keep,main.keep+footer{display:block}
.brief{display:block;font-size:9.5pt;line-height:1.35}.brief h1{font-size:15pt;margin:0 0 2mm}.brief h2{font-size:10.5pt;margin:3.5mm 0 1mm}.brief p,.brief li{max-width:none;margin:0 0 1.2mm}.brief ul{margin:0;padding-left:4.5mm}}
"""
FILTER_JS = """
(function(){var f=document.getElementById('filters'),r=[].slice.call(document.querySelectorAll('#rows tr')),n=document.getElementById('shown'),b=document.getElementById('all'),open=false;
f.style.display='flex';function go(){var s=f.elements,q=s.q.value.toLowerCase().trim(),used=q||s.state.value||s.theme.value||s.status.value,k=0;
r.forEach(function(t){var d=t.dataset,ok=(!s.state.value||d.state===s.state.value)&&(!s.theme.value||d.theme===s.theme.value)&&(!s.status.value||d.status===s.status.value)&&(!q||t.textContent.toLowerCase().indexOf(q)>-1);
k+=ok;t.hidden=!ok||(!used&&!open&&k>12)});n.textContent=k+' of '+r.length+' rows match.';b.style.display=used||open?'none':'inline-block'}
f.addEventListener('input',go);f.addEventListener('submit',function(e){e.preventDefault()});b.onclick=function(){open=true;go()};go()})();
"""


class Site:
    def __init__(self, result, out):
        self.out, self.result, self.totals, self.as_of = out, result, result["totals"], result["as_of"]
        self.sources = index(load("sources"), "source_id")
        self.passages = index(load("passages"), "row_id")
        self.exhibits = json.loads((ROOT / "exhibits" / "exhibits_manifest.json").read_text(encoding="utf-8"))
        self.found = {p["finding_id"]: (p, s["metric"]) for v in result["services"].values() for s in v["series"] for p in s["points"]}

    # ---- shared pieces
    def page(self, path, title, body, brief="", keep=True):
        up = "../" * path.count("/")
        nav = "".join(f'<a href="{up}{href}">{label}</a>' for href, label in (
            ("index.html", "Dobara"), ("all-states.html", "All States and UTs"), ("methodology.html", "Methodology and corrections")))
        cite = CITATION.format(as_of=self.as_of)
        bib = (f"@misc{{dobara2026,\n  title = {{Dobara: repeat findings in CAG audits of Indian fire services}},\n  author = {{{{Dobara project}}}},\n"
               f"  year = {{2026}},\n  version = {{2}},\n  note = {{Data as of {self.as_of}, CC BY 4.0}}\n}}")
        data = {"@context": "https://schema.org", "@type": "Dataset", "name": title, "version": "2.0.0", "dateModified": self.as_of, "isAccessibleForFree": True,
                "description": "Findings, government replies and comparisons read from CAG audit reports on Indian fire services, each with a verbatim quote and page.",
                "license": "https://creativecommons.org/licenses/by/4.0/", "creator": {"@type": "Organization", "name": "Dobara project"},
                "isBasedOn": sorted({s["landing_url"] for s in self.sources.values() if s["kind"] == "AUDIT" and s["landing_url"]})}
        how = (f'<h2 id="cite">How to cite Dobara</h2><p>{escape(cite)} Add the address of this page. For a single figure, cite the CAG report and paragraph as well.</p>'
               f'<details class="soft"><summary>BibTeX</summary><pre>{escape(bib)}</pre></details>')
        target = self.out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(
            '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{escape(title)}</title><style>{CSS}</style><script type="application/ld+json">{json.dumps(data).replace("<", chr(92) + "u003c")}</script></head>'
            f'<body><header>{nav}</header><main{" class=keep" if keep else ""}>{body}{how}</main>'
            f"<footer>Figures are copied from the linked official documents. Data as of {self.as_of}. Not a government website.</footer>{brief}</body></html>\n", encoding="utf-8")

    def source_link(self, row, words=None):
        src = self.sources[row["source_id"]]
        return f'<a href="{escape(link(row, src))}">{escape(words or reference(row, src))}</a>'

    def proof(self, rid, row, up):
        """The proof drawer: a crop of the page, the text around the quote, and where to find it."""
        src, shot = self.sources[row["source_id"]], self.exhibits[rid]
        x0, y0, x1, y1 = shot["crop_pt"]
        size = f'width="{round((x1 - x0) * 1.667)}" height="{round((y1 - y0) * 1.667)}"'
        around = escape(self.passages[rid]["passage"])
        at = 0
        for part in row["quote"].split(FRAGMENT):
            part = escape(re.sub(r"\s+", " ", part).strip())
            at = around.index(part, at)
            around = f"{around[:at]}<mark>{part}</mark>{around[at + len(part):]}"
            at += len(part) + 13
        note = "" if shot["mode"] == "EXACT_BBOX" else '<p class="soft">The quote is spread over table cells here, so the whole page is shown without a highlight.</p>'
        return (f'<details class="proof"><summary>Verify in 3 seconds</summary><p>{self.source_link(row, "Open the PDF at page " + row["pdf_page"])}. {escape(reference(row, src))}.</p>'
                f'<img loading="lazy" {size} src="{up}exhibits/{shot["file"]}" alt="Crop of PDF page {row["pdf_page"]} with the quote highlighted">{note}'
                f'<details class="soft"><summary>Text around the quote</summary><p class="context">{around}</p></details><p class="soft">SHA-256 of the PDF: <code>{src["sha256"]}</code></p></details>')

    def quote(self, row):
        return f"<blockquote>“{escape(row['quote'])}”</blockquote>"

    def table(self, head, rows, attrs="", kind=""):
        return f'<div class="wrap"><table{kind}><thead><tr>{head}</tr></thead><tbody{attrs}>{"".join(rows)}</tbody></table></div>'

    def chart(self, name):
        return f'<div class="wrap">{self.charts[name]}</div>'

    # ---- state pages
    def reading_html(self, p, kind):
        width = p["coverage_pct"] if kind == "COUNT" else p["value"] if kind == "RATE" else None
        bar = f'<span class="meter" title="{width}%"><i style="width:{min(float(width), 100)}%"></i></span>' if width else ""
        lines = [f"Covers: {lower(p['universe_scope']) if p['universe_scope'].startswith('Whole') else p['universe_scope']}. Measured: {lower(p['metric_definition'])}."]
        if p["benchmark"]:
            lines.append(f"Norm: {p['benchmark']}.")
        if "undivided" in p["state"]:
            lines.append("Covers Andhra Pradesh (undivided).")
        lines += [x for x in (p["footnote_caveat"], f"Restated from: {p['restated_from']}." if p["restated_from"] else "") if x]
        return (f'<article class="fig" id="{p["finding_id"]}" data-row="{p["finding_id"]}"><h4>{month_name(p["as_of"])}: {escape(reading(p, kind))}</h4>{bar}'
                f'{self.quote(p)}<p class="soft">{escape(" ".join(lines))}</p>{self.proof(p["finding_id"], p, "../")}</article>')

    def reply_html(self, r):
        dated = month_name(r["made_on"]) if r["made_on"] else "Undated"
        later = f' (<a href="#{r["later_finding_id"]}">later reading</a>)' if r["later_finding_id"] else ""
        note = f'<p class="soft">{escape(r["note"])}</p>' if r["note"] else ""
        return (f'<article class="fig reply" id="{r["reply_id"]}" data-row="{r["reply_id"]}"><h4>{dated}, government reply: {lower(SPEECH[r["speech_act"]])}</h4>{self.quote(r)}'
                f'<p class="soft">{escape(OUTCOME[r["outcome"]])}{later}.</p>{note}{self.proof(r["reply_id"], r, "../")}</article>')

    def verdict_html(self, c):
        a, b = (self.found[c[k]][0]["as_of"] for k in ("from_finding", "to_finding"))
        kind = "none" if c["comparability_verdict"] != "COMPARABLE" else "warm" if c["status"] == "REPEATED_WORSENED" else ""
        once = "" if c["two_audits"] or c["comparability_verdict"] != "COMPARABLE" else " Both figures are printed in one report."
        said = escape(step_text(c)) if c["comparability_verdict"] == "COMPARABLE" else ""
        return (f'<p class="verdict {kind}"><strong>{escape(STATUS[c["status"]])}, {month_name(a)} to {month_name(b)}.</strong> {said}{once} '
                f'<span class="soft">{escape(c["comparability_basis"])}</span></p>')

    def series_html(self, series, service, told):
        """Audit, reply, next audit, in date order."""
        metric, points = series["metric"], series["points"]
        ids, dates = {p["finding_id"] for p in points}, {p["finding_id"]: p["as_of"] for p in points}
        events = [(p["as_of"], 0, self.reading_html(p, metric["kind"]), p["finding_id"]) for p in points]
        for r in service["replies"]:
            if r["concerns_finding"] in ids and r["reply_id"] not in told:
                told.add(r["reply_id"])
                events.append((r["made_on"] or dates[r["concerns_finding"]], 1, self.reply_html(r), r["reply_id"]))
        body = ""
        for _, _, html, rid in sorted(events, key=lambda e: (e[0], e[1], e[3])):
            body += html + "".join(self.verdict_html(c) for c in service["comparisons"] if c["to_finding"] == rid)
        return f'<h3>{escape(metric["label"])}</h3>{body}'

    def state_page(self, name, service):
        docs, told = [self.sources[i] for i in service["audits"]], set()
        accepted = [c for c in service["comparisons"] if c["comparability_verdict"] == "COMPARABLE"]
        declined = [c for c in service["comparisons"] if c["comparability_verdict"] != "COMPARABLE"]
        by_metric = {s["metric"]["metric_id"]: s for s in service["series"]}
        rank = {"REPEATED_UNRESOLVED": 0, "REPEATED_WORSENED": 1, "IMPROVED": 2, "PARTIAL_PROGRESS": 3}
        first = list(dict.fromkeys(c["metric_id"] for c in sorted(accepted, key=lambda c: (rank[c["status"]], -c["months"]))))
        second = [m for m in dict.fromkeys(self.found[c[k]][1]["metric_id"] for c in declined for k in ("from_finding", "to_finding")) if m not in first]
        rest = [m for m in by_metric if m not in first + second]
        draw = lambda ids: "".join(self.series_html(by_metric[m], service, told) for m in ids)
        n, years = len(docs), service["years_spanned"]
        head = (f'<h1>{escape(name)}</h1><p>{n} CAG audit{"s" * (n != 1)} of fire services on file'
                + (f", for years ending {service['first_year']} to {service['last_year']} ({years} years)." if n > 1 else f", for the year ending {service['last_year']}.") + "</p><ul>")
        for d in docs:
            period = f'{month_name(d["audit_period_start"])} to {month_name(d["audit_period_end"])}' if d["audit_period_start"] else f'year ended {month_name(d["audit_period_end"])}'
            head += (f'<li><a href="{escape(d["url"].replace(" ", "%20"))}">{escape(d["title"])}</a>. <span class="soft">Covers {period}.'
                     f'{" Tabled " + d["tabled_date"] + "." if d["tabled_date"] else " Tabling date not shown on the CAG site."}</span></li>')
        a = draw(first)
        b = "".join(f'<li>{escape(self.found[c["to_finding"]][1]["label"])}, {self.found[c["from_finding"]][0]["as_of"][:4]} and {self.found[c["to_finding"]][0]["as_of"][:4]}: '
                    f'{escape(c["comparability_basis"])} <a href="#{c["from_finding"]}">Earlier</a>, <a href="#{c["to_finding"]}">later</a></li>' for c in declined)
        b = (f"<ul>{b}</ul>" if declined else "<p>None. No two audits here measured the same subject in different ways.</p>") + draw(second)
        d = draw(rest)
        gains = [c for c in accepted if c["status"] in ("IMPROVED", "PARTIAL_PROGRESS")]
        e = "".join(f'<li>{escape(self.found[c["to_finding"]][1]["label"])}: {escape(STATUS[c["status"]])}. {escape(self.change(c))}'
                    f' <a href="#{c["to_finding"]}">Evidence</a></li>' for c in gains)
        e = (f"<ul>{e}</ul>" if gains else "") + "".join(
            f'<article class="fig" id="{i["improvement_id"]}" data-row="{i["improvement_id"]}"><h4>{escape(i["label"])}</h4>{self.quote(i)}'
            f'{"<p class=soft>" + escape(i["note"]) + "</p>" if i["note"] else ""}{self.proof(i["improvement_id"], i, "../")}</article>' for i in service["improvements"])
        e = e or "<p>None found in the reports on file.</p>"
        left = "".join(self.reply_html(r) for r in service["replies"] if r["reply_id"] not in told)
        rows = [f'<tr><td>{r["made_on"] or "–"}</td><td><a href="#{r["reply_id"]}">{escape(THEME.get(r["theme"], "Whole chapter"))}</a></td><td>{escape(SPEECH[r["speech_act"]])}</td>'
                f'<td>{escape(OUTCOME[r["outcome"]])}</td></tr>' for r in service["replies"]]
        after = "".join(f'<article class="fig" id="{o["oversight_id"]}" data-row="{o["oversight_id"]}"><h4>{escape(OVERSIGHT[o["status"]])}</h4>{self.quote(o)}{self.proof(o["oversight_id"], o, "../")}</article>'
                        for o in service["oversight"])
        asked = "".join(f'<li>{escape(q["text"])} <span class="soft">Basis: {"; ".join(self.source_link(r) for r in q["basis"])}.</span></li>' for q in toolkits.questions(service, self.sources))
        rti = (BUILD / "toolkits" / f'{service["slug"]}-atn-rti.txt').read_text(encoding="utf-8")
        money = "".join(f'<p>{escape(m["state"])}, central fire modernisation scheme: Rs {m["released_crore"]} crore released of Rs {m["central_share_crore"]} crore central share approved ({m["released_pct"]}%), '
                        f'as of 31 January 2026. <a href="{escape(self.sources["PIB-2225857"]["url"])}">PIB 2225857</a></p>' for m in service["scheme"])
        lost = "".join(f'<p>{escape(x["state"])}, fire accident deaths recorded in 2024: {x["deaths"]}. <a href="{escape(self.sources["NCRB-2024"]["url"])}#page=139">NCRB 2024, Table 1.12</a>.</p>' for x in service["deaths"])
        jumps = [("declined", "Why comparisons were declined"), ("better", "Improvements"), ("replies", "Replies"), ("questions", "Questions for legislators"), ("rti", "RTI drafts"), ("cite", "Cite")]
        jumps = ([("audits", "Audit to audit")] if a else []) + jumps[:2] + ([("once", "Read once")] if d else []) + jumps[2:]
        body = (head + '</ul><p class="jump soft">' + " ".join(f'<a href="#{i}">{t}</a>' for i, t in jumps) + '</p><button class="js" id="print" type="button">Print / Save as 1-Page Brief</button>'
                + (f'<h2 id="audits">Audit to audit</h2>{a}' if a else "")
                + f'<h2 id="declined">Why certain comparisons were declined</h2>{b}<h2 id="better">Documented improvements</h2>{e}'
                + (f'<h2 id="once">Read in one audit only</h2>{d}' if d else "")
                + f'<h2 id="replies">What the government told the auditor</h2><p class="soft">One entry for each tracked paragraph, not every reply in the report. Only promises are followed up.</p>'
                + self.table("<th>Date</th><th>Subject</th><th>Type of reply</th><th>Since then</th>", rows) + left
                + (f"<h2>What the legislature did with earlier reports</h2>{after}" if after else "")
                + f'<h2 id="questions">Questions for legislators</h2><p><a href="{service["slug"]}-questions.md">Download with quotes (Markdown)</a></p><ol>{asked}</ol>'
                + f'<h2 id="rti">RTI drafts on action taken</h2><p><a href="../rti_atn/{service["slug"]}-atn-rti.txt">Download (plain text)</a></p><details><summary>Read here</summary><pre>{escape(rti)}</pre></details>'
                + f'<h2>Context</h2>{money}{lost}<p class="soft">Deaths are police-recorded accident cases, not fire brigade calls. No link to the audit findings is implied.</p>'
                + "<script>(function(){var b=document.getElementById('print');b.style.display='block';b.onclick=function(){window.print()}})()</script>")
        self.page(f'states/{service["slug"]}.html', f"{name}: fire service audits", body, self.brief(name, service, docs), keep=False)

    def spoken(self, fid):
        p, metric = self.found[fid]
        return f"{lower(reading(p, metric['kind']))} ({p['as_of'][:4]})"

    def change(self, c):
        """The two readings. A changed requirement is left out, because only the counts were compared."""
        (a, metric), (b, _) = self.found[c["from_finding"]], self.found[c["to_finding"]]
        if metric["kind"] == "STATUS":
            return f"Read in {a['as_of'][:4]} and {b['as_of'][:4]}."
        if metric["kind"] == "COUNT" and a["required"] != b["required"]:
            a, b = {**a, "required": ""}, {**b, "required": ""}
        return f"{reading(a, metric['kind'])} ({a['as_of'][:4]}) to {reading(b, metric['kind'])} ({b['as_of'][:4]})."

    def brief(self, name, service, docs):
        """One printed A4 page. Shown only on paper."""
        gaps = sorted((c for c in service["comparisons"] if c["status"].startswith("REPEATED")), key=lambda c: -c["months"])[:6]
        gains = [c for c in service["comparisons"] if c["status"] in ("IMPROVED", "PARTIAL_PROGRESS")][:4]
        waiting = [p for p, _ in (self.found[q["finding_id"]] for s in service["series"] for q in s["points"]) if p["not_reaudited"]]
        cite = lambda fid: (lambda p: f"{self.sources[p['source_id']]['cag_report_no']}, para {p['para_no']}, PDF p. {p['pdf_page']}")(self.found[fid][0])
        out = [f"<h1>{escape(name)}: what CAG audits of the fire service found</h1><p>Audits: {escape('; '.join(d['cag_report_no'] for d in docs))}.</p>"]
        if gaps:
            out.append("<h2>Reported again, or worse</h2><ul>" + "".join(
                f"<li><strong>{escape(self.found[c['to_finding']][1]['label'])}.</strong> {escape(self.change(c))} {escape(step_text(c))} "
                f"({escape(cite(c['from_finding']))}; {escape(cite(c['to_finding']))})</li>" for c in gaps) + "</ul>")
        if gains:
            out.append("<h2>Improved, or count rose</h2><ul>" + "".join(
                f"<li>{escape(self.found[c['to_finding']][1]['label'])}. {escape(self.change(c))} ({escape(cite(c['to_finding']))})</li>" for c in gains) + "</ul>")
        if waiting:
            shown = waiting[:5]
            out.append(f"<h2>Reported, and not audited again since ({len(shown)} of {len(waiting)})</h2><ul>" + "".join(
                f"<li>{escape(self.found[p['finding_id']][1]['label'])}: {escape(self.spoken(p['finding_id']))} ({escape(cite(p['finding_id']))})</li>" for p in shown) + "</ul>")
        acts = Counter(r["speech_act"] for r in service["replies"])
        declined = sum(c["comparability_verdict"] != "COMPARABLE" for c in service["comparisons"])
        out.append("<h2>Government replies on file</h2><p>" + escape("; ".join(f"{SPEECH[k].lower()}: {acts[k]}" for k in SPEECH if acts[k])) + f".</p><p>Comparisons declined because the audits did not measure the same thing: {declined}.</p>")
        out.append(f"<h2>Source</h2><p>{escape(CITATION.format(as_of=self.as_of))} Every figure is quoted from a report on cag.gov.in.</p>")
        return f'<section class="brief">{"".join(out)}</section>'

    # ---- home page
    def declined_cell(self, service):
        codes = Counter(c["decline_code"] for c in service["comparisons"] if c["decline_code"])
        if not codes:
            return "0"
        why = ", ".join(f"{DECLINE[k]} ({n})" for k, n in codes.most_common())
        return f'<a href="states/{service["slug"]}.html#declined">{sum(codes.values())}</a><br> <span class="soft">{why}</span>'

    def index_page(self):
        t, services = self.totals, self.result["services"]
        label = lambda s, wanted: "; ".join(dict.fromkeys(escape(self.found[c["to_finding"]][1]["label"]) for c in s["comparisons"] if c["status"] == wanted)) or "–"
        open_ = lambda s: sum(r["outcome"] == "NOT_REAUDITED" for r in s["replies"])
        many, single = [], []
        for name, s in sorted(services.items(), key=lambda kv: (-len(kv[1]["audits"]), -kv[1]["years_spanned"], kv[0])):
            where = f'<a href="states/{s["slug"]}.html">{escape(name)}</a>'
            if len(s["audits"]) > 1:
                many.append(f'<tr data-service="{s["slug"]}"><td>{where}</td><td class="n" data-l="Audits">{len(s["audits"])}</td><td class="n" data-l="Years spanned">{s["years_spanned"]}<br> <span class="soft">{s["first_year"]}–{s["last_year"]}</span></td>'
                            f'<td data-l="Reported again">{label(s, "REPEATED_UNRESOLVED")}</td><td data-l="Got worse">{label(s, "REPEATED_WORSENED")}</td><td data-l="Improved">{label(s, "IMPROVED")}</td>'
                            f'<td data-l="Count rose">{label(s, "PARTIAL_PROGRESS")}</td>'
                            f'<td class="why" data-l="Declined">{self.declined_cell(s)}</td><td class="n" data-l="Promises not re-audited">{open_(s)}</td></tr>')
            else:
                p, metric = self.found[s["primary_finding"]]
                said = SPEECH["NO_REPLY_RECORDED"] if all(r["speech_act"] == "NO_REPLY_RECORDED" for r in s["replies"]) else f"{open_(s)} not re-audited"
                single.append(f'<tr data-service="{s["slug"]}"><td>{where}</td><td class="n" data-l="Audit year">{s["last_year"]}</td><td data-l="Main shortfall reported">{escape(metric["label"])}: {escape(reading(p, metric["kind"]))}<br>{self.source_link(p)}</td><td data-l="Government reply">{said}</td></tr>')
        ranked = [f'<tr><td class="n">{c["months"] / 12:.1f}</td><td><a href="states/{services[c["service"]]["slug"]}.html#{c["to_finding"]}">{escape(c["service"])}: {escape(lower(self.found[c["to_finding"]][1]["label"]))}</a></td>'
                  f'<td>{STATUS[c["status"]]}</td><td>{"; ".join(self.source_link(self.found[c[k]][0], month_name(self.found[c[k]][0]["as_of"])) for k in ("from_finding", "to_finding"))}'
                  f'{"" if c["two_audits"] else "<br><span class=soft>Both printed in one report</span>"}</td></tr>' for c in self.result["persistent"]]
        cards = (("audits", "CAG audits linked"), ("services", "fire services"), ("quotes", "quotes checked against the PDF"), ("persistent_gaps", "gaps found in two separate audits"),
                 ("documented_improvements", "improvements or higher counts"), ("replies", "government reply entries"), ("declined", "comparisons declined"))
        t_ = lambda k: f'<span data-count="{k}">{t[k]}</span>'
        rows = self.explorer()
        choose = lambda key, words, options: (f'<label>{words}<select name="{key}"><option value="">All</option>' + "".join(f'<option value="{escape(v)}">{escape(w)}</option>' for v, w in options) + "</select></label>")
        used = [k for k in STATUS if f'data-status="{k}"' in "".join(rows)]
        self.page("index.html", "Dobara: what India's fire audits found again",
            "<h1>What India's fire audits found again</h1>"
            "<p>The Comptroller and Auditor General (CAG) has audited several State fire services more than once. Each report is a separate PDF, which makes it hard to see whether a gap was closed. "
            "Dobara puts the audits side by side, with the exact words and page for every figure.</p>"
            "<p><strong>What it shows:</strong> what CAG reported, when, and whether a later audit reported the same thing. "
            "<strong>What it does not claim:</strong> why a gap stayed open, who is responsible, or what the position is today. Two figures are compared only if they cover the same area and use the same definition.</p>"
            + '<dl class="cards">' + "".join(f'<div><dt>{w}</dt><dd data-count="{k}">{t[k]}</dd></div>' for k, w in cards) + "</dl>"
            + f'<h2>Longest-running unresolved gaps</h2><p>Time between the first and latest audit readings of the same gap. All {t_("persistent_gaps")} were found in two separate audits.</p>' + self.chart("unresolved-timeline")
            + "<details><summary>Table with links to both sources</summary>" + self.table('<th class="n">Years</th><th>Gap</th><th>Status</th><th>Readings</th>', ranked) + "</details>"
            + f'<h2>Services audited more than once</h2><p>{t_("multi_audit_services")} services with two or more audits.</p>'
            + self.table('<th>Service</th><th class="n">Audits</th><th class="n">Years spanned</th><th>Reported again</th><th>Got worse</th><th>Improved</th><th>Count rose</th><th>Declined</th><th class="n">Promises not re-audited</th>', many, ' id="multi"', ' class="stack"')
            + '<p class="soft">“Declined” counts pairs of readings that look alike but were not measured the same way, with the reasons. “Count rose” means more stations or equipment, not that the requirement was met. '
              "Years spanned runs from the end of the first audit period to the end of the latest.</p>"
            + f'<h2>Services audited once</h2><p>{t_("single_audit_services")} services with one audit on file. Nothing here has been checked by a later audit, so nothing is called a repeat.</p>'
            + self.table('<th>Service</th><th class="n">Audit year</th><th>Main shortfall reported</th><th>Government reply</th>', single, ' id="single"', ' class="stack"')
            + "<h2>Before and after</h2><p>The shortfall percentages that CAG measured the same way twice. Lower is better.</p>" + self.chart("before-after")
            + f'<h2>What governments told the auditor</h2><p>Replies are sorted by what was actually said. Only the {t_("promises")} promises are followed up: {t_("promises_open")} have not been re-audited, '
              f'and for {t_("promises_gap_again")} a later audit reports the gap again.</p>' + self.chart("reply-breakdown")
            + '<h2 id="find">Search the findings</h2><form id="filters" class="js">' + choose("state", "Service", [(n, n) for n in services]) + choose("theme", "Subject", THEME.items())
            + choose("status", "Status", [(k, STATUS[k]) for k in used]) + '<label>Words, or a paragraph number<input name="q" type="search"></label></form><p class="soft" id="shown" aria-live="polite"></p>'
            + self.table("<th>Service and subject</th><th>Status</th><th>What the audits say</th>", rows, ' id="rows"') + '<button class="js" id="all" type="button">Show all rows</button>'
            + '<h2>Data</h2><p><a href="data/findings.csv">Findings</a>, <a href="data/comparisons.csv">comparisons</a>, <a href="data/replies.csv">replies</a>, <a href="data/passages.csv">quotes in context</a>, '
              '<a href="data/datapackage.json">data package</a>, <a href="data/dobara_summary.json">summary (JSON)</a>, <a href="exhibits/exhibits_manifest.json">exhibit manifest</a>, '
              '<a href="paper/dobara_whitepaper.pdf">whitepaper (PDF)</a>. A State that is missing has no fire service audit on file here. '
              'See <a href="docs/MISSING_AUDITS.md">what we searched for and did not find</a>.</p>' + f"<script>{FILTER_JS}</script>")

    def explorer(self):
        rows = []

        def add(service, status, ids):
            metric = self.found[ids[-1]][1]
            slug = self.result["services"][service]["slug"]
            said = "".join(f'<p>{month_name(p["as_of"])}, {escape(lower(reading(p, m["kind"])))}. <q>{escape(p["quote"])}</q> <span class="soft">{self.source_link(p)}</span></p>' for p, m in (self.found[i] for i in ids))
            rows.append(f'<tr data-state="{escape(service)}" data-theme="{metric["theme"]}" data-status="{status}"><td><a href="states/{slug}.html#{ids[-1]}">{escape(service)}</a><br>{escape(metric["label"])}</td>'
                        f"<td>{STATUS[status]}</td><td>{said}</td></tr>")
        order = list(STATUS)
        for c in sorted((c for s in self.result["services"].values() for c in s["comparisons"]), key=lambda c: (order.index(c["status"]), -c["months"], c["comparison_id"])):
            add(c["service"], c["status"], [c["from_finding"], c["to_finding"]])
        for name, s in self.result["services"].items():
            for x in s["series"]:
                for p in x["points"]:
                    if p["not_reaudited"]:
                        add(name, "NOT_REAUDITED", [p["finding_id"]])
        return rows

    # ---- other pages
    def all_states_page(self):
        scheme = index(load("scheme_releases"), "state")
        audits = {state: (len(s["audits"]), s["slug"]) for s in self.result["services"].values() for state in s["states"]}
        rows = []
        for d in load("fire_deaths_2024"):
            m, (n, page) = scheme.get(d["state"]), audits.get(d["state"], (0, ""))
            money = f'<td class="n">{m["central_share_crore"]}</td><td class="n">{m["released_crore"]}</td>' if m else '<td class="n">–</td><td class="n">–</td>'
            on_file = f'<a href="states/{page}.html">{n}</a>' if n else "0"
            rows.append(f'<tr><td>{escape(d["state"])}</td><td class="n">{d["deaths"]}</td>{money}<td class="n">{on_file}</td></tr>')
        self.page("all-states.html", "All States and Union Territories",
            "<h1>All States and Union Territories</h1><p>Three official figures side by side. They measure different things, and no cause is implied.</p>"
            + self.table('<th>State or UT</th><th class="n">Fire deaths, 2024</th><th class="n">Central share approved, Rs crore</th><th class="n">Released by 31 Jan 2026, Rs crore</th><th class="n">Audits on file</th>', rows)
            + f'<p class="soft">Deaths: <a href="{escape(self.sources["NCRB-2024"]["url"])}#page=139">NCRB 2024, Table 1.12</a>. Money: <a href="{escape(self.sources["PIB-2225857"]["url"])}">PIB 2225857</a>; the scheme covers the 28 States only. '
              "Andhra Pradesh and Telangana share one set of three audits: two of undivided Andhra Pradesh and one of Telangana.</p>")

    def methodology_page(self):
        t = self.totals
        items = [f'<tr><td>{escape(s["source_id"])}</td><td><a href="{escape(s["url"].replace(" ", "%20"))}">{escape(s["title"])}</a><br><span class="soft">{"Audit" if s["kind"] == "AUDIT" else "Context, not an audit"}. SHA-256 <code>{s["sha256"]}</code></span></td></tr>'
                 for s in self.sources.values()]
        context = t["source_files"] - t["audits"]
        self.page("methodology.html", "Methodology, limitations and corrections", f"""<h1>Methodology, limitations and corrections</h1>
<h2>What is included</h2><p>CAG audits with a chapter or paragraph that reviews a fire service, taken from the PDF on cag.gov.in. A passing mention, or a paragraph about one purchase, is not included. News reports are used only to look for audits, never as a source.</p>
<h2>How a figure is checked</h2><p>Each figure carries a verbatim quote, a paragraph number, a printed page and a PDF page. A script finds the quote on that page of the original file, checks that the paragraph number is printed before it, and checks that every number in the data is printed inside the quote. It recomputes each percentage that comes with its two counts. If a report prints no date for a figure, the reading carries the last month of the audit period, or a note says which date was used.</p>
<p>Each quote also has an exhibit, a picture cut from the PDF page. The highlight is drawn only if every character of the quote is found among the word positions of the page. Otherwise the whole page is shown without a highlight.</p>
<h2>When two readings are compared</h2><p>Only when they cover the same area and use the same definition. Both checks are recorded by hand, with a reason, and the build stops if either is missing. If the requirement changed but the thing counted did not, the counts are compared and the shortfalls are not. If a report leaves the point unclear, the pair is marked unclear and not compared. {t["declined"]} of {t["comparisons"]} pairs were declined.</p>
<p>“Reported again” means two readings describe the same gap. The headline counts only gaps found in two separate audits. A pair of years that comes from one report is not counted there.</p>
<h2 id="reply-rule">How replies are sorted</h2><p>By what was said. One reply can admit a gap, give a reason and claim a step all at once, so the classes have an order. A reply takes the first class below that fits.</p>
<ol>{"".join(f"<li><strong>{escape(SPEECH[k])}</strong> (<code>{k}</code>). {escape(v)}</li>" for k, v in RULE.items())}</ol>
<ul>{"".join(f"<li>{escape(n)}</li>" for n in RULE_NOTES)}</ul>
<p>The <a href="docs/SPEECH_ACT_RULE.md">written rule</a> also lists the entries that changed when it was adopted. Only promises can be marked as not yet re-audited or as reported again. An admission or a disagreement is never counted as a promise.</p>
<h2>Limits</h2><ul><li>The set of audits is what we found by searching, not a complete register. <a href="docs/MISSING_AUDITS.md">What we searched for and did not find</a>.</li>
<li>One reader chose and classed the findings and replies by hand, and no independent outside reader has signed off. That review is still open. The <a href="docs/SECOND_READER_PACKET.md">second-reader packet</a> lists every entry, and corrections are tracked in public on <a href="https://github.com/MACVXACE/dobara/issues">GitHub Issues</a>.</li>
<li>What has been checked: all {t["quotes"]} quotes were found by script on their cited pages in the {t["source_files"]} hashed official sources, and 88 automated tests guard the data and this site. A structured second pass by the project covered all 214 entries then in the packet and corrected 52 of them, as listed in the <a href="changelog.html">change log</a>. One scanned table (Delhi 2009, Table 2.3) and one chart (Assam 2026, Chart 3.2.6) were read by eye.</li>
<li>Do not turn the counts into rates. States are audited at different times and in different depth.</li><li>An audit describes its own period. Things may have changed since.</li>
<li>For Kerala in 2003 only the report overview is available on the CAG site, so those readings come from the overview.</li></ul>
<h2>Public corrections charter</h2><ul><li>Anyone may report an error by opening an issue on <a href="https://github.com/MACVXACE/dobara/issues">GitHub Issues</a>. Give the row ID, which is the last part of the link to the reading.</li>
<li>If a quote, number or page is wrong, it is corrected or removed, and the change is listed in the <a href="changelog.html">change log</a>.</li><li>If a comparison is open to doubt, it is declined until the doubt is settled.</li>
<li>A reply or document from the government that post-dates an audit is linked beside the finding if it is published on an official site. The finding itself stays as CAG wrote it.</li></ul>
<h2>Sources</h2><p>{t["audits"]} audits and {context} context documents: the NCRB accident report for 2024 and a PIB release on scheme funds. That is {t["source_files"]} files in all.</p>{self.table("<th>ID</th><th>Document</th>", items)}""")

    def changelog_page(self):
        """CHANGELOG.md as a page. It uses only headings, paragraphs, list items and `code`."""
        body, items = [], []
        for line in [*(ROOT / "CHANGELOG.md").read_text(encoding="utf-8").splitlines(), ""]:
            said = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(line.lstrip("#- "), quote=False))
            if line.startswith("- "):
                items.append(f"<li>{said}</li>")
                continue
            if items:
                body.append(f"<ul>{''.join(items)}</ul>")
                items = []
            if line:
                tag = "h1" if line.startswith("# ") else "h2" if line.startswith("## ") else "p"
                body.append(f"<{tag}>{said}</{tag}>")
        self.page("changelog.html", "Change log", "".join(body) + '<p><a href="methodology.html">Methodology, limitations and corrections</a></p>')

    def build(self):
        for folder in ("data", "states", "rti_atn", "docs", "charts", "paper"):
            (self.out / folder).mkdir(parents=True)
        self.charts = charts.build(self.result)
        for name, service in self.result["services"].items():
            self.state_page(name, service)
            shutil.copy(BUILD / "toolkits" / f'{service["slug"]}-questions.md', self.out / "states")
            shutil.copy(BUILD / "toolkits" / f'{service["slug"]}-atn-rti.txt', self.out / "rti_atn")
        self.index_page()
        self.all_states_page()
        self.methodology_page()
        self.changelog_page()
        for path in (*DATA.glob("*.csv"), BUILD / "analysis.json"):
            shutil.copy(path, self.out / "data")
        for path in (BUILD / "charts").glob("*.svg"):
            shutil.copy(path, self.out / "charts")
        for name in ("MISSING_AUDITS.md", "SECOND_READER_PACKET.md", "SPEECH_ACT_RULE.md"):
            shutil.copy(ROOT / "docs" / name, self.out / "docs")
        for path in (ROOT / "paper").glob("dobara_whitepaper.*"):
            shutil.copy(path, self.out / "paper")
        text = (ROOT / "paper" / "dobara_whitepaper.md").read_text(encoding="utf-8")
        (self.out / "paper" / "dobara_whitepaper.md").write_text(text.replace("../build/charts/", "../charts/"), encoding="utf-8")
        for name in ("LICENSE-CODE", "LICENSE-DATA", "NOTICE.md"):
            shutil.copy(ROOT / name, self.out)
        shutil.copytree(ROOT / "exhibits", self.out / "exhibits")
        open_data.write(self.out / "data", self.result)


def update(new, old):
    """Make old the same as new, touching only files that differ. Replacing the whole folder makes iCloud and similar tools leave "name 2" copies."""
    keep = {p.relative_to(new) for p in new.rglob("*")}
    for path in sorted(old.rglob("*"), reverse=True):
        if path.relative_to(old) not in keep:
            path.rmdir() if path.is_dir() else path.unlink()
    for name in sorted(keep):
        if (new / name).is_dir():
            (old / name).mkdir(parents=True, exist_ok=True)
        elif not (old / name).exists() or (old / name).read_bytes() != (new / name).read_bytes():
            (old / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(new / name, old / name)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        Site(json.loads((BUILD / "analysis.json").read_text(encoding="utf-8")), Path(tmp)).build()
        update(Path(tmp), SITE)
    print(f"site: {len(list(SITE.rglob('*.html')))} pages")
