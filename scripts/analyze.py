"""Join the audits of each service. Writes build/analysis.json, which every page and file is built from.

The verdict on each pair of readings is written by hand in data/comparisons.csv. This script
only works out the direction of the accepted pairs and counts what is there.
"""
import json
import sys
from collections import Counter, defaultdict
from decimal import Decimal

from common import BUILD, config, index, load, months, pct, slug


def value(row, kind):
    if kind == "COUNT":
        return Decimal(row["available"])
    if kind == "RATE":
        return Decimal(row["value_pct"]) if row["value_pct"] else pct(row["numerator"], row["denominator"])
    return None


def status(comparison, findings, metrics):
    """What happened between two readings. Only an accepted pair gets a direction."""
    if comparison["comparability_verdict"] != "COMPARABLE":
        return comparison["comparability_verdict"]
    a, b = findings[comparison["from_finding"]], findings[comparison["to_finding"]]
    metric = metrics[a["metric_id"]]
    if metric["kind"] == "STATUS":
        return {("GAP", "GAP"): "REPEATED_UNRESOLVED", ("GAP", "MET"): "IMPROVED"}[a["status"], b["status"]]
    old, new = value(a, metric["kind"]), value(b, metric["kind"])
    if old == new:
        return "REPEATED_UNRESOLVED"
    if (new > old) != (metric["better"] == "up"):
        return "REPEATED_WORSENED"
    return "IMPROVED" if metric["kind"] == "RATE" else "PARTIAL_PROGRESS"  # a higher count is not a closed gap


def reports_gap(row, metric):
    if metric["kind"] == "STATUS":
        return row["status"] == "GAP"
    if metric["kind"] == "RATE":
        return True  # every rate on file is a vacancy, a shortfall, or a share below 100
    return bool(row["required"]) and Decimal(row["required"]) > Decimal(row["available"])


def analyse():
    cfg = config()
    sources, metrics = index(load("sources"), "source_id"), index(load("metrics"), "metric_id")
    findings, benchmarks = index(load("findings"), "finding_id"), index(load("benchmarks"), "benchmark_id")
    scheme, deaths = index(load("scheme_releases"), "state"), index(load("fire_deaths_2024"), "state")
    comparisons = load("comparisons")
    for c in comparisons:
        a, b = findings[c["from_finding"]], findings[c["to_finding"]]
        c.update(status=status(c, findings, metrics), months=months(a["as_of"], b["as_of"]),
                 service=sources[a["source_id"]]["chain"], metric_id=a["metric_id"],
                 two_audits=a["source_id"] != b["source_id"])  # False: CAG prints both years in one report
    # A split State leaves the older State's reading open. Any other later reading supersedes it.
    superseded = {c["from_finding"] for c in comparisons if c["decline_code"] != "JURISDICTION"}
    repeated = {c["to_finding"] for c in comparisons if c["status"].startswith("REPEATED")}
    audits = defaultdict(list)
    for s in sources.values():
        if s["kind"] == "AUDIT":
            audits[s["chain"]].append(s)
    services = {}
    for name in sorted(audits):
        docs = sorted(audits[name], key=lambda s: s["audit_period_end"])
        mine = lambda table: [r for r in load(table) if sources[r["source_id"]]["chain"] == name]
        series = defaultdict(list)
        for f in mine("findings"):
            metric = metrics[f["metric_id"]]
            v = value(f, metric["kind"])
            series[f["metric_id"]].append({
                **f, "state": sources[f["source_id"]]["state"], "benchmark": benchmarks[f["benchmark_id"]]["label"] if f["benchmark_id"] != "NONE" else "",
                "value": None if v is None else str(v), "gap": reports_gap(f, metric),
                "not_reaudited": reports_gap(f, metric) and f["finding_id"] not in superseded | repeated,
                "coverage_pct": str(pct(f["available"], f["required"])) if f["required"] else None})
        states = cfg["service_states"].get(name, [name])
        services[name] = {
            "slug": slug(name), "audits": [s["source_id"] for s in docs], "states": states,
            "first_year": docs[0]["audit_period_end"][:4], "last_year": docs[-1]["audit_period_end"][:4],
            "years_spanned": months(docs[0]["audit_period_end"], docs[-1]["audit_period_end"]) // 12,
            "primary_finding": cfg["primary_finding"].get(name),
            "series": [{"metric": metrics[m], "points": sorted(rows, key=lambda r: (r["as_of"], r["finding_id"]))} for m, rows in series.items()],
            "comparisons": [c for c in comparisons if c["service"] == name],
            "replies": mine("replies"), "improvements": mine("improvements"), "oversight": mine("oversight"),
            "scheme": [{**scheme[s], "released_pct": str(pct(scheme[s]["released_crore"], scheme[s]["central_share_crore"]))} for s in states if s in scheme],
            "deaths": [deaths[s] for s in states if s in deaths]}
    by_status = Counter(c["status"] for c in comparisons)
    gaps = [c for c in comparisons if c["status"].startswith("REPEATED")]
    replies = load("replies")
    outcomes, acts = Counter(r["outcome"] for r in replies), Counter(r["speech_act"] for r in replies)
    sizes = [len(s["audits"]) for s in services.values()]
    totals = {
        "audits": sum(sizes), "services": len(services),
        "multi_audit_services": sum(n > 1 for n in sizes), "single_audit_services": sum(n == 1 for n in sizes),
        "source_files": len(sources), "quotes": len(load("passages")), "findings": len(findings),
        "comparisons": len(comparisons),
        "persistent_gaps": sum(c["two_audits"] for c in gaps), "same_report_gaps": sum(not c["two_audits"] for c in gaps),
        "worsened": by_status["REPEATED_WORSENED"], "improved": by_status["IMPROVED"], "count_rose": by_status["PARTIAL_PROGRESS"],
        "documented_improvements": by_status["IMPROVED"] + by_status["PARTIAL_PROGRESS"],
        "declined": by_status["DECLINED_INCOMPARABLE"] + by_status["AMBIGUOUS"],
        "not_reaudited_findings": sum(p["not_reaudited"] for s in services.values() for x in s["series"] for p in x["points"]),
        "replies": len(replies), "promises": acts["PROMISE_TIMELINED"] + acts["PROMISE_UNDATED"],
        "promises_open": outcomes["NOT_REAUDITED"], "promises_gap_again": outcomes["GAP_REPORTED_AGAIN"],
        "speech_acts": dict(sorted(acts.items())), "statuses": dict(sorted(by_status.items()))}
    return {"as_of": cfg["as_of"], "totals": totals, "services": services,
            "persistent": sorted(gaps, key=lambda c: (-c["months"], c["comparison_id"]))}


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    result = analyse()
    (BUILD / "analysis.json").write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("analyze:", json.dumps(result["totals"]))
    sys.exit(0)
