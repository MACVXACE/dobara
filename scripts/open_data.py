"""The machine-readable side of the site: datapackage.json and dobara_summary.json."""
import csv
import hashlib
import io
import json

NUMBERS = {"available", "required", "stated_shortfall_pct", "value_pct", "numerator", "denominator", "pdf_page", "bytes", "cases", "deaths",
           "approved_crore", "central_share_crore", "state_share_crore", "released_crore", "same_universe_verified", "same_definition_verified"}
KEYS = {"sources": "source_id", "findings": "finding_id", "comparisons": "comparison_id", "replies": "reply_id", "improvements": "improvement_id",
        "oversight": "oversight_id", "metrics": "metric_id", "benchmarks": "benchmark_id", "passages": "row_id",
        "scheme_releases": "state", "fire_deaths_2024": "state"}
LINKS = {"findings": {"source_id": "sources", "metric_id": "metrics", "benchmark_id": "benchmarks"}, "replies": {"source_id": "sources"},
         "comparisons": {"from_finding": "findings", "to_finding": "findings"}, "improvements": {"source_id": "sources"},
         "oversight": {"source_id": "sources"}, "passages": {"source_id": "sources"}}


def package(folder, as_of):
    """A Frictionless Data Package that describes every CSV in folder."""
    resources = []
    for path in sorted(folder.glob("*.csv")):
        data = path.read_bytes()
        header = next(csv.reader(io.StringIO(data.decode("utf-8"))))
        schema = {"fields": [{"name": h, "type": "number" if h in NUMBERS else "string"} for h in header],
                  "missingValues": [""], "primaryKey": KEYS[path.stem]}
        if path.stem in LINKS:
            schema["foreignKeys"] = [{"fields": f, "reference": {"resource": r, "fields": KEYS[r]}} for f, r in LINKS[path.stem].items()]
        resources.append({"name": path.stem, "path": path.name, "profile": "tabular-data-resource", "format": "csv", "mediatype": "text/csv",
                          "encoding": "utf-8", "bytes": len(data), "hash": f"sha256:{hashlib.sha256(data).hexdigest()}", "schema": schema})
    return {"profile": "tabular-data-package", "name": "dobara", "title": "Dobara: repeat findings in CAG audits of Indian fire services",
            "version": "2.0.0", "created": f"{as_of}T00:00:00Z",
            "licenses": [{"name": "CC-BY-4.0", "path": "https://creativecommons.org/licenses/by/4.0/", "title": "Creative Commons Attribution 4.0"}],
            "sources": [{"title": "Comptroller and Auditor General of India, audit reports", "path": "https://cag.gov.in/en/audit-report"}],
            "resources": resources}


def summary(result):
    """One small file per build for other tools to read. See docs/FIRE_VAULT_INTEGRATION.md."""
    return {"schema": "dobara-summary/1", "as_of": result["as_of"],
            "totals": {k: v for k, v in result["totals"].items() if isinstance(v, int)},
            "services": [{"service": name, "states": s["states"], "slug": s["slug"], "audits": s["audits"],
                          "first_audit_year": s["first_year"], "latest_audit_year": s["last_year"],
                          "repeated_gaps": [{"metric_id": c["metric_id"], "status": c["status"], "months": c["months"], "two_audits": c["two_audits"],
                                             "from_finding": c["from_finding"], "to_finding": c["to_finding"]}
                                            for c in s["comparisons"] if c["status"].startswith("REPEATED")],
                          "comparisons_declined": sum(c["comparability_verdict"] != "COMPARABLE" for c in s["comparisons"]),
                          "promises_not_reaudited": sum(r["outcome"] == "NOT_REAUDITED" for r in s["replies"]),
                          "page": f"states/{s['slug']}.html"} for name, s in result["services"].items()]}


def write(folder, result):
    for name, body in (("datapackage.json", package(folder, result["as_of"])), ("dobara_summary.json", summary(result))):
        (folder / name).write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
