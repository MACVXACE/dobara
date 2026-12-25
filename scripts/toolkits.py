"""Write the question packs and the RTI drafts, one of each per service.

build/toolkits/<service>-questions.md    questions for a legislator, 100 words or fewer each
build/toolkits/<service>-atn-rti.txt     RTI requests on action taken notes and current status
"""
import json
from collections import defaultdict

from common import BUILD, index, load, month_name
from wording import SPEECH, STATUS, link, lower, reading, reference, span

OUT = BUILD / "toolkits"


def context():
    result = json.loads((BUILD / "analysis.json").read_text(encoding="utf-8"))
    return result, index(load("sources"), "source_id")


def points(service):
    return {p["finding_id"]: (p, s["metric"]) for s in service["series"] for p in s["points"]}


def open_findings(service):
    """Latest reading of every repeated gap, then every other gap with no later reading on file."""
    found, out = points(service), []
    for c in sorted(service["comparisons"], key=lambda c: -c["months"]):
        if c["status"].startswith("REPEATED"):
            out.append((c["status"], found[c["to_finding"]][0], found[c["from_finding"]][0], c))
    for p, _ in found.values():
        if p["not_reaudited"]:
            out.append(("NOT_REAUDITED", p, None, None))
    return out


def questions(service, sources):
    """List of {"text", "basis"}. The basis carries the quotes and links and is not part of the question."""
    found, out = points(service), []
    replies = {r["concerns_finding"]: r for r in service["replies"] if r["speech_act"] != "NO_REPLY_RECORDED"}
    done = set()
    for status, p, old, c in open_findings(service):
        metric, src, answer = found[p["finding_id"]][1], sources[p["source_id"]], None
        subject = lower(metric["label"])
        if old and c["two_audits"]:
            first = sources[old["source_id"]]
            lead = f"CAG reported on {subject} in {first['cag_report_no']} (para {old['para_no']}) and again in {src['cag_report_no']} (para {p['para_no']})."
        elif old:
            lead = f"{src['cag_report_no']}, para {p['para_no']}, sets out {subject} for {old['as_of'][:4]} and {p['as_of'][:4]}."
        else:
            lead = f"{src['cag_report_no']}, para {p['para_no']}, reports on {subject}: {lower(reading(p, metric['kind']))} as of {month_name(p['as_of'])}."
        answer = replies.get(p["finding_id"]) or (replies.get(old["finding_id"]) if old else None)
        asks = ["the position as on date", "the action taken since that report, with order numbers and dates", "the date by which the matter will be completed"]
        text = f"{lead} Will the Minister state: " + "; ".join(f"({x}) {a}" for x, a in zip("abc", asks)) + "?"
        basis = [p] + ([old] if old else []) + ([answer] if answer else [])
        out.append({"status": STATUS[status], "text": text, "basis": basis})
        if answer:
            done.add(answer["reply_id"])
    for r in service["replies"]:
        if r["outcome"] in ("NOT_REAUDITED", "GAP_REPORTED_AGAIN") and r["reply_id"] not in done:
            src = sources[r["source_id"]]
            dated = f" in {month_name(r['made_on'])}" if r["made_on"] else ""
            out.append({"status": SPEECH[r["speech_act"]], "basis": [r], "text":
                        f"{src['cag_report_no']}, para {r['para_no']}, records a government reply made{dated}. Will the Minister state: "
                        "(a) whether the action in that reply has been completed; (b) the orders and sanctions issued for it, with dates; "
                        "(c) the present stage, if it is not complete?"})
    return out


def pack(name, service, sources):
    out = [f"# {name}: questions on fire services", "",
           "Drafts for a member of the legislature or its Public Accounts Committee. Each question has 100 words or fewer.",
           "Check the quote on the linked page and follow the rules of the House.", ""]
    for n, q in enumerate(questions(service, sources), 1):
        out += [f"## Question {n}", "", q["text"], "", f"Basis ({q['status'].lower()}):", ""]
        for row in q["basis"]:
            src = sources[row["source_id"]]
            out += [f"> {row['quote']}", ">", f"> {reference(row, src)}: <{link(row, src)}>", ""]
            if row.get("footnote_caveat"):
                out += [f"Read before using: {row['footnote_caveat']}", ""]
    return "\n".join(out)


def rti(name, service, sources):
    """One request per State and per report paragraph, so each can be sent on its own."""
    found = points(service)
    replies = defaultdict(list)
    for r in service["replies"]:
        if r["speech_act"] != "NO_REPLY_RECORDED":
            replies[r["concerns_finding"]].append(r)
    items = defaultdict(lambda: defaultdict(list))
    for status, p, old, _ in open_findings(service):
        src = sources[p["source_id"]]
        logged = replies[p["finding_id"]] + (replies[old["finding_id"]] if old else [])
        items[src["state"]][p["source_id"], p["para_no"]].append((status, p, old, logged))
    out = [f"RTI DRAFTS: ACTION TAKEN ON CAG FIRE AUDITS, {name.upper()}", "",
           "HOW TO USE THIS FILE",
           "1. Each numbered request can be sent on its own. Some States limit an application to one subject or about 150 words, so check your State's RTI rules.",
           "2. Send part (a) to the Public Information Officer of the Legislature Secretariat, and parts (b) and (c) to the department in charge of fire services.",
           "3. Write your name, postal address and the date by hand. Pay the fee your State prescribes.",
           "4. You do not have to give a reason for asking (section 6(2) of the RTI Act, 2005).", ""]
    for state in sorted(items):
        out += ["=" * 72, f"To: The Public Information Officer, {state.replace(' (undivided)', '')}",
                "Application under section 6(1) of the Right to Information Act, 2005", ""]
        if "undivided" in state:
            out += ["The reports below cover the undivided State, before June 2014.", ""]
        for n, ((source_id, para), group) in enumerate(sorted(items[state].items(), key=lambda kv: (kv[1][0][0] == "NOT_REAUDITED", kv[0])), 1):
            src = sources[source_id]
            subjects = list(dict.fromkeys(lower(found[p["finding_id"]][1]["label"]) for _, p, _, _ in group))
            where = f"{para} of {src['cag_report_no']}" if para.startswith("Overview") else f"para {para} of {src['cag_report_no']}"
            out += [f"Request {n}. Subject: {'; '.join(subjects)}", f"Reference: {where}, Comptroller and Auditor General of India, {src['state']}"
                    + (f", tabled {src['tabled_date']}" if src["tabled_date"] else "") + "."]
            for _, p, old, _ in group:
                if old and old["source_id"] != source_id:
                    first = sources[old["source_id"]]
                    out.append(f"Earlier report on the same subject: para {old['para_no']} of {first['cag_report_no']}.")
            logged = list({r["reply_id"]: r for *_, rs in group for r in rs}.values())
            out += ["", "Please provide:", f"(a) a copy of the action taken note or explanatory note submitted to the Public Accounts Committee on {where}, and its date. If none was submitted, please say so;",
                    "(b) the current status of the matter reported in that paragraph, as on the date of your reply;"]
            if logged:
                spoken = " and ".join(dict.fromkeys(f"para {r['para_no']}" + (f" ({month_name(r['made_on'])})" if r["made_on"] else "") for r in logged))
                out.append(f"(c) copies of the orders and sanctions issued after the government reply recorded in {spoken} of the CAG reports.")
            else:
                out.append("(c) copies of the orders and sanctions issued after that paragraph was reported.")
            out.append("")
    out.append(f"Source of the references: Dobara. Every paragraph number was checked against the PDF published on cag.gov.in.")
    return "\n".join(out) + "\n"


def main():
    result, sources = context()
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.iterdir():
        if old.name.removesuffix("-questions.md").removesuffix("-atn-rti.txt") not in {s["slug"] for s in result["services"].values()}:
            old.unlink()
    for name, service in result["services"].items():
        (OUT / f"{service['slug']}-questions.md").write_text(pack(name, service, sources), encoding="utf-8")
        (OUT / f"{service['slug']}-atn-rti.txt").write_text(rti(name, service, sources), encoding="utf-8")
    print(f"toolkits: {len(result['services'])} question packs, {len(result['services'])} RTI files")


if __name__ == "__main__":
    main()
