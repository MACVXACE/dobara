"""Needs raw/, pdftotext, pdftoppm and cwebp. Crop each cited passage out of its PDF page and mark the quote.

Writes exhibits/<row id>.webp and exhibits/exhibits_manifest.json. EXACT_BBOX means every character
of the quote was found among the word boxes of the page and is highlighted. FULL_PAGE_FALLBACK means
it was not, so the whole page is shown with no highlight. With --check it renders nothing and compares
the files on disk with the manifest and the data.
"""
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from html import unescape
from pathlib import Path

from common import FRAGMENT, QUOTED_TABLES, ROOT, config, index, load
from extract_evidence import GLYPHS

OUT = ROOT / "exhibits"
MANIFEST = OUT / "exhibits_manifest.json"
DPI, MARGIN, LIMIT = 120, 62, 100_000  # LIMIT is the largest file allowed, in bytes
AMBER = (255, 205, 80)
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')


def rows():
    for table, key in QUOTED_TABLES.items():
        for row in load(table):
            yield row[key], row


def words_on(pdf, page, glyphs):
    out = subprocess.run(["pdftotext", "-bbox", "-f", str(page), "-l", str(page), str(pdf), "-"], capture_output=True, check=True)
    text = out.stdout.decode("utf-8", "ignore")
    size = re.search(r'<page width="([\d.]+)" height="([\d.]+)"', text)
    words = [(*map(float, m[:4]), unescape(m[4]).translate(glyphs).replace("\u00ad", "")) for m in WORD.findall(text)]
    return float(size[1]), float(size[2]), words


def reading_orders(words):
    """The order stored in the PDF, then left to right along each printed line."""
    yield words
    lines = []
    for w in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
        middle = (w[1] + w[3]) / 2
        if lines and lines[-1][-1][1] <= middle <= lines[-1][-1][3]:
            lines[-1].append(w)
        else:
            lines.append([w])
    yield [w for line in lines for w in sorted(line)]


def find(text, words):
    """Words that spell out every fragment of text, in order, or None."""
    owner = [i for i, w in enumerate(words) for _ in "".join(w[4].split())]
    stream, hits, pos = "".join("".join(w[4].split()) for w in words), [], 0
    for part in text.split(FRAGMENT):
        part = "".join(part.split())
        at = stream.find(part, pos)
        if at < 0:
            return None
        pos = at + len(part)
        hits += [words[i] for i in dict.fromkeys(owner[at:pos])]
    return hits


def locate_boxes(text, words):
    return next((hit for order in reading_orders(words) if (hit := find(text, order))), None)


def bars(hits):
    """One box per run of neighbouring words on a line."""
    out = []
    for w in hits:
        last = out[-1] if out else None
        if last and abs(w[1] - last[1]) < 4 and 0 <= w[0] - last[2] < 1.5 * (w[3] - w[1]):
            last[1], last[2], last[3] = min(last[1], w[1]), w[2], max(last[3], w[3])
        else:
            out.append(list(w[:4]))
    return out


def crop_box(hits, words, height, names):
    """Vertical limits of the crop, never through a line of text, with no private name in view."""
    top, bottom = min(w[1] for w in hits), max(w[3] for w in hits)
    y0, y1 = max(0, top - MARGIN), min(height, bottom + MARGIN)
    for name in names:
        for w in locate_boxes(name, words) or []:
            if w[3] <= top:
                y0 = max(y0, w[3] + 1)
            elif w[1] >= bottom:
                y1 = min(y1, w[1] - 1)
    seen = [w for w in words if w[1] >= y0 and w[3] <= y1]
    return max(0, min(w[1] for w in seen) - 3), min(height, max(w[3] for w in seen) + 3)


def highlight(ppm, boxes, x0, y0):
    head = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", ppm)
    width, height, data, k = int(head[1]), int(head[2]), bytearray(ppm[head.end():]), DPI / 72
    scale = [bytes(v * c // 255 for v in range(256)) for c in AMBER]
    painted = set()
    for x_min, y_min, x_max, y_max in boxes:
        for y in range(max(0, int((y_min - y0 - 1) * k)), min(height, int((y_max - y0 + 1) * k))):
            painted |= {(y, x) for x in range(max(0, int((x_min - x0 - 2) * k)), min(width, int((x_max - x0 + 2) * k)))}
    for y, x in painted:
        at = 3 * (y * width + x)
        data[at], data[at + 1], data[at + 2] = scale[0][data[at]], scale[1][data[at + 1]], scale[2][data[at + 2]]
    return b"P6\n%d %d\n255\n" % (width, height) + bytes(data)


def recipe(row, src, names):
    """Changes when the quote, the page, the PDF, the clip list or this script changes."""
    parts = (row["quote"], row["pdf_page"], src["sha256"], json.dumps(names), Path(__file__).read_text(encoding="utf-8"))
    return hashlib.sha256("\0".join(parts).encode()).hexdigest()


def render(job):
    rid, row, src, names = job
    pdf, page = ROOT / "raw" / f"{src['source_id']}.pdf", int(row["pdf_page"])
    width, height, words = words_on(pdf, page, GLYPHS.get(src["source_id"], {}))
    hits = locate_boxes(row["quote"], words)
    y0, y1 = crop_box(hits, words, height, names) if hits else (0, height)
    x0, x1 = (max(0, min(w[0] for w in words) - 12), min(width, max(w[2] for w in words) + 12)) if hits else (0, width)
    k = DPI / 72
    ppm = subprocess.run(["pdftoppm", "-r", str(DPI), "-f", str(page), "-l", str(page), "-x", str(int(x0 * k)), "-y", str(int(y0 * k)),
                          "-W", str(int((x1 - x0) * k)), "-H", str(int((y1 - y0) * k)), str(pdf)], capture_output=True, check=True).stdout
    if hits:
        ppm = highlight(ppm, bars(hits), x0, y0)
    target = OUT / f"{rid}.webp"
    with tempfile.NamedTemporaryFile(suffix=".ppm") as tmp:
        tmp.write(ppm)
        tmp.flush()
        for quality in ("70", "50", "30"):
            subprocess.run(["cwebp", "-quiet", "-q", quality, "-m", "6", tmp.name, "-o", str(target)], check=True)
            if target.stat().st_size < LIMIT:
                break
    data = target.read_bytes()
    return rid, {"recipe": recipe(row, src, names), "mode": "EXACT_BBOX" if hits else "FULL_PAGE_FALLBACK", "source_id": src["source_id"], "pdf_sha256": src["sha256"],
                 "pdf_page": page, "quote_sha256": hashlib.sha256(row["quote"].encode()).hexdigest(),
                 "crop_pt": [round(v, 1) for v in (x0, y0, x1, y1)], "words_highlighted": len(hits or []),
                 "file": target.name, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def problems():
    """Every quoted row has one intact exhibit, made from the quote as it stands now."""
    if not MANIFEST.exists():
        yield "exhibits: no manifest"
        return
    listed, wanted, sources = json.loads(MANIFEST.read_text(encoding="utf-8")), dict(rows()), index(load("sources"), "source_id")
    for rid in sorted(wanted.keys() ^ listed.keys()):
        yield f"exhibits: {rid} is in only one of the data and the manifest"
    for rid in sorted(wanted.keys() & listed.keys()):
        item, row, path = listed[rid], wanted[rid], OUT / listed[rid]["file"]
        if not path.exists() or hashlib.sha256(path.read_bytes()).hexdigest() != item["sha256"]:
            yield f"exhibits: {rid} image is missing or changed"
        elif item["bytes"] >= LIMIT:
            yield f"exhibits: {rid} is larger than {LIMIT // 1000} KB"
        if (item["quote_sha256"], str(item["pdf_page"]), item["pdf_sha256"]) != (
                hashlib.sha256(row["quote"].encode()).hexdigest(), row["pdf_page"], sources[row["source_id"]]["sha256"]):
            yield f"exhibits: {rid} was made from an older quote, page or PDF"


def main(argv):
    if "--check" not in argv:
        OUT.mkdir(exist_ok=True)
        sources, names = index(load("sources"), "source_id"), config()["clip"]
        jobs = [(rid, row, sources[row["source_id"]], names) for rid, row in rows()]
        before = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}

        def keep(job):
            old, path = before.get(job[0], {}), OUT / f"{job[0]}.webp"
            return old.get("recipe") == recipe(*job[1:]) and path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() == old["sha256"]
        same = {job[0] for job in jobs if keep(job)}
        with ThreadPoolExecutor(6) as pool:
            done = {rid: before[rid] for rid in same} | dict(pool.map(render, [job for job in jobs if job[0] not in same]))
        done = dict(sorted(done.items()))
        for old in OUT.glob("*.webp"):
            if old.stem not in done:
                old.unlink()
        MANIFEST.write_text(json.dumps(done, indent=1) + "\n", encoding="utf-8")
    errors = list(problems())
    if errors:
        print("\n".join(errors))
        return 1
    listed = json.loads(MANIFEST.read_text(encoding="utf-8")).values()
    exact = sum(i["mode"] == "EXACT_BBOX" for i in listed)
    print(f"exhibits: {exact} with the quote highlighted, {len(listed) - exact} full page, {sum(i['bytes'] for i in listed) // 1024} KB in all")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
