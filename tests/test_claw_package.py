"""The NemoClaw / ZeroClaw package, its network presets, and the file-based caller.

Neither runtime is installed where these tests run, so nothing here proves an
install works. What it does prove is everything that can be checked from the
runtimes' published rules: the built folder has no symbolic links, hidden
paths or shell scripts; the checker notices when one is added; the network
presets name exactly the hosts, paths and methods the three clients call; and
`scripts/lib_call.py` cannot publish without `--approved`.

The publish path is exercised with `lib.publish` replaced by a recording stub.
No request leaves the machine.

Offline. No credentials, no network.
"""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile
import unittest
from urllib.parse import urlparse

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PRESETS = ROOT / "integrations" / "nemoclaw" / "presets"
SKILLS = sorted(d.name for d in (ROOT / "skills").iterdir() if (d / "SKILL.md").is_file())
NUMBER_WORDS = {12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen",
                17: "seventeen", 18: "eighteen", 19: "nineteen", 20: "twenty"}


def load(name):
    spec = importlib.util.spec_from_file_location(f"{name}_under_test", ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


builder = load("build_claw_package")
lib_call = load("lib_call")


class BuiltPackage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.package = builder.build(pathlib.Path(cls._tmp.name))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def copy(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        dest = pathlib.Path(tmp.name) / self.package.name
        shutil.copytree(self.package, dest)
        return dest

    def test_it_passes_both_runtimes_install_rules(self):
        self.assertEqual(builder.verify(self.package), [])

    def test_the_folder_is_named_by_the_frontmatter(self):
        self.assertEqual(self.package.name, builder.frontmatter(ROOT / "SKILL.md")["name"])
        self.assertEqual(self.package.name, "linkedin-marketing")

    def test_every_skill_travels(self):
        manifest = json.loads((self.package / builder.MARKER).read_text(encoding="utf-8"))
        self.assertEqual(manifest["skills"], SKILLS)
        self.assertEqual(manifest["files"], sum(1 for p in self.package.rglob("*") if p.is_file()))
        for skill in SKILLS:
            self.assertTrue((self.package / "skills" / skill / "SKILL.md").is_file(), skill)

    def test_what_a_runtime_needs_is_there(self):
        for rel in ("SKILL.md", "references/voice-rules.md", "references/operating-rules.md",
                    "references/claw-runtimes.md", "lib/__init__.py", "lib/claims.py", "scripts/memory.py",
                    "scripts/lib_call.py", "scripts/claims.py", "scripts/format_lint.py",
                    "scripts/performance.py", "scripts/check_config.py", "memory.example/rubric.md",
                    "memory.example/performance.md", "requirements.txt", "LICENSE", "env.example",
                    "integrations/nemoclaw/README.md", "integrations/zeroclaw/README.md"):
            self.assertTrue((self.package / rel).is_file(), f"{rel} is missing from the package")

    def test_what_must_stay_behind_does(self):
        for rel in ("tests", "evals", "assets", ".git", ".claude", ".claude-plugin", ".codex-plugin",
                    ".codex-marketplace", ".env", ".env.example", "testing", "dist", "linkedin-memory", "memory"):
            self.assertFalse((self.package / rel).exists(), f"{rel} must not be in the package")
        for script in builder.NOT_PACKAGED:
            self.assertTrue((ROOT / "scripts" / script).is_file(), f"NOT_PACKAGED names a script that is gone: {script}")
            self.assertFalse((self.package / "scripts" / script).exists(), script)
        self.assertEqual([p for p in self.package.rglob("__pycache__")], [])

    def test_the_stdin_approval_script_is_not_shipped_to_agents(self):
        """post_comment.py asks `Post? [yes/no]` on stdin. In a sandbox the
        agent is the one at stdin, so the prompt would be self-approval."""
        self.assertIn("input(", (ROOT / "scripts" / "post_comment.py").read_text(encoding="utf-8"))
        self.assertIn("post_comment.py", builder.NOT_PACKAGED)

    def test_personal_templates_are_blank(self):
        for rel in builder.PERSONAL:
            self.assertIsNone(builder.FILLED.search((self.package / rel).read_text(encoding="utf-8")), rel)
        tracked = builder._git("ls-files", "memory.example")
        if not tracked:
            self.skipTest("not a git clone")
        self.assertEqual(sorted(str(p.relative_to(self.package)) for p in (self.package / "memory.example").rglob("*")
                                if p.is_file()), sorted(tracked.split()))

    def test_memory_added_in_place_never_reaches_the_package(self):
        """Someone fills memory.example/ where it stands: edits the rubric,
        drops a real post into gold/. Only what git has staged may travel."""
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            repo, dest = pathlib.Path(tmp) / "repo", pathlib.Path(tmp) / "package"
            (repo / "memory.example" / "gold").mkdir(parents=True)
            (repo / "memory.example" / "rubric.md").write_text("# Rubric\n\n(blank)\n", encoding="utf-8")
            (repo / "memory.example" / "gold" / "README.md").write_text("Put posts here.\n", encoding="utf-8")
            try:
                subprocess.run(["git", "init", "-q"], cwd=repo, check=True, capture_output=True)
                subprocess.run(["git", "add", "memory.example"], cwd=repo, check=True, capture_output=True)
            except (OSError, subprocess.CalledProcessError):
                self.skipTest("git is not available")
            (repo / "memory.example" / "rubric.md").write_text("# Rubric\n\nR-001 never open on a question\n",
                                                               encoding="utf-8")
            (repo / "memory.example" / "gold" / "my-best-post.md").write_text("We lost the Acme deal.\n",
                                                                              encoding="utf-8")
            (repo / "memory.example" / "rubric-pending.md").write_text("P-001\n", encoding="utf-8")
            shutil.copytree(repo / "memory.example", dest / "memory.example")     # what the plain copy did
            builder._memory_template(dest, root=repo)
            self.assertEqual(sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()),
                             ["memory.example/gold/README.md", "memory.example/rubric.md"])
            self.assertEqual((dest / "memory.example" / "rubric.md").read_text(encoding="utf-8"),
                             "# Rubric\n\n(blank)\n")

    def test_the_router_names_every_skill(self):
        router = (self.package / "SKILL.md").read_text(encoding="utf-8")
        for skill in SKILLS:
            self.assertIn(f"`{skill}`", router, f"the top-level SKILL.md never routes to {skill}")
        self.assertIn("references/claw-runtimes.md", router)

    def test_the_router_frontmatter_is_flat(self):
        """ZeroClaw splits every frontmatter line at the first colon, indented
        or not, so a nested block would overwrite top-level fields."""
        block = re.match(r"\A---\n(.*?)\n---\n", (ROOT / "SKILL.md").read_text(encoding="utf-8"), re.S).group(1)
        for line in block.splitlines():
            self.assertFalse(line[:1].isspace(), line)
        self.assertLessEqual(set(builder.frontmatter(ROOT / "SKILL.md")), set(builder.ZEROCLAW_KEYS))

    def test_scripts_run_from_inside_the_package(self):
        import subprocess

        with tempfile.TemporaryDirectory() as cwd:
            run = subprocess.run([sys.executable, str(self.package / "scripts" / "memory.py"), "where"],
                                 capture_output=True, encoding="utf-8", cwd=cwd,
                                 env={k: v for k, v in os.environ.items()
                                      if k not in ("LINKEDIN_MEMORY_DIR", "CLAUDE_PLUGIN_DATA")})
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertIn("memory: ", run.stdout + run.stderr)
            self.assertNotIn(str(self.package), (run.stdout + run.stderr).splitlines()[0],
                             "memory must resolve to the working folder, never into the installed skill")
            lint = subprocess.run([sys.executable, str(self.package / "scripts" / "claims.py"), "--draft", "-",
                                   "--no-memory"], input="We grew 47%.", capture_output=True, encoding="utf-8", cwd=cwd)
            self.assertEqual(lint.returncode, 1)
        shutil.rmtree(self.package / "lib" / "__pycache__", ignore_errors=True)
        shutil.rmtree(self.package / "scripts" / "__pycache__", ignore_errors=True)

    # --- the checker has to be able to fail --------------------------------
    def test_a_symbolic_link_is_caught(self):
        package = self.copy()
        try:
            os.symlink(package / "LICENSE", package / "skills" / "link.md")
        except (OSError, NotImplementedError):
            self.skipTest("cannot create symlinks here")
        self.assertTrue(any("symbolic link" in p for p in builder.verify(package)))

    def test_a_hidden_path_is_caught(self):
        package = self.copy()
        (package / ".env").write_text("PUBLORA_API_KEY=x\n", encoding="utf-8")
        self.assertTrue(any(".env: hidden path" in p for p in builder.verify(package)))

    def test_shell_scripts_are_caught_by_suffix_and_by_shebang(self):
        package = self.copy()
        (package / "scripts" / "setup.sh").write_text("echo hi\n", encoding="utf-8")
        (package / "scripts" / "tool").write_text("#!/usr/bin/env bash\necho hi\n", encoding="utf-8")
        problems = [p for p in builder.verify(package) if "shell script" in p]
        self.assertEqual(len(problems), 2, problems)

    def test_python_files_are_not_mistaken_for_shell_scripts(self):
        self.assertFalse(builder._shell_shebang(ROOT / "scripts" / "memory.py"))

    def test_an_unsafe_file_name_is_caught(self):
        package = self.copy()
        (package / "references" / "my notes.md").write_text("x\n", encoding="utf-8")
        self.assertTrue(any("characters outside" in p for p in builder.verify(package)))

    def test_links_that_leave_the_package_or_dangle_are_caught(self):
        package = self.copy()
        (package / "references" / "bad.md").write_text(
            "[out](../../outside.md) [gone](missing.md) [abs](/etc/passwd.md) [js](javascript:alert.md) "
            "[ok](voice-rules.md) [web](https://example.com/a.md)\n", encoding="utf-8")
        (package.parent / "outside.md").write_text("x\n", encoding="utf-8")
        found = "\n".join(p for p in builder.verify(package) if "bad.md" in p)
        for needle in ("escapes the package", "missing file", "absolute path", "javascript: scheme"):
            self.assertIn(needle, found)
        self.assertEqual(found.count("bad.md"), 4, found)

    def test_an_oversized_markdown_file_is_caught(self):
        package = self.copy()
        (package / "references" / "huge.md").write_text("x" * (builder.MAX_TEXT_BYTES + 1), encoding="utf-8")
        self.assertTrue(any("audit limit" in p for p in builder.verify(package)))

    def test_nested_frontmatter_and_a_renamed_folder_are_caught(self):
        package = self.copy()
        skill = package / "SKILL.md"
        skill.write_text(skill.read_text(encoding="utf-8").replace(
            "\n---\n", "\nmetadata:\n  author: someone\n---\n", 1), encoding="utf-8")
        problems = builder.verify(package)
        self.assertTrue(any("not a plain `key: value`" in p for p in problems), problems)
        renamed = package.parent / "linkedin"
        package.rename(renamed)
        self.assertTrue(any("must match" in p for p in builder.verify(renamed)))

    def test_a_broken_relative_reference_in_a_skill_is_caught(self):
        package = self.copy()
        (package / "references" / "voice-rules.md").unlink()
        self.assertTrue(any("`../../references/voice-rules.md` does not resolve" in p
                            for p in builder.verify(package)))

    def test_it_will_not_delete_a_folder_it_did_not_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            theirs = pathlib.Path(tmp) / "linkedin-marketing"
            theirs.mkdir()
            (theirs / "keep.txt").write_text("mine\n", encoding="utf-8")
            with self.assertRaises(SystemExit):
                builder.build(pathlib.Path(tmp))
            self.assertTrue((theirs / "keep.txt").is_file())

    def test_a_rebuild_replaces_its_own_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = builder.build(pathlib.Path(tmp))
            (first / "stale.txt").write_text("old\n", encoding="utf-8")
            second = builder.build(pathlib.Path(tmp))
            self.assertFalse((second / "stale.txt").exists())

    def test_the_limits_are_the_documented_ones(self):
        self.assertEqual((builder.MAX_FILES, builder.MAX_BYTES), (1024, 64 * 1024 * 1024))
        self.assertEqual(builder.MAX_TEXT_BYTES, 512 * 1024)
        self.assertIsNotNone(builder.NAME.match("linkedin-marketing"))
        self.assertIsNone(builder.NAME.match("linkedin marketing"))
        self.assertIsNone(builder.NAME.match("x" * 65))

    def test_build_output_is_gitignored(self):
        self.assertRegex((ROOT / ".gitignore").read_text(encoding="utf-8"), r"(?m)^dist/$")


class NetworkPresets(unittest.TestCase):
    """Deny-by-default only helps if the allow list is exactly what the code
    calls. A preset wider than the client is a hole; narrower, and publishing
    fails in a way that looks like a bug in the skill."""

    CLIENTS = {"linkedin-publora": "publora_client.py", "linkedin-apify": "apify_client.py",
               "linkedin-pixfaro": "pixfaro_client.py"}

    @staticmethod
    def parse(path):
        text = path.read_text(encoding="utf-8")
        body = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
        return {
            "name": re.search(r"^preset:\n\s+name:\s*(\S+)", body, re.M).group(1),
            "policy_keys": re.findall(r"^  (\S+):\n    name:\s*(\S+)", body, re.M),
            "hosts": re.findall(r"^\s*- host:\s*(\S+)", body, re.M),
            "ports": re.findall(r"^\s*port:\s*(\S+)", body, re.M),
            "protocols": re.findall(r"^\s*protocol:\s*(\S+)", body, re.M),
            "enforcement": re.findall(r"^\s*enforcement:\s*(\S+)", body, re.M),
            "rules": re.findall(r"allow:\s*\{\s*method:\s*(\S+?),\s*path:\s*\"([^\"]+)\"\s*\}", body),
            "binaries": re.findall(r"^\s*- \{ path: (\S+) \}", body, re.M),
            "keys": set(re.findall(r"^\s*-?\s*([a-z_]+):", body, re.M)),
        }

    def client(self, preset):
        source = (ROOT / "lib" / self.CLIENTS[preset]).read_text(encoding="utf-8")
        base = urlparse(re.search(r'BASE_URL\s*=\s*"([^"]+)"', source).group(1))
        used = {m.upper() for m in re.findall(r"_session\.(get|post|put|patch|delete)\(", source)}
        return base, used

    def test_there_is_one_preset_per_client_and_no_other(self):
        self.assertEqual(sorted(p.stem for p in PRESETS.glob("*.yaml")), sorted(self.CLIENTS))
        self.assertEqual([p.name for p in PRESETS.iterdir() if p.suffix != ".yaml"], [])

    def test_each_preset_is_exactly_its_clients_host_and_path(self):
        for path in sorted(PRESETS.glob("*.yaml")):
            preset = self.parse(path)
            base, used = self.client(path.stem)
            with self.subTest(preset=path.stem):
                self.assertEqual(preset["name"], path.stem)
                self.assertEqual(preset["policy_keys"], [(path.stem, path.stem)])
                self.assertRegex(preset["name"], r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$", "RFC 1123 label")
                self.assertEqual(preset["hosts"], [base.hostname], "one host, the client's")
                self.assertEqual(base.scheme, "https")
                self.assertEqual((preset["ports"], preset["protocols"], preset["enforcement"]),
                                 (["443"], ["rest"], ["enforce"]))
                prefix = base.path.rstrip("/") + "/**"
                self.assertEqual({p for _, p in preset["rules"]}, {prefix},
                                 "every rule is scoped to the client's API prefix, not the whole host")
                allowed = {m for m, _ in preset["rules"]}
                self.assertLessEqual(used, allowed, f"the client uses {sorted(used - allowed)} and the preset denies it")
                self.assertLessEqual(allowed, used | {"GET"}, "the preset allows a method no client code uses")
                self.assertNotIn("*", allowed)

    def test_only_python_may_use_these_hosts(self):
        for path in PRESETS.glob("*.yaml"):
            binaries = self.parse(path)["binaries"]
            self.assertTrue(binaries, "an endpoint with no binary authorises no process")
            for binary in binaries:
                self.assertRegex(binary, r"^/(usr/bin|usr/local/bin|sandbox/\.venv/bin)/python3?\*$", binary)

    def test_no_wildcards_and_no_rejected_keys(self):
        for path in PRESETS.glob("*.yaml"):
            preset = self.parse(path)
            for host in preset["hosts"]:
                self.assertNotIn("*", host)
                self.assertNotIn(host, ("0.0.0.0", "::"))
            self.assertEqual(preset["keys"] & {"allowed_ips", "access", "tls"}, set(),
                             "custom presets must not use keys NemoClaw rejects or that widen the rule")

    def test_the_detector_tester_has_no_preset(self):
        """It posts drafts to third-party detector sites. Leaving it without
        egress is the design; this fails if someone adds a preset for it."""
        tool = (ROOT / "skills" / "linkedin-humanizer" / "scripts" / "test_detectors.py").read_text(encoding="utf-8")
        detector_hosts = {urlparse(u).hostname for u in re.findall(r"https?://[A-Za-z0-9./_-]+", tool)}
        preset_hosts = {h for p in PRESETS.glob("*.yaml") for h in self.parse(p)["hosts"]}
        self.assertEqual(preset_hosts & detector_hosts, set())
        self.assertEqual(len(preset_hosts), 3)

    def test_the_guide_describes_the_presets_that_exist(self):
        guide = (ROOT / "integrations" / "nemoclaw" / "README.md").read_text(encoding="utf-8")
        for path in PRESETS.glob("*.yaml"):
            preset = self.parse(path)
            self.assertIn(f"`{path.name}`", guide)
            self.assertIn(f"`{preset['hosts'][0]}`", guide)
        self.assertIn("not run against a live", guide)
        self.assertIn("no preset for the humanizer's detector tester", guide.replace("**", ""))


class Guides(unittest.TestCase):
    def test_the_zeroclaw_config_fragment_is_valid_toml(self):
        try:
            import tomllib
        except ImportError:                       # Python 3.10
            self.skipTest("tomllib needs Python 3.11")
        data = tomllib.loads((ROOT / "integrations" / "zeroclaw" / "config.example.toml").read_text(encoding="utf-8"))
        profile = data["risk_profiles"]["linkedin"]
        self.assertEqual(profile["level"], "supervised")
        self.assertIs(profile["workspace_only"], True)
        self.assertEqual(profile["shell_env_passthrough"], [], "no key is passed through by default")
        self.assertNotIn("sandbox_enabled", profile, "the fragment must not switch the sandbox off by default")
        self.assertNotIn("skills", data, "the bundle needs no [skills] change, least of all allow_scripts")

    def test_both_guides_say_what_was_not_verified(self):
        for runtime in ("nemoclaw", "zeroclaw"):
            guide = (ROOT / "integrations" / runtime / "README.md").read_text(encoding="utf-8")
            self.assertIn("not run against a live", guide.replace("**", ""), runtime)
            self.assertIn("What was checked and what was not", guide)
            self.assertIn("dist/claw/linkedin-marketing", guide)
            self.assertIn("scripts/build_claw_package.py", guide)

    def test_the_skill_count_is_the_same_everywhere_it_is_stated(self):
        count = len(SKILLS)
        word = NUMBER_WORDS[count]
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        heading = re.search(r"^## The (\d+) skills$", readme, re.M)
        self.assertEqual(int(heading.group(1)), count)
        table = readme.split(heading.group(0), 1)[1].split("\n## ", 1)[0]
        self.assertEqual(len(re.findall(r"^\| \*\*", table, re.M)), count, "README skill table rows")
        self.assertRegex((ROOT / "SKILL.md").read_text(encoding="utf-8"), rf"A bundle of {count} focused skills")
        for runtime in ("nemoclaw", "zeroclaw"):
            self.assertIn(f"the\n{word} skills", (ROOT / "integrations" / runtime / "README.md")
                          .read_text(encoding="utf-8").replace(f"the {word} skills", f"the\n{word} skills"))
        for conventions in ("CLAUDE.md", "AGENTS.md"):
            text = (ROOT / conventions).read_text(encoding="utf-8")
            self.assertIn(f"**Exactly {count} skills.**", text)
            self.assertIn(f"# must equal {count}", text)

    def test_the_agent_guide_keeps_its_two_hard_lines(self):
        guide = (ROOT / "references" / "claw-runtimes.md").read_text(encoding="utf-8")
        self.assertIn("Do not route around it", guide)
        self.assertIn("A sandbox is not an approval", guide)
        self.assertIn("scripts/lib_call.py", guide)
        for host in ("api.publora.com", "api.apify.com", "api.pixfaro.com"):
            self.assertIn(host, guide)


class CallFromAFile(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self._tmp.name)
        self.addCleanup(self._tmp.cleanup)
        self.sent = []

    def call(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = lib_call.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def spec(self, payload, name="call.json"):
        path = self.dir / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return str(path)

    def stub_publish(self):
        import lib

        def publish(*args, **kwargs):             # a real function: the caller lists functions only
            self.sent.append((args, kwargs))
            return {"mode": "stub"}

        original = lib.publish
        lib.publish = publish
        self.addCleanup(setattr, lib, "publish", original)

    def comment_call(self):
        (self.dir / "comment.txt").write_text("It's the footnote, not a sequel.\n\nSource: \"Q3 invoices\".\n",
                                              encoding="utf-8")
        return self.spec({"args": ["comment"], "kwargs": {
            "draft_text": {"@file": "comment.txt"},
            "target_url": "https://www.linkedin.com/feed/update/urn:li:activity:7320867199693246465/",
            "post_urn": "urn:li:activity:7320867199693246465"}})

    def test_it_lists_functions_and_marks_the_public_ones(self):
        code, out, _ = self.call("list")
        self.assertEqual(code, 0)
        lines = out.splitlines()
        for name in lib_call.PUBLIC:
            self.assertIn(f"{name}   (needs --approved)", lines)
        self.assertIn("parse_linkedin_url", lines)
        self.assertIn("ApifyClient.fetch_post_comments", lines)
        self.assertEqual([l for l in lines if "PubloraClient" in l or "PixfaroClient" in l], [])

    def test_everything_that_changes_a_public_account_is_gated(self):
        import lib

        outward = {name for name in lib.__all__ if name in ("publish", "unpublish", "repost")}
        self.assertEqual(outward, set(lib_call.PUBLIC))

    def test_without_approved_it_previews_and_sends_nothing(self):
        self.stub_publish()
        code, out, _ = self.call("publish", "--args-file", self.comment_call())
        self.assertEqual(code, 3)
        self.assertEqual(self.sent, [], "publish ran without --approved")
        preview = json.loads(out)
        self.assertTrue(preview["preview"])
        self.assertEqual(preview["kwargs"]["draft_text"], "It's the footnote, not a sequel.\n\nSource: \"Q3 invoices\".")

    def test_with_approved_the_draft_is_sent_exactly_as_written(self):
        self.stub_publish()
        code, out, _ = self.call("publish", "--args-file", self.comment_call(), "--approved")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {"mode": "stub"})
        self.assertEqual(len(self.sent), 1)
        args, kwargs = self.sent[0]
        self.assertEqual(args, ("comment",))
        self.assertEqual(kwargs["draft_text"], "It's the footnote, not a sequel.\n\nSource: \"Q3 invoices\".")
        self.assertEqual(kwargs["post_urn"], "urn:li:activity:7320867199693246465")

    def test_unpublish_and_repost_are_gated_the_same_way(self):
        for name in ("unpublish", "repost"):
            code, out, _ = self.call(name, "--args-file", self.spec({"kwargs": {}}, f"{name}.json"))
            self.assertEqual(code, 3, name)
            self.assertTrue(json.loads(out)["preview"])

    def test_a_read_only_function_needs_no_flag(self):
        code, out, _ = self.call("parse_linkedin_url", "--args-file", self.spec(
            {"args": ["https://www.linkedin.com/feed/update/urn:li:activity:7320867199693246465/"]}))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["post_urn"], "urn:li:activity:7320867199693246465")

    def test_only_exported_functions_and_named_read_methods_can_be_called(self):
        for name in ("PubloraClient", "ApifyClient", "ApifyClient.__init__", "ApifyClient._run", "os.system",
                     "memory", "load_env", "__import__"):
            code, _, err = self.call(name)
            self.assertEqual(code, 2, name)
            self.assertIn("lib has no function", err)

    def test_the_named_read_methods_exist_on_the_client(self):
        from lib.apify_client import ApifyClient

        for method in lib_call.READ_METHODS:
            self.assertTrue(callable(getattr(ApifyClient, method, None)), method)

    def test_bad_argument_files_are_usage_errors(self):
        for payload in ("not json", '["a list"]', '{"args": "x"}', '{"kwargs": [], "args": []}',
                        '{"args": [], "extra": 1}'):
            path = self.dir / "bad.json"
            path.write_text(payload, encoding="utf-8")
            self.assertEqual(self.call("parse_linkedin_url", "--args-file", str(path))[0], 2, payload)
        self.assertEqual(self.call("parse_linkedin_url", "--args-file", str(self.dir / "missing.json"))[0], 2)
        missing_file = self.spec({"args": [{"@file": "nope.txt"}]})
        self.assertEqual(self.call("parse_linkedin_url", "--args-file", missing_file)[0], 2)

    def test_a_failing_call_is_reported_once_and_never_retried(self):
        import lib

        calls = []

        def active_backend():
            calls.append(1)
            raise RuntimeError("boom")

        original = lib.active_backend
        lib.active_backend = active_backend
        self.addCleanup(setattr, lib, "active_backend", original)
        code, out, _ = self.call("active_backend")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out), {"error": "RuntimeError", "message": "boom"})
        self.assertEqual(len(calls), 1)

    def test_the_operating_rules_point_at_it(self):
        rules = (ROOT / "references" / "operating-rules.md").read_text(encoding="utf-8")
        self.assertIn("scripts/lib_call.py", rules)
        self.assertIn("--approved", rules)


if __name__ == "__main__":
    unittest.main()
