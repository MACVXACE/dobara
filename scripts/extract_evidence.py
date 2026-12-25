"""Needs raw/ and pdftotext. Re-read every quote, paragraph number and page from the documents.

Writes data/passages.csv (each quote with its surrounding text and the hash of the page
text), data/scheme_releases.csv and data/fire_deaths_2024.csv. With --check it writes
nothing and fails if the committed files differ from what the documents say.
"""
import csv
import hashlib
import html
import io
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

from common import DATA, QUOTED_TABLES, ROOT, config, load, locate, norm

RAW = ROOT / "raw"
CONTEXT = 1200  # characters kept on each side of a quote, running on to the next page if needed
# The 2013 Andhra Pradesh PDF maps headings and digits to odd characters.
GLYPHS = {"AP-2013": {**{0x372 + n: str(n) for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 9)}, 0x2b9: "2", 0x1e4: ".", 0x1e6: "-", 0x20b: "(", 0x20c: ")"}}


def page_range(source_id):
    """First and last PDF page worth reading: the cited pages, plus room for headings and context."""
    if source_id == "NCRB-2024":
        return 130, 145
    cited = [int(r["pdf_page"]) for t in QUOTED_TABLES for r in load(t) if r["source_id"] == source_id]
    return max(1, min(cited) - 13), max(cited) + 7


def read_pages(src):
    """Page texts, indexed from zero. Pages outside page_range are left empty."""
    path = RAW / f"{src['source_id']}.{src['format']}"
    data = path.read_bytes()
    if src["format"] == "html":
        text = re.sub(r"(?s)<(script|style).*?</\1>", "", data.decode("utf-8", "ignore"))
        return ["\n".join(filter(None, (norm(x) for x in html.unescape(re.sub(r"<[^>]+>", "\n", text)).split("\n"))))]
    if hashlib.sha256(data).hexdigest() != src["sha256"]:
        raise SystemExit(f"{src['source_id']}: SHA-256 does not match data/sources.csv")
    first, last = page_range(src["source_id"])
    out = subprocess.run(["pdftotext", "-layout", "-f", str(first), "-l", str(last), str(path), "-"], capture_output=True, check=True)
    return [""] * (first - 1) + out.stdout.decode("utf-8", "ignore").translate(GLYPHS.get(src["source_id"], {})).split("\f")


def context(pages, n, span, clip):
    """The quote with CONTEXT characters either side. Stops short of any private name in clip."""
    text = norm(pages[n])
    before, after = text[:span[0]], text[span[1]:]
    if len(before) < CONTEXT and n:
        before = f"{norm(pages[n - 1])} [PDF page {n + 1}] {before}"
    if len(after) < CONTEXT and n + 1 < len(pages):
        after = f"{after} [PDF page {n + 2}] {norm(pages[n + 1])}"
    before, after = before[-CONTEXT:], after[:CONTEXT]
    for name in clip:
        if name in before:
            before = before[before.rindex(name) + len(name):]
        if name in after:
            after = after[:after.index(name)]
    return before + text[span[0]:span[1]] + after


def reference_errors(rid, row, pages, start):
    """The paragraph number must be printed before the quote, and the page number must fit."""
    n = int(row["pdf_page"]) - 1
    para = re.match(r"[\d.]+\d", row["para_no"])
    if para:
        heading = re.compile(rf"(?<![\d.]){re.escape(para[0])}(?!\d)")
        text = norm(pages[n])  # the highlights box prints "(Paragraph 3.4.4)" after the sentence instead
        cited = re.search(rf"\(Paragraph {re.escape(para[0])}\b", text[start:])
        if not (cited or heading.search(text[:start]) or any(heading.search(p) for p in pages[max(0, n - 12):n])):
            yield f"{rid}: paragraph {row['para_no']} is not printed before the quote on PDF page {n + 1}"
    if row["printed_page"].isdigit():
        shift = int(row["printed_page"]) - n
        near = [norm(p) for p in pages[max(0, n - 6):n + 7]]
        first = max(0, n - 6)
        if sum(bool(re.search(rf"(?<!\d){first + i + shift}(?!\d)", p[:140] + " " + p[-140:])) for i, p in enumerate(near)) < 3:
            yield f"{rid}: printed page {row['printed_page']} does not fit PDF page {n + 1}"


def passages(pages):
    rows, errors, clip = [], [], config()["clip"]
    for table, key in QUOTED_TABLES.items():
        for row in load(table):
            doc, n = pages[row["source_id"]], int(row["pdf_page"]) - 1
            text = norm(doc[n])
            span = locate(row["quote"], text)
            if span is None:
                errors.append(f"{row[key]}: quote not on page {row['pdf_page']} of {row['source_id']}")
                continue
            errors += reference_errors(row[key], row, doc, span[0])
            rows.append([row[key], row["source_id"], row["pdf_page"],
                         hashlib.sha256(text.encode()).hexdigest(), context(doc, n, span, clip)])
    return rows, errors


def scheme(page):
    lines = page.split("\n")
    money = re.compile(r"^\d+\.\d\d$")
    rows, i = [], lines.index("Fund released") + 1
    while len(rows) < 28:
        cells = lines[i:i + 6]
        if not (cells[0] == str(len(rows) + 1) and all(money.match(c) for c in cells[2:])):
            raise SystemExit(f"PIB annexure layout changed at row {len(rows) + 1}: {cells}")
        rows.append(cells[1:])
        i += 6
    return rows


def deaths(pages):
    """Table 1.12, last page: columns (3) cases and (115) persons died, total."""
    page = next(p for p in pages if "Table 1.12 (Concluded)" in p)
    rows = []
    for line in page.split("\n"):
        hit = re.match(r"^\s*(\d{1,2})\s+([A-Z][A-Z&() ]+?)?\s{2,}([\d\s]+)$", line)
        if not hit:
            continue
        values = hit.group(3).split()
        if len(values) == 9:
            name = hit.group(2) or "D & N HAVELI AND DAMAN & DIU"
            name = name.replace("(UT)", "").strip().title().replace(" And", " and")
            rows.append([name, values[0], values[8]])
    if len(rows) != 36:
        raise SystemExit(f"NCRB Table 1.12: expected 36 states and UTs, read {len(rows)}")
    return rows


def as_csv(header, rows):
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(header)
    writer.writerows(rows)
    return buf.getvalue()


def main(argv):
    sources = load("sources")
    with ThreadPoolExecutor(6) as pool:
        pages = dict(zip([s["source_id"] for s in sources], pool.map(read_pages, sources)))
    rows, errors = passages(pages)
    if errors:
        print("\n".join(errors))
        return 1
    files = {
        "passages.csv": as_csv(["row_id", "source_id", "pdf_page", "page_text_sha256", "passage"], rows),
        "scheme_releases.csv": as_csv(["state", "approved_crore", "central_share_crore", "state_share_crore", "released_crore"], scheme(pages["PIB-2225857"][0])),
        "fire_deaths_2024.csv": as_csv(["state", "cases", "deaths"], deaths(pages["NCRB-2024"])),
    }
    for name, text in files.items():
        path = DATA / name
        if "--check" in argv:
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                print(f"DIFFERS  {name}")
                errors.append(name)
        else:
            path.write_text(text, encoding="utf-8")
    print(f"{len(rows)} quotes found on their cited pages" + ("" if not errors else ", but files differ"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
