#!/usr/bin/env python3
"""Log a published post's results and read the log back.

    python3 scripts/performance.py log --post <url> --posted 2026-11-24 \\
        --impressions 5210 --reactions 143 --comments 31 --reposts 6 --saves 22 \\
        --followers 4200 --format text --formula F7 --pillar Authority --slot "Tue 08"
    python3 scripts/performance.py report
    python3 scripts/performance.py report --json
    python3 scripts/performance.py report --plugin-data "<CLAUDE_PLUGIN_DATA path>"

`log` writes one entry to performance.md in the author's memory folder, or
replaces the entry already there for the same --post, so logging a post again
a week later keeps one entry with the newer numbers. Only --post, --posted and
--impressions are required. Every number comes from the author's own
analytics: nothing is estimated and nothing defaults to zero.

`report` compares each post with the author's own median and with the
follower-band benchmark, then groups settled posts by format, formula, pillar
and slot. Groups under three posts are listed, never ranked. Rules:
`skills/linkedin-post-retro/SKILL.md`. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import memory, performance  # noqa: E402


def _root(args, create: bool) -> Path | None:
    if args.memory:
        root = Path(args.memory).expanduser()
        if not root.is_dir():
            print(f"--memory {args.memory}: no such folder", file=sys.stderr)
            raise SystemExit(2)
        print(f"memory: {root.resolve()}", file=sys.stderr)
        return root
    loc = memory.resolve(plugin_data=args.plugin_data or os.getenv("CLAUDE_PLUGIN_DATA", ""))
    if not loc.exists and create:
        try:
            memory.init(loc.path)
        except ValueError as e:
            print(f"refused: {e}", file=sys.stderr)
            raise SystemExit(2)
        loc = memory.resolve(plugin_data=args.plugin_data or os.getenv("CLAUDE_PLUGIN_DATA", ""))
        print(f"created {loc.path} from memory.example/", file=sys.stderr)
    print(loc.banner(), file=sys.stderr)
    return loc.path if loc.exists else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--memory", help="memory folder (default: the documented lookup)")
    common.add_argument("--plugin-data", default="", help="the CLAUDE_PLUGIN_DATA path the skill text shows")
    sub = ap.add_subparsers(dest="cmd", required=True)

    log = sub.add_parser("log", parents=[common], help="add or replace one post's results")
    log.add_argument("--post", required=True, help="the post's URL, or any id you will recognise it by")
    log.add_argument("--posted", required=True, help="date it went live, YYYY-MM-DD")
    log.add_argument("--measured", help="date the numbers were read, YYYY-MM-DD (default: today)")
    log.add_argument("--impressions", required=True)
    for name in ("reactions", "comments", "reposts", "saves", "followers", "chars"):
        log.add_argument(f"--{name}")
    log.add_argument("--format", default="", choices=("",) + performance.FORMATS)
    log.add_argument("--formula", default="", help="hook formula code, e.g. F7")
    log.add_argument("--pillar", default="")
    log.add_argument("--slot", default="", help='weekday and hour it went out, e.g. "Tue 08"')
    log.add_argument("--hook", default="", help="the post's first line")
    log.add_argument("--note", default="")

    rep = sub.add_parser("report", parents=[common], help="each post against your median, then the groups")
    rep.add_argument("--json", action="store_true", help="machine-readable output")
    rep.add_argument("--limit", type=int, default=10, help="posts shown in the table (default 10)")
    args = ap.parse_args(argv)

    if args.cmd == "log":
        root = _root(args, create=True)
        try:
            entry_id = performance.log_post(
                root, post=args.post, posted=args.posted, measured=args.measured,
                impressions=args.impressions, reactions=args.reactions, comments=args.comments,
                reposts=args.reposts, saves=args.saves, followers=args.followers,
                format=args.format, formula=args.formula, pillar=args.pillar, slot=args.slot,
                hook=args.hook, chars=args.chars, note=args.note)
        except ValueError as e:
            print(f"not logged: {e}", file=sys.stderr)
            return 2
        print(f"logged {entry_id} in {Path(root) / performance.FILE}")
        print(f"learned: {performance.FILE} {entry_id}")
        return 0

    root = _root(args, create=False)
    data = performance.report(performance.entries(root))
    if args.json:
        print(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False))
    else:
        print(performance.render(data, limit=args.limit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
