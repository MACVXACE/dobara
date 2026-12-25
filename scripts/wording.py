"""Plain-English labels and sentences built from analysis.json. Shared by the site, the toolkits and the paper."""
STATUS = {"REPEATED_UNRESOLVED": "Reported again", "REPEATED_WORSENED": "Got worse", "PARTIAL_PROGRESS": "Count rose",
          "IMPROVED": "Improved", "NOT_REAUDITED": "Not re-audited", "DECLINED_INCOMPARABLE": "Not compared", "AMBIGUOUS": "Unclear, not compared"}
THEME = {"stations": "Stations", "vehicles": "Vehicles and rescue equipment", "manpower": "Manpower", "water": "Hydrants and water",
         "highrise": "High-rise records and NOCs", "response": "Response times", "systems": "Radio and GPS", "law": "Law and cause records"}
SPEECH = {"PROMISE_TIMELINED": "Promise with a date", "PROMISE_UNDATED": "Promise without a date",
          "PARTIAL_ACTION_CLAIMED": "Action said to be under way", "ADMISSION_NO_COMMITMENT": "Gap admitted, no commitment",
          "DISAGREEMENT_OR_DEFLECTION": "Disagreed, or gave a reason", "NO_REPLY_RECORDED": "No reply recorded"}
# The order matters: a reply that fits more than one class takes the first. Printed in docs/SPEECH_ACT_RULE.md and on the methodology page.
RULE = {"PROMISE_TIMELINED": "A clear commitment to do something, with a deadline for finishing it.",
        "PROMISE_UNDATED": "A clear commitment to do something, with no such deadline. Words about work already going on, such as “efforts were on” or “were being opened”, are not a commitment.",
        "PARTIAL_ACTION_CLAIMED": "A step said to be done or going on, such as instructions issued, a proposal submitted or a station under construction. “Under consideration” alone is not a step.",
        "ADMISSION_NO_COMMITMENT": "The reply admits the gap. It stays here if it also gives a cause, or says that something is under consideration.",
        "DISAGREEMENT_OR_DEFLECTION": "The reply denies the gap, or gives a cause or blames others, without admitting it or claiming a step.",
        "NO_REPLY_RECORDED": "The report says that no reply was received. For a whole review, this means the Government’s own reply."}
RULE_NOTES = ("The whole reply on that point is read, as CAG prints it, not only the part quoted here.",
              "A reply admits a gap only if the report says so, in words such as admitted, accepted or confirmed. Giving a cause is not enough.",
              "Something “planned” or “expected” is not a commitment.",
              "A reply that two reports print is counted as a promise once.",
              "If the report does not say who is speaking, the words are not listed as a reply.")
OUTCOME = {"NOT_REAUDITED": "Not yet re-audited", "GAP_REPORTED_AGAIN": "Later audit reports the gap again",
           "PARTIAL_PROGRESS": "Later audit shows a higher count", "RETEST_AMBIGUOUS": "Later audit does not settle it",
           "NOT_A_COMMITMENT": "Not a promise, so not scored"}
OVERSIGHT = {"NOT_DISCUSSED": "Earlier audit not discussed by the Public Accounts Committee",
             "DISCUSSED_NOT_FIXED": "Raised by the committee, and found open at the next audit",
             "DISCUSSED_LATE": "Discussed years after the audit period",
             "ACCEPTED_NOT_FIXED": "Recommendations accepted, one of five partly implemented",
             "NOTES_NOT_SUBMITTED": "Most action taken notes not submitted"}
DECLINE = {"JURISDICTION": "different State", "SAMPLE_OR_AREA": "different sample or area", "NORM_CHANGED": "different norm",
           "DEFINITION": "different definition", "REPORT_UNCLEAR": "report unclear"}
STATE = {"GAP": "Gap reported", "MET": "In place"}
CITATION = "Dobara project. Dobara: repeat findings in CAG audits of Indian fire services. Version 2, data as of {as_of}. CC BY 4.0."


def span(months):
    years, rest = divmod(months, 12)
    parts = [f"{years} year{'s' * (years != 1)}"] * bool(years) + [f"{rest} month{'s' * (rest != 1)}"] * bool(rest)
    return " ".join(parts) or "0 months"


def lower(label):
    """Lower the first letter only, so Act, GPS and NOC keep their capitals."""
    return label if label[:2].isupper() else label[0].lower() + label[1:]


def thousands(n):
    return f"{int(n):,}"


def reading(point, kind):
    if kind == "STATUS":
        return STATE[point["status"]]
    if kind == "RATE":
        return f"{point['value']}%"
    return thousands(point["available"]) + (f" of {thousands(point['required'])} required" if point["required"] else "")


def step_text(c):
    when = span(c["months"])
    return {"REPEATED_UNRESOLVED": f"The same gap was reported again after {when}.",
            "REPEATED_WORSENED": f"This got worse over {when}. Same measure at both dates.",
            "IMPROVED": f"This improved over {when}. Same measure at both dates.",
            "PARTIAL_PROGRESS": f"The count rose over {when}. A higher count does not by itself mean the requirement was met."}[c["status"]]


def reference(row, src):
    page = f"printed page {row['printed_page']}, " if row["printed_page"] else ""
    para = row["para_no"] if row["para_no"].startswith("Overview") else f"para {row['para_no']}"
    return f"{src['cag_report_no']}, {src['state']}, {para}, {page}PDF page {row['pdf_page']}"


def link(row, src):
    return f"{src['url'].replace(' ', '%20')}#page={row['pdf_page']}"
