# Dobara

Dobara (Hindi for "again") is a reproducible, longitudinal ledger of what the Comptroller and Auditor General of India (CAG) found in its audits of 13 State and Union Territory fire services, 11 of them audited more than once, and of what governments replied. Two readings are compared only when they cover the same area and use the same definition, and every figure carries the exact words of the report, a picture of the passage, the paragraph and page, and the SHA-256 of the file.

**[Live site](https://macvxace.github.io/dobara/)** · [Methodology whitepaper (PDF)](paper/dobara_whitepaper.pdf) · [Speech-act precedence rule](docs/SPEECH_ACT_RULE.md) · [Red-team audit](docs/RED_TEAM_AUDIT.md) · [Change log](CHANGELOG.md) · [Report an error](https://github.com/MACVXACE/dobara/issues)

| Scorecard | |
|---|---|
| Coverage | 28 CAG audits of 13 fire services, 164 findings |
| Comparisons declined | **44 of 69**, each with a written reason |
| Gaps found in two separate audits | 13 |
| Government replies | 82 reply entries, of which 25 are promises |
| Quotes found on their cited PDF page | **260 of 260** |
| Sources with a recorded SHA-256 | 30 of 30 |
| Automated tests | 88 |

**What has been checked.** A script finds all 260 quotes on their cited pages in the 30 hashed official sources, and 88 automated tests guard the data and the site. A structured second pass by the project covered all 214 entries then in the [reading packet](docs/SECOND_READER_PACKET.md) and corrected 52 of them, as listed in the [change log](CHANGELOG.md). One scanned table (Delhi 2009, Table 2.3) and one chart (Assam 2026, Chart 3.2.6) were read by eye.

**What has not.** No independent outside reader has signed off. That review is still open, and corrections are tracked in public on [GitHub Issues](https://github.com/MACVXACE/dobara/issues).

**Licence.** Code is MIT ([LICENSE-CODE](LICENSE-CODE)). Structured tables and prose are CC BY 4.0 ([LICENSE-DATA](LICENSE-DATA)). The underlying audit reports are the work of the CAG of India and are not relicensed here ([NOTICE.md](NOTICE.md)).

## What is in it

| Count | |
|---|---|
| CAG audits | 28 |
| Other official documents | 2 |
| Source files in all | 30 |
| Fire services | 13 |
| Services with two or more audits | 11 |
| Services with one audit | 2 |
| Quotes | 260 |
| Gaps found in two separate audits | 13 |
| Improvements or higher counts | 12 |
| Reply entries | 82 |
| Promises | 25 |
| Promises not re-audited | 15 |
| Comparisons declined | 44 |

The two other documents are the NCRB accident report for 2024 and a PIB release on scheme funds. They are not audits. `scripts/lint_dobara.py` works these numbers out from the CSV files and fails if one is wrong here or on the home page.

## Look at it

```sh
open build/site/index.html
```

It works offline. Search and the print button need JavaScript, and nothing else does. To publish it, serve the `build/site/` folder.

## Check it

Needs Python 3.12 or newer and nothing else. No network.

```sh
./run_all.sh
```

This also checks every quote against the original PDFs, if they are in `raw/`. To download them first (about 45 MB, needs `pdftotext` from `brew install poppler`):

```sh
./run_all.sh --full
```

## When two readings are compared

Only when both cover the same area and use the same definition. A person records both checks and the reason in `data/comparisons.csv`, and the build stops if either is missing. If only the requirement changed, the counts are compared and the shortfalls are not.

This matters. Assam's fire station requirement was 1,670 in one audit and 202 in the next, because CAG used a different norm. Reading those two shortfalls as progress would be wrong.

## Add an audit

1. Add a row to `data/sources.csv` with the SHA-256 of the PDF.
2. Add rows to `data/findings.csv` and `data/replies.csv`. Copy each quote exactly, with its paragraph, printed page and PDF page. Use ` [...] ` between two parts of the same page.
3. Add a row to `data/comparisons.csv` for each pair with an earlier reading. If in doubt, decline it and say why.
4. Update any promise in `data/replies.csv` that the new audit tests.
5. Run `python3 scripts/fetch_sources.py`, then `python3 scripts/extract_evidence.py` and `python3 scripts/render_exhibits.py` (needs `cwebp` from `brew install webp`).
6. Read the matching text in `data/passages.csv`. Check that the quote means what your row says. The scripts cannot do this for you.
7. Run `./run_all.sh --update`. If you changed the paper, run `python3 scripts/build_paper.py --pdf` too (needs `pandoc` and `tectonic`).

## Files

| Path | What it is |
|---|---|
| `data/sources.csv` | Every source file, with URL and hash |
| `data/findings.csv` | One reading per row, with quote and page |
| `data/comparisons.csv` | Every pair of readings, accepted or declined, with the reason |
| `data/replies.csv` | What governments told the auditor, sorted by what was said |
| `data/improvements.csv`, `data/oversight.csv` | Improvements CAG notes, and what happened to earlier audits |
| `data/passages.csv` | Each quote with the text around it (generated) |
| `exhibits/` | A picture of each quote on its page, and a manifest (generated) |
| `build/site/` | The site, question packs, RTI drafts and open data (generated) |
| `paper/` | The whitepaper. Figures come from the CSV files (generated from `template.md`) |
| `CHANGELOG.md` | What changed in each release and correction |
| `CITATION.cff` | How to cite Dobara |
| `docs/SECOND_READER_PACKET.md` | Every accepted pair, reply and other gap, to check by hand |
| `docs/MISSING_AUDITS.md` | What we searched for and did not find |
| `docs/RED_TEAM_AUDIT.md` | Flaws found in this project, and the test for each |
| `docs/FIRE_VAULT_INTEGRATION.md` | How another tool can read the summary file |

## Limits

- The set of audits is what we found by searching. It is not a complete register.
- One reader chose and classed the findings, comparisons and replies. No independent outside reader has signed off yet, so check the linked page before relying on a row.
- An audit describes its own period. Things may have changed since.
- This is not legal advice, and it is not a government website.
