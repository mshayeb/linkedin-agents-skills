"""The author's own post results: a log in their memory folder and an honest read of it.

Every reach number in `references/algorithm-heuristics.md` is a measurement of
someone else's corpus. This module is the other half: what happened to *this*
author's posts, so the planner and the writer can lean on evidence instead of
a benchmark. It keeps one file, **performance.md**, in the author's memory
folder (`references/memory.md`), one entry per published post.

What it refuses to do is the point of it:

- it never fills in a number. A metric the author did not give stays empty;
- it compares a post with the author's own median, and only once there are
  `MIN_BASELINE` settled posts to take a median of;
- it reports a formula, format, pillar or slot as a pattern only at
  `MIN_GROUP` posts or more. Below that the group is listed and not ranked;
- it leaves out posts measured before they settled (`SETTLED_DAYS`), because
  a two-hour-old post always loses to a week-old one.

Medians throughout: one viral post should not rewrite the plan. Standard
library only and deterministic; `scripts/performance.py` is the CLI and
`tests/test_performance.py` holds the arithmetic and the refusals.
"""
from __future__ import annotations

import datetime as _dt
import re
import statistics
from pathlib import Path
from typing import Iterable, Optional

from . import memory

FILE = "performance.md"
HEADER = ("# Performance log\n\n"
          "One entry per published post: what it was and what it did. Numbers come from\n"
          "your own LinkedIn analytics. Nothing here is estimated; a metric you did not\n"
          "give stays empty. Read by `linkedin-post-retro` and the content planner.\n")
PREFIX = "M"

#: Counts read from LinkedIn's own analytics. `saves` and `followers` are optional.
METRICS = ("impressions", "reactions", "comments", "reposts", "saves", "followers")
#: What a post can be grouped by.
DIMENSIONS = ("format", "formula", "pillar", "slot")
FORMATS = ("text", "carousel", "poll", "image", "multi-image", "video", "article", "reshare")

#: House rules, stated as such. Change them here, not in the prose.
SETTLED_DAYS = 3        # a post measured sooner is logged but not compared
MIN_BASELINE = 5        # settled posts needed before "your median" means anything
MIN_GROUP = 3           # posts needed before a formula/format/slot is ranked
OVER, UNDER = 1.5, 0.5  # multiples of the author's own median

#: Expected engagement rate (%) by follower count, from
#: references/industry-benchmarks.md. tests/test_performance.py reads that
#: table and fails if this copy drifts from it.
BANDS = (
    (1_000, 5_000, 4.0, 8.0),
    (5_000, 10_000, 3.0, 5.0),
    (10_000, 50_000, 2.0, 4.0),
    (50_000, None, 1.0, 3.0),
)

_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


# ------------------------------------------------------------- writing ---
def _date(value: str, name: str) -> _dt.date:
    if not _ISO.match(str(value).strip()):
        raise ValueError(f"{name} must be a date like 2026-11-24, got {value!r}")
    return _dt.date.fromisoformat(str(value).strip())


def _count(value, name: str, required: bool = False) -> Optional[int]:
    if value is None or str(value).strip() == "":
        if required:
            raise ValueError(f"{name} is required: read it off the post's analytics, do not estimate it")
        return None
    text = str(value).replace(",", "").replace(" ", "").strip()
    if not text.isdigit():
        raise ValueError(f"{name} must be a whole number, got {value!r}")
    return int(text)


def log_post(root: Path, *, post: str, posted: str, impressions, reactions=None, comments=None,
             reposts=None, saves=None, followers=None, measured: Optional[str] = None,
             format: str = "", formula: str = "", pillar: str = "", slot: str = "",
             hook: str = "", chars=None, note: str = "") -> str:
    """Add one post's results, or replace the entry already logged for that
    `post` (a URL or any id the author uses). Logging the same post again a
    week later keeps one entry with the newer numbers, never two.

    Only `post`, `posted` and `impressions` are required. Every number must
    come from the author's analytics; nothing is defaulted to zero.
    """
    post = memory._one_line(post)
    if not post:
        raise ValueError("post is required: the post's URL, or any id you will recognise it by")
    posted_on = _date(posted, "posted")
    measured_on = _date(measured or memory.today(), "measured")
    if measured_on < posted_on:
        raise ValueError(f"measured ({measured_on}) is before posted ({posted_on})")
    numbers = {
        "followers": _count(followers, "followers"),
        "impressions": _count(impressions, "impressions", required=True),
        "reactions": _count(reactions, "reactions"),
        "comments": _count(comments, "comments"),
        "reposts": _count(reposts, "reposts"),
        "saves": _count(saves, "saves"),
    }
    if numbers["impressions"] == 0:
        raise ValueError("impressions is 0: the post has not been shown yet, log it later")
    if format and format not in FORMATS:
        raise ValueError(f"format must be one of {', '.join(FORMATS)}, got {format!r}")

    path = Path(root) / FILE
    body = memory._read(path, HEADER)
    marks = list(memory.ENTRY.finditer(body))
    existing = None
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(body)
        fields = memory.fields(body[m.end():end])
        if m.group("id").startswith(PREFIX + "-") and fields.get("post") == post:
            existing = (m.group("id"), m.start(), end)
            break
    entry_id = existing[0] if existing else memory._next_id(body, PREFIX)

    lines = [f"## {entry_id}", f"- post: {post}", f"- posted: {posted_on.isoformat()}",
             f"- measured: {measured_on.isoformat()}"]
    for key, value in (("format", format), ("formula", formula), ("pillar", pillar), ("slot", slot)):
        if value:
            lines.append(f"- {key}: {memory._one_line(value)}")
    if hook:
        lines.append(f"- hook: {memory.quote_untrusted(hook, limit=210)}")
    if _count(chars, "chars") is not None:
        lines.append(f"- chars: {_count(chars, 'chars')}")
    for key, value in numbers.items():
        if value is not None:
            lines.append(f"- {key}: {value}")
    if note:
        lines.append(f"- note: {memory.quote_untrusted(note)}")
    block = "\n".join(lines) + "\n"

    if existing:
        _, start, end = existing
        body = body[:start] + block + ("\n" if end < len(body) else "") + body[end:]
    else:
        body = body.rstrip() + "\n\n" + block
    path.write_text(body, encoding="utf-8")
    return entry_id


# ------------------------------------------------------------- reading ---
def _int(value) -> Optional[int]:
    try:
        return int(str(value).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _rate(part: Optional[int], whole: Optional[int]) -> Optional[float]:
    if part is None or not whole:
        return None
    return round(100.0 * part / whole, 2)


def enrich(entry: dict) -> dict:
    """Typed numbers plus the derived figures. The engagement rate is the one
    `references/engagement-metrics-taxonomy.md` defines:
    (reactions + comments + reposts) / impressions."""
    out = dict(entry)
    for key in METRICS + ("chars",):
        out[key] = _int(entry.get(key))
    try:
        posted = _dt.date.fromisoformat(entry.get("posted", ""))
        measured = _dt.date.fromisoformat(entry.get("measured", ""))
        out["age_days"] = (measured - posted).days
    except ValueError:
        out["age_days"] = None
    out["settled"] = out["age_days"] is not None and out["age_days"] >= SETTLED_DAYS
    parts = [out["reactions"], out["comments"], out["reposts"]]
    engaged = sum(p for p in parts if p is not None) if any(p is not None for p in parts) else None
    out["engagement_rate"] = _rate(engaged, out["impressions"])
    out["comment_rate"] = _rate(out["comments"], out["impressions"])
    out["save_rate"] = _rate(out["saves"], out["impressions"])
    for key in ("hook", "note"):
        if isinstance(out.get(key), str):
            out[key] = out[key].strip('"')
    return out


def entries(root: Optional[Path]) -> list[dict]:
    """Every logged post, newest first."""
    path = Path(root) / FILE if root else None
    if not path or not path.is_file():
        return []
    rows = [enrich(e) for e in memory.parse_entries(path.read_text(encoding="utf-8"))
            if e["id"].startswith(PREFIX + "-")]
    return sorted(rows, key=lambda e: (e.get("posted", ""), e["id"]), reverse=True)


def band(followers: Optional[int]) -> Optional[tuple[float, float]]:
    """The benchmark engagement-rate range for an audience this size, or None
    when the reference has no row for it (under 1,000 followers)."""
    if followers is None:
        return None
    for low, high, rate_low, rate_high in BANDS:
        if followers >= low and (high is None or followers < high):
            return (rate_low, rate_high)
    return None


def baseline(rows: Iterable[dict], exclude: str = "") -> dict:
    """The author's own medians over settled posts. `ready` is False until
    there are MIN_BASELINE of them; the medians are still returned so the
    report can show how far along the log is."""
    settled = [r for r in rows if r["settled"] and r["id"] != exclude and r["engagement_rate"] is not None]
    out = {"n": len(settled), "ready": len(settled) >= MIN_BASELINE,
           "engagement_rate": None, "impressions": None}
    if settled:
        out["engagement_rate"] = round(statistics.median(r["engagement_rate"] for r in settled), 2)
        out["impressions"] = int(statistics.median(r["impressions"] for r in settled))
    return out


def verdict(row: dict, base: dict) -> str:
    """`over`, `within` or `under` the author's own median, or the reason no
    verdict is honest yet."""
    if not row["settled"]:
        return "early"
    if row["engagement_rate"] is None:
        return "no-engagement-data"
    if not base["ready"] or not base["engagement_rate"]:
        return "no-baseline"
    ratio = row["engagement_rate"] / base["engagement_rate"]
    return "over" if ratio >= OVER else "under" if ratio <= UNDER else "within"


def band_verdict(row: dict) -> str:
    expected = band(row["followers"])
    if expected is None or row["engagement_rate"] is None:
        return "no-band"
    low, high = expected
    return "below-band" if row["engagement_rate"] < low else "above-band" if row["engagement_rate"] > high else "in-band"


def by(rows: Iterable[dict], dimension: str) -> list[dict]:
    """Settled posts grouped by one dimension. Groups under MIN_GROUP posts are
    marked `thin` and sorted after the rest: they are listed, never ranked."""
    if dimension not in DIMENSIONS:
        raise ValueError(f"dimension must be one of {', '.join(DIMENSIONS)}")
    groups: dict[str, list[dict]] = {}
    for row in rows:
        value = (row.get(dimension) or "").strip()
        if value and row["settled"] and row["engagement_rate"] is not None:
            groups.setdefault(value, []).append(row)
    out = []
    for value, members in groups.items():
        saves = [m["save_rate"] for m in members if m["save_rate"] is not None]
        out.append({
            "value": value, "n": len(members), "thin": len(members) < MIN_GROUP,
            "engagement_rate": round(statistics.median(m["engagement_rate"] for m in members), 2),
            "impressions": int(statistics.median(m["impressions"] for m in members)),
            "comment_rate": round(statistics.median(m["comment_rate"] or 0.0 for m in members), 2),
            "save_rate": round(statistics.median(saves), 2) if saves else None,
        })
    return sorted(out, key=lambda g: (g["thin"], -g["engagement_rate"], g["value"]))


def report(rows: list[dict]) -> dict:
    """Everything `linkedin-post-retro` reads: each post against the author's
    own baseline and the follower-band benchmark, then the groups."""
    posts = []
    for row in rows:
        base = baseline(rows, exclude=row["id"])
        posts.append({**row, "verdict": verdict(row, base), "band": band_verdict(row),
                      "baseline_rate": base["engagement_rate"] if base["ready"] else None})
    overall = baseline(rows)
    notes = []
    if not overall["ready"]:
        notes.append(f"{overall['n']} settled post(s) logged; {MIN_BASELINE} are needed before a post "
                     "can be called over or under your own median.")
    early = [p["id"] for p in posts if not p["settled"]]
    if early:
        notes.append(f"{', '.join(early)} measured less than {SETTLED_DAYS} days after posting: "
                     "logged, left out of every comparison. Log again later to replace the numbers.")
    groups = {d: by(rows, d) for d in DIMENSIONS}
    thin = sorted({d for d, gs in groups.items() if any(g["thin"] for g in gs)})
    if thin:
        notes.append(f"Groups under {MIN_GROUP} posts ({', '.join(thin)}) are listed, not ranked: "
                     "one or two posts are an anecdote.")
    return {"posts": posts, "baseline": overall, "by": groups, "notes": notes}


# ---------------------------------------------------------------- render ---
def _show(value, suffix: str = "") -> str:
    return "" if value is None else f"{value}{suffix}"


def render(data: dict, limit: int = 10) -> str:
    base = data["baseline"]
    lines = ["Performance report",
             f"your median over {base['n']} settled post(s): "
             + (f"{base['engagement_rate']}% engagement, {base['impressions']} impressions"
                if base["engagement_rate"] is not None else "nothing settled yet")
             + ("" if base["ready"] else " (not enough to judge a post against yet)"), ""]
    lines += ["| Post | Posted | Format | Formula | Impr. | Eng. % | Comments % | Saves % | vs your median | vs band |",
              "|---|---|---|---|---|---|---|---|---|---|"]
    for p in data["posts"][:limit]:
        lines.append(f"| {p['id']} | {p.get('posted', '')} | {p.get('format', '')} | {p.get('formula', '')} | "
                     f"{_show(p['impressions'])} | {_show(p['engagement_rate'])} | {_show(p['comment_rate'])} | "
                     f"{_show(p['save_rate'])} | {p['verdict']} | {p['band']} |")
    if not data["posts"]:
        lines.append("| (no posts logged yet) | | | | | | | | | |")
    for dimension, groups in data["by"].items():
        if not groups:
            continue
        lines += ["", f"By {dimension} (settled posts, medians):", "",
                  "| " + dimension.capitalize() + " | Posts | Eng. % | Impr. | Comments % | Saves % | Read as |",
                  "|---|---|---|---|---|---|---|"]
        for g in groups:
            lines.append(f"| {g['value']} | {g['n']} | {g['engagement_rate']} | {g['impressions']} | "
                         f"{g['comment_rate']} | {_show(g['save_rate'])} | "
                         f"{'too few to rank' if g['thin'] else 'pattern'} |")
    if data["notes"]:
        lines += [""] + [f"- {note}" for note in data["notes"]]
    return "\n".join(lines)
