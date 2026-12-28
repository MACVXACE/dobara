---
title: "Found again: what repeat CAG audits show about Indian fire services"
author: "Dobara project"
date: "Data as of 2026-12-26"
---

# Summary

The Comptroller and Auditor General of India (CAG) has audited several State fire services more than once. We read 28 of those audits, covering 13 services, and recorded 164 readings, each with its exact words and page.

- We lined up 69 pairs of readings on the same subject. We declined 44 of them, because the two audits did not measure the same thing or the reports leave it unclear.
- Of the 25 pairs that can be compared, 13 are gaps found in two separate audits. The longest run is 15 years (Puducherry, fire services Act).
- 3 pairs show an improvement, and in 9 the number of stations or items rose.
- We tracked 82 reply entries. 25 are promises. 15 of those have not been re-audited, and for 2 a later audit reports the gap again.

The results describe what CAG reported. They do not show why a gap stayed open, who is responsible, or what the position is today.

# Question

When CAG reports a gap in a fire service, does a later CAG audit find the same gap? Each report is a separate PDF, and a later report does not always mention the earlier one, so the answer is hard to see from any single document.

# Data

The sources are 28 CAG audits with a chapter or paragraph that reviews a fire service, all downloaded from the CAG website. 11 services have two or more audits. 2 have one, and nothing about those is called a repeat. Andhra Pradesh and Telangana count as one service, because the older audits cover the undivided State.

| Service | Audits | Years ending | Pairs compared | Pairs declined |
| --- | ---: | --- | ---: | ---: |
| Andhra Pradesh and Telangana | 3 | 2003 to 2017 | 2 | 7 |
| Assam | 3 | 2007 to 2025 | 9 | 11 |
| Bihar | 1 | 2003 | 0 | 0 |
| Delhi | 2 | 2015 to 2024 | 1 | 7 |
| Haryana | 1 | 2003 | 0 | 0 |
| Himachal Pradesh | 2 | 2016 to 2021 | 1 | 4 |
| Karnataka | 2 | 2003 to 2022 | 0 | 1 |
| Kerala | 2 | 2003 to 2016 | 1 | 2 |
| Madhya Pradesh | 2 | 2003 to 2016 | 1 | 2 |
| Maharashtra | 3 | 2003 to 2021 | 1 | 5 |
| Odisha | 2 | 2003 to 2016 | 2 | 1 |
| Puducherry | 2 | 2003 to 2018 | 2 | 1 |
| West Bengal | 3 | 2001 to 2019 | 5 | 3 |

The set is what we found by searching. It is not a complete register. A CAG audit of Gujarat is described in the news, but we could not find the report on an official site, so it is not used. The searches are listed in `docs/MISSING_AUDITS.md`.

# Method

**Quotes.** Every reading carries a verbatim quote, a paragraph number and a page. A script finds the quote on that page of the original PDF, and checks that every number in the data is printed inside it. All 260 quotes pass.

**Comparison.** Two readings are compared only if they cover the same area and use the same definition. Each check is recorded by hand with a reason. If only the requirement changed, the counts are compared and the shortfalls are not. Where a report leaves the point unclear, the pair is declined.

**Replies.** Each reply is sorted by what it says: a promise with a date, a promise without one, action said to be under way, a gap admitted, a disagreement or reason, or no reply. A reply that fits more than one takes the first in that order. The full rule is in `docs/SPEECH_ACT_RULE.md`. Only promises are followed up.

# Results

## Gaps found again

![Timeline of 13 gaps, from first to latest reading](../build/charts/unresolved-timeline.svg)

| Gap | Readings | Time | Status | Source and paragraph |
| ---------------------------------- | ------------------------ | -------------- | -------------- | -------------------------- |
| Puducherry: fire services Act | March 2003 to March 2018 | 15 years | Reported again | PY-2003, 3.5.1; PY-2018, 2.1.6.1 |
| Kerala: rules under the fire Act | March 2003 to January 2017 | 13 years 10 months | Reported again | KL-2003, Overview item 6; KL-2017, 5.1.3.2 |
| Madhya Pradesh: fire services Act | March 2003 to January 2017 | 13 years 10 months | Reported again | MP-2003, 3.4; MP-2017, 5.1.2.3 |
| Odisha: rules under the fire Act | March 2003 to October 2016 | 13 years 7 months | Reported again | OD-2003, 3.3.5; OD-2017, 3.3.2.2 |
| Assam: fire tax notification | July 2007 to November 2017 | 10 years 4 months | Reported again | AS-2007, 3.1.7.4; AS-2018, 3.2.3.3 |
| Assam: record of high-rise buildings | March 2007 to March 2017 | 10 years | Reported again | AS-2007, 3.1.14.1; AS-2018, 3.2.4.1.4 |
| West Bengal: completion of new fire stations | March 2010 to February 2020 | 9 years 11 months | Reported again | WB-2010, 2.3.7; WB-2021, 3.1.2.2 |
| West Bengal: fireman and fire operator vacancy | March 2010 to April 2019 | 9 years 1 month | Got worse | WB-2010, 2.3.11.1; WB-2021, 3.1.3.1 |
| West Bengal: licensed agencies for fire safety checks | March 2010 to March 2019 | 9 years | Reported again | WB-2010, 2.3.16.1; WB-2021, 3.1.6.4 |
| Assam: vacancy against sanctioned strength | March 2017 to March 2025 | 8 years | Got worse | AS-2018, 3.2.7.1; AS-2026, 3.2.9.8 |
| Assam: high-rise rescue vehicles | November 2017 to March 2025 | 7 years 4 months | Reported again | AS-2018, 3.2.6.8; AS-2026, 3.2.9.7 |
| Assam: fire hydrants at strategic places | November 2017 to March 2025 | 7 years 4 months | Reported again | AS-2018, 3.2.6.6; AS-2026, 3.2.9.3 |
| Himachal Pradesh: survey of fire-vulnerable buildings | August 2016 to March 2021 | 4 years 7 months | Reported again | HP-2017, 2.4.11.1; HP-2022, 4.3.2 |

## Changes in shortfall percentages

![Before and after for 3 shortfall percentages](../build/charts/before-after.svg)

Few percentages were measured the same way twice. The Delhi improvement in operational staff, from 43.37% to 18.84%, comes with a caution from CAG itself: the same page reports that shortfalls grew in nearly all other staff categories.

## Higher counts

| What was counted | Earlier | Later | Dates |
| ---------------------------------------- | -------------------- | -------------------- | -------------------------------- |
| Andhra Pradesh and Telangana: fire stations | 233 | 253 | March 2003 to November 2012 |
| Assam: fire stations | 124 of 1,670 required | 132 | March 2017 to March 2025 |
| Assam: proximity suits | 57 | 718 of 2,372 required | March 2017 to March 2025 |
| Assam: breathing apparatus sets | 170 | 321 of 2,372 required | March 2017 to March 2025 |
| Assam: fire entry suits | 121 | 154 of 2,372 required | March 2017 to March 2025 |
| Odisha: fire stations | 153 | 290 of 840 required | March 2003 to March 2016 |
| Puducherry: fire stations | 10 | 13 of 22 required | March 2003 to March 2018 |
| West Bengal: fire stations | 93 | 106 | March 2001 to March 2010 |
| West Bengal: fire stations | 106 | 138 of 435 required | March 2010 to February 2020 |

A higher count does not show that the requirement was met.

## Why pairs were declined

| Reason | Pairs |
| --- | ---: |
| Different sample or area | 16 |
| Different definition | 11 |
| Different norm | 7 |
| Different State | 5 |
| Report unclear | 5 |

Assam shows why this matters. CAG measured 124 regular fire stations against a requirement of 1,670 in one audit. The next audit counted 132 regular stations and used a different, much lower norm. A reader who compared the two shortfalls would see great progress. The count of regular stations rose by 8.

Delhi shows that a comparison printed by CAG also needs checking. The 2026 report says the shortfall of rescue tenders rose from 50% to 86%. The report for 2009 measured need by the fire department's own assessment, and the 2026 report used the SFAC population norm. We declined the pair. The 2009 report is a scan, so we read that page by eye.

## Replies

![Replies by type, and what became of the promises](../build/charts/reply-breakdown.svg)

Of the 25 promises, 2 gave a date. 12 replies disagreed or gave a reason, and 8 admitted the gap without a commitment. In 9 cases the report records no reply. None of these is counted as a promise.

# Limits

- One reader chose and classed the findings, comparisons and replies. A script finds all 260 quotes on their cited pages in the 30 hashed sources, and a structured second pass by the project led to the corrections in `CHANGELOG.md`. No independent outside reader has signed off. That review is still open: `docs/SECOND_READER_PACKET.md` lists every entry, and corrections are tracked in public on GitHub Issues.
- States are audited at different times and in different depth. The counts should not be turned into rates or rankings.
- CAG chooses what to look at. A subject that a later audit does not mention may have been fixed, or may not have been looked at.
- An audit describes its own period. Things may have changed since.

# Reproducing this paper

Every figure above is filled in by `scripts/build_paper.py` from the CSV files in `data/`. Run `./run_all.sh` to rebuild and check everything. The full list of sources, with a SHA-256 for each file, is in `data/sources.csv`.

# Sources

- `AP-2003`: [CAG Audit Report (Civil), Andhra Pradesh, year ended 31 March 2003, Chapter III para 3.2](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Andhra_Pradesh/rep_2003/civil_ch3.pdf>)
- `AP-2013`: [CAG Report No. 4 of 2013, Social Sector, Andhra Pradesh, Chapter 2 (follow-up audit)](<https://www.cag.gov.in/uploads/download_audit_report/2013/Andhra_Pradesh_Social_sector_report_4_2013_chapter_4.pdf>)
- `TS-2018`: [CAG Report No. 4 of 2018, General and Social Sector, Telangana, para 3.3 (follow-up audit)](<https://cag.gov.in/webroot/uploads/download_audit_report/2018/Report_No_4_of_2018_-_General_&_Social_Sector_Government_of_Telangana.pdf>)
- `AS-2007`: [CAG Audit Report (Civil), Assam, year ended 31 March 2007, Chapter III para 3.1](<https://cag.gov.in/uploads/old_reports/state/Assam/2007/Civil/Civil_Assm_2007/civil_chap_3.pdf>)
- `AS-2018`: [CAG Report No. 5 of 2018, Social, General and Economic (Non-PSUs) Sectors, Assam, Chapter III para 3.2](<https://cag.gov.in/uploads/download_audit_report/2018/Chapter_3_General_Sector_of_Report_No_5_of_2018_-_Social_General_and_Economic_Non-PSUs_Sectors_Government_o.pdf>)
- `AS-2026`: [CAG Report No. 4 of 2026, Social, Economic and General Sectors, Assam, para 3.2](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2026/Report-No.-4-of-2026---Audit-Report-on-Social,-Economic-and-General-Sectors,-Government-of-Assam-06b2a2e62343ed4.16681026.pdf>)
- `BR-2003`: [CAG Audit Report (Civil), Bihar, year ended 31 March 2003, Chapter III para 3.5](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Bihar/rep_2003/civil_chapter_III.pdf>)
- `DL-2016`: [CAG Report No. 2 of 2016, Social, General and Economic Sectors (Non-PSUs), Delhi, para 2.2](<https://www.cag.gov.in/uploads/download_audit_report/2016/Delhi_Non_PSU_Report_2_2016.pdf>)
- `DL-2026`: [CAG Report No. 3 of 2026, Performance Audit on Disaster Management in Delhi](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2026/GNCTD_Report-No.-3-of-2026-PA-on-DM-in-Delhi---English-PDF-A-06b2a60e509da89.20856060.pdf>)
- `HR-2003`: [CAG Audit Report (Civil), Haryana, year ended 31 March 2003, Chapter III para 3.4](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Haryana/rep_2003/civil_ch3.pdf>)
- `HP-2017`: [CAG Report No. 3 of 2017, Social, General and Economic Sectors (Non-PSUs), Himachal Pradesh, Chapter II para 2.4.11](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2017/HP_Chapter_2_Performance_Audit_Report_No_3_of_2017_SGE_Sectors_Non_PSUs.pdf>)
- `HP-2022`: [CAG Report No. 4 of 2022, Compliance Audit, Himachal Pradesh, Chapter 4](<https://cag.gov.in/uploads/download_audit_report/2022/Chapter-IV-Fire-0642d57b34c5d38.23855546.pdf>)
- `KA-2003`: [CAG Audit Report (Civil), Karnataka, year ended 31 March 2003, Chapter III para 3.4](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Karnataka/rep_2003/civil_ch3.pdf>)
- `KA-2024`: [CAG Report No. 3 of 2024, Compliance Audit, Karnataka, para 2.5](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2024/EN-Chapter-2-066a241b7d79a24.15125666.pdf>)
- `KL-2003`: [CAG Audit Report (Civil), Kerala, year ended 31 March 2003, Overview item 6](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Kerala/rep_2003/civil_OVERVIEW.pdf>)
- `KL-2017`: [CAG Report No. 5 of 2017, General and Social Sector, Kerala, para 5.1](<https://cag.gov.in/uploads/download_audit_report/2017/Kerala_Chapter_5_Compliance_Audit_Report_No._5_Of_2017_On_GSS.pdf>)
- `MP-2003`: [CAG Audit Report (Civil), Madhya Pradesh, year ended 31 March 2003, Chapter III para 3.4](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Madhya_Pradesh/rep_2003/civil_chapter3.pdf>)
- `MP-2017`: [CAG Report No. 4 of 2017, Local Bodies, Madhya Pradesh, para 5.1](<https://www.cag.gov.in/uploads/download_audit_report/2017/Chapter_5_Compliance_Audit_of_Report_No.4_of_2017_Local_Bodies_Government_of_Madhya_Pradesh.pdf>)
- `MH-2003`: [CAG Audit Report (Civil), Maharashtra, year ended 31 March 2003, Chapter III para 3.3](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Maharashtra/rep_2003/civil_ch3.pdf>)
- `MH-2016`: [CAG Report No. 5 of 2016, Local Bodies, Maharashtra, Chapter IV para 4.1](<https://www.cag.gov.in/uploads/download_audit_report/2016/Chapter_4_Results_of_Audit_of_Urban_Local_Bodies.pdf>)
- `MH-2022`: [CAG Report No. 3 of 2022, Maharashtra, 74th Constitutional Amendment Act, para 7.3](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2021/Report%20No.%203%20of%202022_74th%20CAA_English_hyperlinked-063076628bed713.59051744.pdf>)
- `OD-2003`: [CAG Audit Report (Civil), Orissa, year ended 31 March 2003, Chapter III para 3.3](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Orissa/rep_2003/chapter3_civil.pdf>)
- `OD-2017`: [CAG Report No. 1 of 2017, General and Social Sector, Odisha, para 3.3](<https://cag.gov.in/webroot/uploads/download_audit_report/2017/Report_No.1_of_2017_-_General_and_Social_Sector_Government_of_Odisha.pdf>)
- `PY-2003`: [CAG Audit Report, Pondicherry, year ended 31 March 2003, Chapter III para 3.5](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/Pondicherry/rep_2003/civil_ChapterIII.pdf>)
- `PY-2018`: [CAG Report No. 2 of 2019, Puducherry, year ended 31 March 2018, Chapter II para 2.1](<https://cag.gov.in/uploads/download_audit_report/2018/5%20Chapter%20II-061cc509843faf9.39647918.pdf>)
- `WB-2001`: [CAG Audit Report (Civil) Volume I, West Bengal, year ended 31 March 2001, Chapter III para 3.22](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/old_reports/state/West_Bengal/rep_2001/civil_ch3.pdf>)
- `WB-2010`: [CAG Audit Report (Civil), West Bengal, year ended 31 March 2010, Chapter 2 para 2.3](<https://d1jmc0u14z2tmp.cloudfront.net/uploads/download_audit_report/2010/West_Bengal_Civil_2010.pdf>)
- `WB-2021`: [CAG Report No. 1 of 2021, General and Social Sector, West Bengal, para 3.1](<https://cag.gov.in/uploads/download_audit_report/2021/Chapter%203%20of%20Report%20No.%201%20of%202021_General%20&%20Social%20Sector,%20Government%20of%20West%20Bengal%20of%202018-19-06242c769a19516.96444665.pdf>)
- `NCRB-2024`: [NCRB, Accidental Deaths & Suicides in India 2024, Tables 1.11 and 1.12](<https://www.ncrb.gov.in/uploads/files/1ADSIPublication-2024.pdf>)
- `PIB-2225857`: [PIB release 2225857, Ministry of Home Affairs, Lok Sabha reply with annexure, 10 February 2026](<https://www.pib.gov.in/PressReleasePage.aspx?PRID=2225857>)
