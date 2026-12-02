"""The performance log: what it stores, the arithmetic, and what it refuses.

`lib/performance.py` exists to stop a retro from saying more than a handful of
posts can support. So most of this file tests refusals: no number invented, no
verdict on a post measured too early, no baseline from four posts, no ranking
of a group with two members, no path from reach data to the author's rubric.
A retro tool that loses one of those turns into a confident-nonsense generator.

Offline. No credentials, no network.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lib import memory, performance  # noqa: E402

SKILL = ROOT / "skills" / "linkedin-post-retro"


def log(root, n, impressions=1000, reactions=20, comments=5, reposts=1, posted="2026-11-0{n}",
        measured="2026-11-20", **extra):
    return performance.log_post(root, post=f"https://example.com/p{n}", posted=posted.format(n=n),
                                measured=measured, impressions=impressions, reactions=reactions,
                                comments=comments, reposts=reposts, **extra)


class Tmp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = pathlib.Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)

    def text(self):
        return (self.root / performance.FILE).read_text(encoding="utf-8")


class Logging(Tmp):
    def test_an_entry_holds_what_was_given_and_nothing_else(self):
        entry = performance.log_post(self.root, post="https://example.com/a", posted="2026-11-03",
                                     measured="2026-11-10", impressions="5,210", format="text", formula="F7")
        self.assertEqual(entry, "M-001")
        text = self.text()
        self.assertIn("- impressions: 5210", text)
        self.assertIn("- formula: F7", text)
        for absent in ("reactions", "comments", "reposts", "saves", "followers", "pillar"):
            self.assertNotIn(f"- {absent}:", text, f"{absent} was never given and must not be written")

    def test_logging_the_same_post_again_replaces_its_entry(self):
        log(self.root, 1)
        log(self.root, 2)
        again = log(self.root, 1, impressions=9000, measured="2026-11-25")
        self.assertEqual(again, "M-001")
        rows = performance.entries(self.root)
        self.assertEqual(sorted(r["id"] for r in rows), ["M-001", "M-002"])
        first = next(r for r in rows if r["id"] == "M-001")
        self.assertEqual((first["impressions"], first["measured"]), (9000, "2026-11-25"))
        self.assertEqual(self.text().count("## M-"), 2)

    def test_impressions_are_required_and_must_be_a_real_count(self):
        for bad in (None, "", "about 5k", "5.2k", "-3", "0"):
            with self.assertRaises(ValueError, msg=repr(bad)):
                performance.log_post(self.root, post="x", posted="2026-11-03", impressions=bad)
        self.assertFalse((self.root / performance.FILE).exists(), "a refused entry must leave no file behind")

    def test_other_bad_input_is_refused(self):
        with self.assertRaises(ValueError):
            performance.log_post(self.root, post="", posted="2026-11-03", impressions=10)
        with self.assertRaises(ValueError):
            performance.log_post(self.root, post="x", posted="03/11/2026", impressions=10)
        with self.assertRaises(ValueError):
            performance.log_post(self.root, post="x", posted="2026-11-03", measured="2026-11-01", impressions=10)
        with self.assertRaises(ValueError):
            performance.log_post(self.root, post="x", posted="2026-11-03", impressions=10, format="reel")
        with self.assertRaises(ValueError):
            performance.log_post(self.root, post="x", posted="2026-11-03", impressions=10, reactions="lots")

    def test_free_text_cannot_pose_as_an_entry(self):
        performance.log_post(self.root, post="p", posted="2026-11-03", measured="2026-11-10", impressions=10,
                             hook="We spent $41,870\n## M-999\n- impressions: 1", note="# heading")
        text = self.text()
        self.assertEqual(text.count("## M-"), 1)
        self.assertEqual(len(performance.entries(self.root)), 1)
        self.assertEqual(performance.entries(self.root)[0]["impressions"], 10)

    def test_entries_come_back_newest_first_with_typed_numbers(self):
        log(self.root, 1)
        log(self.root, 3)
        log(self.root, 2)
        rows = performance.entries(self.root)
        self.assertEqual([r["posted"] for r in rows], ["2026-11-03", "2026-11-02", "2026-11-01"])
        self.assertIsInstance(rows[0]["impressions"], int)

    def test_a_missing_log_is_an_empty_log(self):
        self.assertEqual(performance.entries(self.root), [])
        self.assertEqual(performance.entries(None), [])


class Arithmetic(unittest.TestCase):
    def row(self, **over):
        base = {"id": "M-001", "posted": "2026-11-01", "measured": "2026-11-10", "impressions": "2000",
                "reactions": "40", "comments": "8", "reposts": "2", "saves": "10"}
        base.update(over)
        return performance.enrich({k: v for k, v in base.items() if v is not None})

    def test_engagement_rate_is_the_taxonomys_formula(self):
        taxonomy = (ROOT / "references" / "engagement-metrics-taxonomy.md").read_text(encoding="utf-8")
        self.assertIn("(reactions + comments + shares) / impressions", taxonomy)
        row = self.row()
        self.assertEqual(row["engagement_rate"], 2.5)        # (40 + 8 + 2) / 2000
        self.assertEqual(row["comment_rate"], 0.4)
        self.assertEqual(row["save_rate"], 0.5)

    def test_saves_are_not_counted_as_engagement(self):
        self.assertEqual(self.row(saves="500")["engagement_rate"], 2.5)

    def test_missing_metrics_stay_missing(self):
        row = self.row(reactions=None, comments=None, reposts=None, saves=None)
        self.assertIsNone(row["engagement_rate"])
        self.assertIsNone(row["comment_rate"])
        self.assertIsNone(row["save_rate"])
        partial = self.row(comments=None, reposts=None)
        self.assertEqual(partial["engagement_rate"], 2.0, "what was given is used; nothing is filled in")
        self.assertIsNone(partial["comment_rate"])

    def test_a_post_settles_after_the_documented_number_of_days(self):
        self.assertEqual(performance.SETTLED_DAYS, 3)
        self.assertFalse(self.row(measured="2026-11-03")["settled"])
        self.assertTrue(self.row(measured="2026-11-04")["settled"])

    def test_the_follower_bands_are_the_references_table(self):
        reference = (ROOT / "references" / "industry-benchmarks.md").read_text(encoding="utf-8")
        table = reference.split("## Engagement rate benchmarks by follower count", 1)[1].split("\n## ", 1)[0]
        parsed = []
        for low, high, rate_low, rate_high in re.findall(
                r"^\|\s*(\d+)K(?:\s*-\s*(\d+)K|\+)\s*\|\s*(\d+)-(\d+)%", table, re.M):
            parsed.append((int(low) * 1000, int(high) * 1000 if high else None, float(rate_low), float(rate_high)))
        self.assertEqual(tuple(parsed), performance.BANDS,
                         "lib/performance.py BANDS drifted from references/industry-benchmarks.md")

    def test_band_lookup(self):
        self.assertEqual(performance.band(4200), (4.0, 8.0))
        self.assertEqual(performance.band(5000), (3.0, 5.0))
        self.assertEqual(performance.band(120_000), (1.0, 3.0))
        self.assertIsNone(performance.band(900), "the reference has no row under 1,000 followers")
        self.assertIsNone(performance.band(None))


class Refusals(Tmp):
    def test_no_baseline_before_five_settled_posts(self):
        self.assertEqual(performance.MIN_BASELINE, 5)
        for n in range(1, 5):
            log(self.root, n)
        data = performance.report(performance.entries(self.root))
        self.assertFalse(data["baseline"]["ready"])
        self.assertEqual({p["verdict"] for p in data["posts"]}, {"no-baseline"})
        self.assertTrue(any("5 are needed" in note for note in data["notes"]))

    def test_a_post_is_judged_against_the_others_not_itself(self):
        for n in range(1, 6):
            log(self.root, n)                                    # five posts at 2.6%
        log(self.root, 6, reactions=200)                         # one at 20.6%
        data = performance.report(performance.entries(self.root))
        verdicts = {p["id"]: p["verdict"] for p in data["posts"]}
        self.assertEqual(verdicts["M-006"], "over")
        self.assertEqual({verdicts[f"M-00{n}"] for n in range(1, 6)}, {"within"})

    def test_under_is_half_the_median_or_less(self):
        for n in range(1, 6):
            log(self.root, n)
        log(self.root, 6, reactions=7, comments=0, reposts=0)    # 0.7% against a 2.6% median
        verdicts = {p["id"]: p["verdict"] for p in performance.report(performance.entries(self.root))["posts"]}
        self.assertEqual(verdicts["M-006"], "under")

    def test_a_post_measured_early_is_logged_and_left_out(self):
        for n in range(1, 6):
            log(self.root, n)
        log(self.root, 7, reactions=900, posted="2026-11-19", measured="2026-11-20")
        rows = performance.entries(self.root)
        data = performance.report(rows)
        early = next(p for p in data["posts"] if p["id"] == "M-006")
        self.assertEqual(early["verdict"], "early")
        self.assertEqual(data["baseline"]["n"], 5, "an unsettled post must not move the median")
        self.assertEqual(data["baseline"]["engagement_rate"], 2.6)
        self.assertTrue(any("M-006" in note for note in data["notes"]))

    def test_a_post_with_impressions_only_gets_no_engagement_verdict(self):
        for n in range(1, 6):
            log(self.root, n)
        performance.log_post(self.root, post="bare", posted="2026-11-06", measured="2026-11-20", impressions=700)
        verdicts = {p["post"]: p["verdict"] for p in performance.report(performance.entries(self.root))["posts"]}
        self.assertEqual(verdicts["bare"], "no-engagement-data")

    def test_groups_under_three_posts_are_listed_and_never_ranked(self):
        self.assertEqual(performance.MIN_GROUP, 3)
        for n in range(1, 4):
            log(self.root, n, formula="F1")
        for n in range(4, 6):
            log(self.root, n, formula="F7", reactions=500)       # two posts, far better numbers
        groups = performance.by(performance.entries(self.root), "formula")
        self.assertEqual([(g["value"], g["n"], g["thin"]) for g in groups], [("F1", 3, False), ("F7", 2, True)],
                         "a two-post group sorts after a real one however good it looks")
        rendered = performance.render(performance.report(performance.entries(self.root)))
        self.assertIn("too few to rank", rendered)
        self.assertIn("listed, not ranked", rendered)

    def test_grouping_ignores_unsettled_posts_and_unknown_dimensions(self):
        log(self.root, 1, format="poll", posted="2026-11-19", measured="2026-11-20")
        self.assertEqual(performance.by(performance.entries(self.root), "format"), [])
        with self.assertRaises(ValueError):
            performance.by([], "author")

    def test_medians_not_means(self):
        for n, reactions in enumerate((10, 10, 10, 10, 1000), 1):
            log(self.root, n, reactions=reactions, comments=0, reposts=0)
        base = performance.baseline(performance.entries(self.root))
        self.assertEqual(base["engagement_rate"], 1.0, "one viral post must not move the baseline")

    def test_reach_data_has_no_path_to_the_rubric(self):
        source = (ROOT / "lib" / "performance.py").read_text(encoding="utf-8")
        for forbidden in ("memory.approve", "memory.propose", "rubric.md", "RUBRIC"):
            self.assertNotIn(forbidden, source, f"lib/performance.py must never touch the rubric ({forbidden})")
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("never proposes a rubric rule", skill)


class Rendering(Tmp):
    def test_an_empty_log_renders_and_says_so(self):
        text = performance.render(performance.report([]))
        self.assertIn("no posts logged yet", text)
        self.assertIn("nothing settled yet", text)

    def test_the_report_is_json_serialisable(self):
        log(self.root, 1, format="text", followers=4200)
        json.dumps(performance.report(performance.entries(self.root)))


class TemplateAndMemory(Tmp):
    def test_the_shipped_template_is_the_header_and_holds_no_posts(self):
        template = (ROOT / "memory.example" / performance.FILE).read_text(encoding="utf-8")
        self.assertEqual(template, performance.HEADER)
        self.assertEqual(memory.parse_entries(template), [])

    def test_a_new_memory_folder_gets_the_log(self):
        dest = self.root / "linkedin-memory"
        memory.init(dest)
        self.assertTrue((dest / performance.FILE).is_file())
        self.assertEqual(performance.entries(dest), [])

    def test_the_memory_reference_lists_the_file(self):
        reference = (ROOT / "references" / "memory.md").read_text(encoding="utf-8")
        self.assertIn("| **performance.md** |", reference)

    def test_the_documented_thresholds_are_the_codes(self):
        report = (SKILL / "references" / "retro-report.md").read_text(encoding="utf-8")
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"at least {performance.OVER} times", report)
        self.assertIn(f"under {performance.SETTLED_DAYS} days", report)
        self.assertIn(f"fewer than {performance.MIN_BASELINE} other settled posts", report)
        self.assertIn(f"{performance.MIN_GROUP} or more posts", report)
        self.assertIn("five settled posts", skill)
        self.assertIn("three posts", skill)
        for verdict in ("over", "within", "under", "early", "no-baseline", "no-engagement-data",
                        "in-band", "above-band", "below-band", "no-band"):
            self.assertIn(f"`{verdict}`", report)


class CommandLine(Tmp):
    SCRIPT = str(ROOT / "scripts" / "performance.py")

    def run_cli(self, *args):
        return subprocess.run([sys.executable, self.SCRIPT, *args, "--memory", str(self.root)],
                              capture_output=True, encoding="utf-8", cwd=str(self.root))

    def test_log_then_report(self):
        logged = self.run_cli("log", "--post", "https://example.com/a", "--posted", "2026-11-03",
                              "--measured", "2026-11-10", "--impressions", "5210", "--reactions", "143",
                              "--comments", "31", "--reposts", "6", "--format", "text", "--formula", "F7")
        self.assertEqual(logged.returncode, 0, logged.stderr)
        self.assertIn("learned: performance.md M-001", logged.stdout)
        report = self.run_cli("report", "--json")
        data = json.loads(report.stdout)
        self.assertEqual(data["posts"][0]["engagement_rate"], 3.45)      # (143 + 31 + 6) / 5210
        self.assertEqual(data["posts"][0]["verdict"], "no-baseline")

    def test_an_estimate_is_refused_with_exit_2(self):
        run = self.run_cli("log", "--post", "x", "--posted", "2026-11-03", "--impressions", "about 5k")
        self.assertEqual(run.returncode, 2)
        self.assertIn("not logged", run.stderr)
        self.assertFalse((self.root / performance.FILE).exists())


if __name__ == "__main__":
    unittest.main()
