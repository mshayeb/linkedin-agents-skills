"""Lints for the two formats the planner assigns and nothing else builds:
carousels (document posts and image grids) and polls.

A lint here only reports what has a right answer. `error` means LinkedIn will
refuse the post or the script cannot be built as written: a poll option past
30 characters, a document with no title, slides numbered 1, 2, 4. `warning`
means the draft left this bundle's defaults, which come from
`references/algorithm-heuristics.md` (6-9 slides, under 12 words a slide) and
can be changed per call. Whether a slide is any good is not something a
function can know, so nothing here pretends to.

Standard library only and deterministic. `scripts/format_lint.py` is the CLI;
`skills/linkedin-carousel-builder` and `skills/linkedin-poll-builder` own the
script formats parsed below, and `tests/test_formats.py` holds both to them.
"""
from __future__ import annotations

import re
from typing import Optional

from . import voice_stats

# LinkedIn's own limits. The post, image and document numbers are the ones
# Publora reports (tests/fixtures/publora_platform_limits.json); the poll
# numbers are the composer's.
POST_MAX_CHARS = 3000
GRID_MIN_IMAGES, GRID_MAX_IMAGES = 2, 10
DOCUMENT_MAX_PAGES = 300
POLL_QUESTION_MAX_CHARS = 140
POLL_OPTION_MAX_CHARS = 30
POLL_MIN_OPTIONS, POLL_MAX_OPTIONS = 2, 4
POLL_DURATIONS = ("1 day", "3 days", "1 week", "2 weeks")

# This bundle's defaults (references/algorithm-heuristics.md), not platform rules.
SLIDES_LOW, SLIDES_HIGH = 6, 9
SLIDE_WORDS = 12
COVER_WORDS = 12

_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_FIELD = re.compile(r"^(?P<key>[A-Za-z][A-Za-z ]{0,20}):\s?(?P<value>.*)$")
_SLIDE = re.compile(r"^##\s+Slide\s+(?P<n>\d+)\s*(?:[·:|-]\s*(?P<role>[A-Za-z-]+))?\s*$", re.I)
_SECTION = re.compile(r"^##\s+(?P<name>.+?)\s*$")
_OPTION = re.compile(r"^\s*(?:[-*•]|\d[.)])\s+(?P<text>.*)$")
_DURATION_ALIASES = {
    "1 day": "1 day", "1d": "1 day", "one day": "1 day", "24h": "1 day", "24 hours": "1 day",
    "3 days": "3 days", "3d": "3 days", "three days": "3 days",
    "1 week": "1 week", "1w": "1 week", "one week": "1 week", "7 days": "1 week", "7d": "1 week",
    "2 weeks": "2 weeks", "2w": "2 weeks", "two weeks": "2 weeks", "14 days": "2 weeks", "14d": "2 weeks",
}
_LEADING = re.compile(
    r"\b(?:don'?t you (?:think|agree)|wouldn'?t you (?:say|agree)|isn'?t it (?:true|obvious)|"
    r"surely|obviously|we all know|agree that|, right\?)", re.I)


def chars(text: str) -> int:
    """Length the way LinkedIn counts it: UTF-16 code units, so most emoji
    cost two. Counting code points would pass a draft the composer cuts."""
    return len(text.encode("utf-16-le")) // 2


def _issue(code: str, message: str, where: str = "") -> dict:
    return {"code": code, "message": message, "where": where}


def _fields(lines: list[str], known: tuple[str, ...]) -> dict:
    """`Key: value` blocks. A value runs on until the next known key."""
    out: dict[str, str] = {}
    current: Optional[str] = None
    for line in lines:
        m = _FIELD.match(line)
        key = m.group("key").strip().lower() if m else None
        if key in known:
            current = key
            out[current] = m.group("value").strip()
        elif current is not None and line.strip():
            out[current] = (out[current] + "\n" + line.strip()).strip()
    return out


def _split_sections(text: str) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """Lines before the first `## ` heading, then (heading line, body lines)."""
    head: list[str] = []
    sections: list[tuple[str, list[str]]] = []
    for line in text.splitlines():
        if _SECTION.match(line):
            sections.append((line, []))
        elif sections:
            sections[-1][1].append(line)
        else:
            head.append(line)
    return head, sections


# -------------------------------------------------------------- carousel ---
def parse_carousel(text: str) -> dict:
    """The slide script `linkedin-carousel-builder` writes.

        Title: <the document title LinkedIn asks for>
        Format: document | grid

        ## Slide 1 · cover
        Headline: ...
        Body: ...
        Visual: ...
        Alt: ...

        ## Caption
        <the post text above the slides>
    """
    head, sections = _split_sections(text)
    meta = _fields(head, ("title", "format"))
    slides, caption = [], None
    for heading, body in sections:
        m = _SLIDE.match(heading)
        if m:
            fields = _fields(body, ("headline", "body", "visual", "alt"))
            slides.append({
                "n": int(m.group("n")), "role": (m.group("role") or "").lower(),
                "headline": fields.get("headline", ""), "body": fields.get("body", ""),
                "visual": fields.get("visual", ""), "alt": fields.get("alt", ""),
            })
        elif _SECTION.match(heading).group("name").strip().lower() == "caption":
            caption = "\n".join(body).strip()
    fmt = (meta.get("format") or "document").strip().lower()
    return {"title": meta.get("title", "").strip(),
            "format": "grid" if fmt.startswith("grid") else "document",
            "slides": slides, "caption": caption}


def lint_carousel(text: str, slide_words: int = SLIDE_WORDS, slides_low: int = SLIDES_LOW,
                  slides_high: int = SLIDES_HIGH) -> dict:
    deck = parse_carousel(text)
    slides, errors, warnings = deck["slides"], [], []
    grid = deck["format"] == "grid"

    if len(slides) < 2:
        errors.append(_issue("no-slides", f"{len(slides)} slide(s) found; a carousel needs at least 2 "
                                          "`## Slide N` sections"))
    numbers = [s["n"] for s in slides]
    if numbers != list(range(1, len(slides) + 1)):
        errors.append(_issue("numbering", f"slides are numbered {numbers}; expected 1 to {len(slides)} in order"))
    if grid and len(slides) > GRID_MAX_IMAGES:
        errors.append(_issue("too-many-images", f"{len(slides)} images; a LinkedIn image grid holds "
                                                f"{GRID_MIN_IMAGES}-{GRID_MAX_IMAGES}. Use Format: document"))
    if not grid and len(slides) > DOCUMENT_MAX_PAGES:
        errors.append(_issue("too-many-pages", f"{len(slides)} pages; LinkedIn documents stop at {DOCUMENT_MAX_PAGES}"))
    if not grid and not deck["title"]:
        errors.append(_issue("title-missing", "a document post needs a title; add a `Title:` line at the top"))
    if deck["caption"] is None or not deck["caption"].strip():
        errors.append(_issue("caption-missing", "no `## Caption` section: the post text above the slides"))
    elif chars(deck["caption"]) > POST_MAX_CHARS:
        errors.append(_issue("caption-too-long", f"caption is {chars(deck['caption'])} characters; "
                                                 f"LinkedIn stops at {POST_MAX_CHARS}"))

    counts, seen = [], {}
    for slide in slides:
        where = f"slide {slide['n']}"
        if not slide["headline"]:
            errors.append(_issue("no-headline", "no `Headline:` line", where))
        words = len(voice_stats.words(slide["headline"])) + len(voice_stats.words(slide["body"]))
        counts.append(words)
        if words > slide_words:
            warnings.append(_issue("slide-dense", f"{words} words on the slide; the budget is {slide_words}", where))
        if _URL.search(slide["headline"] + " " + slide["body"]):
            warnings.append(_issue("link-on-slide", "a link on a slide cannot be clicked in the document viewer; "
                                                    "put it in the first comment", where))
        if grid and not slide["alt"]:
            warnings.append(_issue("alt-missing", "no `Alt:` text; each grid image takes alt text for screen readers", where))
        key = re.sub(r"\W+", " ", slide["headline"].lower()).strip()
        if key and key in seen:
            warnings.append(_issue("duplicate-headline", f"same headline as slide {seen[key]}", where))
        seen.setdefault(key, slide["n"])

    if slides:
        cover = slides[0]["headline"]
        if len(voice_stats.words(cover)) > COVER_WORDS:
            warnings.append(_issue("cover-long", f"cover headline runs {len(voice_stats.words(cover))} words; "
                                                 f"keep it to {COVER_WORDS} so it reads in the feed thumbnail", "slide 1"))
        if cover.rstrip().endswith("?"):
            warnings.append(_issue("cover-question", "the cover opens with a question; a statement or a number "
                                                     "opens stronger (hook rules in references/hook-formulas.md)", "slide 1"))
        last = slides[-1]
        if len(slides) >= 2 and last["role"] not in ("close", "cta") and "?" not in last["headline"] + last["body"]:
            warnings.append(_issue("no-close", "the last slide neither asks a question nor is marked `close`; "
                                               "end on the takeaway or one specific question", f"slide {last['n']}"))
    if len(slides) >= 2 and not slides_low <= len(slides) <= slides_high:
        warnings.append(_issue("slide-count", f"{len(slides)} slides; the benchmark range is {slides_low}-{slides_high}"))
    if deck["caption"] and _URL.search(deck["caption"]):
        warnings.append(_issue("link-in-caption", "a link in the caption cuts reach; move it to the first comment"))

    return {
        "kind": "carousel", "format": deck["format"], "ok": not errors,
        "errors": errors, "warnings": warnings,
        "stats": {"slides": len(slides), "words_per_slide": counts,
                  "caption_chars": chars(deck["caption"] or ""), "title": deck["title"]},
    }


# ------------------------------------------------------------------ poll ---
def parse_poll(text: str) -> dict:
    """The poll script `linkedin-poll-builder` writes.

        Question: <up to 140 characters>
        - <option, up to 30 characters>
        - <option>
        Duration: 1 week

        ## Post text
        <what you write above the poll>
    """
    head, sections = _split_sections(text)
    meta = _fields([l for l in head if not _OPTION.match(l)], ("question", "duration"))
    options = [m.group("text").strip() for m in (_OPTION.match(l) for l in head) if m]
    post_text = None
    for heading, body in sections:
        if _SECTION.match(heading).group("name").strip().lower() in ("post text", "post", "caption"):
            post_text = "\n".join(body).strip()
    return {"question": meta.get("question", "").strip(), "options": options,
            "duration": meta.get("duration", "").strip(), "post_text": post_text}


def normal_duration(value: str) -> Optional[str]:
    return _DURATION_ALIASES.get(re.sub(r"\s+", " ", value.strip().lower()))


def lint_poll(text: str) -> dict:
    poll = parse_poll(text)
    errors, warnings = [], []
    question, options = poll["question"], poll["options"]

    if not question:
        errors.append(_issue("question-missing", "no `Question:` line"))
    elif chars(question) > POLL_QUESTION_MAX_CHARS:
        errors.append(_issue("question-too-long", f"question is {chars(question)} characters; "
                                                  f"LinkedIn stops at {POLL_QUESTION_MAX_CHARS}"))
    if not POLL_MIN_OPTIONS <= len(options) <= POLL_MAX_OPTIONS:
        errors.append(_issue("option-count", f"{len(options)} option(s); a LinkedIn poll takes "
                                             f"{POLL_MIN_OPTIONS}-{POLL_MAX_OPTIONS}"))
    seen: dict[str, int] = {}
    for n, option in enumerate(options, 1):
        where = f"option {n}"
        if not option:
            errors.append(_issue("option-empty", "empty option", where))
            continue
        if chars(option) > POLL_OPTION_MAX_CHARS:
            errors.append(_issue("option-too-long", f"{chars(option)} characters; "
                                                    f"LinkedIn stops at {POLL_OPTION_MAX_CHARS}", where))
        key = re.sub(r"\W+", " ", option.lower()).strip()
        if key in seen:
            errors.append(_issue("option-duplicate", f"same as option {seen[key]}", where))
        seen.setdefault(key, n)
    duration = normal_duration(poll["duration"]) if poll["duration"] else None
    if not poll["duration"]:
        errors.append(_issue("duration-missing", f"no `Duration:` line; pick one of {', '.join(POLL_DURATIONS)}"))
    elif duration is None:
        errors.append(_issue("duration-invalid", f"'{poll['duration']}' is not a poll length; "
                                                 f"LinkedIn offers {', '.join(POLL_DURATIONS)}"))
    if poll["post_text"] and chars(poll["post_text"]) > POST_MAX_CHARS:
        errors.append(_issue("post-text-too-long", f"post text is {chars(poll['post_text'])} characters; "
                                                   f"LinkedIn stops at {POST_MAX_CHARS}"))

    if question and not question.rstrip().endswith("?"):
        warnings.append(_issue("question-not-a-question", "the question does not end with a question mark"))
    if question and _LEADING.search(question):
        warnings.append(_issue("leading-question", "the wording pushes one answer; ask it so either side would word it that way"))
    if {re.sub(r"\W+", "", o.lower()) for o in options} == {"yes", "no"}:
        warnings.append(_issue("yes-no", "a yes/no poll tells you a headcount, not a reason; "
                                         "offer the positions people actually hold"))
    if not (poll["post_text"] or "").strip():
        warnings.append(_issue("post-text-missing", "no `## Post text` section; a poll with no context reads as bait"))
    elif _URL.search(poll["post_text"]):
        warnings.append(_issue("link-in-post-text", "a link in the post text cuts reach; move it to the first comment"))

    return {
        "kind": "poll", "ok": not errors, "errors": errors, "warnings": warnings,
        "stats": {"question_chars": chars(question), "option_chars": [chars(o) for o in options],
                  "duration": duration, "post_text_chars": chars(poll["post_text"] or "")},
    }


# ---------------------------------------------------------------- render ---
def render(report: dict) -> str:
    stats = report["stats"]
    if report["kind"] == "carousel":
        head = (f"Carousel lint ({report['format']}): {stats['slides']} slides, "
                f"words per slide {stats['words_per_slide']}, caption {stats['caption_chars']} chars")
    else:
        head = (f"Poll lint: question {stats['question_chars']}/{POLL_QUESTION_MAX_CHARS} chars, "
                f"options {stats['option_chars']} (max {POLL_OPTION_MAX_CHARS}), "
                f"duration {stats['duration'] or 'not set'}")
    lines = [head, f"result: {'ok' if report['ok'] else 'fix the errors'} "
                   f"({len(report['errors'])} error(s), {len(report['warnings'])} warning(s))"]
    for label, issues in (("error", report["errors"]), ("warning", report["warnings"])):
        for issue in issues:
            where = f" [{issue['where']}]" if issue["where"] else ""
            lines.append(f"- {label} {issue['code']}{where}: {issue['message']}")
    return "\n".join(lines)
