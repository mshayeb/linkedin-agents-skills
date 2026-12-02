#!/usr/bin/env python3
"""Lint a carousel slide script or a poll script before it is shown for approval.

    python3 scripts/format_lint.py carousel deck.md
    python3 scripts/format_lint.py carousel deck.md --slide-words 20 --slides 5-12
    python3 scripts/format_lint.py poll poll.md --json
    python3 scripts/format_lint.py poll - < poll.md

Errors are things LinkedIn refuses or a script that cannot be built as written
(a poll option past 30 characters, a document with no title). Warnings are
departures from this bundle's defaults, which the flags above change. The
script formats are defined in `skills/linkedin-carousel-builder/SKILL.md` and
`skills/linkedin-poll-builder/SKILL.md`.

Exit status: 0 no errors, 1 errors, 2 a usage problem. Standard library only
and deterministic.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import formats  # noqa: E402


def _range(value: str) -> tuple[int, int]:
    low, sep, high = value.partition("-")
    if not sep or not low.isdigit() or not high.isdigit() or int(low) > int(high):
        raise argparse.ArgumentTypeError(f"expected a range like 6-9, got {value!r}")
    return int(low), int(high)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=("carousel", "poll"))
    ap.add_argument("file", help="the script file, or - for stdin")
    ap.add_argument("--slide-words", type=int, default=formats.SLIDE_WORDS,
                    help=f"word budget per slide (default {formats.SLIDE_WORDS})")
    ap.add_argument("--slides", type=_range, default=(formats.SLIDES_LOW, formats.SLIDES_HIGH),
                    metavar="LOW-HIGH", help=f"slide-count range (default {formats.SLIDES_LOW}-{formats.SLIDES_HIGH})")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    try:
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    except OSError as e:                      # exit 2: 1 would read as "the script has errors"
        print(f"{args.file}: {e.strerror or e}", file=sys.stderr)
        return 2
    if args.kind == "carousel":
        report = formats.lint_carousel(text, slide_words=args.slide_words,
                                       slides_low=args.slides[0], slides_high=args.slides[1])
    else:
        report = formats.lint_poll(text)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False))
    else:
        print(formats.render(report))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
