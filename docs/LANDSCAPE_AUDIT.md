# Landscape audit

Checked on 25 December 2026. "Not found" means our searches did not find it. It does not prove that nothing exists.

## What already exists

| Tool or source | What it does | Where it stops |
|---|---|---|
| [Dataful](https://insights.dataful.in/articles/nearly-6000-fire-accident-deaths-in-2024-despite-sharp-decline-in-accidents) | NCRB fire deaths as datasets and articles | Mortality only. No capacity, audits or replies |
| [OpenCity](https://data.opencity.in) | Fire station locations for some cities, NCRB files | Points for a few cities. No requirement or time series. Blocks automated access, so we did not read the files |
| RMSI national study, 2012, for the Home Ministry | Station gaps and response-time mapping by State | One point in time. The government site did not respond to us; CAG reports quote its figures |
| Beyond Carlton, "Fire Safety in India", February 2025 | Written report | No dataset or tracker found |
| [CAG report library](https://cag.gov.in/en/audit-report) | Every report as a PDF | No structured findings, no link from one audit to the next |
| fire-vault v3 (our own) | Haryana RTIs, HRERA scraper, aerial-ladder tender clock | One State. No audit history |
| GitHub | Eight searches of public repositories | No tracker of Indian fire services or CAG findings. Only NCRB notebooks, a vendor page and one concept app |

## White space

We found nothing that links one CAG fire audit to the next for the same State. CAG does this itself in places. Its 2018 Telangana report checks five earlier recommendations and finds "only one recommendation was partially implemented" (PDF page 115). Its 2022 Himachal chapter finds no "significant improvement [...] even after lapse of six years" (page 14). We found no place that collects those links.

## Official data that can be used today

| Data | Tier | Status |
|---|---|---|
| CAG fire audits: Assam 2007, 2018, 2026; Delhi 2016, 2026; Himachal 2017, 2022; Andhra 2013; Telangana 2018; Kerala, Karnataka, West Bengal, Maharashtra, Madhya Pradesh, Puducherry | T1 | Used. The two newest were tabled on 18 and 21 December 2026 |
| Central scheme releases to 28 States, [PIB 2225857](https://www.pib.gov.in/PressReleasePage.aspx?PRID=2225857) | T1 | Used as context. The rows sum to the printed Rs 1,798.20 crore |
| NCRB accidental fire deaths 2024 | T1 | Used as context. The rows sum to the printed 5,888 |
| Model fire service bill, circulated 16 September 2019, [PIB 1942468](https://www.pib.gov.in/PressReleasePage.aspx?PRID=1942468) | T1 | Verified, not used |
| NBCS 2026 gazette | T0 | Already in fire-vault |
| OpenStreetMap building heights | T1 | Tested and rejected, see the tournament |
| GeM and tender data for fire vehicles | – | One search found no open structured dataset. Not checked further |
| Delhi 2009 audit | T1 | A scan with no text layer. Used only where the 2016 and 2026 reports restate it |

## Leads we could not verify, so did not use

- **Gujarat, 2024.** [Gujarat Samachar](https://english.gujaratsamachar.com/news/gujarat/only-1447-fire-personnel-against-required-4240-in-gujarat-says-cag-report) reports a CAG audit of the fire service. `[SECONDARY / NEWS: LEAD ONLY]` We did not find the report itself.
- **Bihar, 2003.** A CAG report with a fire section exists. It is a single old audit, so we left it out.
