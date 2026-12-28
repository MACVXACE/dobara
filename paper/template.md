---
title: "Found again: what repeat CAG audits show about Indian fire services"
author: "Dobara project"
date: "Data as of {{as_of}}"
---

# Summary

The Comptroller and Auditor General of India (CAG) has audited several State fire services more than once. We read {{audits}} of those audits, covering {{services}} services, and recorded {{findings}} readings, each with its exact words and page.

- We lined up {{comparisons}} pairs of readings on the same subject. We declined {{declined}} of them, because the two audits did not measure the same thing or the reports leave it unclear.
- Of the {{accepted}} pairs that can be compared, {{persistent_gaps}} are gaps found in two separate audits. The longest run is {{longest}}.
- {{improved}} pairs show an improvement, and in {{count_rose}} the number of stations or items rose.
- We tracked {{replies}} reply entries. {{promises}} are promises. {{promises_open}} of those have not been re-audited, and for {{promises_gap_again}} a later audit reports the gap again.

The results describe what CAG reported. They do not show why a gap stayed open, who is responsible, or what the position is today.

# Question

When CAG reports a gap in a fire service, does a later CAG audit find the same gap? Each report is a separate PDF, and a later report does not always mention the earlier one, so the answer is hard to see from any single document.

# Data

The sources are {{audits}} CAG audits with a chapter or paragraph that reviews a fire service, all downloaded from the CAG website. {{multi_audit_services}} services have two or more audits. {{single_audit_services}} have one, and nothing about those is called a repeat. Andhra Pradesh and Telangana count as one service, because the older audits cover the undivided State.

{{table:services}}

The set is what we found by searching. It is not a complete register. A CAG audit of Gujarat is described in the news, but we could not find the report on an official site, so it is not used. The searches are listed in `docs/MISSING_AUDITS.md`.

# Method

**Quotes.** Every reading carries a verbatim quote, a paragraph number and a page. A script finds the quote on that page of the original PDF, and checks that every number in the data is printed inside it. All {{quotes}} quotes pass.

**Comparison.** Two readings are compared only if they cover the same area and use the same definition. Each check is recorded by hand with a reason. If only the requirement changed, the counts are compared and the shortfalls are not. Where a report leaves the point unclear, the pair is declined.

**Replies.** Each reply is sorted by what it says: a promise with a date, a promise without one, action said to be under way, a gap admitted, a disagreement or reason, or no reply. A reply that fits more than one takes the first in that order. The full rule is in `docs/SPEECH_ACT_RULE.md`. Only promises are followed up.

# Results

## Gaps found again

{{chart:unresolved-timeline}}

{{table:persistent}}

## Changes in shortfall percentages

{{chart:before-after}}

Few percentages were measured the same way twice. The Delhi improvement in operational staff, from {{DL15-OP.value_pct}}% to {{DL24-OP.value_pct}}%, comes with a caution from CAG itself: the same page reports that shortfalls grew in nearly all other staff categories.

## Higher counts

{{table:counts}}

A higher count does not show that the requirement was met.

## Why pairs were declined

{{table:declined}}

Assam shows why this matters. CAG measured {{AS18-ST.available}} regular fire stations against a requirement of {{AS18-ST.required}} in one audit. The next audit counted {{AS26-ST.available}} regular stations and used a different, much lower norm. A reader who compared the two shortfalls would see great progress. The count of regular stations rose by {{assam_rise}}.

Delhi shows that a comparison printed by CAG also needs checking. The 2026 report says the shortfall of rescue tenders rose from {{DL09-RS.value_pct}}% to {{DL24-RS.value_pct}}%. The report for 2009 measured need by the fire department's own assessment, and the 2026 report used the SFAC population norm. We declined the pair. The 2009 report is a scan, so we read that page by eye.

## Replies

{{chart:reply-breakdown}}

Of the {{promises}} promises, {{PROMISE_TIMELINED}} gave a date. {{DISAGREEMENT_OR_DEFLECTION}} replies disagreed or gave a reason, and {{ADMISSION_NO_COMMITMENT}} admitted the gap without a commitment. In {{NO_REPLY_RECORDED}} cases the report records no reply. None of these is counted as a promise.

# Limits

- One reader chose and classed the findings, comparisons and replies. A script finds all {{quotes}} quotes on their cited pages in the {{source_files}} hashed sources, and a structured second pass by the project led to the corrections in `CHANGELOG.md`. No independent outside reader has signed off. That review is still open: `docs/SECOND_READER_PACKET.md` lists every entry, and corrections are tracked in public on GitHub Issues.
- States are audited at different times and in different depth. The counts should not be turned into rates or rankings.
- CAG chooses what to look at. A subject that a later audit does not mention may have been fixed, or may not have been looked at.
- An audit describes its own period. Things may have changed since.

# Reproducing this paper

Every figure above is filled in by `scripts/build_paper.py` from the CSV files in `data/`. Run `./run_all.sh` to rebuild and check everything. The full list of sources, with a SHA-256 for each file, is in `data/sources.csv`.

# Sources

{{table:sources}}
