# Red-team audit

Version 2, 25 December 2026.

## The five questions

**1. What is the weakest data point?**
Assam's record of high-rise buildings. The 2007 and 2018 audits both say no data was kept, so that pair is accepted. The 2026 audit says high-rise NOCs cannot be readily identified, which is a different test, so it is marked unclear. Next weakest are the three Kerala readings for 2003, which come from the report's overview because its chapter is not available.

**2. How would a hostile official, lawyer or journalist attack on day one?**
- *"You compared different things."* 44 of 69 pairs are declined, each with a reason. Two of those are pairs that CAG itself prints side by side.
- *"You left out our progress."* Improvements and higher counts have their own columns, and each State page has a section for them.
- *"That is your allegation."* Findings are verbatim quotes with a picture of the page. The linter blocks verdict words in our own text.
- *"You picked the bad ones."* This one is fair. One reader chose the rows. The site says so and warns against turning the counts into rates.

**3. Which silent assumption could fail in Indian bureaucracy?**
That a second audit will come. CAG chooses its own topics, and a State may wait ten years or more. 15 of the 25 promises have not been re-audited. The question packs and RTI drafts exist so that someone can ask before the next audit.

**4. Any unverified claim, stale figure or arithmetic mismatch?**
Yes. The tables below list what we found and fixed. CAG's own reports have some too. The Himachal chapter prints 257 vacancies in its summary and 259 in its table. We use the table and say so.

**5. Would two busy volunteers maintain this?**
Yes, if they treat it as event-driven. Nothing expires between audits. The part that cannot be automated is reading each quote in context.

## Flaws found in version 1, fixed in version 2

| # | Flaw | Fix | Test |
|---|---|---|---|
| 1 | The home page said gaps "appear in two or more audits", but Kerala was listed with one audit | The headline counts only gaps with readings from two separate audits. Kerala's 2003 audit has since been found and added | `test_v2_01`, `test_v2_02` |
| 2 | Telangana showed a row of dashes with no reason | The main table shows years spanned, the number of pairs declined, and why | `test_v2_03` |
| 3 | Delhi's fire tender and rescue tender shortfalls were shown as worse, from 23% to 32% and from 50% to 86%. The 2009 report used a requirement assessed by the fire department, and the 2026 report used the SFAC norm | Declined. One reply match that relied on it is now marked as not settled | `test_v2_04`, `test_declined_pair_cannot_be_flipped` |
| 4 | 15 audits on the home page, 16 PDFs in the folder, with no explanation | Audits and context documents are counted apart, and the linter recounts both | `test_v2_05`, `test_count_in_the_readme` |
| 5 | Admissions and claims of partial action were counted as promises | Every reply is classed by what it says. Only promises can be marked open or reported again | `test_v2_06`, `test_admission_or_disagreement_scored_as_a_promise` |
| 6 | Himachal's 22 stations were compared across two different norms | Declined | `verify.py`, same-definition check |
| 7 | Wrong references: Andhra Pradesh 2013 was cited to Chapter 4 instead of Chapter 2, and the Himachal 2022 report had the wrong number | Corrected. Each paragraph number must now be printed in the report just before its quote | `extract_evidence.py`, reference check |

## Flaws made while building version 2, and caught

| # | Flaw | Fix | Test |
|---|---|---|---|
| 8 | Eight declined pairs had no verdict on their State page | Shown | `test_v2_07` |
| 9 | "Not re-audited" left out any reading that had been part of a declined pair, so 45 open gaps were missing from the RTI drafts | A reading is open until a later audit of the same State returns to the subject | `test_v2_08` |
| 10 | The printed brief read "124 of 1,670 required to 132", which looks like a comparison with the old norm | Only the two counts are printed | `test_v2_09` |
| 11 | `MISSING_AUDITS.md` described archive files that would not open without having checked them. 15 of 38 had failed only because of spaces in the address | The 15 were opened and searched, with no fire review in them. The other 23 are listed | Read by hand |
| 12 | A download cut short by the server was kept as if complete. The hash check then failed the run | The fetcher tries again up to three times and never keeps a file with the wrong hash | Run again from a cut-off file |
| 13 | Each build replaced the whole site folder, so iCloud left copies named "index 2.html" | Only files that changed are written, and strays are removed | `test_rebuild_removes_stray_files` |

Flaw 3 passed every automatic check. The quote was exact, and CAG made the comparison itself. We found it by opening the 2009 scan. A quote can be exact and still be used wrongly.

## Flaws found while building version 1

Assam fire tenders counted different vehicle types. Delhi response times came from different samples. Delhi's staff improvement was shown without CAG's next sentence. Undivided Andhra Pradesh was not labelled. Swapped figures passed the checks. The linter read table figures as an Aadhaar number. All six are still tested, in the `test_v1` tests and in `test_swapped_available_and_required` and `test_aadhaar_needs_valid_check_digit`.

## [HUMAN CHECK REQUIRED]

1. A second person should complete `docs/SECOND_READER_PACKET.md`: 25 pairs and 82 replies in about 45 minutes, then the other gaps in Part 3.
2. The 2018 Assam tender figures (392 and 748). The PDF prints them with footnote marks attached, so we took them from the footnotes.
3. The 2009 Delhi audit is a scan. We read one table by eye. A second person should confirm it, on printed page 14.
4. `docs/MISSING_AUDITS.md` lists three full reviews that are not yet added (Goa, Rajasthan, Tamil Nadu), and Gujarat, which we could not find.
5. Have someone legally qualified read the site before it goes public. The linter is a word filter, not legal review.
6. The corrections charter sends readers to the issues page of the repository. Switch issues on when you publish.
