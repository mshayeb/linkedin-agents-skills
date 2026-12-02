<p align="center">
  <img src="assets/linkedin-skills-hero.png" alt="A cartoon robot holding a giant pencil beside a checked post, a poll, a chart and a rocket: LinkedIn skills for Claude Code, Codex, NemoClaw and ZeroClaw. Open source, MIT licensed." width="900" />
</p>


**Claude skills for LinkedIn.** 17 Claude Code and Codex skills that write LinkedIn posts, carousels, polls, comments, and replies in your voice. They draft content, strip AI tells, check every number against your own notes, and wait for your approval before anything gets published. Also installable in NemoClaw and ZeroClaw sandboxes. No coding required.

## Install

Pick whichever way you use Claude Code or Codex:

### Codex CLI

```bash
codex plugin marketplace add mshayeb/linkedin-agents-skills
codex plugin add linkedin-skills@linkedin-skills
```

To test a local clone before publishing changes:

```bash
git clone https://github.com/mshayeb/linkedin-agents-skills.git
cd linkedin-agents-skills
codex plugin marketplace add .
codex plugin add linkedin-skills@linkedin-skills
```

### claude.ai (web)

1. Open [claude.ai](https://claude.ai) and click **Customize** in the sidebar
2. Open the **Plugins** tab
3. Click **Add**
4. Choose **Add marketplace** → **Add from a repository**
5. Paste `mshayeb/linkedin-agents-skills` there and sync
6. Find the plugin under **Discover**, then click **Add**
7. Done. The skills activate automatically when you ask about LinkedIn.

> Note: Skills/Plugins require a paid Claude plan (Pro, Max, Team, or Enterprise) with code execution enabled.

### Claude Desktop (Mac / Windows)

1. Open Claude Desktop
2. Click **Customize** in the left sidebar, then open the **Plugins** tab
3. Click the **Add** dropdown at the top right and choose **Add marketplace**
4. Select **Add from a repository**, paste `mshayeb/linkedin-agents-skills`, and sync
5. Switch to the **Discover** tab and find the plugin in the list
6. Click the **+** on the plugin card to install it
7. Switch back to **Yours** to confirm it is listed and enabled
8. Done. Start a new conversation and ask Claude to write a LinkedIn post.

> The tab switch in steps 5 and 7 is the part that trips people: syncing a marketplace puts the plugin in the catalog (**Discover**), not in your installed list (**Yours**). The **+** in step 6 sits on the plugin card itself, not beside a section heading.

### OpenClaw

1. Open your OpenClaw working directory
2. Clone the skills into it:
   ```bash
   git clone https://github.com/mshayeb/linkedin-agents-skills.git linkedin-skills
   ```
3. In OpenClaw settings, add this to your system prompt:
   ```
   You have LinkedIn marketing skills in ./linkedin-skills/.
   For any LinkedIn task, read the relevant skills/*/SKILL.md first.
   Use lib/url_parser.py for URL parsing,
       lib/apify_client.py for reading posts / comments / engagers,
       lib/publora_client.py for publishing actions.
   ```
4. Done. Ask OpenClaw to write a LinkedIn post or comment.

### Claude Code (CLI / VS Code / JetBrains)

```
/plugin marketplace add mshayeb/linkedin-agents-skills
/plugin install linkedin-skills@linkedin-skills
```

Or clone the repo and open it as your working directory — the skills activate with no plugin install, which is the route to use where `/plugin` is unavailable:

```bash
git clone https://github.com/mshayeb/linkedin-agents-skills.git
cd linkedin-agents-skills
```

The repo ships a `.claude/skills/` mirror of symlinks, so Claude Code finds all 17 skills on its own.

**On Windows** those symlinks check out as seventeen one-line text files unless git can create
them, which needs Developer Mode or an elevated shell plus `git config core.symlinks true`.
Without that, a plain clone loads no skills at all. Either clone with symlinks enabled, or
replace the mirror with directory junctions, which need no admin rights:

```cmd
for /d %s in (skills\*) do mklink /J .claude\skills\%~nxs ..\..\%s
```

### Hermes Agent

Hermes Agent (Nous Research) follows the agentskills.io open standard and loads `skills/*/SKILL.md` directly. Clone the bundle into your Hermes skills folder:

```bash
git clone https://github.com/mshayeb/linkedin-agents-skills.git ~/.hermes/skills/linkedin-skills
```

Coming from OpenClaw? `hermes claw migrate` imports these skills automatically. Then call `/<skill-name>` from any of your Hermes chat surfaces.

### NemoClaw (NVIDIA)

NemoClaw runs OpenClaw or Hermes inside a sandbox that denies network access by default. It installs one clean skill folder, so build that first, from a clone of this repo:

```bash
python3 scripts/build_claw_package.py
nemoclaw <sandbox> skill install dist/claw/linkedin-marketing
```

That is a complete draft-only setup: no network policy, no keys. Publishing, reading LinkedIn and image rendering are three separate policy presets you add only if you want them. Full guide, with the presets and what each one costs you: [`integrations/nemoclaw/README.md`](integrations/nemoclaw/README.md).

### ZeroClaw

ZeroClaw audits a skill folder before loading it and refuses symbolic links and shell scripts. Build the same package, audit it, and copy it into your agent's workspace:

```bash
python3 scripts/build_claw_package.py
zeroclaw skills audit dist/claw/linkedin-marketing
cp -R dist/claw/linkedin-marketing ~/.zeroclaw/agents/<alias>/workspace/skills/
```

The default config runs every skill in draft-only mode. Keys, the sandbox and network choices: [`integrations/zeroclaw/README.md`](integrations/zeroclaw/README.md).

> Both guides were written from the runtimes' documentation and source and checked offline by this repo's tests. They have not been run against a live install; each guide says which lines to verify.

### Any agent (skills CLI)

One command that works across Claude Code, Codex, Cursor, and any other agent that reads SKILL.md files:

```bash
npx skills add mshayeb/linkedin-agents-skills
```

> **Found this useful? [Star the repo](https://github.com/mshayeb/linkedin-agents-skills).** Curated Claude Code and Codex directories rank and gate by star count, so a star is what makes these skills findable for the next person. It is the only thing we ask. No signup, no email.

## What you can do

Once installed, just ask Claude Code or Codex for help with LinkedIn. The right skill activates automatically.

**Write a post:**
> "Write me a LinkedIn post about why AI agencies are replacing traditional ones. Make it viral."

**Comment on someone's post:**
> "Comment on this post: https://linkedin.com/posts/... — I want to add a thoughtful take."

**Check a draft before publishing:**
> "Audit this post draft for AI tells and algorithm issues: [paste your text]"

**Fact-check a draft against your own notes:**
> "Check the claims in this draft. Here are the notes it came from: [paste both]"

**Build a carousel or a poll:**
> "Turn this post into a carousel: [paste]"
> "Write a poll asking my audience how they review AI-written code."

**Launch a post properly:**
> "This goes live at 8:30. Write the first comment with the source link and give me the run sheet."

**Learn from your own results:**
> "Here are the analytics for my last six posts: [paste]. What is working?"

**Reverse-engineer a viral post:**
> "What hook formula does this post use? https://linkedin.com/posts/..."

**Plan your week:**
> "Create a 7-day LinkedIn content plan. I'm a B2B SaaS founder targeting VPs of Marketing."

**Rewrite your profile:**
> "Optimize my LinkedIn profile for inbound leads: https://linkedin.com/in/yourname"

**Teach it your rules, then check drafts against them:**
> "Build my rubric from these three posts I wrote and the notes they came from: [paste]"
> "Judge this draft against my rubric: [paste]"
> "Here is what I actually posted. Learn from my edits: [paste]"

**Remove AI tells from any text:**
> "Humanize this text: [paste AI-generated draft]"

Every skill shows you a draft first and waits for your OK before doing anything. Nothing gets posted without your approval.

## The 17 skills

| Skill | What it does |
|---|---|
| **Post Writer** | Drafts viral-ready posts using 20 proven 2026 hook formulas (anaphora, R.I.P. obituary, year-over-year pivot, curiosity gap, emotional cold-open, controlled A/B, false-binary, and 13 more) plus a founders-edition angle library, picked by engagement goal. Offers 2-3 hooks on different ideas from your source, marks `[MY TAKE]` where your opinion is missing instead of inventing one, keeps quotes word for word. Also `--mode transcript` (voice memo to post) and `--mode pair` (you write, it fills `[FIND]` / `[EXPAND]` / `[CHART]`) |
| **Comment Drafter** | Drafts a comment on any LinkedIn post from its URL |
| **Reply Handler** | Drafts a reply to any comment, correctly handling LinkedIn's 2-level thread flattening. Or give it just a post URL and it sweeps the whole thread — every top-level comment and reply — filters out low-value ones, and drafts the rest in one batch |
| **Post Audit** | Checks your draft against 2026 algorithm rules and AI-detection patterns before you publish |
| **Humanizer** | Removes the AI tells human readers and LinkedIn's slop filter react to: 2026 AI vocabulary scored by paragraph density, reveal bridges, staccato fragment stacks, stacked triads, performed sincerity; caps em dashes instead of banning them. Does not promise to beat detectors (no edit reliably does). Bundles three sub-tools: AI-emoji density scorer, multi-detector spread tester (GPTZero, Originality.ai, ZeroGPT, Sapling, Copyleaks) that documents how much they disagree, and a rule-explainer reference for defending stylistic choices. Also builds your rubric (`--mode rubric-setup`), judges drafts against it in a clean context (`--mode judge`), and learns rules from your edits (`--mode learn`), always waiting for your yes. |
| **Hook Extractor** | Reverse-engineers the hook formula from any viral post. Returns a blank template you can fill with your own topic |
| **Content Planner** | Creates a 7-day plan with daily post topics, formats, hooks, posting times, and comment targets |
| **Engagement Monitor** | Two read-side workflows: (1) tracks your comment threads for author replies and drafts follow-ups in the 6-24h window; (2) pulls likers and commenters on any post and groups them by ICP fit (peer / aspirational / prospect). |
| **Profile Optimizer** | Rewrites your headline, About section, Featured section, and Experience for 2026 conversion patterns |
| **Employee Advocacy** | Plans a team LinkedIn program: 14-day launch, posting cadence, brand governance, ROI tracking |
| **Repurposer** | Turns content from another platform (tweet, thread, YouTube video, blog, newsletter) into a native LinkedIn post: re-hooks for the fold, expands to the 900-1300 char sweet spot, moves links to the first comment, runs the humanizer |
| **Interviewer** | Interviews you and keeps the answers in a Story Bank: roles, receipts with real numbers, turning points, scars, positions you would defend. Every other skill reads it, so drafts stop asking you for a specific number mid-request. Also runs a focused interview that turns one topic into a post spine. The only skill that works when you have never posted before, since it needs a career rather than an archive |
| **Claim Checker** | Lists every number, date, quote, absolute and "studies show" in a draft and traces each to your notes, your Story Bank or your own confirmation. Blocks approval while a figure has nothing behind it, and catches names you marked never-name. Checks that a claim is backed, not that your notes are right |
| **Carousel Builder** | Builds the carousels the planner assigns: a slide-by-slide script with a cover hook, one idea per slide, a close, the caption and the document title. Lints it against LinkedIn's limits, then renders the slides. Ships as a document you upload or a 2-10 image post published on approval |
| **Poll Builder** | Writes a poll that fits LinkedIn's limits (140-character question, 2-4 options of 30 characters) and is worth voting on: a neutral question, options people really hold, a plan for the results post. Refuses the polls LinkedIn removes |
| **First Hour** | Runs the launch window from 15 minutes before to 3 hours after: drafts the first comment (where the link goes) and posts it on approval once the post is live, lines up warm-up comments and reply sweeps, holds edits until the window closes |
| **Post Retro** | Logs your own post analytics and compares each post with your own median instead of someone else's benchmark. Reports which formats, hooks and slots work for you, and says so when five posts are too few to tell |

## Built for founders

If you are a founder, the bundle ships a dedicated founder layer. Your real constraint is rarely reach. It is a small number of high-stakes readers: the next investor, the next hire, the design partner who becomes a case study. The founder layer optimizes for trust with that narrow audience instead of impressions.

- **10 founder angles** (`references/founder-topics.md`) as fill-in templates: reprice the category, content-to-pipeline, audience of one, the scarce-shots math, the unglamorous bet, the limit of delegation, designed serendipity, the evasive-sentence test, the delegation line, the learning gate. Each maps to an engagement goal and a hook formula.
- **4 structural hook formulas (F17-F20)** that shape a post's logic: controlled A/B anecdote, false-binary dissolve, anecdote-meets-evidence bridge, diverging-curves close.
- **A founders-edition content plan** (Conviction / Building in public / The math / Proof) in the Content Planner.

Just tell the Post Writer you are a founder, or ask the Content Planner for a "founder plan," and the skills reach for these first.

## Voice rules

Every skill follows these rules automatically:

1. Em dashes capped at about 1 per 100 words. The character stopped being a tell in 2026; the density is.
2. Capitalize names. Always. Lowercase reads as disrespectful.
3. No AI vocabulary: "leverage", "fundamentally", "streamline", "harness", "delve", "unlock", "foster".
4. Specific numbers beat adjectives. "$14,200" beats "significant savings".
5. One sharp insight per comment beats three vague ones.
6. 200-350 chars for comments, 900-1,300 chars for posts.

## Troubleshooting

| Problem | Fix |
|---|---|
| Skills don't activate when I ask about LinkedIn | Make sure you installed via the Skills panel, `/plugin install`, or `codex plugin add`. Try starting a new conversation. |
| "Publora API key not provided" | Your `.env` file is missing or in the wrong folder. It should be in the `linkedin-skills/` root. |
| "401 Unauthorized" from Publora | Your API key expired. Go to Publora Settings > API > Create a new key. |
| Image skills keep saying "No Pixfaro key set" although you added one | The key was not loaded: `.env` must be at the `linkedin-skills/` root and `python-dotenv` installed. `python3 scripts/check_config.py` now says exactly which — and, with a key, whether Pixfaro accepts it (`GET /v1/key`). |
| "401" from Pixfaro | The key was copied short or revoked. Keys are shown once — mint a new one in the Pixfaro dashboard and paste the whole `pf_live_...` string. |
| "404 on comment/post" | Your `LINKEDIN_PLATFORM_ID` is wrong. Go to Publora Channels and copy the full `linkedin-...` string. |
| "400 reactionType" error | Known Publora quirk. The skills handle this automatically. If you're calling the API manually, use PRAISE (not CELEBRATE), INTEREST (not INSIGHTFUL). |
| `pip install` fails | Use a virtual environment: `python -m venv venv && source venv/bin/activate && pip install requests python-dotenv` |

## Cross-cutting references

- [`references/claw-runtimes.md`](references/claw-runtimes.md) — how the skills behave inside a sandboxed runtime: no inline code, memory in the workspace, and a blocked request means copy-paste, never a workaround

- [`references/industry-benchmarks.md`](references/industry-benchmarks.md) — engagement rates, time-per-post, reach multipliers across industries
- [`references/engagement-metrics-taxonomy.md`](references/engagement-metrics-taxonomy.md) — what to measure at post / account / team / business level

---

<details>
<summary><b>For developers: runtime compatibility, URL parsing, and internals</b></summary>

## Runtime compatibility

```
linkedin-skills/
├── skills/          ← SKILL.md frontmatter; native to Claude Code and Codex, others read as markdown
├── .codex-marketplace/ ← generated nested Codex package (run scripts/sync_codex_marketplace.py)
├── integrations/    ← NemoClaw policy presets and guide, ZeroClaw guide and config fragment
├── lib/             ← pure Python, works in any agent runtime
├── references/      ← pure markdown, works anywhere
└── scripts/         ← pure Python CLI, works anywhere
```

| Runtime | Auto-discovers skills? | Setup |
|---|---|---|
| **Claude Code** (CLI, Desktop, Web, IDE) | Yes | Install via plugin or clone. Skills activate on matching prompts. |
| **Codex CLI** | Yes | Install via `codex plugin marketplace add mshayeb/linkedin-agents-skills` and `codex plugin add linkedin-skills@linkedin-skills`. |
| **Anthropic Managed Agents** (`/v1/agents`) | Yes | Pass skill files in the agent context. |
| **OpenClaw** | Manual | Mount the repo, add system prompt pointing to `skills/*/SKILL.md`. |
| **NemoClaw** (OpenClaw or Hermes in a sandbox) | Yes, as one skill | `python3 scripts/build_claw_package.py`, then `nemoclaw <sandbox> skill install dist/claw/linkedin-marketing`. Network layers are opt-in presets in `integrations/nemoclaw/`. |
| **ZeroClaw** | Yes, as one skill | Build the same package, `zeroclaw skills audit` it, copy it into the agent's workspace `skills/`. See `integrations/zeroclaw/`. |
| **Cursor / Cline / Aider** | Manual | Read `SKILL.md` files as prompt context; import `lib/` as Python. |
| **Manus** | No | Upload `references/` as knowledge base. Call Publora API directly. |
| **LangChain / AutoGen** | No | Use `lib/` as a package; feed `references/` as prompt context. |

### OpenClaw quickstart

```bash
git clone git@github.com:mshayeb/linkedin-agents-skills.git linkedin-skills

# Add to OpenClaw system prompt:
# "You have LinkedIn marketing skills in ./linkedin-skills/.
#  Read the relevant skills/*/SKILL.md before any LinkedIn task.
#  Use lib/url_parser.py for URL parsing,
#      lib/apify_client.py for reading posts / comments / engagers,
#      lib/publora_client.py for publishing."
```

### Generic Python agent quickstart

```python
import sys; sys.path.insert(0, "path/to/linkedin-skills")
from lib import parse_linkedin_url, PubloraClient, ApifyClient

parsed = parse_linkedin_url("https://www.linkedin.com/posts/slug-activity-7448808898326654978-iW20")
print(parsed["post_urn"])  # urn:li:activity:7448808898326654978

# Read side (Apify)
apify = ApifyClient()  # reads APIFY_TOKEN from env
post = apify.fetch_post(post_url="https://www.linkedin.com/posts/...")
engagers = apify.fetch_post_engagers(post_url="https://www.linkedin.com/posts/...", max_items=50)

# Write side (Publora)
client = PubloraClient()  # reads PUBLORA_API_KEY from env
client.create_comment(post_urn=parsed["post_urn"], message="draft", platform_id="linkedin-xxx")

# Image side (Pixfaro) — optional, reads PIXFARO_TOKEN from env
from lib import illustrate
img = illustrate("Minimal flat-vector lighthouse, calm blue palette", kind="wide")
# img["url"] -> pass to publish(..., media_urls=[img["url"]])
```

## Apify actors (read layer)

`lib/apify_client.py` calls these four actors, billed to your `APIFY_TOKEN`:

| Use case | Actor | Approx cost |
|---|---|---|
| Post body by URL | `apimaestro/linkedin-post-detail` | $1 / 1,000 |
| Comments + replies on a post | `apimaestro/linkedin-post-comments-replies-engagements-scraper-no-cookies` | $5 / 1,000 |
| Your own recent comments | `apimaestro/linkedin-profile-comments` | $5 / 1,000 |
| Likers + commenters on any post | `scraping_solutions/linkedin-posts-engagers-likers-and-commenters-no-cookies` | $5 / 1,000 |

## URL handling

LinkedIn has three post URN types. The `lib/url_parser.py` handles all of them:

| URL fragment | URN |
|---|---|
| `/posts/slug-activity-7448...` | `urn:li:activity:7448...` |
| `/posts/slug-share-7449...` | `urn:li:share:7449...` |
| `/feed/update/urn:li:ugcPost:7447...` | `urn:li:ugcPost:7447...` |

Comment URLs include a `commentUrn` query param. The parser extracts both `post_urn` and `comment_id`.

## Thread flattening

LinkedIn flattens reply threads to 2 levels. When replying to a reply, `parentComment` must point to the top-level comment URN, not the reply's URN. The `linkedin-reply-handler` skill handles this correctly.

## Testing the parser

```bash
python lib/url_parser.py "https://www.linkedin.com/posts/<author-handle>_activity-<id>"
```

</details>

## License

MIT

