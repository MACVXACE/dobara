#!/bin/sh
# Verify, build, lint and test. Needs only Python 3.12 or newer. No network.
#   --full    download the PDFs first, and fail if any quote cannot be checked against them
#   --update  rewrite MANIFEST.sha256 at the end, after a change you meant to make
set -e
cd "$(dirname "$0")"
raw=""
if [ "$1" = "--full" ]; then
  python3 scripts/fetch_sources.py
  raw="--require-raw"
fi
python3 scripts/verify.py
python3 scripts/analyze.py
python3 scripts/charts.py
python3 scripts/toolkits.py
python3 scripts/packet.py
python3 scripts/build_paper.py
python3 scripts/site.py
python3 scripts/lint_dobara.py $raw
python3 -W error -m unittest discover -s tests
if [ "$1" = "--update" ]; then python3 scripts/manifest.py; fi
python3 scripts/manifest.py --check
