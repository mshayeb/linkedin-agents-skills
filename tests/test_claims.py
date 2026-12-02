"""The claim ledger: what it extracts, what counts as backed, and what blocks.

`references/precedence.md` puts truth of the specifics second in the order, and
outside quotes nothing checked it. `lib/claims.py` is the part with a right
answer, so it is tested the way the repo tests anything a skill relies on:
against fixed drafts, including the ones it must NOT flag. A checker that
blocks "8:00 AM" or "GPT-4" gets switched off, and then it checks nothing.

Offline. No credentials, no network.
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lib import claims  # noqa: E402

SKILL = ROOT / "skills" / "linkedin-claim-checker"
NOTES = ("Deploy went from 22 min to 9 min, Q2 2025. March invoice: $14,200 saved (47 percent). "
         'Carta churned 14 Feb. CEO: "Ship the smallest thing that can fail." Users: 15,240.')
BANK = """## 8. Names you can use

- Free to name: Vercel, Stripe
- Never name: Acme Corp, Globex (old client)
- Ask first: Carta

## 9. Off limits

- the Series B terms
- (…)

---
"""


def kinds(text):
    return [(c["kind"], c["text"]) for c in claims.extract(text)]


def row(report, text):
    return next(r for r in report["claims"] if r["text"] == text)


class Extraction(unittest.TestCase):
    def test_each_kind_of_figure_is_found(self):
        found = dict((t, k) for k, t in kinds(
            "We saved $14,200, which is 47% of the bill, 3x faster, with 15k users in 2025."))
        self.assertEqual(found, {"$14,200": "money", "47%": "percent", "3x": "multiple",
                                 "15k": "count", "2025": "year"})

    def test_money_and_magnitude_words(self):
        claim = claims.extract("Revenue hit 1.2 million dollars.")[0]
        self.assertEqual((claim["kind"], claim["value"]), ("money", 1_200_000.0))

    def test_dates_are_one_claim_not_three(self):
        found = kinds("Carta left on 14 Feb 2025. Then May 12 came. Shipped 2026-03-04.")
        self.assertEqual([k for k, _ in found], ["date", "date", "date"])

    def test_the_verb_may_is_not_a_month(self):
        self.assertEqual(kinds("You may 12 times regret it."), [("count", "12")])

    def test_things_that_look_like_figures_and_are_not_claims(self):
        for text in ("Posted at 8:00 AM in 9:16 format.", "We are open 24/7.",
                     "See https://example.com/2024/report-99 for more.", "Tagging #growth2025 and @user123.",
                     "We tested GPT-4 and 360Brew on B2B data.", "Formula F7, version v3.",
                     "Fill in [MY TAKE] and [FIND: 2024 churn number]."):
            self.assertEqual(kinds(text), [], text)

    def test_single_digits_are_left_alone_unless_they_carry_a_unit(self):
        self.assertEqual(kinds("We post 3 times a week."), [])
        self.assertEqual(kinds("It grew 3% and cost $5."), [("percent", "3%"), ("money", "$5")])

    def test_list_markers_are_not_counts(self):
        self.assertEqual(kinds("10. Ship it\n11) Measure it"), [])

    def test_a_number_that_counts_the_posts_own_items_is_marked(self):
        report = claims.check("12 hard lessons from a failed launch.")
        self.assertEqual(row(report, "12")["status"], claims.SELF)
        self.assertEqual(report["verdict"], "clear")

    def test_sentences_split_on_line_breaks(self):
        self.assertEqual(claims.sentences("One idea\nAnother idea. A third."),
                         ["One idea", "Another idea.", "A third."])


class Matching(unittest.TestCase):
    def test_figures_present_in_a_source_are_backed(self):
        report = claims.check("We cut deploys from 22 minutes to 9 in 2025 and saved $14,200, about 47%.",
                              [("notes", NOTES)])
        self.assertEqual(report["verdict"], "clear")
        self.assertEqual({r["text"]: r["status"] for r in report["claims"]},
                         {"22": "backed", "2025": "backed", "$14,200": "backed", "47%": "backed"})
        self.assertEqual(row(report, "47%")["backed_by"], "notes")

    def test_a_figure_in_no_source_blocks(self):
        report = claims.check("Teams like ours ship 3x faster.", [("notes", NOTES)])
        self.assertEqual(report["verdict"], "blocked")
        self.assertEqual(row(report, "3x")["status"], claims.UNBACKED)

    def test_no_sources_means_everything_is_unbacked(self):
        report = claims.check("We grew 47% in 2025.")
        self.assertEqual((report["blocking"], report["backed"]), (2, 0))

    def test_rounding_is_reported_with_the_exact_figure_and_does_not_block(self):
        report = claims.check("We grew to 15k users.", [("notes", NOTES)])
        rounded = row(report, "15k")
        self.assertEqual(rounded["status"], claims.ROUNDED)
        self.assertIn("15,240", rounded["note"])
        self.assertEqual(report["verdict"], "clear")
        self.assertEqual(report["review"], 1)

    def test_the_same_number_with_a_contradicting_unit_is_not_backing(self):
        report = claims.check("It cost $30.", [("notes", "Our fee is 30%.")])
        self.assertEqual(row(report, "$30")["status"], claims.UNBACKED)
        self.assertIn("different unit", row(report, "$30")["note"])

    def test_a_bare_number_in_shorthand_notes_backs_any_unit(self):
        report = claims.check("Margin reached 47%.", [("notes", "Margin: 47")])
        self.assertEqual(row(report, "47%")["status"], claims.BACKED)

    def test_a_date_needs_its_day_and_month_in_a_source(self):
        backed = claims.check("Carta left on 14 Feb 2025.", [("notes", NOTES)])
        self.assertEqual(row(backed, "14 Feb 2025")["status"], claims.BACKED)
        wrong_day = claims.check("Carta left on 15 Feb 2025.", [("notes", NOTES)])
        self.assertEqual(wrong_day["verdict"], "blocked")

    def test_a_year_alone_does_not_back_a_different_year(self):
        report = claims.check("That was 2019.", [("notes", NOTES)])
        self.assertEqual(report["verdict"], "blocked")

    def test_quotes_must_be_word_for_word(self):
        exact = claims.check('The CEO said "ship the smallest thing that can fail" and we did.', [("notes", NOTES)])
        self.assertEqual(exact["verdict"], "clear")
        changed = claims.check('The CEO said "ship the smallest thing that could fail" and we did.',
                               [("notes", NOTES)])
        self.assertEqual(changed["verdict"], "blocked")
        self.assertEqual([r["kind"] for r in changed["claims"] if r["status"] == claims.UNBACKED], ["quote"])

    def test_the_same_claim_twice_is_one_row(self):
        report = claims.check("We grew 47%.\nYes, 47%.", [("notes", NOTES)])
        self.assertEqual(len(report["claims"]), 1)
        self.assertEqual(report["claims"][0]["occurrences"], 2)

    def test_the_ledger_is_deterministic(self):
        draft = "We saved $14,200 in 2025, 3x the plan. Studies show it always works."
        self.assertEqual(claims.check(draft, [("notes", NOTES)]), claims.check(draft, [("notes", NOTES)]))

    def test_internal_fields_do_not_leak_into_the_report(self):
        report = claims.check("We grew to 15k users and $14,200.", [("a", "Users 15,240"), ("b", NOTES)])
        for claim in report["claims"]:
            self.assertEqual({k for k in claim if k.startswith("_")}, set())
            self.assertEqual(set(claim) & {"value", "significant", "structure", "date"}, set())


class SoftClaims(unittest.TestCase):
    def test_absolutes_and_unnamed_authority_are_read_not_blocked(self):
        report = claims.check("Studies show this always works. We were the first.")
        found = {(r["kind"], r["text"].lower()) for r in report["claims"]}
        self.assertEqual(found, {("authority", "studies show"), ("absolute", "always"), ("absolute", "the first")})
        self.assertEqual(report["verdict"], "clear")
        self.assertEqual(report["review"], 3)

    def test_ordinary_prose_raises_nothing(self):
        report = claims.check("I changed how I review pull requests after one bad week.")
        self.assertEqual(report["claims"], [])


class Names(unittest.TestCase):
    def test_the_bank_lists_are_read(self):
        got = claims.restricted_names(BANK)
        self.assertEqual(got["never"], ["Acme Corp", "Globex"])
        self.assertEqual(got["ask"], ["Carta"])
        self.assertEqual(got["free"], ["Vercel", "Stripe"])
        self.assertEqual(got["off_limits"], ["the Series B terms"])

    def test_a_never_name_hit_blocks_and_an_ask_first_hit_does_not(self):
        report = claims.check("Acme Corp was first. Carta followed. Stripe helped.", story_bank=BANK)
        self.assertEqual(row(report, "Acme Corp")["kind"], "never-name")
        self.assertEqual(row(report, "Carta")["status"], claims.REVIEW)
        self.assertNotIn("Stripe", [r["text"] for r in report["claims"]])
        self.assertEqual(report["verdict"], "blocked")
        self.assertEqual(report["off_limits"], ["the Series B terms"])

    def test_names_match_whole_words_in_any_case(self):
        self.assertEqual(len(claims.name_hits("acme corp was first", claims.restricted_names(BANK))), 1)
        self.assertEqual(claims.name_hits("Globexia is unrelated", claims.restricted_names(BANK)), [])

    def test_the_blank_template_restricts_nothing(self):
        template = (ROOT / "references" / "story-bank.md").read_text(encoding="utf-8")
        got = claims.restricted_names(template)
        self.assertEqual((got["never"], got["ask"], got["off_limits"]), ([], [], []),
                         "the unfilled Story Bank template must not produce names or subjects")

    def test_the_template_still_has_the_sections_the_parser_reads(self):
        template = (ROOT / "references" / "story-bank.md").read_text(encoding="utf-8")
        for needle in ("Names you can use", "Never name:", "Ask first:", "Off limits"):
            self.assertIn(needle, template, f"story-bank.md lost '{needle}', which lib/claims.py parses")


class Rendering(unittest.TestCase):
    def test_blocking_rows_come_first_and_the_verdict_leads(self):
        report = claims.check("We saved $14,200. Teams ship 3x faster.", [("notes", NOTES)])
        text = claims.render(report)
        self.assertTrue(text.startswith("Claim check: **blocked**"))
        body = [line for line in text.splitlines() if line.startswith("| 1 ") or line.startswith("| 2 ")]
        self.assertIn("unbacked", body[0])
        self.assertIn("backed", body[1])

    def test_an_empty_draft_renders(self):
        self.assertIn("no figures", claims.render(claims.check("Nothing to see.")))

    def test_table_cells_cannot_be_broken_by_the_draft(self):
        text = claims.render(claims.check("We grew 47% | DROP | fast."))
        row_line = next(line for line in text.splitlines() if line.startswith("| 1 "))
        self.assertEqual(row_line.count("|"), 7)


class CommandLine(unittest.TestCase):
    SCRIPT = str(ROOT / "scripts" / "claims.py")

    def run_cli(self, draft, *args):
        with tempfile.TemporaryDirectory() as tmp:
            notes = pathlib.Path(tmp) / "notes.md"
            notes.write_text(NOTES, encoding="utf-8")
            cmd = [sys.executable, self.SCRIPT, "--draft", "-", "--no-memory", *args]
            cmd = [a.replace("NOTES", str(notes)) for a in cmd]
            return subprocess.run(cmd, input=draft, capture_output=True, encoding="utf-8", cwd=tmp)

    def test_exit_status_is_the_verdict(self):
        self.assertEqual(self.run_cli("We saved $14,200.", "--source", "notes=NOTES").returncode, 0)
        blocked = self.run_cli("We saved $99,000.", "--source", "notes=NOTES")
        self.assertEqual(blocked.returncode, 1)
        self.assertIn("blocked", blocked.stdout)

    def test_a_missing_source_file_is_a_usage_error_not_a_pass(self):
        self.assertNotIn(self.run_cli("We saved $1,000.", "--source", "nope.md").returncode, (0, 1))


class DocumentsAgreeWithTheCode(unittest.TestCase):
    def test_every_kind_the_skill_tabulates_exists(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        table = text.split("## What blocks and what only needs reading", 1)[1].split("\n## ", 1)[0]
        named = set()
        for line in table.splitlines()[4:]:
            if line.startswith("|"):
                first = re.sub(r"\(.*?\)", "", line.split("|")[1])
                named |= {w.strip() for w in first.split(",") if w.strip()}
        known = set(claims.BLOCKING_KINDS) | set(claims.REVIEW_KINDS) | {"rounded", "structure", "ask-first name"}
        self.assertEqual(named - known, set(), "the skill names claim kinds the code does not produce")
        for kind in claims.BLOCKING_KINDS:
            self.assertIn(kind, table, f"the skill's table does not say that '{kind}' blocks")

    def test_the_worked_example_in_the_reference_is_what_the_code_returns(self):
        draft = ("We cut deploy time from 22 minutes to 9 in Q2 2025.\n\n"
                 "That saved $14,200 on the March invoice. Studies show teams like ours ship\n"
                 "3x faster once the pipeline is under ten minutes.")
        notes = "Deploy went from 22 min to 9 min, Q2 2025. March invoice: $14,200 saved."
        reference = (SKILL / "references" / "claim-ledger.md").read_text(encoding="utf-8")
        self.assertIn("We cut deploy time from 22 minutes to 9 in Q2 2025.", reference)
        self.assertIn(notes, reference)
        report = claims.check(draft, [("notes", notes)])
        got = {r["text"]: (r["kind"], r["status"]) for r in report["claims"]}
        self.assertEqual(got, {"3x": ("multiple", "unbacked"), "Studies show": ("authority", "review"),
                               "22": ("count", "backed"), "2025": ("year", "backed"),
                               "$14,200": ("money", "backed")})
        example = reference.split("## Worked example", 1)[1].split("\n## ", 1)[0]
        for text, (kind, status) in got.items():
            self.assertRegex(example, rf"\|\s*{re.escape(text)}\s*\|\s*{kind}\s*\|\s*{status}\s*\|")

    def test_the_statuses_in_the_reference_are_the_codes(self):
        reference = (SKILL / "references" / "claim-ledger.md").read_text(encoding="utf-8")
        for status in (claims.BACKED, claims.ROUNDED, claims.UNBACKED, claims.SELF, claims.REVIEW):
            self.assertIn(f"| `{status}` |", reference)


if __name__ == "__main__":
    unittest.main()
