# LinkedIn skills in ZeroClaw

Run the bundle in [ZeroClaw](https://github.com/zeroclaw-labs/zeroclaw), the
Rust agent runtime. ZeroClaw audits every skill folder before it loads it,
runs shell commands under a risk profile, and can wrap them in an OS sandbox.
The bundle fits that model: its helpers are plain Python files with no shell
scripts, and every skill works with no network at all.

> **Status.** Written against the ZeroClaw v0.9.0 documentation and source as
> of December 2026. The package builder applies ZeroClaw's audit rules offline
> in this repo's test suite. The commands below were **not run against a live
> ZeroClaw install**. Lines marked *unverified* are read from docs or source,
> not observed. The three open questions are listed at the end.

## What works where

| Setup | Needs | What works |
|---|---|---|
| Default config, no keys | steps 1-2 | every skill in draft-only mode: write, plan, audit, humanize, claim check, carousel and poll scripts, run sheets, memory, the performance log |
| Keys passed through, network reachable | steps 3-4 | publish on approval, read LinkedIn, render images |

Draft-only is a complete setup. The approved text comes back as a copy-paste
block. On macOS with the default sandbox it is also the setup you will get
(see step 4).

## 1. Build the package

ZeroClaw's audit refuses symbolic links and shell scripts, and its loader reads
one `SKILL.md` per skill folder. The repo as cloned has a folder of symbolic
links and many skills, so build the clean single-skill folder first:

```bash
python3 scripts/build_claw_package.py
zeroclaw skills audit dist/claw/linkedin-marketing
```

The first command writes `dist/claw/linkedin-marketing/` and applies the same
rules the audit does (no links, no shell scripts by suffix or shebang, markdown
and TOML under 512 KiB, every markdown link inside the folder). The second is
ZeroClaw's own verdict; it should agree.

## 2. Install the skill

**Into one agent's workspace (recommended).** The files sit inside the
workspace, so the default path rules already let the agent read the references
and run the scripts:

```bash
mkdir -p ~/.zeroclaw/agents/<alias>/workspace/skills
cp -R dist/claw/linkedin-marketing ~/.zeroclaw/agents/<alias>/workspace/skills/
zeroclaw skills list --agent <alias>
```

`<alias>` is your agent's name in `~/.zeroclaw/config.toml`. The folder must
keep the name `linkedin-marketing`.

**As a shared bundle, for several agents.**

```bash
zeroclaw skills bundle add linkedin
zeroclaw skills install dist/claw/linkedin-marketing --bundle linkedin
```

Then list the bundle in each agent's `skill_bundles`. A shared bundle lives in
`~/.zeroclaw/shared/skills/linkedin/`, outside any agent's workspace, so an
agent with `workspace_only = true` also needs that folder in its profile's
`allowed_roots` to read the references and run the scripts (*unverified*).
`config.example.toml` in this folder shows both.

Either way the agent gets one skill, `linkedin-marketing`. ZeroClaw loads the
top-level `SKILL.md` only; that file routes to the seventeen skills inside the
folder, and `references/claw-runtimes.md` tells the agent how to work in a
sandbox. Try it: *"Use the linkedin-marketing skill to check the claims in this
draft: ..."*

What to expect while it runs:

- At the default `supervised` level, each script run is a shell command the
  operator approves. `python3` is on the default allowed-command list; nothing
  else the bundle runs needs adding.
- ZeroClaw blocks inline `python3 -c`. The bundle does not need it: every
  helper is a script file, and library calls go through
  `scripts/lib_call.py` with the arguments in a JSON file.
- With the default `prompt_injection_mode = "full"` the router file is in the
  system prompt. It is about 80 lines; `"compact"` keeps only its description
  and loads it on demand.

## 3. Python packages and keys (only for the network layers)

Skip this section for draft-only use.

**Packages.** The HTTP clients need `requests`; reading keys from a `.env` file
needs `python-dotenv`. ZeroClaw blocks `python3 -m pip install` inside an agent
turn and its docs ask for packages to be installed outside it, so do it
yourself, for the `python3` the agent's shell resolves:

```bash
python3 -m pip install -r dist/claw/linkedin-marketing/requirements.txt
```

Use a virtual environment if your system Python is externally managed, and
start ZeroClaw from it so `python3` resolves there (*unverified* that the
shell tool keeps your `PATH`).

**Keys.** `PUBLORA_API_KEY` (and `LINKEDIN_PLATFORM_ID` when the Publora
account has more than one LinkedIn channel), `APIFY_TOKEN`, `PIXFARO_TOKEN`.
Set only the ones for the layers you want.

ZeroClaw runs shell commands in a minimal environment and never passes names
that look like secrets unless you list them. Export the keys in the
environment ZeroClaw starts in and list them in the profile:

```toml
[risk_profiles.linkedin]
shell_env_passthrough = ["PUBLORA_API_KEY", "LINKEDIN_PLATFORM_ID", "APIFY_TOKEN", "PIXFARO_TOKEN"]
```

Alternatively put a `.env` file (template: `env.example` in the package) in the
agent's workspace; the bundle's own loader reads it when `python-dotenv` is
installed and the command runs from the workspace.

Then ask the agent to run the check, or run it yourself from the workspace:

```bash
python3 skills/linkedin-marketing/scripts/check_config.py
```

It verifies each key against its API and prints which layers are live, without
printing the keys. If a key you set shows as "not set", it did not reach the
subprocess: that is the passthrough, not the bundle.

**What a key in the agent's reach means.** Either route makes the key readable
by the agent's shell. The skills are written never to print or move it, but
that is an instruction. Give this agent its own keys, a Pixfaro key with
generate scope only, a spending limit on Apify, and only the LinkedIn account
it should post to. Leave out any layer you do not need.

## 4. Network and the sandbox

The bundle calls three hosts from Python: `api.publora.com`, `api.apify.com`,
`api.pixfaro.com`. Whether those calls leave the machine depends on the
sandbox backend the agent's risk profile uses, as the ZeroClaw sandboxing docs
describe it:

| Backend | Shell network | Result for this bundle |
|---|---|---|
| Seatbelt (`sandbox-exec`, macOS default) | outbound denied except DNS and localhost | draft-only |
| Bubblewrap | none | draft-only |
| Docker backend / Docker runtime | `none` by default (`[runtime.docker].network`) | draft-only unless you change it |
| Landlock, Firejail | unchanged | network layers work |
| sandbox off for the profile | unchanged | network layers work |

The docs name no per-host allow rule for the shell under Seatbelt or
Bubblewrap. `[http_request].allowed_domains` governs ZeroClaw's own HTTP tool,
which the bundle does not use.

So there is a real choice, and it is yours:

- **Keep the sandbox and stay draft-only.** The agent writes, checks and plans;
  you paste the approved text into LinkedIn. Nothing can be published by
  mistake, and no key is needed. This is what we would run on a laptop.
- **Give one dedicated agent the network.** A separate agent alias with its own
  risk profile, on a backend that leaves the network alone, or with
  `sandbox_enabled = false` on that profile. Turning the sandbox off removes
  OS-level isolation for everything that agent's shell runs, not only for
  these three hosts. Keep its `allowed_commands` narrow (see
  `config.example.toml`), keep it `supervised`, and do not give it other work.

When a request is refused, the skill falls back to the copy-paste block and
says once what was blocked. It is told not to look for another way out.

## 5. Memory

The author's memory (Voice Profile, Story Bank, rubric, approved posts,
performance log) belongs in `linkedin-memory/` inside the agent's workspace,
never in the skill folder, which a reinstall replaces. Check where it lands:

```bash
python3 skills/linkedin-marketing/scripts/memory.py where
```

The first line is `memory: <absolute path>`. If it is not inside the workspace
(the shell's working directory is not documented), export
`LINKEDIN_MEMORY_DIR` with the absolute path you want and add that name to
`shell_env_passthrough`.

Memory holds the author's own posts and rules. It is not in git by default;
keep it that way.

## Updating

```bash
git pull
python3 scripts/build_claw_package.py
zeroclaw skills audit dist/claw/linkedin-marketing
rm -r ~/.zeroclaw/agents/<alias>/workspace/skills/linkedin-marketing
cp -R dist/claw/linkedin-marketing ~/.zeroclaw/agents/<alias>/workspace/skills/
```

Look at the path before the `rm`: it must end in `skills/linkedin-marketing`.
For a bundle install, `zeroclaw skills remove linkedin-marketing --bundle linkedin`
and install again; `skills install` refuses to overwrite an existing skill.
Memory and `.env` are outside the skill folder and are not touched.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| audit: "symlinks are not allowed in installed skills" | you pointed ZeroClaw at the repo, not the built package | run step 1 and use `dist/claw/linkedin-marketing` |
| audit: "script-like files are blocked" | a shell script was added to the package by hand | remove it; do not turn on `skills.allow_scripts` for this bundle, it needs none |
| the skill is not listed for the agent | installed with `skills install` and no `--bundle`, so it went to the global folder agents do not load | use one of the two routes in step 2 |
| "Destination skill already exists" | `skills install` does not overwrite | remove it first (see Updating) |
| `python3 -c ...` is blocked | ZeroClaw blocks inline Python | the agent should be using `scripts/lib_call.py`; `references/claw-runtimes.md` says so |
| publishing stays in manual mode with keys set | the key did not reach the subprocess, `requests` is missing, or the sandbox cut the network | `check_config.py` names which |
| the agent cannot read `references/...` | a shared-bundle install without `allowed_roots` | add the bundle folder to `allowed_roots`, or use the workspace install |

## What was checked and what was not

Checked in this repo, offline (`tests/test_claw_package.py`): the package
builds; it has no symbolic links and no shell scripts by suffix or shebang;
markdown and TOML files are under the audit's size limit; every markdown link
and every relative reference resolves inside the folder; the top-level
frontmatter uses only keys ZeroClaw reads, one `key: value` per line.

Not checked, and worth a minute on your install:

1. Whether variables listed in `shell_env_passthrough` reach a `python3`
   subprocess when their names look like secrets.
2. The shell tool's working directory, which decides where `./linkedin-memory/`
   and `.env` are looked for.
3. Which sandbox backend your build enables by default.

`check_config.py` and `memory.py where` answer the first two directly.

Sources: the ZeroClaw book (`docs/book/src/` in `zeroclaw-labs/zeroclaw`:
`tools/skills.md`, `tools/python-skills.md`, `security/autonomy.md`,
`security/sandboxing.md`, `agents/filesystem.md`) and the runtime source
(`crates/zeroclaw-runtime/src/skills/audit.rs`, `skills/mod.rs`,
`crates/zeroclaw-config/src/skill_bundles.rs`, `policy.rs`).
