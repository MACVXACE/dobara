"""Linter for everything we publish. Exits non-zero on any problem.

1. verify.py: sources, quotes, numbers, comparisons, replies, totals.
2. No personal data anywhere, quotes included.
3. No verdict words in our own text. Text inside quote tags is exempt, but it must be a quote on file.
4. Every reading on the site has its quote, page link, SHA-256 and picture. Every local link works.
5. Every headline count is worked out again from the CSV files, without analyze.py, and must match.
6. Every quote is found again on its page of the PDF in raw/. Skipped, and says so, if raw/ is absent.
   With --require-raw a missing raw/ is an error.
"""
import csv
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from html import unescape
from urllib.parse import unquote

import build_paper
import render_exhibits
import verify
from common import BUILD, DATA, QUOTED_TABLES, ROOT, SITE, index, load, norm, slug

PII = {
    "mobile number": re.compile(r"(?<![\w./-])(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?![\w/-])"),
    "PAN": re.compile(r"\b[A-Z]{3}[ABCFGHLJPT][A-Z]\d{4}[A-Z]\b"),
    "Aadhaar": re.compile(r"(?<![\d.,])[2-9]\d{3}[\s-]\d{4}[\s-]\d{4}(?![\d.,])"),
    "email address": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
    "named person": re.compile(r"\b(?:Shri|Smt|Mr|Mrs|Ms|Dr)\.? (?!No\b)[A-Z][a-z]+"),
}
VERDICTS = re.compile(r"\b(?:scams?|corrupt\w*|fraud\w*|negligen\w*|criminal\w*|culpab\w*|guilty|illegal\w*|cheat\w*|loot\w*|mafia|"
                      r"murder\w*|killers?|cover-?up|incompeten\w*|bogus|sham|liars?|lied|dishonest\w*|complicit\w*|apath\w*|callous\w*|"
                      r"unsafe|failed miserably|broken promises?|death ?traps?)\b", re.I)
OFFICIAL = {"quote", "passage"}  # CSV columns that hold verbatim official text
QUOTE_TAG = re.compile(r'(?s)<blockquote>(.*?)</blockquote>|<q>(.*?)</q>|<p class="context">(.*?)</p>')
README_COUNTS = {"CAG audits": "audits", "Other official documents": "context", "Source files in all": "source_files", "Fire services": "services",
                 "Services with two or more audits": "multi_audit_services", "Services with one audit": "single_audit_services", "Quotes": "quotes",
                 "Gaps found in two separate audits": "persistent_gaps", "Improvements or higher counts": "documented_improvements",
                 "Reply entries": "replies", "Promises": "promises", "Promises not re-audited": "promises_open", "Comparisons declined": "declined"}


_D = ("0123456789", "1234067895", "2340178956", "3401289567", "4012395678",
      "5987604321", "6598710432", "7659821043", "8765932104", "9876543210")
_P = ("0123456789", "1576283094", "5803796142", "8916043527", "9453126870", "4286573901", "2793806415", "7046913258")


def verhoeff_ok(digits):
    """Aadhaar numbers end in a Verhoeff check digit; three table figures in a row rarely pass."""
    check = 0
    for i, ch in enumerate(reversed(digits)):
        check = int(_D[check][int(_P[i % 8][int(ch)])])
    return check == 0


def words(html):
    return unescape(re.sub(r"<[^>]+>", " ", html))


def published_texts():
    """Yield (label, full text, our own words) for every published file."""
    for path in sorted(DATA.glob("*.csv")):
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        full = "\n | ".join(v for r in rows for v in r.values())
        yield f"data/{path.name}", full, "\n".join(v for r in rows for k, v in r.items() if k not in OFFICIAL)
    loose = [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*"), *(ROOT / "paper").glob("*.md"), *(BUILD / "toolkits").glob("*")]
    for path in sorted(p for p in loose if p.is_file() and not p.name.startswith(".")):
        text = path.read_text(encoding="utf-8")
        own = "\n".join(x for x in text.split("\n") if not x.startswith(">"))
        yield str(path.relative_to(ROOT)), text, re.sub(r"`[^`\n]*`", " ", own)  # `code` names a word without using it
    for path in sorted(SITE.rglob("*.html")):
        text = re.sub(r"(?s)<style>.*?</style>", " ", path.read_text(encoding="utf-8"))
        yield f"site/{path.relative_to(SITE)}", words(text), words(QUOTE_TAG.sub(" ", text))


def lint_text(label, full, own):
    for kind, rx in PII.items():
        for hit in rx.finditer(re.sub(r"https?://\S+", " ", full)):
            if kind == "Aadhaar" and not verhoeff_ok(re.sub(r"\D", "", hit.group(0))):
                continue
            yield f"{label}: possible {kind}: {hit.group(0)!r}"
    for hit in VERDICTS.finditer(own):
        yield f"{label}: verdict word outside an official quote: {hit.group(0)!r}"


def recount():
    """The headline counts, from the CSV files alone."""
    sources, findings, metrics = index(load("sources"), "source_id"), index(load("findings"), "finding_id"), index(load("metrics"), "metric_id")
    chains = Counter(s["chain"] for s in sources.values() if s["kind"] == "AUDIT")
    pairs, replies = load("comparisons"), load("replies")
    repeat = better = 0
    for c in pairs:
        if c["comparability_verdict"] != "COMPARABLE":
            continue
        a, b = findings[c["from_finding"]], findings[c["to_finding"]]
        kind, up = metrics[a["metric_id"]]["kind"], metrics[a["metric_id"]]["better"] == "up"
        read = {"COUNT": lambda r: float(r["available"]), "STATUS": lambda r: float(r["status"] == "MET"),
                "RATE": lambda r: float(r["value_pct"] or 100 * float(r["numerator"]) / float(r["denominator"]))}[kind]
        change = (read(b) - read(a)) * (1 if up or kind == "STATUS" else -1)
        better += change > 0
        repeat += change <= 0 and a["source_id"] != b["source_id"]
    audits, promised = sum(chains.values()), [r for r in replies if r["speech_act"].startswith("PROMISE")]
    return {"audits": audits, "context": len(sources) - audits, "source_files": len(sources), "services": len(chains),
            "multi_audit_services": sum(n > 1 for n in chains.values()), "single_audit_services": sum(n == 1 for n in chains.values()),
            "quotes": sum(len(load(t)) for t in QUOTED_TABLES), "persistent_gaps": repeat, "documented_improvements": better, "replies": len(replies),
            "promises": len(promised), "promises_open": sum(r["outcome"] == "NOT_REAUDITED" for r in promised),
            "promises_gap_again": sum(r["outcome"] == "GAP_REPORTED_AGAIN" for r in promised),
            "declined": sum(c["comparability_verdict"] != "COMPARABLE" for c in pairs), "comparisons": len(pairs), "findings": len(findings)}


def lint_counts():
    want = recount()
    home = (SITE / "index.html").read_text(encoding="utf-8")
    shown = re.findall(r'data-count="(\w+)">([\d,]+)<', home)
    for key in ("audits", "services", "quotes", "persistent_gaps", "documented_improvements", "replies", "declined"):
        if key not in dict(shown):
            yield f"index.html: the {key} count is missing"
    for key, n in shown:
        if int(n) != want.get(key):
            yield f"index.html: {key} is shown as {n}, the data gives {want.get(key)}"
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    table = dict(re.findall(r"(?m)^\| ([^|]+?) \| (\d+) \|$", readme))
    for label, key in README_COUNTS.items():
        if table.get(label) != str(want[key]):
            yield f"README.md: {label} is {table.get(label)}, the data gives {want[key]}"
    prose = {"audits": "audits", "quotes": "quotes", "source files": "source_files", "reply entries": "replies", "fire services": "services"}
    for n, noun in re.findall(r"\b(\d+) (?:CAG )?(audits|quotes|source files|reply entries|fire services)\b", readme):
        if int(n) != want[prose[noun]]:
            yield f"README.md: says {n} {noun}, the data gives {want[prose[noun]]}"
    summary = json.loads((SITE / "data" / "dobara_summary.json").read_text(encoding="utf-8"))["totals"]
    for key in want.keys() & summary.keys():
        if summary[key] != want[key]:
            yield f"dobara_summary.json: {key} is {summary[key]}, the data gives {want[key]}"
    yield from lint_home_tables(home)


def lint_home_tables(home):
    """One row per service, in the right table, with its own counts."""
    sources, findings = index(load("sources"), "source_id"), index(load("findings"), "finding_id")
    ends, declined = defaultdict(list), Counter()
    for s in sources.values():
        if s["kind"] == "AUDIT":
            ends[s["chain"]].append(s["audit_period_end"])
    for c in load("comparisons"):
        declined[sources[findings[c["from_finding"]]["source_id"]]["chain"]] += c["comparability_verdict"] != "COMPARABLE"
    got = {}
    for name in ("multi", "single"):
        body = re.search(rf'(?s)<tbody id="{name}">(.*?)</tbody>', home)[1]
        for s, row in re.findall(r'(?s)<tr data-service="([^"]+)">(.*?)</tr>', body):
            got[s] = name, {k: re.search(r"\d+", words(v)) for k, v in re.findall(r'(?s)<td[^>]*data-l="([^"]+)">(.*?)</td>', row)}
    for chain, dates in ends.items():
        name, cells = got.pop(slug(chain), (None, {}))
        if name != ("multi" if len(dates) > 1 else "single"):
            yield f"index.html: {chain} has {len(dates)} audits but is in the {name} table"
        elif name == "multi":
            (y1, m1), (y2, m2) = (map(int, d.split("-")) for d in (min(dates), max(dates)))
            years = ((y2 - y1) * 12 + m2 - m1) // 12
            for label, n in (("Audits", len(dates)), ("Years spanned", years), ("Declined", declined[chain])):
                if not cells.get(label) or int(cells[label][0]) != n:
                    yield f"index.html: {chain}, {label} should be {n}"
    for extra in got:
        yield f"index.html: {extra} is listed but has no audit"


def lint_site():
    rows, sources, shown = {}, index(load("sources"), "source_id"), set()
    for table, key in QUOTED_TABLES.items():
        rows.update(index(load(table), key))
    passages = " \n ".join(norm(p["passage"]) for p in load("passages"))
    quotes = {norm(r["quote"]).strip("“”") for r in rows.values()}
    pages = {p: p.read_text(encoding="utf-8") for p in sorted(SITE.rglob("*.html"))}
    ids = {p.resolve(): set(re.findall(r' id="([^"]+)"', t)) for p, t in pages.items()}
    for path, text in pages.items():
        label = path.relative_to(SITE)
        for rid, body in re.findall(r'(?s)<article class="fig[^"]*" id="[^"]+" data-row="([^"]+)">(.*?)</article>', text):
            shown.add(rid)
            row = rows.get(rid)
            if row is None:
                yield f"{label}: {rid} has no dataset row"
                continue
            body, src = unescape(body), sources[row["source_id"]]
            for part, needed in (("link to its source page", f"{src['url'].replace(' ', '%20')}#page={row['pdf_page']}\""), ("SHA-256", src["sha256"]),
                                 ("picture", f'exhibits/{rid}.webp"'), ("paragraph number", row["para_no"]), ("quote", norm(row["quote"]))):
                if needed not in norm(body):
                    yield f"{label}: {rid} is shown without its {part}"
        for block, inline, context in QUOTE_TAG.findall(text):
            said = norm(unescape(re.sub(r"</?mark>", "", block or inline or context))).strip("“”")
            if said not in (passages if context else quotes):
                yield f"{label}: text is marked as a quote but is not one on file: {said[:70]!r}"
        for src in re.findall(r"""<(?:script|img|iframe|source)[^>]+src=["']?((?:https?:)?//[^"' >]+)|<link[^>]+href=["']?([^"' >]+)|@import|url\((?!#)""", text):
            yield f"{label}: loads an outside resource: {src}"
        for href in re.findall(r'(?:href|src)="([^"]+)"', text):
            if href.startswith("https://"):
                continue
            file, _, anchor = unescape(href).partition("#")
            target = (path.parent / unquote(file)).resolve() if file else path.resolve()
            if not target.exists() or (anchor and target in ids and anchor not in ids[target]):
                yield f"{label}: broken link {href}"
    for rid in sorted(rows.keys() - shown):
        yield f"site: {rid} is in the data but not shown"


def lint_open_data():
    folder = SITE / "data"
    listed = {r["path"]: r for r in json.loads((folder / "datapackage.json").read_text(encoding="utf-8"))["resources"]}
    if listed.keys() != {p.name for p in folder.glob("*.csv")}:
        yield "datapackage.json: does not list exactly the CSV files beside it"
    for name, item in listed.items():
        data = (DATA / name).read_bytes()
        header = next(csv.reader(data.decode("utf-8").splitlines()))
        if item["hash"] != f"sha256:{hashlib.sha256(data).hexdigest()}" or [f["name"] for f in item["schema"]["fields"]] != header:
            yield f"datapackage.json: {name} does not match the file in data/"
        if (folder / name).read_bytes() != data:
            yield f"site/data/{name}: differs from data/{name}"


def lint_toolkits():
    """Every open finding has an RTI request that names its paragraph and report. Questions stay within 100 words."""
    import toolkits
    result, sources = toolkits.context()
    for name, service in result["services"].items():
        text = (BUILD / "toolkits" / f"{service['slug']}-atn-rti.txt").read_text(encoding="utf-8")
        for _, p, _, _ in toolkits.open_findings(service):
            where = p["para_no"] if p["para_no"].startswith("Overview") else f"para {p['para_no']}"
            if f"Reference: {where} of {sources[p['source_id']]['cag_report_no']}, " not in text:
                yield f"rti: {name} has no request for {p['finding_id']}"
        for q in toolkits.questions(service, sources):
            if len(q["text"].split()) > 100:
                yield f"questions: {name} has a question over 100 words"


def lint_raw(required):
    if not (ROOT / "raw").is_dir():
        if required:
            yield "raw/: missing. Run scripts/fetch_sources.py first"
        else:
            print("lint: SKIPPED the check of quotes against the PDFs, because raw/ is absent. Use ./run_all.sh --full")
        return
    for src in load("sources"):
        path = ROOT / "raw" / f"{src['source_id']}.{src['format']}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None
        if digest != src["sha256"] and not (src["format"] == "html" and digest):  # a web page changes on every visit, so only its text is checked
            yield f"raw/{path.name}: missing, or its SHA-256 has changed"
    done = subprocess.run([sys.executable, str(render_exhibits.Path(__file__).with_name("extract_evidence.py")), "--check"], capture_output=True, text=True)
    if done.returncode:
        yield f"quotes against PDFs: {done.stdout.strip() or done.stderr.strip()[-300:]}"
    else:
        print("lint:", done.stdout.strip())


def run(require_raw=False):
    errors = verify.run()
    if errors:
        return errors
    for item in published_texts():
        errors += lint_text(*item)
    result = json.loads((BUILD / "analysis.json").read_text(encoding="utf-8"))
    paper = build_paper.fill((ROOT / "paper" / "template.md").read_text(encoding="utf-8"), build_paper.values(result))
    if (ROOT / "paper" / "dobara_whitepaper.md").read_text(encoding="utf-8") != paper:
        errors.append("paper: the Markdown does not match the data. Run scripts/build_paper.py")
    if set(re.findall(r"\d+", re.sub(r"\{\{.+?\}\}", "", (ROOT / "paper" / "template.md").read_text(encoding="utf-8")))) - {"2009", "2026", "256"}:
        errors.append("paper: the template has a typed-in number")
    return [*errors, *lint_site(), *lint_counts(), *lint_open_data(), *lint_toolkits(), *render_exhibits.problems(), *lint_raw(require_raw)]


if __name__ == "__main__":
    problems = run("--require-raw" in sys.argv)
    print("\n".join(problems) or "lint: clean")
    sys.exit(1 if problems else 0)
