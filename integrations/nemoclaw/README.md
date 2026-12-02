# LinkedIn skills in NemoClaw

Run the bundle inside an [NVIDIA NemoClaw](https://github.com/NVIDIA/NemoClaw)
sandbox, with OpenClaw or Hermes as the agent. NemoClaw denies network access by
default, which suits this bundle: every skill drafts, lints and checks claims
offline, and each of the three network layers is a separate preset you add only
if you want it.

> **Status.** Written against the NemoClaw v0 CLI (`0.0.x`) documentation and
> source as of December 2026. The package builder and its checks run offline in
> this repo's test suite. The commands below were **not run against a live
> NemoClaw install**. Lines marked *unverified* are read from source, not
> observed; check them with `--help` and `--dry-run` before relying on them.

## What you get at each step

| After step | Network policy added | Secrets in the sandbox | What works |
|---|---|---|---|
| 1-2 | none | none | every skill in draft-only mode: write, plan, audit, humanize, claim check, carousel and poll scripts, run sheets, memory, the performance log |
| 3 | `pypi` (to install two packages) | none | the same, plus the library is ready for the layers below |
| 4 | one preset per layer you choose | that layer's key | publish on approval (Publora), read LinkedIn (Apify), render images (Pixfaro) |

Stopping after step 2 is a complete setup. The approved text comes back as a
copy-paste block.

## 1. Build the package

NemoClaw installs one skill folder and refuses symbolic links, hidden files and
unusual file names. The repo as cloned has all three, so build the clean folder
first, on the host:

```bash
python3 scripts/build_claw_package.py
```

It writes `dist/claw/linkedin-marketing/` and checks it against NemoClaw's
install rules (name, 1024 files, 64 MiB, no links, no hidden paths). A filled
Voice Profile or Story Bank is never copied; the blank templates are.

## 2. Install the skill

```bash
nemoclaw <sandbox> skill install dist/claw/linkedin-marketing
nemoclaw <sandbox> skill list
```

- With OpenClaw, NemoClaw hands the folder to `openclaw skills install --force`,
  so running the same command again updates the skill in place. The skills root
  is `/sandbox/.openclaw/workspace/skills`.
- With Hermes, the folder is placed under `/sandbox/.hermes/skills`, and an
  existing skill is refused. Update with
  `nemoclaw <sandbox> skill remove linkedin-marketing`, then install again.
- *Unverified:* the source shows two spellings of the command
  (`nemoclaw <sandbox> skill install <path>` in the printed help,
  `install <name> <path>` in the command definition). If the first is rejected,
  run `nemoclaw <sandbox> skill --help`.
- *Unverified:* whether the agent needs a new session to see the skill. NemoClaw
  leaves discovery to the agent. If it does not appear, start a new session or
  run `nemoclaw <sandbox> gateway restart`.

The agent now has one skill, `linkedin-marketing`. Its top-level file routes to
the seventeen skills inside the folder, and `references/claw-runtimes.md` tells
the agent how to behave in a sandbox. Try it: *"Use the linkedin-marketing skill
to check the claims in this draft: ..."*

## 3. Python packages (only if you want a network layer)

The sandbox image has Python 3 and `venv`. The bundle's HTTP clients need
`requests`, and reading keys from a file needs `python-dotenv`. Skip this step
for draft-only use.

```bash
nemoclaw <sandbox> policy add pypi --dry-run
nemoclaw <sandbox> policy add pypi --yes
nemoclaw <sandbox> exec -- python3 -m venv /sandbox/.venv
nemoclaw <sandbox> exec -- /sandbox/.venv/bin/pip install -r /sandbox/.openclaw/workspace/skills/linkedin-marketing/requirements.txt
nemoclaw <sandbox> policy remove pypi --yes     # optional: close PyPI again
```

The Balanced policy tier already includes `pypi`; `policy list` shows what is
active. For Hermes, replace the path with
`/sandbox/.hermes/skills/linkedin-marketing/requirements.txt`. The agent is told
to use `/sandbox/.venv/bin/python` when it exists.

## 4. Network layers, one at a time

Three preset files, one per layer, in `integrations/nemoclaw/presets/`:

| Preset | Host | Methods | Turn it on when | Cost of turning it on |
|---|---|---|---|---|
| `linkedin-publora.yaml` | `api.publora.com` | GET, POST, DELETE under `/api/v1/` | the sandbox should publish approved drafts | the agent can post to the connected LinkedIn account |
| `linkedin-apify.yaml` | `api.apify.com` | GET, POST under `/v2/` | the sandbox should read posts and threads | text written by strangers enters the sandbox; Apify credit is spent |
| `linkedin-pixfaro.yaml` | `api.pixfaro.com` | GET, POST under `/v1/` | the sandbox should render slides and cards | each render is billed |

Preview, then apply only the ones you want:

```bash
nemoclaw <sandbox> policy add --from-file integrations/nemoclaw/presets/linkedin-publora.yaml --dry-run
nemoclaw <sandbox> policy add --from-file integrations/nemoclaw/presets/linkedin-publora.yaml --yes
```

`policy add --from-dir integrations/nemoclaw/presets/ --yes` applies all three;
it runs in alphabetical order and stops at the first failure without rolling
back. Remove one with `nemoclaw <sandbox> policy remove linkedin-publora --yes`.

Things to know about these presets:

- They are **custom presets**. NemoClaw's maintainers have not reviewed these
  hosts; you are the reviewer. Each file is short and says which library file it
  mirrors.
- Each one authorises only Python (`/usr/bin/python3*`,
  `/usr/local/bin/python3*`, `/sandbox/.venv/bin/python*`). NemoClaw matches the
  process that opens the connection; if a request is still denied, run
  `openshell term`, read the executable path it reports, and add that path to
  the preset's `binaries`.
- Dynamic policy changes live in the running sandbox. `rebuild` carries them
  forward; a recreated sandbox needs them added again.
- There is deliberately **no preset for the humanizer's detector tester**. It
  sends draft text to third-party detector sites, which is the opposite of what
  a sandbox is for. Add hosts for it yourself only if you have decided that
  trade.

## 5. Keys

Each layer needs its key: `PUBLORA_API_KEY` (and `LINKEDIN_PLATFORM_ID` when the
Publora account has more than one LinkedIn channel), `APIFY_TOKEN`,
`PIXFARO_TOKEN`. The package ships the template as `env.example`.

NemoClaw's credential store substitutes secrets at the network edge for its
built-in providers. Its documentation describes no way to do that for an
arbitrary key and host, and `exec` has no environment flag. So the route that
works is a `.env` file in the agent's workspace:

```bash
cp dist/claw/linkedin-marketing/env.example ./linkedin.env    # fill in only the keys for the layers you enabled
nemoclaw <sandbox> upload ./linkedin.env /sandbox/.openclaw/workspace/
nemoclaw <sandbox> exec -- mv /sandbox/.openclaw/workspace/linkedin.env /sandbox/.openclaw/workspace/.env
nemoclaw <sandbox> exec --workdir /sandbox/.openclaw/workspace -- /sandbox/.venv/bin/python skills/linkedin-marketing/scripts/check_config.py
rm ./linkedin.env
```

`check_config.py` verifies each key against its API and prints which layers are
live, without printing the keys.

**Be clear about what this means.** A key in the workspace is readable by the
agent. The skills are written never to print or move it, and the presets mean
it can only be sent to its own API host, but that is an instruction and an
egress rule, not isolation. Reduce the exposure where the provider allows it:

- give the sandbox its own keys, not the ones you use elsewhere;
- use a Pixfaro key with generate scope only (logo upload needs a full-scope
  key; do that once from the host);
- set a spending limit on the Apify account;
- connect only the LinkedIn account this agent should post to;
- leave out any layer you do not need. No preset and no key is the only setup
  with nothing to leak.

If NemoClaw adds a supported way to inject a custom secret at the proxy, prefer
it over the file.

## 6. Memory and backups

The author's memory (Voice Profile, Story Bank, rubric, approved posts,
performance log) is written to `linkedin-memory/` in the agent's workspace,
never into the skill folder. Workspace files survive a restart and are deleted
by `destroy`. Back up before destroying or rebuilding from scratch:

```bash
nemoclaw <sandbox> download /sandbox/.openclaw/workspace/linkedin-memory ./linkedin-memory-backup
nemoclaw <sandbox> upload ./linkedin-memory-backup/ /sandbox/.openclaw/workspace/linkedin-memory/
```

Memory holds the author's own posts and rules. Keep the backup private.

## Updating

```bash
git pull
python3 scripts/build_claw_package.py
nemoclaw <sandbox> skill install dist/claw/linkedin-marketing
```

With Hermes, remove the skill first (step 2). Memory and `.env` are outside the
skill folder and are not touched. Re-run step 3 only if `requirements.txt`
changed.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| "Skill contains an unsafe, symbolic-link, or special path" | you pointed `skill install` at the repo, not the built package | run step 1 and install `dist/claw/linkedin-marketing` |
| "Skipping hidden paths: ..." | a hidden file in the source | harmless for the built package, which has none; rebuild if you copied files in by hand |
| the agent drafts but says publishing is in manual mode | no key, no `requests`, or no Publora preset | run `check_config.py` as in step 5; it names which |
| a request is denied although the preset is applied | the connecting binary is not in the preset | `openshell term`, then add the reported path under `binaries` |
| the agent tries `curl` or another route after a denial | it should not | `references/claw-runtimes.md` tells it to fall back to the copy-paste block; report it as a bug if it does not |
| keys set but "token set but not loaded" | `python-dotenv` missing, or `.env` is not in the folder the command ran from | step 3, and run from `/sandbox/.openclaw/workspace` |

## What was checked and what was not

Checked in this repo, offline (`tests/test_claw_package.py`): the package builds;
it contains no symbolic links, hidden paths, shell scripts or unsafe file names;
it stays inside the file and size limits; every relative reference inside it
resolves; the preset hosts, path prefixes and methods match what the three
library clients actually call.

Not checked: any command above against a running NemoClaw, the final location
OpenClaw gives the skill, and whether a session restart is needed.

Sources: the NemoClaw documentation at `docs.nvidia.com/nemoclaw` (network
policy, custom presets, state transfer, credential storage) and the
`NVIDIA/NemoClaw` repository (`src/lib/skill-install.ts`, `src/lib/skill-name.ts`,
the agent manifests, `Dockerfile.base`, `nemoclaw-blueprint/policies/`).
