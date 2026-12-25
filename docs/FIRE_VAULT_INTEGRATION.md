# Using Dobara from another tool

Dobara publishes one small file for other tools: `build/site/data/dobara_summary.json`. fire-vault, or anything else, can read a copy of it. Neither project imports the other, and Dobara never writes outside its own folder.

## What the file holds

| Key | Meaning |
|---|---|
| `schema` | `dobara-summary/1`. The number goes up if a key is renamed or removed |
| `as_of` | Date of the data |
| `totals` | The headline counts shown on the home page |
| `services` | One entry per audited fire service |
| `services[].states` | State names as printed in the NCRB table. Match on this |
| `services[].repeated_gaps` | `metric_id`, `status`, `months`, and the two finding IDs |
| `services[].repeated_gaps[].two_audits` | `false` means one report printed both years |
| `services[].page` | Path of the page on the Dobara site |

To show the quote behind a gap, look up its finding IDs in `findings.csv`. `datapackage.json` describes every column.

## Rules for a consumer

1. Copy the file in at build time. Do not fetch it while a page loads.
2. Check `schema` first and stop if it is not one you know.
3. Show `as_of` next to any count.
4. Do not add `repeated_gaps` across States to make a rate or a ranking. States are audited at different times and in different depth.
5. Link to the Dobara page, so the reader can see the quote.
