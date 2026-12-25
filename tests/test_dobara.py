"""Unit, integration and adversarial tests. Each adversarial test spoils a copy and expects a non-zero exit."""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import analyze  # noqa: E402
import build_paper  # noqa: E402
import charts  # noqa: E402
import common  # noqa: E402
import lint_dobara  # noqa: E402
import toolkits  # noqa: E402
import verify  # noqa: E402
import wording  # noqa: E402

BUILD = ("analyze", "charts", "toolkits", "packet", "build_paper", "site")


def run(root, name, *args):
    return subprocess.run([sys.executable, "-W", "error", str(REPO / "scripts" / f"{name}.py"), *args], capture_output=True, text=True,
                          env={**os.environ, "DOBARA_ROOT": str(root), "PYTHONDONTWRITEBYTECODE": "1"})


def build(root):
    for name in BUILD:
        done = run(root, name)
        if done.returncode and name != "build_paper":  # build_paper exits 1 when only the PDF is out of date
            raise AssertionError(f"{name}: {done.stdout}{done.stderr}")


def setUpModule():
    """One clean build, copied by every test that needs a site to spoil. raw/ is left out on purpose."""
    global BASE
    BASE = Path(tempfile.mkdtemp())
    unittest.addModuleCleanup(shutil.rmtree, BASE)
    for name in ("data", "docs", "paper", "exhibits"):
        shutil.copytree(REPO / name, BASE / name)
    for path in (*REPO.glob("*.md"), *REPO.glob("LICENSE*")):
        shutil.copy(path, BASE)
    build(BASE)


class Maths(unittest.TestCase):
    def test_pct_rounds_half_up(self):
        self.assertEqual(common.pct(1, 8), Decimal("12.5"))
        self.assertEqual(common.pct("0.0625", 1), Decimal("6.3"))

    def test_months(self):
        self.assertEqual(common.months("2009-03", "2024-03"), 180)
        self.assertEqual(common.months("2017-11", "2026-12-25"), 109)

    def test_numbers_reads_commas_decimals_and_words(self):
        self.assertEqual(common.numbers("only Two of 1,549 (18.84 per cent)"), {Decimal(2), Decimal(1549), Decimal("18.84")})

    def test_number_glued_to_a_footnote_mark_is_not_accepted(self):
        self.assertNotIn(Decimal(748), common.numbers("against 74844 required"))


class Status(unittest.TestCase):
    def status(self, kind, a, b, better="up", verdict="COMPARABLE"):
        empty = dict.fromkeys(("available", "required", "value_pct", "numerator", "denominator", "status"), "")
        findings = {"A": {**empty, "metric_id": "m", **a}, "B": {**empty, "metric_id": "m", **b}}
        return analyze.status({"from_finding": "A", "to_finding": "B", "comparability_verdict": verdict}, findings, {"m": {"kind": kind, "better": better}})

    def test_direction(self):
        self.assertEqual(self.status("STATUS", {"status": "GAP"}, {"status": "GAP"}), "REPEATED_UNRESOLVED")
        self.assertEqual(self.status("STATUS", {"status": "GAP"}, {"status": "MET"}), "IMPROVED")
        self.assertEqual(self.status("RATE", {"value_pct": "11"}, {"value_pct": "17"}, "down"), "REPEATED_WORSENED")
        self.assertEqual(self.status("RATE", {"value_pct": "43.37"}, {"value_pct": "18.84"}, "down"), "IMPROVED")

    def test_a_higher_count_is_not_called_an_improvement(self):
        self.assertEqual(self.status("COUNT", {"available": "10"}, {"available": "15"}), "PARTIAL_PROGRESS")

    def test_a_declined_pair_never_gets_a_direction(self):
        for verdict in ("DECLINED_INCOMPARABLE", "AMBIGUOUS"):
            self.assertEqual(self.status("RATE", {"value_pct": "1"}, {"value_pct": "9"}, "down", verdict), verdict)


class RealData(unittest.TestCase):
    """One test per flaw found while auditing this project. See docs/RED_TEAM_AUDIT.md."""

    @classmethod
    def setUpClass(cls):
        cls.result = analyze.analyse()
        cls.pairs = {(c["from_finding"], c["to_finding"]): c for s in cls.result["services"].values() for c in s["comparisons"]}
        cls.home = (BASE / "build" / "site" / "index.html").read_text(encoding="utf-8")

    def declined(self, a, b):
        self.assertIn(self.pairs[a, b]["status"], ("DECLINED_INCOMPARABLE", "AMBIGUOUS"), (a, b))

    def test_v2_01_gaps_in_two_audits_only_come_from_services_with_two_audits(self):
        for c in self.result["persistent"]:
            self.assertGreaterEqual(len(self.result["services"][c["service"]]["audits"]), 2)
        for s in self.result["services"].values():
            if len(s["audits"]) == 1:
                self.assertFalse(s["comparisons"])
        self.assertEqual(self.result["totals"]["persistent_gaps"], sum(c["two_audits"] for c in self.result["persistent"]))

    def test_v2_02_single_audit_services_have_their_own_table(self):
        multi, single = (re.search(rf'(?s)<tbody id="{i}">(.*?)</tbody>', self.home)[1] for i in ("multi", "single"))
        for name, s in self.result["services"].items():
            here, other = (multi, single) if len(s["audits"]) > 1 else (single, multi)
            self.assertIn(f'data-service="{s["slug"]}"', here, name)
            self.assertNotIn(f'data-service="{s["slug"]}"', other, name)

    def test_v2_03_main_table_shows_years_and_declined(self):
        for head in ("Years spanned", "Declined"):
            self.assertRegex(self.home, rf"<th[^>]*>{head}</th>")

    def test_v2_04_delhi_vehicle_shortfalls_are_not_compared(self):
        self.declined("DL09-TS", "DL24-TS")  # department's own assessment in 2009, SFAC norm in 2024
        self.declined("DL09-RS", "DL24-RS")
        self.assertEqual(self.pairs["DL09-RS", "DL24-RS"]["decline_code"], "NORM_CHANGED")

    def test_v2_05_context_documents_are_not_counted_as_audits(self):
        kinds = [s["kind"] for s in common.load("sources")]
        self.assertEqual(self.result["totals"]["audits"], kinds.count("AUDIT"))
        self.assertEqual(self.result["totals"]["source_files"], len(kinds))
        self.assertGreater(kinds.count("CONTEXT"), 0)

    def test_v2_06_admissions_and_disagreements_are_never_scored(self):
        for r in common.load("replies"):
            if not r["speech_act"].startswith("PROMISE"):
                self.assertEqual((r["outcome"], r["later_finding_id"]), ("NOT_A_COMMITMENT", ""), r["reply_id"])

    def test_v2_07_every_verdict_is_shown_on_its_state_page(self):
        for s in self.result["services"].values():
            text = (BASE / "build" / "site" / "states" / f"{s['slug']}.html").read_text(encoding="utf-8")
            self.assertEqual(text.count('<p class="verdict'), len(s["comparisons"]), s["slug"])

    def test_v2_08_a_reading_is_open_until_a_later_audit_returns_to_it(self):
        points = {p["finding_id"]: p for s in self.result["services"].values() for x in s["series"] for p in x["points"]}
        self.assertTrue(points["AP13-RT"]["not_reaudited"])  # later audit covers another State
        for c in self.pairs.values():
            if c["decline_code"] != "JURISDICTION":
                self.assertFalse(points[c["from_finding"]]["not_reaudited"], c["comparison_id"])

    def test_v2_09_changed_requirement_is_left_out_of_the_brief(self):
        text = (BASE / "build" / "site" / "states" / "assam.html").read_text(encoding="utf-8")
        self.assertIn("124 (2017) to 132 (2025)", text)
        self.assertNotIn("124 of 1,670 required (2017) to", text)

    def test_v1_assam_counts_with_other_vehicle_types_are_not_compared(self):
        self.declined("AS07-FT", "AS18-FT")
        self.declined("AS18-FT", "AS26-FT")

    def test_v1_samples_from_different_years_are_not_compared(self):
        self.declined("DL09-RT", "DL14-RT")
        self.declined("DL14-RT", "DL24-RT")

    def test_v1_undivided_andhra_is_never_compared_with_telangana(self):
        state = {s["source_id"]: s["state"] for s in common.load("sources")}
        found = {f["finding_id"]: state[f["source_id"]] for f in common.load("findings")}
        for (a, b), c in self.pairs.items():
            if found[a] != found[b]:
                self.assertEqual(c["comparability_verdict"], "DECLINED_INCOMPARABLE", (a, b))

    def test_v1_rows_from_undivided_andhra_say_so(self):
        text = (BASE / "build" / "site" / "states" / "andhra-pradesh-and-telangana.html").read_text(encoding="utf-8")
        rows = sum(r["source_id"] in ("AP-2003", "AP-2013") for r in common.load("findings"))
        self.assertEqual(text.count("Covers Andhra Pradesh (undivided)"), rows)

    def test_v1_delhi_staff_improvement_carries_the_other_categories(self):
        row = next(r for r in common.load("findings") if r["finding_id"] == "DL24-OP")
        self.assertIn("shortfalls grew in nearly all other staff categories", row["footnote_caveat"])

    def test_v1_missing_scheme_money_is_not_zero(self):
        self.assertEqual(self.result["services"]["Delhi"]["scheme"], [])

    # ---- found by the second reader of Part A of docs/SECOND_READER_PACKET.md
    def row(self, table, key):
        return next(r for r in common.load(table) if next(iter(r.values())) == key)

    def test_v3_01_licensed_agency_reading_does_not_use_maharashtras_date(self):
        self.assertEqual(self.row("findings", "WB21-LA")["as_of"], "2019-03")  # December 2019 on that page is about Maharashtra

    def test_v3_02_assam_vacancy_uses_the_operational_subtotal(self):
        for key, vacant, posts in (("AS18-MP", "285", "2565"), ("AS26-MP", "481", "2853")):
            row = self.row("findings", key)
            self.assertEqual((row["numerator"], row["denominator"]), (vacant, posts))
            self.assertTrue(row["quote"].startswith("Sub-total of ‘A’"), key)

    def test_v3_03_undated_assam_equipment_counts_say_so(self):
        for key in ("AS18-PX", "AS18-BA", "AS18-EN"):
            row = self.row("findings", key)
            self.assertEqual(row["as_of"], "2017-03")
            self.assertIn("prints no date", row["footnote_caveat"])

    def test_v3_04_replies_without_a_printed_date_carry_none(self):
        for key in ("R-PY03-NM", "R-PY03-WA", "R-KA03-ALL"):
            row = self.row("replies", key)
            self.assertEqual(row["made_on"], "", key)
            self.assertIn("no date", row["note"])

    def test_v3_05_quotes_are_not_cut_before_the_words_that_matter(self):
        for key, end in (("R-AS26-GPS", "equipped with GPS in a phased manner"), ("R-AP13-BU", "in the next financial year"),
                         ("R-OD17-ST", "April 1993 and December 1998")):
            self.assertTrue(self.row("replies", key)["quote"].endswith(end), key)

    def test_v3_06_a_higher_count_carries_the_context_cag_prints(self):
        self.assertIn("shortfall is nine in both", self.pairs["PY03-ST", "PY18-ST"]["comparability_basis"])
        self.assertIn("no fire station was set up during 2007-12", self.row("findings", "AP13-ST")["footnote_caveat"])

    def test_v3_07_no_reply_rows_name_whose_reply_is_missing(self):
        for key in ("R-AP03-ALL", "R-AS07-ALL", "R-HP22-ALL", "R-HR03-ALL", "R-MH03-ALL", "R-MH16-ALL"):
            self.assertRegex(self.row("replies", key)["note"], r"^This is the (?:State )?Government's reply", key)

    # ---- docs/SPEECH_ACT_RULE.md, adopted 26 December 2026
    def test_v3_08_the_written_rule_is_the_same_everywhere(self):
        self.assertEqual(list(wording.RULE), list(wording.SPEECH))
        self.assertEqual(set(wording.RULE), verify.SPEECH_ACTS)
        doc = (REPO / "docs" / "SPEECH_ACT_RULE.md").read_text(encoding="utf-8")
        for text in (*wording.RULE.values(), *wording.RULE_NOTES):
            self.assertIn(text, doc)
        places = [doc.index(f"(`{key}`)") for key in wording.RULE]
        self.assertEqual(places, sorted(places))

    def test_v3_09_second_reader_calls_on_replies(self):
        want = {"R-AP13-BU": "PROMISE_UNDATED", "R-AP13-MSB": "PROMISE_TIMELINED", "R-TS18-PL": "ADMISSION_NO_COMMITMENT",
                "R-AS18-RT": "ADMISSION_NO_COMMITMENT", "R-OD17-RU": "ADMISSION_NO_COMMITMENT"}
        want |= dict.fromkeys(("R-AS26-RT", "R-DL16-GPS", "R-DL16-ST", "R-DL16-HR", "R-HP17-ST", "R-OD03-DR", "R-WB21-ST", "R-WB21-DL"), "PARTIAL_ACTION_CLAIMED")
        self.assertEqual({key: self.row("replies", key)["speech_act"] for key in want}, want)
        for key in ("R-AS18-ST", "R-PY03-ST"):
            self.assertEqual(self.row("replies", key)["outcome"], "RETEST_AMBIGUOUS")
        self.assertNotIn("R-MP03-MP", {r["reply_id"] for r in common.load("replies")})

    def test_v3_10_no_promise_rests_on_work_already_going_on(self):
        going_on = re.compile(r"efforts were (?:on|being)|(?:was|were) (?:putting|being)|under (?:active )?consideration|it was expected|(?:is|was|were) planned")
        for r in common.load("replies"):
            if r["speech_act"].startswith("PROMISE"):
                self.assertIsNone(going_on.search(r["quote"]), r["reply_id"])

    # Part B of the second reading.
    def test_v4_01_a_date_is_not_borrowed_from_another_sentence(self):
        self.assertEqual(self.row("findings", "AP13-FM")["as_of"], "2012-03")  # June 2012 is when one officer's post fell vacant
        self.assertEqual(self.row("findings", "PY18-CO")["as_of"], "2018-03")  # October 2018 is the reply's date
        for key in ("AP13-FM", "PY18-CO", "TS18-ST", "TS18-WA", "KL17-AER"):
            self.assertIn("prints no date", self.row("findings", key)["footnote_caveat"], key)

    def test_v4_02_assam_2007_staff_shortfall_is_the_2007_row(self):
        r = self.row("findings", "AS07-MP")
        self.assertEqual([r[k] for k in ("metric_id", "value_pct", "numerator", "denominator", "pdf_page")], ["staff_shortfall_pct", "50", "543", "1077", "6"])
        self.assertIn("SFAC", r["denominator_basis"])

    def test_v4_03_margin_headings_are_not_inside_quotes(self):
        self.assertNotIn("not filled in", self.row("findings", "AP03-VAC")["quote"])
        for words in ("Tenders/ fire fighting", "equipments"):
            self.assertNotIn(words, self.row("findings", "HR03-FT")["quote"])

    def test_v4_04_table_columns_and_counts_are_named_correctly(self):
        r = self.row("findings", "KA03-MP")
        self.assertIn("required, sanctioned, working", r["footnote_caveat"])
        self.assertNotIn("Sanctioned", r["denominator_basis"])
        self.assertNotIn("working condition", self.row("findings", "HR03-HY")["metric_definition"])  # 77 available, 10 working
        r = self.row("findings", "WB10-FT")
        self.assertIn("Total strength", r["metric_definition"])
        self.assertIn("Both counts are total strength", r["footnote_caveat"])

    def test_v4_05_numbers_are_not_cut_short(self):
        r = self.row("findings", "HP22-MP")
        self.assertEqual(r["value_pct"], "27.61")
        self.assertTrue(r["quote"].endswith("27.61"))

    def test_v4_06_assam_2018_gps_covers_five_stations(self):
        self.assertIn("Kamrup", self.row("findings", "AS18-GPS")["universe_scope"])
        self.assertEqual(self.pairs["AS18-GPS", "AS26-GPS"]["same_universe_verified"], "0")

    def test_v4_07_context_on_the_page_is_carried(self):
        for key, words in {"AS18-FT": "out of order", "HR03-FT": "same number, 105", "HP17-FL": "109", "WB21-CO": "97 of the 190", "WB21-RR": "time of the Brigade", "AS26-GPS": "12 rescue boat",
                           "AS07-CU": "75 reports", "AS26-CU": "59.8", "DL09-TS": "144 of 186", "DL24-RT": "76.33", "MH03-MP": "June 2003"}.items():
            self.assertIn(words, self.row("findings", key)["footnote_caveat"], key)
        self.assertIn("printed earlier", self.row("replies", "R-WB01-ALL")["note"])

    def test_v4_08_every_status_row_names_its_basis_the_same_way(self):
        self.assertEqual({r["denominator_basis"] for r in common.load("findings") if r["status"]}, {"Not applicable: the audit states presence or absence"})

    def test_v4_09_a_reply_is_linked_only_to_the_finding_it_answers(self):
        r = self.row("replies", "R-WB10-FT")  # about delivery time, not the shortage of tenders
        self.assertEqual(r["concerns_finding"], "")
        self.assertIn("14 to 37 months", r["note"])

    # Final decisions, 26 December 2026. The dataset is frozen after these.
    def test_v5_01_inspection_reply_stands_on_its_own(self):
        r = self.row("replies", "R-WB10-HR")
        self.assertEqual((r["speech_act"], r["concerns_finding"]), ("ADMISSION_NO_COMMITMENT", ""))
        self.assertIn("inspecting high-risk buildings", r["note"])
        self.assertIn("does not say who", r["note"])

    def test_v5_02_bihar_rows_say_no_more_than_the_source(self):
        r = self.row("findings", "BR03-HY")
        self.assertEqual(r["universe_scope"], "Nine test-checked fire stations")
        self.assertIn("nine sampled stations", r["footnote_caveat"])
        r = self.row("findings", "BR03-RU")
        self.assertEqual((r["metric_id"], r["metric_definition"]), ("sfac_rules", "Rules framed on the SFAC norms"))
        self.assertIn("1948", r["footnote_caveat"])
        self.assertEqual(self.row("findings", "AS07-CU")["universe_scope"], "Sampled districts")  # kept, with its caveat

    def test_v5_03_telangana_high_rises_and_the_2012_promise(self):
        r = self.row("findings", "TS18-MSB")
        self.assertEqual((r["source_id"], r["pdf_page"], r["status"]), ("TS-2018", "127", "GAP"))
        self.assertIn("2,034 high-rise buildings", r["quote"])
        self.assertIn("May 2017", r["footnote_caveat"])
        r = self.row("replies", "R-AP13-MSB")
        self.assertEqual((r["speech_act"], r["outcome"], r["later_finding_id"]), ("PROMISE_TIMELINED", "RETEST_AMBIGUOUS", "TS18-MSB"))
        self.assertIn("Telangana only", r["note"])

    def test_v5_04_furthest_point_times_are_not_shown_as_call_times(self):
        r = self.row("findings", "WB21-RT")
        self.assertEqual([r[k] for k in ("pdf_page", "value_pct", "numerator", "denominator")], ["12", "84", "56", "67"])
        self.assertIn("not based on the logged times", r["footnote_caveat"])
        self.assertEqual([f["finding_id"] for f in common.load("findings") if f["metric_id"] == r["metric_id"]], ["WB21-RT"])  # never beside a share of calls

    def test_v5_05_the_frozen_totals(self):
        t = self.result["totals"]
        want = {"findings": 164, "quotes": 260, "comparisons": 69, "declined": 44, "persistent_gaps": 13, "documented_improvements": 12,
                "replies": 82, "promises": 25, "promises_open": 15, "promises_gap_again": 2}
        self.assertEqual({k: t[k] for k in want}, want)
        self.assertEqual(sum(r["outcome"] == "RETEST_AMBIGUOUS" for r in common.load("replies")), 8)

    def test_v5_06_the_promised_change_log_exists_and_names_real_rows(self):
        text = (BASE / "CHANGELOG.md").read_text(encoding="utf-8")
        page = (BASE / "build" / "site" / "changelog.html").read_text(encoding="utf-8")
        self.assertIn('href="changelog.html"', (BASE / "build" / "site" / "methodology.html").read_text(encoding="utf-8"))
        self.assertEqual(text.count("\n## "), page.count("<h2>"))
        self.assertEqual(text.count("\n- "), page.split('<h2 id="cite">')[0].count("<li>"))
        self.assertNotIn("`", page.split("</main>")[0].split("<main")[1])
        known = {next(iter(r.values())) for t in ("findings", "replies") for r in common.load(t)} | {"R-MP03-MP"}  # removed, and the log says so
        named = {w for w in re.findall(r"`([^`]+)`", text) if not w.endswith(".md")}
        self.assertEqual(named - known, set())


class Outputs(unittest.TestCase):
    def test_charts_and_paper_are_the_same_every_time(self):
        result = analyze.analyse()
        self.assertEqual(charts.build(result), charts.build(result))
        self.assertEqual(build_paper.values(result), build_paper.values(result))

    def test_paper_stops_on_an_unknown_name(self):
        with self.assertRaises(KeyError):
            build_paper.fill("{{no_such_count}}", {})

    def test_questions_are_short_and_neutral(self):
        os.environ.pop("DOBARA_ROOT", None)
        result, sources = analyze.analyse(), common.index(common.load("sources"), "source_id")
        for name, service in result["services"].items():
            asked = toolkits.questions(service, sources)
            self.assertTrue(asked, name)
            for q in asked:
                self.assertLessEqual(len(q["text"].split()), 100)
                self.assertRegex(q["text"], r"[Pp]ara|Overview")
                self.assertFalse(re.search(r"\b(?:fail\w*|poor|serious|shocking|alarming|neglect\w*)\b", q["text"], re.I), q["text"])

    def test_brief_and_scripts_need_nothing_from_outside(self):
        for path in (BASE / "build" / "site").rglob("*.html"):
            text = path.read_text(encoding="utf-8")
            self.assertNotRegex(text, r"""<script[^>]+src=|<link |@import|fetch\(|XMLHttpRequest|CONTACT_EMAIL|mailto:""")


class Linter(unittest.TestCase):
    def hits(self, full, own=""):
        return list(lint_dobara.lint_text("t", full, own))

    def test_pii_blocked(self):
        for text in ("call 98765 43210", "call +91 9876543210", "ABCPK1234L", "someone@example.com", "Shri Ramesh said", "2341 2341 2346"):
            self.assertTrue(self.hits(text), text)

    def test_aadhaar_needs_valid_check_digit(self):
        self.assertFalse(self.hits("4274 5000 2062"))

    def test_money_and_hashes_are_not_pii(self):
        self.assertFalse(self.hits("Rs 5,000 crore, 1,41,534 incidents, " + "a9876543210b" * 4))

    def test_every_listed_verdict_word_is_caught_in_our_text_only(self):
        for word in ("corrupt", "negligent", "criminal", "fraud", "failed miserably", "lied", "broken promise", "unsafe", "illegal", "death trap"):
            self.assertTrue(self.hits("", f"This was {word}."), word)
            self.assertFalse(self.hits(f"This was {word}.", ""), word)


class Spoiled(unittest.TestCase):
    """Spoil a copy of the project and expect the right script to refuse it."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "copy"
        shutil.copytree(BASE, self.root)
        self.site = self.root / "build" / "site"

    def edit(self, table, key, **fields):
        path = self.root / "data" / f"{table}.csv"
        with open(path, newline="", encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        hit = [r for r in rows if next(iter(r.values())) == key]
        self.assertEqual(len(hit), 1, key)
        hit[0].update(fields)
        with open(path, "w", newline="", encoding="utf-8") as fh:
            out = csv.DictWriter(fh, rows[0], lineterminator="\n")
            out.writeheader()
            out.writerows(rows)

    def swap(self, path, old, new):
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def rejects(self, script, message):
        done = run(self.root, script)
        self.assertEqual(done.returncode, 1, done.stdout + done.stderr)
        self.assertIn(message, done.stdout)

    def test_clean_copy_passes_and_builds_twice_the_same(self):
        done = run(self.root, "lint_dobara")
        self.assertEqual(done.returncode, 0, done.stdout)
        self.assertIn("SKIPPED", done.stdout)  # no raw/ here, and the linter must say so
        self.assertEqual(run(self.root, "lint_dobara", "--require-raw").returncode, 1)
        read = lambda: {p.relative_to(self.root): p.read_bytes() for p in self.root.rglob("*") if p.is_file()}
        first = read()
        build(self.root)
        self.assertEqual(first, read())

    def test_rebuild_removes_stray_files_and_leaves_the_rest_alone(self):
        stray, page = self.site / "index 2.html", self.site / "index.html"
        stray.write_text("old copy", encoding="utf-8")
        before = page.stat().st_mtime_ns
        build(self.root)
        self.assertFalse(stray.exists())
        self.assertEqual(page.stat().st_mtime_ns, before)

    # ---- data
    def test_changed_number(self):
        self.edit("findings", "DL26-ST", available="67")
        self.rejects("verify", "available=67 is not printed in its quote")

    def test_swapped_available_and_required(self):
        self.edit("findings", "MP17-ST-B", available="28", required="10")
        self.rejects("verify", "Are the two swapped?")

    def test_changed_quote(self):
        self.edit("findings", "DL26-ST", quote="only 67 fire stations were operational as of March 2024")
        self.rejects("verify", "quote does not match the passage")

    def test_wrong_page(self):
        self.edit("findings", "DL26-ST", pdf_page="40")
        self.rejects("verify", "different source or page")

    def test_news_tier(self):
        self.edit("sources", "DL-2026", tier="NEWS")
        self.rejects("verify", "cannot support a published figure")

    def test_unofficial_host(self):
        self.edit("sources", "DL-2026", url="https://cag.gov.in.example.com/a.pdf")
        self.rejects("verify", "not on an official host")

    def test_dangling_source(self):
        self.edit("findings", "DL26-ST", source_id="ZZ-1")
        self.rejects("verify", "unknown source ZZ-1")

    def test_money_and_death_totals(self):
        self.edit("scheme_releases", "Assam", released_crore="29.03")
        self.edit("fire_deaths_2024", "Assam", deaths="25")
        self.rejects("verify", "PIB prints 1798.20")
        self.rejects("verify", "NCRB deaths sum to")

    # ---- comparisons and replies
    def test_accepted_pair_needs_both_flags(self):
        for flag in ("same_universe_verified", "same_definition_verified"):
            self.edit("comparisons", "C-AS18-MP-AS26-MP", same_universe_verified="1", same_definition_verified="1")
            self.edit("comparisons", "C-AS18-MP-AS26-MP", **{flag: "0"})
            self.rejects("verify", "accepted without both")

    def test_accepted_pair_needs_a_basis(self):
        self.edit("comparisons", "C-AS18-MP-AS26-MP", comparability_basis=" ")
        self.rejects("verify", "comparability_basis is empty")

    def test_declined_pair_cannot_be_flipped_by_editing_the_verdict(self):
        self.edit("comparisons", "C-DL09-RS-DL24-RS", comparability_verdict="COMPARABLE", same_universe_verified="1", same_definition_verified="1", decline_code="")
        self.rejects("verify", "accepted although metric_definition differs")

    def test_pair_across_two_states(self):
        self.edit("comparisons", "C-AP13-ST-TS18-ST", comparability_verdict="COMPARABLE", same_universe_verified="1", same_definition_verified="1", decline_code="")
        self.rejects("verify", "accepted across two jurisdictions")

    def test_a_pair_cannot_be_left_out(self):
        path = self.root / "data" / "comparisons.csv"
        lines = path.read_text(encoding="utf-8").splitlines(True)
        path.write_text("".join(x for x in lines if not x.startswith("C-DL09-RT-DL14-RT")), encoding="utf-8")
        self.rejects("verify", "no comparison or refusal is recorded")

    def test_admission_or_disagreement_scored_as_a_promise(self):
        replies = common.load("replies")
        for act in ("ADMISSION_NO_COMMITMENT", "DISAGREEMENT_OR_DEFLECTION"):
            rid = next(r["reply_id"] for r in replies if r["speech_act"] == act)
            self.edit("replies", rid, outcome="NOT_REAUDITED")
            self.rejects("verify", f"{rid}: {act} is not a promise")
            self.edit("replies", rid, outcome="NOT_A_COMMITMENT")

    def test_later_finding_must_be_later(self):
        self.edit("replies", "R-AS18-NOC", later_finding_id="AS07-HR")
        self.rejects("verify", "is not a later reading")

    def test_reply_and_later_finding_share_a_theme(self):
        self.edit("replies", "R-AS18-DC", later_finding_id="AS26-CU")
        self.rejects("verify", "is about a different theme")

    def test_gap_again_needs_an_accepted_pair(self):
        self.edit("replies", "R-DL16-EQ", outcome="GAP_REPORTED_AGAIN")
        self.rejects("verify", "is not a repeated gap")

    # ---- published files
    def test_verdict_word_in_a_note(self):
        self.edit("replies", "R-HP17-ST", note="This was negligence.")
        build(self.root)
        self.rejects("lint_dobara", "verdict word outside an official quote")

    def test_verdict_word_hidden_in_a_quote_tag(self):
        self.swap(self.site / "index.html", "<q>", "<q>negligent </q><q>")
        self.rejects("lint_dobara", "marked as a quote but is not one on file")

    def test_named_official(self):
        self.swap(self.site / "methodology.html", "<h2>Limits</h2>", "<h2>Limits</h2><p>Shri Ramesh signed it.</p>")
        self.rejects("lint_dobara", "possible named person")

    def test_reading_removed_from_the_site(self):
        self.swap(self.site / "states" / "delhi.html", 'data-row="DL26-ST"', 'data-row="NOPE"')
        self.rejects("lint_dobara", "NOPE has no dataset row")

    def test_headline_count_on_the_home_page(self):
        n = analyze.analyse()["totals"]["audits"]
        self.swap(self.site / "index.html", f'data-count="audits">{n}<', f'data-count="audits">{n + 1}<')
        self.rejects("lint_dobara", f"index.html: audits is shown as {n + 1}")

    def test_count_in_the_readme(self):
        n = analyze.analyse()["totals"]["declined"]
        self.swap(self.root / "README.md", f"| Comparisons declined | {n} |", f"| Comparisons declined | {n - 1} |")
        self.rejects("lint_dobara", f"README.md: Comparisons declined is {n - 1}")

    def test_service_row_on_the_home_page(self):
        self.swap(self.site / "index.html", 'data-l="Audits">3<', 'data-l="Audits">2<')
        self.rejects("lint_dobara", "Audits should be 3")

    def test_paper_figure(self):
        self.swap(self.root / "paper" / "dobara_whitepaper.md", "fire services", "fire  services")
        self.rejects("lint_dobara", "the Markdown does not match the data")

    def test_exhibit_missing_or_changed(self):
        (self.root / "exhibits" / "DL26-ST.webp").write_bytes(b"not the picture")
        (self.root / "exhibits" / "AS26-MP.webp").unlink()
        self.rejects("lint_dobara", "DL26-ST image is missing or changed")
        self.rejects("lint_dobara", "AS26-MP image is missing or changed")

    def test_exhibit_of_an_older_quote(self):
        self.edit("findings", "AS07-TAX", quote="no notification was issued till date")
        self.rejects("lint_dobara", "AS07-TAX was made from an older quote")

    def test_open_data_drift(self):
        with open(self.site / "data" / "findings.csv", "a", encoding="utf-8") as fh:
            fh.write("x\n")
        self.rejects("lint_dobara", "site/data/findings.csv: differs")

    def test_outside_resource_and_broken_link(self):
        self.swap(self.site / "all-states.html", "</main>", '<script src="https://cdn.example.com/x.js"></script><a href="nowhere.html">x</a></main>')
        self.rejects("lint_dobara", "loads an outside resource")
        self.rejects("lint_dobara", "broken link nowhere.html")

    def test_missing_rti_request(self):
        path = self.root / "build" / "toolkits" / "delhi-atn-rti.txt"
        path.write_text(re.sub(r"(?m)^Reference: .*$", "", path.read_text(encoding="utf-8")), encoding="utf-8")
        self.rejects("lint_dobara", "rti: Delhi has no request for")

    def test_markup_in_data_is_escaped(self):
        self.edit("replies", "R-HP17-ST", note="<img src=x onerror=alert(1)>")
        build(self.root)
        self.assertNotIn("<img src=x", (self.site / "states" / "himachal-pradesh.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
