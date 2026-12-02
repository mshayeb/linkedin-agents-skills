#!/usr/bin/env python3
"""The claim ledger for a draft: every figure, date and quote, and what backs it.

    python3 scripts/claims.py --draft draft.md --source notes.md
    python3 scripts/claims.py --draft draft.md --source notes=notes.md --source article=piece.txt
    python3 scripts/claims.py --draft - --source author=confirmed.txt --json < draft.md

A claim is `backed` when it is present in one of the sources: the notes or
transcript the draft was built from, the original of a repurposed piece, a
file of lines the author confirmed. The author's Story Bank is added on its
own when memory holds a filled one (`--no-memory` skips it), and its
never-name and ask-first lists are checked against the draft.

Exit status is the verdict: 0 clear, 1 blocked (an unbacked figure, date or
quote, or a never-name hit), 2 a usage problem. Standard library only and
deterministic. Rules: `skills/linkedin-claim-checker/SKILL.md`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lib import claims, memory  # noqa: E402


def _usage(message: str) -> "SystemExit":
    """Exit 2. A bare SystemExit(message) exits 1, which is the 'blocked' verdict."""
    print(message, file=sys.stderr)
    return SystemExit(2)


def _source(spec: str) -> tuple[str, str]:
    label, sep, path = spec.partition("=")
    if not sep or not path:
        label, path = Path(spec).stem, spec
    file = Path(path).expanduser()
    if not file.is_file():
        raise _usage(f"--source {spec}: no such file")
    return label.strip() or file.stem, file.read_text(encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draft", required=True, help="draft file, or - for stdin")
    ap.add_argument("--source", action="append", default=[], metavar="[LABEL=]FILE",
                    help="material the draft was built from; repeat for several")
    ap.add_argument("--story-bank", help="Story Bank file (default: the filled one in memory)")
    ap.add_argument("--no-memory", action="store_true", help="do not look for a Story Bank in memory")
    ap.add_argument("--memory", help="memory folder (default: the documented lookup)")
    ap.add_argument("--plugin-data", default="", help="the CLAUDE_PLUGIN_DATA path the skill text shows")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    try:
        draft = sys.stdin.read() if args.draft == "-" else Path(args.draft).read_text(encoding="utf-8")
    except OSError as e:
        raise _usage(f"--draft {args.draft}: {e.strerror or e}")
    sources = [_source(spec) for spec in args.source]

    bank = ""
    if args.story_bank:
        path = Path(args.story_bank).expanduser()
        if not path.is_file():
            raise _usage(f"--story-bank {args.story_bank}: no such file")
        bank = path.read_text(encoding="utf-8")
    elif not args.no_memory:
        if args.memory:
            root = Path(args.memory).expanduser()
            if not root.is_dir():
                raise _usage(f"--memory {args.memory}: no such folder")
            print(f"memory: {root.resolve()}", file=sys.stderr)
        else:
            loc = memory.resolve(plugin_data=args.plugin_data or os.getenv("CLAUDE_PLUGIN_DATA", ""))
            print(loc.banner(), file=sys.stderr)
            root = loc.path if loc.exists else None
        path = memory.story_bank_path(root)
        if memory.is_filled(path):
            bank = path.read_text(encoding="utf-8")
            print(f"story-bank: {path}", file=sys.stderr)
    if not sources and not bank:
        print("note: no source and no filled Story Bank, so every figure will read as unbacked",
              file=sys.stderr)

    report = claims.check(draft, sources, story_bank=bank)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False))
    else:
        print(claims.render(report))
    return 0 if report["verdict"] == "clear" else 1


if __name__ == "__main__":
    raise SystemExit(main())
