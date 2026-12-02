#!/usr/bin/env python3
"""Call one of the bundle's library functions from a file, with no inline code.

    python3 scripts/lib_call.py list
    python3 scripts/lib_call.py active_backend
    python3 scripts/lib_call.py parse_linkedin_url --args-file call.json
    python3 scripts/lib_call.py publish --args-file call.json              # preview, sends nothing
    python3 scripts/lib_call.py publish --args-file call.json --approved   # sends

The skills show library calls as `lib.publish(...)`, which Claude Code and
Codex run as a `python3 -c` one-liner. Some runtimes refuse inline code
(ZeroClaw blocks `python3 -c`), and quoting a draft through two shells is how
a post loses an apostrophe. This is the same call from a file.

`call.json` holds the arguments exactly as the skill writes them:

    {"args": ["comment"],
     "kwargs": {"draft_text": {"@file": "comment.txt"},
                "target_url": "https://www.linkedin.com/feed/update/urn:li:activity:7.../",
                "post_urn": "urn:li:activity:7..."}}

`{"@file": "path"}` is replaced by that file's text, so an approved draft is
sent byte for byte and never retyped into JSON. The path is read relative to
the folder `call.json` is in.

Only the functions `lib` exports can be called, plus the four read methods the
skills name on the Apify client (`ApifyClient.fetch_post_comments` and its
siblings), written exactly like that. The three that change a public
account (publish, unpublish, repost) do nothing without `--approved`: they
print what would be sent and exit 3. Pass `--approved` only after the author
approved that exact text in the conversation (`references/precedence.md`, 3).
The flag does not replace the approval; it is where a premature call stops.

Output is JSON on stdout. Exit status: 0 done, 2 a usage problem, 3 preview
only, 1 the call raised. Standard library only; the function called may need
`requests` (see `requirements.txt`).
"""
from __future__ import annotations

import argparse
import inspect
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

#: Change something on a public account. Never run without --approved.
PUBLIC = ("publish", "unpublish", "repost")
#: The read layer's client methods, as the skills write them. Read-only; each
#: call spends Apify credit and returns text other people wrote
#: (references/untrusted-content.md).
READ_METHODS = ("fetch_post", "fetch_post_comments", "fetch_user_recent_comments", "fetch_post_engagers")
CLIENT = "ApifyClient"


def callable_names() -> list[str]:
    """Plain functions in `lib.__all__`. Client classes are left out: they are
    for Python callers, and their methods skip the wrappers' fallbacks."""
    import lib

    names = []
    for name in lib.__all__:
        try:
            value = getattr(lib, name)
        except Exception:                       # a lazy client whose dependency is missing
            continue
        if inspect.isfunction(value):
            names.append(name)
    return sorted(names) + [f"{CLIENT}.{method}" for method in READ_METHODS]


def resolve(name: str):
    """The callable behind a listed name. The Apify client is built here, so a
    missing token or a missing `requests` surfaces as that call's error."""
    import lib

    if name.startswith(CLIENT + "."):
        return getattr(getattr(lib, CLIENT)(), name.split(".", 1)[1])
    return getattr(lib, name)


def resolve_files(value, base: Path):
    """Replace every {"@file": "path"} with the text of that file."""
    if isinstance(value, dict):
        if set(value) == {"@file"}:
            path = Path(str(value["@file"])).expanduser()
            path = path if path.is_absolute() else base / path
            return path.read_text(encoding="utf-8").rstrip("\n")
        return {k: resolve_files(v, base) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve_files(v, base) for v in value]
    return value


def load_call(args_file: str | None) -> tuple[list, dict]:
    if not args_file:
        return [], {}
    path = Path(args_file).expanduser()
    spec = json.loads(sys.stdin.read() if args_file == "-" else path.read_text(encoding="utf-8"))
    if not isinstance(spec, dict) or set(spec) - {"args", "kwargs"}:
        raise ValueError('the file must be an object with only "args" (a list) and "kwargs" (an object)')
    args, kwargs = spec.get("args", []), spec.get("kwargs", {})
    if not isinstance(args, list) or not isinstance(kwargs, dict):
        raise ValueError('"args" must be a list and "kwargs" an object')
    base = Path.cwd() if args_file == "-" else path.resolve().parent
    return resolve_files(args, base), resolve_files(kwargs, base)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("function", help="a function lib exports, or `list` to see them")
    ap.add_argument("--args-file", help='JSON file: {"args": [...], "kwargs": {...}}; - for stdin')
    ap.add_argument("--approved", action="store_true",
                    help="the author approved this exact text in the conversation; "
                         f"required for {', '.join(PUBLIC)}")
    args = ap.parse_args(argv)

    names = callable_names()
    if args.function == "list":
        for name in names:
            print(name + ("   (needs --approved)" if name in PUBLIC else ""))
        return 0
    if args.function not in names:
        print(f"lib has no function {args.function!r}. Run `list` to see what it exports.", file=sys.stderr)
        return 2
    try:
        call_args, call_kwargs = load_call(args.args_file)
    except (OSError, ValueError) as e:
        print(f"could not read the arguments: {e}", file=sys.stderr)
        return 2

    if args.function in PUBLIC and not args.approved:
        print(json.dumps({"preview": True, "function": args.function, "args": call_args,
                          "kwargs": call_kwargs,
                          "sent": "nothing. Show this to the author; run again with --approved after "
                                  "they approve this exact text."},
                         indent=1, ensure_ascii=False))
        return 3

    try:
        result = resolve(args.function)(*call_args, **call_kwargs)
    except TypeError as e:
        print(f"lib.{args.function} rejected the arguments: {e}", file=sys.stderr)
        return 2
    except Exception as e:                       # report it, never retry a publish
        print(json.dumps({"error": type(e).__name__, "message": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(result, indent=1, ensure_ascii=False, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
