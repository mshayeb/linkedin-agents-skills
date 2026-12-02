"""Carousel and poll lints: LinkedIn's limits, this bundle's defaults, and the
examples the skills print.

Two kinds of drift are caught here. The limits in `lib/formats.py` against what
the platform reports (the Publora limits fixture) and what the bundle's own
research says (`references/algorithm-heuristics.md`). And the worked examples
in the two skills against the lint itself: an example that fails its own lint
teaches the agent a format the next step rejects.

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

from lib import formats  # noqa: E402

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"
CAROUSEL = ROOT / "skills" / "linkedin-carousel-builder"
POLL = ROOT / "skills" / "linkedin-poll-builder"


def deck(slides=7, fmt="document", title="Where the budget went", caption="Seven slides on one invoice.",
         body="Short body here.", last_role="close", alt=False):
    lines = []
    if title:
        lines.append(f"Title: {title}")
    lines += [f"Format: {fmt}", ""]
    for n in range(1, slides + 1):
        role = " · cover" if n == 1 else f" · {last_role}" if n == slides and last_role else ""
        lines += [f"## Slide {n}{role}", f"Headline: Point number {n} stated plainly", f"Body: {body}"]
        if alt:
            lines.append(f"Alt: Slide {n} shows point {n}.")
        lines.append("")
    if caption is not None:
        lines += ["## Caption", caption]
    return "\n".join(lines)


def poll(question="How does your team review AI-written code?",
         options=("Same as human code", "Extra review step", "Tests only"),
         duration="1 week", post_text="We changed this twice. Curious where others landed."):
    lines = [f"Question: {question}"] + [f"- {o}" for o in options]
    if duration is not None:
        lines.append(f"Duration: {duration}")
    if post_text is not None:
        lines += ["", "## Post text", post_text]
    return "\n".join(lines)


def codes(report, level):
    return [issue["code"] for issue in report[level]]


class Counting(unittest.TestCase):
    def test_characters_are_counted_the_way_linkedin_counts_them(self):
        self.assertEqual(formats.chars("abc"), 3)
        self.assertEqual(formats.chars("a\U0001F680"), 3, "an emoji outside the BMP costs two")
        self.assertEqual(formats.chars("é"), 1)


class Carousel(unittest.TestCase):
    def test_a_well_formed_deck_passes_clean(self):
        report = formats.lint_carousel(deck())
        self.assertTrue(report["ok"])
        self.assertEqual((report["errors"], report["warnings"]), ([], []))
        self.assertEqual(report["stats"]["slides"], 7)

    def test_fields_are_parsed(self):
        parsed = formats.parse_carousel(deck(slides=2, fmt="grid", alt=True))
        self.assertEqual(parsed["format"], "grid")
        self.assertEqual(parsed["slides"][0]["role"], "cover")
        self.assertEqual(parsed["slides"][1]["alt"], "Slide 2 shows point 2.")
        self.assertEqual(parsed["caption"], "Seven slides on one invoice.")

    def test_numbering_gaps_are_an_error(self):
        text = deck().replace("## Slide 4", "## Slide 5", 1)
        self.assertIn("numbering", codes(formats.lint_carousel(text), "errors"))

    def test_a_document_needs_a_title_and_a_grid_does_not(self):
        self.assertIn("title-missing", codes(formats.lint_carousel(deck(title="")), "errors"))
        self.assertNotIn("title-missing", codes(formats.lint_carousel(deck(title="", fmt="grid", slides=4, alt=True)),
                                                "errors"))

    def test_a_grid_holds_ten_images_at_most(self):
        self.assertIn("too-many-images", codes(formats.lint_carousel(deck(slides=11, fmt="grid", alt=True)), "errors"))
        self.assertNotIn("too-many-images", codes(formats.lint_carousel(deck(slides=10, fmt="grid", alt=True)),
                                                  "errors"))

    def test_the_caption_is_required_and_capped(self):
        self.assertIn("caption-missing", codes(formats.lint_carousel(deck(caption=None)), "errors"))
        self.assertIn("caption-too-long", codes(formats.lint_carousel(deck(caption="x" * 3001)), "errors"))
        self.assertNotIn("caption-too-long", codes(formats.lint_carousel(deck(caption="x" * 3000)), "errors"))

    def test_fewer_than_two_slides_is_not_a_carousel(self):
        self.assertIn("no-slides", codes(formats.lint_carousel(deck(slides=1)), "errors"))
        self.assertIn("no-slides", codes(formats.lint_carousel("just some text"), "errors"))

    def test_a_slide_with_no_headline_is_an_error(self):
        text = deck().replace("Headline: Point number 3 stated plainly\n", "", 1)
        report = formats.lint_carousel(text)
        self.assertIn("no-headline", codes(report, "errors"))
        self.assertEqual(report["errors"][0]["where"], "slide 3")

    def test_density_is_a_warning_and_the_budget_is_adjustable(self):
        dense = deck(body="This body runs well past the default word budget for one slide.")
        self.assertIn("slide-dense", codes(formats.lint_carousel(dense), "warnings"))
        self.assertTrue(formats.lint_carousel(dense)["ok"], "density never blocks a deck")
        self.assertNotIn("slide-dense", codes(formats.lint_carousel(dense, slide_words=30), "warnings"))

    def test_slide_count_outside_the_benchmark_range_warns(self):
        self.assertIn("slide-count", codes(formats.lint_carousel(deck(slides=4)), "warnings"))
        self.assertNotIn("slide-count", codes(formats.lint_carousel(deck(slides=4), slides_low=3), "warnings"))

    def test_links_are_flagged_where_they_cannot_work(self):
        on_slide = deck(body="See https://example.com now.")
        self.assertIn("link-on-slide", codes(formats.lint_carousel(on_slide), "warnings"))
        in_caption = deck(caption="Full write-up: https://example.com/post")
        self.assertIn("link-in-caption", codes(formats.lint_carousel(in_caption), "warnings"))

    def test_grid_images_want_alt_text(self):
        self.assertIn("alt-missing", codes(formats.lint_carousel(deck(slides=3, fmt="grid")), "warnings"))
        self.assertNotIn("alt-missing", codes(formats.lint_carousel(deck(slides=3, fmt="grid", alt=True)), "warnings"))

    def test_cover_and_close_checks(self):
        question = deck().replace("Headline: Point number 1 stated plainly", "Headline: Is your budget leaking?", 1)
        self.assertIn("cover-question", codes(formats.lint_carousel(question), "warnings"))
        self.assertIn("no-close", codes(formats.lint_carousel(deck(last_role="")), "warnings"))
        asks = deck(last_role="").replace("Body: Short body here.\n\n## Caption", "Body: What did yours cost?\n\n## Caption")
        self.assertNotIn("no-close", codes(formats.lint_carousel(asks), "warnings"))

    def test_duplicate_headlines_are_flagged(self):
        text = deck().replace("Point number 5 stated plainly", "Point number 4 stated plainly", 1)
        self.assertIn("duplicate-headline", codes(formats.lint_carousel(text), "warnings"))


class Poll(unittest.TestCase):
    def test_a_well_formed_poll_passes_clean(self):
        report = formats.lint_poll(poll())
        self.assertTrue(report["ok"])
        self.assertEqual((report["errors"], report["warnings"]), ([], []))
        self.assertEqual(report["stats"]["duration"], "1 week")

    def test_the_question_limit(self):
        at = "Q" * 139 + "?"
        self.assertNotIn("question-too-long", codes(formats.lint_poll(poll(question=at)), "errors"))
        self.assertIn("question-too-long", codes(formats.lint_poll(poll(question="Q" + at)), "errors"))
        self.assertIn("question-missing", codes(formats.lint_poll(poll(question="")), "errors"))

    def test_the_option_limits(self):
        self.assertNotIn("option-too-long", codes(formats.lint_poll(poll(options=("a" * 30, "b"))), "errors"))
        report = formats.lint_poll(poll(options=("a" * 31, "b")))
        self.assertIn("option-too-long", codes(report, "errors"))
        self.assertEqual(report["errors"][0]["where"], "option 1")
        for bad in (("only one",), ("a", "b", "c", "d", "e")):
            self.assertIn("option-count", codes(formats.lint_poll(poll(options=bad)), "errors"))
        self.assertIn("option-duplicate", codes(formats.lint_poll(poll(options=("Weekly", "weekly!", "Never"))), "errors"))

    def test_only_linkedins_four_durations_pass(self):
        for good in formats.POLL_DURATIONS:
            self.assertTrue(formats.lint_poll(poll(duration=good))["ok"], good)
        self.assertEqual(formats.normal_duration("7 Days"), "1 week")
        self.assertEqual(formats.normal_duration("two weeks"), "2 weeks")
        self.assertIn("duration-invalid", codes(formats.lint_poll(poll(duration="10 days")), "errors"))
        self.assertIn("duration-missing", codes(formats.lint_poll(poll(duration=None)), "errors"))

    def test_warnings_do_not_block(self):
        leading = formats.lint_poll(poll(question="Don't you think most teams skip review?"))
        self.assertIn("leading-question", codes(leading, "warnings"))
        self.assertTrue(leading["ok"])
        self.assertIn("yes-no", codes(formats.lint_poll(poll(options=("Yes", "No"))), "warnings"))
        self.assertIn("post-text-missing", codes(formats.lint_poll(poll(post_text=None)), "warnings"))
        self.assertIn("question-not-a-question", codes(formats.lint_poll(poll(question="Pick one")), "warnings"))
        self.assertIn("link-in-post-text", codes(formats.lint_poll(poll(post_text="More: https://example.com")),
                                                 "warnings"))

    def test_lines_under_other_headings_are_not_options(self):
        text = poll() + "\n\n## Results plan\n- Most say same: write about why\n- Split: that is the post\n"
        self.assertEqual(len(formats.parse_poll(text)["options"]), 3)


class LimitsAgainstTheirSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.limits = json.loads((FIXTURES / "publora_platform_limits.json").read_text(encoding="utf-8"))["linkedin"]
        cls.heuristics = (ROOT / "references" / "algorithm-heuristics.md").read_text(encoding="utf-8")

    def test_platform_limits_match_what_publora_reports(self):
        self.assertEqual(formats.POST_MAX_CHARS, self.limits["characters"]["standard"])
        self.assertEqual(formats.GRID_MAX_IMAGES, self.limits["images"]["maxCount"])
        self.assertEqual(formats.DOCUMENT_MAX_PAGES, self.limits["documents"]["maxPageCount"])
        self.assertTrue(self.limits["documents"]["titleRequired"],
                        "the lint requires a document title because the platform does")

    def test_house_defaults_are_the_bundles_own_benchmark(self):
        m = re.search(r"Carousel \(doc post, (\d+)-(\d+) slides, <(\d+) words/slide\)", self.heuristics)
        self.assertIsNotNone(m, "algorithm-heuristics.md no longer states the carousel benchmark")
        self.assertEqual((formats.SLIDES_LOW, formats.SLIDES_HIGH, formats.SLIDE_WORDS),
                         tuple(int(g) for g in m.groups()))

    def test_the_skills_quote_the_limits_the_code_enforces(self):
        poll_skill = (POLL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"{formats.POLL_QUESTION_MAX_CHARS} characters", poll_skill)
        self.assertIn(f"{formats.POLL_OPTION_MAX_CHARS} characters", poll_skill)
        for duration in formats.POLL_DURATIONS:
            self.assertIn(duration, poll_skill)
        carousel_skill = (CAROUSEL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn(f"{formats.GRID_MIN_IMAGES}-{formats.GRID_MAX_IMAGES} image", carousel_skill)
        self.assertIn(f"{formats.SLIDE_WORDS} words a slide", carousel_skill)
        self.assertIn(f"{formats.POST_MAX_CHARS} characters", carousel_skill)


class ExamplesInTheSkillsLintClean(unittest.TestCase):
    """The examples are what the agent copies. They must pass the next step."""

    @staticmethod
    def block(path, heading):
        return path.read_text(encoding="utf-8").split(heading, 1)[1].split("```")[1]

    def test_the_carousel_example(self):
        report = formats.lint_carousel(self.block(CAROUSEL / "references" / "slide-structures.md",
                                                  "## A complete example"))
        self.assertEqual((report["errors"], report["warnings"]), ([], []), formats.render(report))

    def test_the_poll_example(self):
        reference = POLL / "references" / "poll-patterns.md"
        report = formats.lint_poll(self.block(reference, "## Complete example"))
        self.assertEqual((report["errors"], report["warnings"]), ([], []), formats.render(report))
        stats = report["stats"]
        stated = reference.read_text(encoding="utf-8").split("Lint result:", 1)[1]
        self.assertIn(f"Question {stats['question_chars']} characters", stated)
        for n in stats["option_chars"]:
            self.assertIn(str(n), stated)

    def test_the_format_templates_in_both_skills_parse(self):
        carousel = formats.parse_carousel(self.block(CAROUSEL / "SKILL.md", "## Output"))
        self.assertEqual(carousel["format"], "document")
        self.assertGreaterEqual(len(carousel["slides"]), 3)
        self.assertIsNotNone(carousel["caption"])
        template = formats.parse_poll(self.block(POLL / "SKILL.md", "## Output"))
        self.assertTrue(template["question"])
        self.assertEqual(len(template["options"]), 3)
        self.assertEqual(formats.normal_duration(template["duration"]), "1 week")
        self.assertIsNotNone(template["post_text"])

    def test_every_poll_pattern_question_fits(self):
        text = (POLL / "references" / "poll-patterns.md").read_text(encoding="utf-8")
        table = text.split("## The five patterns", 1)[1].split("\n## ", 1)[0]
        questions = re.findall(r'\| "([^"]+)" \|', table)
        self.assertEqual(len(questions), 5)
        for q in questions:
            self.assertLessEqual(formats.chars(q), formats.POLL_QUESTION_MAX_CHARS, q)


class CommandLine(unittest.TestCase):
    SCRIPT = str(ROOT / "scripts" / "format_lint.py")

    def run_cli(self, kind, text, *args):
        return subprocess.run([sys.executable, self.SCRIPT, kind, "-", *args], input=text,
                              capture_output=True, encoding="utf-8")

    def test_exit_status_follows_errors_not_warnings(self):
        self.assertEqual(self.run_cli("carousel", deck()).returncode, 0)
        self.assertEqual(self.run_cli("carousel", deck(slides=4)).returncode, 0, "a warning is not a failure")
        self.assertEqual(self.run_cli("carousel", deck(title="")).returncode, 1)
        self.assertEqual(self.run_cli("poll", poll(options=("a" * 31, "b"))).returncode, 1)

    def test_flags_reach_the_lint(self):
        out = self.run_cli("carousel", deck(slides=4), "--slides", "3-5").stdout
        self.assertNotIn("slide-count", out)

    def test_json_output_is_the_report(self):
        data = json.loads(self.run_cli("poll", poll(), "--json").stdout)
        self.assertEqual((data["kind"], data["ok"]), ("poll", True))

    def test_a_missing_file_is_a_usage_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = subprocess.run([sys.executable, self.SCRIPT, "poll", str(pathlib.Path(tmp) / "none.md")],
                                 capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 2)


if __name__ == "__main__":
    unittest.main()
