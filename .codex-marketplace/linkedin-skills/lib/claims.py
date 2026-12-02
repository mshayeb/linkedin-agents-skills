"""Checkable specifics in a draft, and whether the material behind it backs them.

`references/precedence.md` puts truth of the specifics second only to the
author's standing instructions: no invented figure, date, client or result on
any path. Outside quotes that was instruction-only. This module is the part a
machine can settle: pull every figure, date and quote out of a draft, and say
which of them appear in the sources the draft was built from.

It decides presence, never truth. A figure found in the author's notes is
backed; whether the notes are right is the author's business, and whether a
claim about the outside world is true is a question for a primary source.

Deterministic, standard library only. `linkedin-claim-checker` runs it through
`scripts/claims.py`, and `tests/test_claims.py` grades with the same functions,
so the check and its grader cannot disagree. Known limits, stated rather than
hidden: number words ("three", "half", "double") are not parsed, and people or
companies are only matched against the Story Bank's own name lists. Those rows
are added by hand; the skill says how.
"""
from __future__ import annotations

import math
import re
from typing import Iterable, Optional

from . import grounding

#: Kinds that hold a draft back when nothing backs them.
BLOCKING_KINDS = ("money", "percent", "multiple", "count", "year", "date", "quote", "never-name")
#: Kinds a person has to read: a machine cannot tell a fair "always" from a false one.
REVIEW_KINDS = ("absolute", "authority", "ask-first")

BACKED, ROUNDED, UNBACKED, SELF, REVIEW = "backed", "rounded", "unbacked", "self", "review"

_MONTHS = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3,
    "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6, "jul": 7, "july": 7,
    "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10,
    "october": 10, "nov": 11, "november": 11, "dec": 12, "december": 12,
}
# Title case only: "may" the verb is far more common than "May" the month.
_MONTH = (r"(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|"
          r"Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)")
_YEAR = r"(?:19|20)\d{2}"
_DATES = (
    re.compile(rf"(?<![\w-])(?P<y>{_YEAR})-(?P<m>0[1-9]|1[0-2])-(?P<d>0[1-9]|[12]\d|3[01])(?![\w-])"),
    re.compile(rf"(?<![\w.])(?P<d>\d{{1,2}})(?:st|nd|rd|th)?\s+(?P<m>{_MONTH})\.?(?:,?\s+(?P<y>{_YEAR}))?(?!\w)"),
    re.compile(rf"(?<!\w)(?P<m>{_MONTH})\.?\s+(?P<d>\d{{1,2}})(?:st|nd|rd|th)?(?:,?\s+(?P<y>{_YEAR}))?(?![\w.,]\d|\w)"),
    re.compile(rf"(?<!\w)(?P<m>{_MONTH})\.?,?\s+(?P<y>{_YEAR})(?!\w)"),
)

_NUMBER = re.compile(r"""
    (?<![\w.,])(?<![A-Za-z]-)
    (?P<cur>[$€£])?
    (?P<num>\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)
    (?:
        (?P<pct>\s?%|\s(?:percent|per\s+cent|pct)\b)
      | (?P<mult>[x×](?![A-Za-z0-9]))
      | (?P<mag>bn|[kKmMbB])(?![A-Za-z0-9])
      | \s(?P<magword>thousand|million|billion|trillion)\b
    )?
    (?P<cur2>\s?(?:USD|EUR|GBP|dollars?|euros?|pounds?)\b)?
    (?![\w]|[.,]\d)
""", re.X)
_MAGNITUDE = {"k": 1e3, "m": 1e6, "b": 1e9, "bn": 1e9,
              "thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12}

# Things that look like figures and are not claims.
_MASKS = (
    re.compile(r"https?://\S+"),
    re.compile(r"(?<!\w)[@#]\w+"),
    re.compile(r"(?<![\w.])\d{1,2}:\d{2}(?::\d{2})?(?![\w.])"),     # 8:00, 9:16
    re.compile(r"(?<!\w)24/7(?!\w)"),
    re.compile(r"\[(?:MY TAKE|FIND|EXPAND|CHART)[^\]]*\]"),
)
_LIST_MARKER = re.compile(r"^\s*(?:\d{1,2}[.)]|[-•*→])\s+")
#: "7 lessons", "5 hard rules": the number describes the post, not the world.
_STRUCTURE = re.compile(
    r"\s+(?:[a-z'-]+\s+){0,2}(?:things|lessons|rules|steps|ways|tips|reasons|mistakes|questions|"
    r"takeaways|points|ideas|signs|habits|principles|truths|myths|slides|parts|examples)\b", re.I)

_ABSOLUTE = re.compile(
    r"(?<!\w)(the\s+(?:first|only|best|worst|fastest|largest|biggest|cheapest|most\s+\w+)|"
    r"no\s+one\s+else|nobody\s+else|never\s+before|always|never|every\s+single|everyone|nobody|"
    r"guarantee[ds]?|proven|unprecedented|industry[- ]leading|world[- ]class|number\s+one|\#1)(?!\w)", re.I)
_AUTHORITY = re.compile(
    r"(?<!\w)(stud(?:y|ies)\s+(?:shows?|found|finds?|suggests?|proves?)|"
    r"research\s+(?:shows|suggests|found|proves)|researchers\s+(?:found|say)|"
    r"according\s+to\s+(?:research|studies|a\s+study|experts|the\s+data|data|reports?|statistics)|"
    r"experts\s+(?:say|agree|believe)|(?:the\s+)?data\s+shows?|statistics\s+show|"
    r"surveys?\s+(?:shows?|found)|it\s+is\s+(?:well\s+)?known\s+that|science\s+says)(?!\w)", re.I)

_SENTENCE_END = re.compile(r"(?<=[.!?…])\s+(?=[\"'“(\[]?[A-Z0-9$€£])")
_PLACEHOLDER = re.compile(r"^\(?\s*(?:…|\.\.\.)?\s*\)?$")


# ------------------------------------------------------------ extraction ---
def sentences(text: str) -> list[str]:
    """One entry per sentence, list markers removed. Line breaks always split:
    LinkedIn posts put one idea per line more often than they end it with a dot."""
    out = []
    for line in text.splitlines():
        line = _LIST_MARKER.sub("", line).strip()
        if line:
            out.extend(s.strip() for s in _SENTENCE_END.split(line) if s.strip())
    return out


def _mask(text: str) -> str:
    for pattern in _MASKS:
        text = pattern.sub(lambda m: " " * len(m.group(0)), text)
    return text


def _significant(literal: str) -> int:
    digits = literal.replace(",", "")
    if "." in digits:
        digits = digits.replace(".", "").lstrip("0")
    else:
        digits = digits.lstrip("0").rstrip("0")
    return max(1, len(digits))


def _dates(sentence: str) -> tuple[list[dict], str]:
    """Dates in the sentence, and the sentence with them blanked out so the
    day and the year are not counted a second time as bare numbers."""
    found = []
    for pattern in _DATES:
        def take(m):
            month = m.group("m")
            month = int(month) if month.isdigit() else _MONTHS[month.lower()]
            groups = m.groupdict()
            day, year = groups.get("d"), groups.get("y")
            found.append({"kind": "date", "text": m.group(0).strip(),
                          "date": (int(year) if year else None, month, int(day) if day else None)})
            return " " * len(m.group(0))
        sentence = pattern.sub(take, sentence)
    return found, sentence


def _numbers(sentence: str, keep_small: bool) -> list[dict]:
    found = []
    for m in _NUMBER.finditer(sentence):
        literal = m.group("num")
        value = float(literal.replace(",", ""))
        magnitude = (m.group("mag") or m.group("magword") or "").lower()
        if magnitude:
            value *= _MAGNITUDE[magnitude]
        plain = not (m.group("cur") or m.group("cur2") or m.group("pct") or m.group("mult") or magnitude)
        if m.group("cur") or m.group("cur2"):
            kind = "money"
        elif m.group("pct"):
            kind = "percent"
        elif m.group("mult"):
            kind = "multiple"
        elif plain and "," not in literal and "." not in literal and 1900 <= value <= 2099:
            kind = "year"
        else:
            kind = "count"
        if kind == "count" and plain and value < 10 and not keep_small:
            continue                      # "3 posts a week": too small and too common to trace
        claim = {"kind": kind, "text": m.group(0).strip(), "value": value,
                 "significant": _significant(literal)}
        if kind == "count" and plain and _STRUCTURE.match(sentence, m.end()):
            claim["structure"] = True
        found.append(claim)
    return found


def extract(text: str, keep_small: bool = False) -> list[dict]:
    """Every figure and date in `text`, each with the sentence it sits in.
    `keep_small` also returns bare single digits; sources are indexed that way
    so that a "9" in the notes can back "9 minutes" in a draft."""
    out = []
    for sentence in sentences(text):
        dates, rest = _dates(_mask(sentence))
        for claim in dates + _numbers(rest, keep_small):
            claim["sentence"] = sentence
            out.append(claim)
    return out


def soft_claims(text: str) -> list[dict]:
    """Absolutes and appeals to unnamed authority. Never settled by a machine:
    they come back as `review` rows for a person to read."""
    out = []
    for sentence in sentences(text):
        for kind, pattern, note in (
            ("absolute", _ABSOLUTE, "true without exception? if not, say how often"),
            ("authority", _AUTHORITY, "name the study or the source, or cut the phrase"),
        ):
            for m in pattern.finditer(sentence):
                out.append({"kind": kind, "text": m.group(0), "sentence": sentence,
                            "status": REVIEW, "note": note})
    return out


# -------------------------------------------------------------- matching ---
def _same(a: float, b: float) -> bool:
    return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)


def _round_significant(value: float, digits: int) -> float:
    if value == 0:
        return 0.0
    return round(value, digits - 1 - int(math.floor(math.log10(abs(value)))))


def _units_agree(a: str, b: str) -> bool:
    return a == b or "count" in (a, b) or {a, b} == {"year", "count"}


def _date_backed(claim: tuple, source_dates: list[tuple], source_years: set[int]) -> bool:
    year, month, day = claim
    for s_year, s_month, s_day in source_dates:
        if s_month != month or (day is not None and s_day != day):
            continue
        if year is None or s_year == year or (s_year is None and year in source_years):
            return True
    return False


def _index(sources: list[tuple[str, str]]) -> list[dict]:
    out = []
    for label, text in sources:
        figures = extract(text, keep_small=True)
        out.append({
            "label": label,
            "text": grounding.norm(text).lower(),
            "numbers": [c for c in figures if c["kind"] != "date"],
            "dates": [c["date"] for c in figures if c["kind"] == "date"],
            "years": ({int(c["value"]) for c in figures if c["kind"] == "year"}
                      | {c["date"][0] for c in figures if c["kind"] == "date" and c["date"][0]}),
        })
    return out


def _settle(claim: dict, index: list[dict]) -> None:
    """Set `status`, `backed_by` and `note` on one figure or date."""
    if claim.get("structure"):
        claim.update(status=SELF, backed_by="", note="counts the post's own items; check the post has that many")
        return
    if claim["kind"] == "date":
        for src in index:
            if _date_backed(claim["date"], src["dates"], src["years"]):
                claim.update(status=BACKED, backed_by=src["label"], note="")
                return
        claim.update(status=UNBACKED, backed_by="", note="date is not in any source")
        return
    near, rounded = None, None
    for src in index:
        if claim["kind"] == "year" and int(claim["value"]) in src["years"]:
            claim.update(status=BACKED, backed_by=src["label"], note="")
            return
        for other in src["numbers"]:
            if _same(other["value"], claim["value"]):
                if _units_agree(claim["kind"], other["kind"]):
                    claim.update(status=BACKED, backed_by=src["label"], note="")
                    return
                near = near or f"same number, different unit in {src['label']}: {other['text']}"
            elif (rounded is None and claim["kind"] != "year"
                  and _units_agree(claim["kind"], other["kind"])
                  and _same(_round_significant(other["value"], claim["significant"]), claim["value"])):
                rounded = (src["label"],
                           f"{src['label']} says {other['text']}; confirm the rounding is the author's")
    if rounded:
        claim.update(status=ROUNDED, backed_by=rounded[0], note=rounded[1])
    else:
        claim.update(status=UNBACKED, backed_by="", note=near or "not in any source")


# ----------------------------------------------------------------- names ---
def _section(text: str, title: str) -> str:
    m = re.search(rf"^##\s*(?:\d+\.\s*)?{title}\s*$", text, re.M | re.I)
    if not m:
        return ""
    end = re.search(r"^(?:##\s|---\s*$)", text[m.end():], re.M)
    return text[m.end(): m.end() + end.start()] if end else text[m.end():]


def _items(value: str) -> list[str]:
    out = []
    for part in re.split(r"[,;]", value):
        part = re.sub(r"\s*\([^)]*\)\s*", " ", part).strip(" .\t")
        if len(part) >= 2 and not _PLACEHOLDER.match(part):
            out.append(part)
    return out


def restricted_names(story_bank: str) -> dict:
    """The Story Bank's own lists: who is never named, who needs asking first,
    and which subjects are off limits. Empty lists when the bank is blank."""
    names = _section(story_bank, "Names you can use")
    out = {"never": [], "ask": [], "free": [], "off_limits": []}
    for key, label in (("never", "Never name"), ("ask", "Ask first"), ("free", "Free to name")):
        m = re.search(rf"^\s*[-*]\s*{label}\s*:\s*(.*)$", names, re.M | re.I)
        if m:
            out[key] = _items(m.group(1))
    for line in _section(story_bank, "Off limits").splitlines():
        m = re.match(r"\s*[-*]\s+(.*)$", line)
        if m and not _PLACEHOLDER.match(m.group(1).strip()):
            out["off_limits"].append(m.group(1).strip())
    return out


def name_hits(draft: str, restricted: dict) -> list[dict]:
    """Restricted names that appear in the draft, whole words, any case."""
    out = []
    for key, kind in (("never", "never-name"), ("ask", "ask-first")):
        for name in restricted.get(key, []):
            pattern = re.compile(rf"(?<!\w){re.escape(name)}(?!\w)", re.I)
            for sentence in sentences(draft):
                if pattern.search(sentence):
                    blocked = kind == "never-name"
                    out.append({
                        "kind": kind, "text": name, "sentence": sentence,
                        "status": UNBACKED if blocked else REVIEW, "backed_by": "",
                        "note": ("on the author's never-name list: describe them instead" if blocked
                                 else "on the author's ask-first list: ask before this ships"),
                    })
                    break
    return out


# ---------------------------------------------------------------- report ---
def check(draft: str, sources: Iterable[tuple[str, str]] = (), story_bank: str = "") -> dict:
    """The claim ledger for one draft.

    `sources` are `(label, text)` pairs: the notes, transcript or article the
    draft was built from, the Story Bank, anything the author confirmed. A
    claim is `backed` when it is present in one of them. `story_bank` is also
    read for the never-name and ask-first lists.
    """
    sources = [(label, text) for label, text in sources if text and text.strip()]
    if story_bank.strip() and not any(text == story_bank for _, text in sources):
        sources.append(("story-bank", story_bank))
    index = _index(sources)
    joined = "\n".join(text for _, text in sources)

    rows: list[dict] = []
    for claim in extract(draft):
        _settle(claim, index)
        rows.append(claim)
    missing = set(grounding.unverified_quotes(draft, joined))
    for quote in grounding.quotes(draft):
        backed_by = next((s["label"] for s in index
                          if grounding.norm(quote).lower().strip(" .,") in s["text"]), "")
        rows.append({"kind": "quote", "text": f'"{quote}"', "sentence": quote,
                     "status": UNBACKED if quote in missing else BACKED, "backed_by": backed_by,
                     "note": "not word for word in any source: fix it or drop the quote marks"
                             if quote in missing else ""})
    rows += soft_claims(draft)
    rows += name_hits(draft, restricted_names(story_bank))

    merged: list[dict] = []
    seen: dict[tuple, dict] = {}
    for row in rows:
        key = (row["kind"], row["text"].lower())
        if key in seen:
            seen[key]["occurrences"] += 1
            continue
        row = {k: v for k, v in row.items() if k not in ("significant", "structure", "date", "value")}
        row.setdefault("backed_by", "")
        row.setdefault("note", "")
        row["occurrences"] = 1
        seen[key] = row
        merged.append(row)

    blocking = [r for r in merged if r["status"] == UNBACKED and r["kind"] in BLOCKING_KINDS]
    review = [r for r in merged if r["status"] in (REVIEW, ROUNDED, SELF)]
    return {
        "claims": merged,
        "blocking": len(blocking),
        "review": len(review),
        "backed": sum(1 for r in merged if r["status"] == BACKED),
        "sources": [label for label, _ in sources],
        "off_limits": restricted_names(story_bank)["off_limits"],
        "verdict": "blocked" if blocking else "clear",
    }


def _cell(text: str, limit: int = 90) -> str:
    text = re.sub(r"\s+", " ", str(text)).replace("|", "/").strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def render(report: dict) -> str:
    """The ledger as a markdown table, blocking rows first."""
    order = {UNBACKED: 0, ROUNDED: 1, REVIEW: 2, SELF: 3, BACKED: 4}
    rows = sorted(report["claims"], key=lambda r: order.get(r["status"], 9))
    lines = [
        f"Claim check: **{report['verdict']}** "
        f"({report['blocking']} blocking, {report['review']} to read, {report['backed']} backed; "
        f"sources: {', '.join(report['sources']) or 'none given'})",
        "",
        "| # | Claim | Kind | Status | Backed by / what to do | In the draft |",
        "|---|---|---|---|---|---|",
    ]
    for n, row in enumerate(rows, 1):
        lines.append(f"| {n} | {_cell(row['text'], 40)} | {row['kind']} | {row['status']} | "
                     f"{_cell(row['note'] or row['backed_by'] or '')} | {_cell(row['sentence'])} |")
    if not rows:
        lines.append("| | (no figures, dates, quotes or absolutes found) | | | | |")
    if report["off_limits"]:
        lines += ["", "Off-limits subjects from the Story Bank (read the draft against them; "
                      "a machine cannot):"]
        lines += [f"- {_cell(item, 160)}" for item in report["off_limits"]]
    return "\n".join(lines)
