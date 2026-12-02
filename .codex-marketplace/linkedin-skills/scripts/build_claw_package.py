#!/usr/bin/env python3
"""Build the one-folder package that NemoClaw and ZeroClaw install.

    python3 scripts/build_claw_package.py              # -> dist/claw/<bundle name>/
    python3 scripts/build_claw_package.py --out /tmp/x
    python3 scripts/build_claw_package.py --check dist/claw/linkedin-marketing

Claude Code and Codex load each `skills/<name>/SKILL.md` on its own and find
the shared `references/`, `lib/` and `scripts/` two folders up. The claw
runtimes install ONE skill folder and copy nothing outside it, so a skill
installed alone would lose every file it runs on. This script builds a folder
that is a single skill to the runtime (the bundle-level `SKILL.md` routes to
the rest) and still has every relative path intact inside it.

The repo itself cannot be installed as-is: both runtimes refuse symbolic links
(the `.claude/skills/` mirror is nothing but), NemoClaw drops dotfiles, and the
clone carries tests, evals and images an agent never reads. So the package is
a copy of the runtime files only, and it is checked against each runtime's
documented install rules before the script reports success:

- NemoClaw (`nemoclaw <sandbox> skill install <path>`): SKILL.md frontmatter
  with a `name` of letters, digits, dot, dash or underscore, 64 characters at
  most; no hidden paths (they are skipped); no symbolic links; path characters
  limited to letters, digits, `._-/`; at most 1024 files and 64 MiB.
- ZeroClaw (`zeroclaw skills audit`): no symbolic links; no shell scripts by
  suffix or shebang; `.md` and `.toml` files under 512 KiB; every markdown link
  to a `.md` file resolves inside the skill folder.

Personal files never travel: a filled Voice Profile or Story Bank is replaced
by the blank template from git, exactly as `sync_codex_marketplace.py` does.
Standard library only. Guides: `integrations/nemoclaw/README.md` and
`integrations/zeroclaw/README.md`.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = "CLAW_PACKAGE.json"

#: Runtime files only. Tests, evals, images and the Claude/Codex plugin
#: folders stay behind.
PATHS_TO_COPY = [
    "SKILL.md",
    "README.md",
    "LICENSE",
    "requirements.txt",
    "requirements-lock.txt",
    "skills",
    "references",
    "lib",
    "scripts",
    "memory.example",
    "integrations",
]
#: NemoClaw skips hidden paths, so the key template travels under a visible name.
RENAMED = {".env.example": "env.example"}
#: Scripts that stay behind. Maintainer tooling needs the git clone, the test
#: suite or PyYAML. The last two are for a person at a terminal:
#: post_comment.py takes its approval from a stdin prompt, which an agent in a
#: sandbox could answer itself, and schedule_post.py keeps its log inside the
#: bundle folder. Agents publish through scripts/lib_call.py instead.
NOT_PACKAGED = (
    "build_claw_package.py",
    "check_actor_inputs.py",
    "check_frontmatter.py",
    "check_markdown_references.py",
    "check_no_secrets.py",
    "selftest.py",
    "sync_codex_marketplace.py",
    "post_comment.py",
    "schedule_post.py",
)
#: Filled by the user; the package ships the blank template or nothing.
PERSONAL = ("references/voice-profile.md", "references/story-bank.md")
FILLED = re.compile(r"^\s*[-*]?\s*filled:\s*yes\b", re.M | re.I)

# NemoClaw: src/lib/skill-install.ts and src/lib/skill-name.ts
NAME = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
SAFE_PATH = re.compile(r"^[A-Za-z0-9._\-/]+$")
MAX_FILES = 1024
MAX_BYTES = 64 * 1024 * 1024
# ZeroClaw: crates/zeroclaw-runtime/src/skills/audit.rs
SCRIPT_SUFFIXES = (".sh", ".bash", ".zsh", ".ksh", ".fish", ".ps1", ".bat", ".cmd")
SHELL_INTERPRETERS = ("sh", "bash", "zsh", "ksh", "fish", "pwsh", "powershell")
MAX_TEXT_BYTES = 512 * 1024
#: Frontmatter keys ZeroClaw's loader reads; anything else is ignored there.
ZEROCLAW_KEYS = ("name", "description", "author", "version", "tags", "always", "slash_options")

_LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_REL_REF = re.compile(r"`((?:\.\./)+(?:references|scripts|lib)/[A-Za-z0-9_./-]+\.(?:md|py))`")


# ----------------------------------------------------------------- build ---
def frontmatter(path: Path) -> dict:
    """Top-level `key: value` lines between the `---` fences. Deliberately as
    simple as the loaders it stands in for: no nesting, no multi-line values."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}
    out = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and key and not key[0].isspace():
            out[key.strip()] = value.strip().strip("\"'")
    return out


def bundle_version() -> str:
    try:
        return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, KeyError, json.JSONDecodeError):
        return ""


def _git(*args: str, cwd: Path = ROOT) -> str | None:
    try:
        run = subprocess.run(["git", *args], cwd=cwd, capture_output=True, encoding="utf-8")
    except OSError:
        return None
    return run.stdout if run.returncode == 0 else None


def _ignore(directory: str, names: list[str]) -> list[str]:
    here = Path(directory)
    skipped = [n for n in names if n.startswith(".") or n == "__pycache__" or n.endswith(".pyc")]
    if here == ROOT / "scripts":
        skipped += [n for n in names if n in NOT_PACKAGED]
    return skipped


def _blank_template(rel: str) -> str:
    """The template as git has it. The working copy may be filled in."""
    working = (ROOT / rel).read_text(encoding="utf-8")
    if not FILLED.search(working):
        return working
    for ref in (f":{rel}", f"HEAD:{rel}"):
        blob = _git("show", ref)
        if blob is not None and not FILLED.search(blob):
            return blob
    raise SystemExit(f"{rel} is filled in and git has no blank copy of it. Move your filled copy to "
                     "your memory folder (python3 scripts/memory.py where) and restore the template.")


def _memory_template(dest: Path, root: Path = ROOT) -> None:
    """memory.example/ ships blank. Only the files git knows (the index) are
    copied, and each as the index has it, so a rubric edited in place or a gold
    post dropped into `gold/` never reaches the package. Same rule as
    `sync_codex_marketplace.py`: a new template travels once it is staged
    (`git add memory.example/<file>`), not before."""
    tracked = _git("ls-files", "memory.example", cwd=root)
    if not tracked:
        return                                   # not a git clone: the copy stands as it is
    shutil.rmtree(dest / "memory.example", ignore_errors=True)
    for rel in tracked.split():
        blob = _git("show", f":{rel}", cwd=root)
        if blob is not None:
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(blob, encoding="utf-8")


def build(out: Path) -> Path:
    name = frontmatter(ROOT / "SKILL.md").get("name", "")
    if not NAME.match(name):
        raise SystemExit(f"SKILL.md frontmatter name {name!r} is not installable (letters, digits, . _ -; 64 max)")
    dest = out / name
    if dest.exists():
        if not (dest / MARKER).is_file():
            raise SystemExit(f"{dest} exists and was not built by this script; refusing to replace it")
        shutil.rmtree(dest)
    dest.mkdir(parents=True)

    for rel in PATHS_TO_COPY:
        src = ROOT / rel
        if not src.exists():
            continue
        if src.is_dir():
            shutil.copytree(src, dest / rel, ignore=_ignore)
        else:
            shutil.copy2(src, dest / rel)
    for src_name, dest_name in RENAMED.items():
        if (ROOT / src_name).is_file():
            shutil.copy2(ROOT / src_name, dest / dest_name)
    for rel in PERSONAL:
        if (ROOT / rel).is_file():
            (dest / rel).write_text(_blank_template(rel), encoding="utf-8")
    _memory_template(dest)

    files = [p for p in dest.rglob("*") if p.is_file()]
    manifest = {
        "name": name,
        "bundle_version": bundle_version(),
        "skills": sorted(p.parent.name for p in dest.glob("skills/*/SKILL.md")),
        "files": len(files) + 1,
        "bytes": sum(p.stat().st_size for p in files),
        "built_by": "scripts/build_claw_package.py",
    }
    (dest / MARKER).write_text(json.dumps(manifest, indent=1) + "\n", encoding="utf-8")
    return dest


# ---------------------------------------------------------------- verify ---
def _shell_shebang(path: Path) -> bool:
    try:
        with path.open("rb") as handle:
            head = handle.read(128)
    except OSError:
        return False
    if not head.startswith(b"#!"):
        return False
    line = head.splitlines()[0].decode("utf-8", "replace")[2:].strip()
    parts = line.split()
    if not parts:
        return False
    interpreter = Path(parts[0]).name
    if interpreter == "env" and len(parts) > 1:
        interpreter = Path(parts[1]).name
    return interpreter in SHELL_INTERPRETERS


def _link_problems(package: Path, document: Path) -> list[str]:
    problems = []
    rel = document.relative_to(package)
    for target in _LINK.findall(document.read_text(encoding="utf-8", errors="replace")):
        scheme = re.match(r"^([A-Za-z][A-Za-z0-9+.-]*):", target)
        if scheme:
            if scheme.group(1).lower() not in ("http", "https", "mailto"):
                problems.append(f"{rel}: link uses the {scheme.group(1)}: scheme ({target})")
            continue
        path = target.split("#", 1)[0].split("?", 1)[0]
        if not path:
            continue                                    # a bare #anchor
        if path.lower().endswith(SCRIPT_SUFFIXES):
            problems.append(f"{rel}: link to a shell script ({target})")
        if not path.lower().endswith((".md", ".markdown")):
            continue                                    # the audit checks markdown targets only
        if path.startswith(("/", "~")):
            problems.append(f"{rel}: link to an absolute path ({target})")
            continue
        resolved = (document.parent / path).resolve()
        if package.resolve() not in resolved.parents:
            problems.append(f"{rel}: link escapes the package ({target})")
        elif not resolved.is_file():
            problems.append(f"{rel}: link points at a missing file ({target})")
    return problems


def verify(package: Path) -> list[str]:
    """Every reason NemoClaw or ZeroClaw would refuse, drop or break this folder.
    An empty list means it installs as built."""
    package = Path(package)
    problems: list[str] = []
    root_skill = package / "SKILL.md"
    if not root_skill.is_file():
        return [f"{package}: no SKILL.md at the top, so neither runtime sees a skill here"]

    meta = frontmatter(root_skill)
    name = meta.get("name", "")
    if not NAME.match(name):
        problems.append(f"SKILL.md: name {name!r} must be letters, digits, . _ - and 64 characters at most")
    if name and package.name != name:
        problems.append(f"folder is {package.name!r} but SKILL.md names {name!r}: ZeroClaw installs under the "
                        "folder name and NemoClaw under the frontmatter name, so they must match")
    if not meta.get("description"):
        problems.append("SKILL.md: no description, so the runtime cannot tell when to use the skill")
    block = re.match(r"\A---\n(.*?)\n---\n", root_skill.read_text(encoding="utf-8"), re.S)
    for line in (block.group(1).splitlines() if block else []):
        if line[:1].isspace() or ":" not in line:
            problems.append(f"SKILL.md frontmatter line is not a plain `key: value`: {line.strip()[:60]!r} "
                            "(ZeroClaw's parser splits every line at the first colon)")
    unknown = sorted(set(meta) - set(ZEROCLAW_KEYS))
    if unknown:
        problems.append(f"SKILL.md frontmatter keys ZeroClaw ignores: {unknown}")

    total, count = 0, 0
    for path in sorted(package.rglob("*")):
        rel = path.relative_to(package).as_posix()
        if path.is_symlink():
            problems.append(f"{rel}: symbolic link (both runtimes refuse them)")
            continue
        if any(part.startswith(".") for part in path.relative_to(package).parts):
            problems.append(f"{rel}: hidden path (NemoClaw skips it, so anything pointing here breaks)")
        if not SAFE_PATH.match(rel):
            problems.append(f"{rel}: path has characters outside letters, digits and ._-/ (NemoClaw refuses it)")
        if not path.is_file():
            continue
        count += 1
        size = path.stat().st_size
        total += size
        if path.suffix.lower() in SCRIPT_SUFFIXES or _shell_shebang(path):
            problems.append(f"{rel}: shell script (ZeroClaw blocks them unless skills.allow_scripts is on)")
        if path.suffix.lower() in (".md", ".markdown", ".toml") and size > MAX_TEXT_BYTES:
            problems.append(f"{rel}: {size} bytes, over ZeroClaw's {MAX_TEXT_BYTES}-byte audit limit")
        if path.suffix.lower() in (".md", ".markdown"):
            problems += _link_problems(package, path)
    if count > MAX_FILES:
        problems.append(f"{count} files, over NemoClaw's limit of {MAX_FILES}")
    if total > MAX_BYTES:
        problems.append(f"{total} bytes, over NemoClaw's limit of {MAX_BYTES}")

    skills = sorted(package.glob("skills/*/SKILL.md"))
    if not skills:
        problems.append("no skills/*/SKILL.md inside the package: nothing for the top-level file to route to")
    for document in sorted(package.glob("skills/**/*.md")):
        for ref in _REL_REF.findall(document.read_text(encoding="utf-8")):
            resolved = (document.parent / ref).resolve()
            if package.resolve() not in resolved.parents or not resolved.is_file():
                problems.append(f"{document.relative_to(package)}: `{ref}` does not resolve inside the package")
    return problems


# ------------------------------------------------------------------ main ---
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "dist" / "claw"),
                    help="folder the package is built into (default: dist/claw)")
    ap.add_argument("--check", metavar="DIR", help="verify an existing package instead of building one")
    ap.add_argument("--quiet", action="store_true", help="print problems only")
    args = ap.parse_args(argv)

    package = Path(args.check).expanduser() if args.check else build(Path(args.out).expanduser())
    problems = verify(package)
    if problems:
        print(f"{package}: {len(problems)} problem(s) a claw runtime would trip on:", file=sys.stderr)
        for line in problems:
            print(f"  - {line}", file=sys.stderr)
        return 1
    if not args.quiet:
        manifest = {}
        if (package / MARKER).is_file():
            manifest = json.loads((package / MARKER).read_text(encoding="utf-8"))
        print(f"OK: {package}")
        if manifest:
            print(f"  {len(manifest['skills'])} skills, {manifest['files']} files, "
                  f"{manifest['bytes'] // 1024} KiB, bundle {manifest['bundle_version'] or 'unversioned'}")
        print("  no symlinks, hidden paths, shell scripts or escaping links: installs under both runtimes' rules")
        print("next:")
        print(f"  NemoClaw   nemoclaw <sandbox> skill install {package}")
        print(f"  ZeroClaw   zeroclaw skills audit {package}   # then see integrations/zeroclaw/README.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
