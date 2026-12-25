"""Offline integrity checks on data/. Exits non-zero on the first run that finds any error."""
import re
import sys
from collections import defaultdict
from decimal import Decimal
from urllib.parse import urlparse

from common import QUOTED_TABLES, config, index, load, locate, month_name, norm, numbers, pct

HOSTS = {"cag.gov.in", "www.cag.gov.in", "www.ncrb.gov.in", "www.pib.gov.in",
         "d1jmc0u14z2tmp.cloudfront.net"}  # the last is the file host cag.gov.in links to
NUMERIC = ("available", "required", "stated_shortfall_pct", "value_pct", "numerator", "denominator")
NEEDS = {"COUNT": ("available",), "STATUS": ("status",), "RATE": ()}
STATUSES = {"GAP", "PARTIAL", "MET"}
PROMISES = {"PROMISE_TIMELINED", "PROMISE_UNDATED"}
SPEECH_ACTS = PROMISES | {"PARTIAL_ACTION_CLAIMED", "ADMISSION_NO_COMMITMENT", "DISAGREEMENT_OR_DEFLECTION", "NO_REPLY_RECORDED"}
PROMISE_OUTCOMES = {"NOT_REAUDITED", "GAP_REPORTED_AGAIN", "PARTIAL_PROGRESS", "RETEST_AMBIGUOUS"}
VERDICTS = {"COMPARABLE", "DECLINED_INCOMPARABLE", "AMBIGUOUS"}
DECLINE_CODES = {"JURISDICTION", "SAMPLE_OR_AREA", "NORM_CHANGED", "DEFINITION", "REPORT_UNCLEAR"}
REQUIRED = {"findings": ("para_no", "printed_page", "universe_scope", "metric_definition", "denominator_basis"),
            "replies": ("para_no", "printed_page"), "improvements": ("para_no", "printed_page", "label"),
            "oversight": ("para_no", "printed_page")}


def check_sources(sources):
    for sid, src in sources.items():
        if src["tier"] not in ("T0", "T1"):
            yield f"{sid}: tier {src['tier']} cannot support a published figure"
        for field in ("url", "landing_url"):
            if src[field] and urlparse(src[field]).hostname not in HOSTS:
                yield f"{sid}: {field} is not on an official host"
        if not re.fullmatch(r"[0-9a-f]{64}", src["sha256"]):
            yield f"{sid}: bad SHA-256"
        if src["kind"] not in ("AUDIT", "CONTEXT"):
            yield f"{sid}: unknown kind {src['kind']}"
        if src["kind"] != "AUDIT":
            continue
        start, end, tabled = src["audit_period_start"], src["audit_period_end"], src["tabled_date"]
        if not src["cag_report_no"] or not re.fullmatch(r"\d{4}", src["report_year"]):
            yield f"{sid}: report number or year is missing"
        if not re.fullmatch(r"\d{4}-\d{2}", end) or (start and not start < end) or (tabled and not tabled[:7] > end):
            yield f"{sid}: audit period and tabling date are out of order"


def check_quotes(tables, passages, sources):
    for table, key in QUOTED_TABLES.items():
        for row in tables[table]:
            rid = row[key]
            for field in REQUIRED[table]:
                if not row[field]:
                    yield f"{rid}: {field} is empty"
            if row["source_id"] not in sources:
                yield f"{rid}: unknown source {row['source_id']}"
                continue
            passage = passages.get(rid)
            if passage is None:
                yield f"{rid}: no passage on file"
            elif (passage["source_id"], passage["pdf_page"]) != (row["source_id"], row["pdf_page"]):
                yield f"{rid}: passage is from a different source or page"
            elif locate(row["quote"], norm(passage["passage"])) is None:
                yield f"{rid}: quote does not match the passage"


def check_findings(findings, metrics, benchmarks):
    for fid, row in findings.items():
        metric = metrics.get(row["metric_id"])
        if metric is None or row["benchmark_id"] not in benchmarks:
            yield f"{fid}: unknown metric or benchmark"
            continue
        printed = numbers(row["quote"])
        for field in NUMERIC:
            if row[field] and Decimal(row[field]) not in printed:
                yield f"{fid}: {field}={row[field]} is not printed in its quote"
        if any(not row[f] for f in NEEDS[metric["kind"]]):
            yield f"{fid}: {metric['kind']} finding is missing its value"
        if metric["kind"] == "RATE" and not (row["value_pct"] or (row["numerator"] and row["denominator"])):
            yield f"{fid}: RATE finding is missing its value"
        if row["status"] and row["status"] not in STATUSES:
            yield f"{fid}: unknown status {row['status']}"
        if row["required"] and Decimal(row["required"]) < Decimal(row["available"]) and not row["footnote_caveat"]:
            yield f"{fid}: more available than required, with no caveat. Are the two swapped?"
        if row["stated_shortfall_pct"] and row["required"]:
            short = pct(Decimal(row["required"]) - Decimal(row["available"]), row["required"])
            if abs(short - Decimal(row["stated_shortfall_pct"])) > 1:
                yield f"{fid}: computed shortfall {short} disagrees with the printed {row['stated_shortfall_pct']}"
        if row["value_pct"] and row["denominator"]:
            share = pct(row["numerator"], row["denominator"])
            if abs(share - Decimal(row["value_pct"])) > 1 and not row["footnote_caveat"]:
                yield f"{fid}: {row['numerator']} of {row['denominator']} is {share}%, the report prints {row['value_pct']}, and no caveat says so"


def check_comparisons(comparisons, findings, metrics, sources):
    """A comparison is accepted only when a person has confirmed both flags and the texts agree."""
    used = set()
    for row in comparisons:
        cid, verdict = row["comparison_id"], row["comparability_verdict"]
        a, b = findings.get(row["from_finding"]), findings.get(row["to_finding"])
        if a is None or b is None:
            yield f"{cid}: unknown finding"
            continue
        used |= {row["from_finding"], row["to_finding"]}
        old, new = sources[a["source_id"]], sources[b["source_id"]]
        flags = (row["same_universe_verified"], row["same_definition_verified"])
        if verdict not in VERDICTS or not set(flags) <= {"0", "1"}:
            yield f"{cid}: unknown verdict or flag"
        if not row["comparability_basis"].strip():
            yield f"{cid}: comparability_basis is empty"
        if old["chain"] != new["chain"] or not a["as_of"] < b["as_of"]:
            yield f"{cid}: the readings are not in order from one service"
        if verdict == "COMPARABLE":
            if flags != ("1", "1"):
                yield f"{cid}: accepted without both same_universe_verified and same_definition_verified"
            for field in ("metric_id", "universe_scope", "metric_definition"):
                if a[field] != b[field]:
                    yield f"{cid}: accepted although {field} differs"
            if old["state"] != new["state"]:
                yield f"{cid}: accepted across two jurisdictions"
            if row["decline_code"]:
                yield f"{cid}: accepted but carries a decline code"
        elif flags == ("1", "1") or row["decline_code"] not in DECLINE_CODES:
            yield f"{cid}: declined without a reason code and a failed check"
    groups = defaultdict(list)
    for fid, row in findings.items():
        groups[sources[row["source_id"]]["chain"], row["metric_id"]].append(fid)
    for (chain, metric), ids in groups.items():
        if len({findings[i]["as_of"] for i in ids}) > 1:
            for fid in sorted(set(ids) - used):
                yield f"{fid}: {chain} has other readings of {metric}, but no comparison or refusal is recorded"


def repeated(row, findings, metrics):
    from analyze import status
    return status(row, findings, metrics).startswith("REPEATED")


def check_replies(replies, findings, comparisons, sources, metrics, passages):
    themes = {m["theme"] for m in metrics.values()} | {"all"}
    again = {c["to_finding"] for c in comparisons if c["comparability_verdict"] == "COMPARABLE"
             and {c["from_finding"], c["to_finding"]} <= findings.keys() and repeated(c, findings, metrics)}
    for row in replies:
        rid, act, outcome, later = row["reply_id"], row["speech_act"], row["outcome"], row["later_finding_id"]
        if act not in SPEECH_ACTS or row["theme"] not in themes:
            yield f"{rid}: unknown speech act or theme"
        if act not in PROMISES and (outcome != "NOT_A_COMMITMENT" or later):
            yield f"{rid}: {act} is not a promise, so it cannot carry the outcome {outcome}"
        if act in PROMISES and outcome not in PROMISE_OUTCOMES:
            yield f"{rid}: unknown outcome {outcome} for a promise"
        if act in PROMISES and (outcome == "NOT_REAUDITED") == bool(later):
            yield f"{rid}: outcome and later_finding_id disagree"
        if row["concerns_finding"] and row["concerns_finding"] not in findings:
            yield f"{rid}: unknown finding {row['concerns_finding']}"
        if not row["made_on"] and "no date" not in row["note"]:
            yield f"{rid}: the reply has no date and no note says why"
        if row["made_on"] and "Undated" not in row["note"] and rid in passages:
            if month_name(row["made_on"]) not in passages[rid]["passage"]:
                yield f"{rid}: {month_name(row['made_on'])} is not printed near the reply"
        if not later:
            continue
        if later not in findings:
            yield f"{rid}: unknown later finding {later}"
            continue
        new = findings[later]
        if sources[row["source_id"]]["chain"] != sources[new["source_id"]]["chain"] or not new["as_of"] > row["made_on"]:
            yield f"{rid}: {later} is not a later reading of the same service"
        if metrics[new["metric_id"]]["theme"] != row["theme"]:
            yield f"{rid}: {later} is about a different theme"
        same_page = (new["source_id"], new["pdf_page"]) == (row["source_id"], row["pdf_page"])
        if outcome == "GAP_REPORTED_AGAIN" and not (same_page or later in again):
            yield f"{rid}: {later} is not a repeated gap, and CAG does not link the two itself"


def check_totals(scheme, deaths, cfg):
    total = sum(Decimal(r["released_crore"]) for r in scheme)
    if len(scheme) != 28 or total != Decimal(cfg["scheme_printed_total_crore"]):
        yield f"scheme releases sum to {total}, PIB prints {cfg['scheme_printed_total_crore']}"
    for r in scheme:
        parts = Decimal(r["central_share_crore"]) + Decimal(r["state_share_crore"])
        if abs(parts - Decimal(r["approved_crore"])) > Decimal("0.02"):
            yield f"scheme {r['state']}: shares sum to {parts}, approved is {r['approved_crore']}"
    printed = cfg["ncrb_printed"]
    got = [sum(int(r["deaths"]) for r in part) for part in (deaths[:28], deaths[28:])]
    if got != [printed["states"], printed["uts"]] or sum(got) != printed["india"]:
        yield f"NCRB deaths sum to {got}, the table prints {printed}"
    if sum(int(r["cases"]) for r in deaths) != printed["cases"]:
        yield "NCRB cases do not sum to the printed total"


def run():
    tables = {t: load(t) for t in QUOTED_TABLES}
    sources = index(load("sources"), "source_id")
    metrics = index(load("metrics"), "metric_id")
    findings = index(tables["findings"], "finding_id")
    errors = list(check_sources(sources))
    passages, comparisons = index(load("passages"), "row_id"), load("comparisons")
    index(comparisons, "comparison_id")
    errors += check_quotes(tables, passages, sources)
    errors += check_findings(findings, metrics, index(load("benchmarks"), "benchmark_id"))
    if errors:  # the checks below assume every row points at a real source and metric
        return errors
    errors += check_comparisons(comparisons, findings, metrics, sources)
    errors += check_replies(tables["replies"], findings, comparisons, sources, metrics, passages)
    errors += check_totals(load("scheme_releases"), load("fire_deaths_2024"), config())
    return errors


if __name__ == "__main__":
    problems = run()
    print("\n".join(problems) or "verify: all quotes, numbers and totals agree")
    sys.exit(1 if problems else 0)
