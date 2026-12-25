"""Shared loading, text normalisation and number handling. Standard library only."""
import csv
import json
import os
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

ROOT = Path(os.environ.get("DOBARA_ROOT", Path(__file__).resolve().parent.parent))
DATA = ROOT / "data"
BUILD = ROOT / "build"
SITE = BUILD / "site"
FRAGMENT = " [...] "

QUOTED_TABLES = {  # table -> id column. Every row carries source_id, pdf_page and quote.
    "findings": "finding_id",
    "replies": "reply_id",
    "improvements": "improvement_id",
    "oversight": "oversight_id",
}
MONTHS = ("January February March April May June July August September October November December").split()
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
         "eight": 8, "nine": 9, "ten": 10}


def load(name):
    with open(DATA / f"{name}.csv", newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def index(rows, key):
    out = {}
    for row in rows:
        if row[key] in out:
            raise ValueError(f"duplicate {key}: {row[key]}")
        out[row[key]] = row
    return out


def config():
    return json.loads((DATA / "config.json").read_text(encoding="utf-8"))


def norm(text):
    """Collapse whitespace so a quote can be matched across PDF line breaks."""
    return re.sub(r"\s+", " ", text.replace("\u00ad", "")).strip()


def locate(quote, text):
    """Return (start, end) covering every fragment of quote, in order, or None."""
    start, pos = None, 0
    for part in quote.split(FRAGMENT):
        at = text.find(norm(part), pos)
        if at < 0:
            return None
        start = at if start is None else start
        pos = at + len(norm(part))
    return start, pos


def numbers(text):
    """Every number printed in text, commas removed, plus small number words."""
    found = {Decimal(n.replace(",", "")) for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    found |= {Decimal(WORDS[w]) for w in re.findall(r"[a-z]+", text.lower()) if w in WORDS}
    return found


def pct(part, whole):
    return (Decimal(part) * 100 / Decimal(whole)).quantize(Decimal("0.1"), ROUND_HALF_UP)


def month_name(ym):
    """2017-11 -> November 2017"""
    return f"{MONTHS[int(ym[5:7]) - 1]} {ym[:4]}"


def slug(name):
    return name.lower().replace(" ", "-")


def months(start, end):
    (y1, m1), (y2, m2) = (map(int, d.split("-")[:2]) for d in (start, end))
    return (y2 - y1) * 12 + (m2 - m1)
