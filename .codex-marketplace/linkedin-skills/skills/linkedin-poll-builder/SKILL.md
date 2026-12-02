---
name: linkedin-poll-builder
description: "Draft a LinkedIn poll that fits the platform limits and is worth voting on: a neutral question (140 characters), 2 to 4 options (30 each) covering positions people really hold, a duration, the post text above it, and a plan for the results post. Lints the lot before you see it. Use for a poll, ask my audience, a vote, market research, or a planner day marked Poll. Not for a text post that ends on a question (use linkedin-post-writer)."
license: MIT
metadata:
  author: linkedin-skills contributors
---

# LinkedIn Poll Builder

The content planner assigns poll days; this skill writes the poll. A poll is the cheapest action LinkedIn offers a reader, which is why it reaches far and why it is easy to waste: most polls ask something nobody needed answered, with options that make the result meaningless.

A poll is worth running when the author does not know the answer, the audience does, and the result changes something the author will do or say next. That last part is the plan for the results post, and it is written before the poll goes out.

## Before you start

These files are part of this skill, not background. Read them before the
first draft (paths are from this skill's folder; in a Claude Code plugin the
bundle root is `${CLAUDE_PLUGIN_ROOT}`):

- `../../references/voice-rules.md`: the voice rules every draft follows.
- `../../references/operating-rules.md`: the approval flow, how to run the
  bundle's code, known gotchas.
- `../../references/precedence.md`: which rule wins when two disagree.
- The author's Voice Profile and Story Bank: run
  `python3 "${CLAUDE_SKILL_DIR}/../../scripts/memory.py" where --plugin-data "${CLAUDE_PLUGIN_DATA}"`
  from the user's working folder (never `cd` into the bundle first: the lookup
  starts in the current folder) and read the `(read)` paths it prints. Outside a
  Claude Code plugin use `python3 <bundle root>/scripts/memory.py where`. They
  live outside the bundle so an update cannot wipe them: `../../references/memory.md`.

## When to use

- "Write a poll about X", "ask my audience", "I want to run a vote", "quick market research"
- A content-plan day whose format is Poll
- After a poll closes: "write up my poll results"

## Input

- **What the author wants to learn**, and what they will do differently depending on the answer. If nothing would change, say so and offer a question post instead.
- **Who should answer.** The options are written in that audience's words.
- For a results write-up: the closed poll's numbers, read off LinkedIn by the author.

## Output

One poll script in this exact format. The lint parses it, so the field names matter:

```
Question: <140 characters at most>
- <option, 30 characters at most>
- <option>
- <option>
Duration: 1 week

## Post text
<what the author writes above the poll>

## Results plan
<what gets written when it closes, for each way it could come out>
```

## Steps

1. **Find the real question.** Ask what decision or post the result feeds. Write that down first; it becomes the results plan.
2. **Pick the pattern** from `references/poll-patterns.md` (trade-off, practice census, prediction, threshold, forced priority).
3. **Write the question** so that either side would word it that way. No adjectives that lean, no "don't you think".
4. **Write the options.** Two to four positions people actually hold, mutually exclusive, in the audience's vocabulary. Add "Other (comment)" only when a real fourth position exists and you cannot name it; never as filler.
5. **Choose the duration.** LinkedIn offers 1 day, 3 days, 1 week and 2 weeks. One week is the default: it catches a full working week. Three days for something tied to the news.
6. **Write the post text** in the author's voice: why they are asking, what they expect, and what they will do with the answer. Three to six lines. It carries no link.
7. **Lint.** Save the script in the user's working folder and run:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/../../scripts/format_lint.py" poll poll.md
   ```
   Outside a Claude Code plugin: `python3 <bundle root>/scripts/format_lint.py poll poll.md`. Fix every error; an option over 30 characters is cut off by the composer. Read each warning.
8. **Check LinkedIn's poll rule** (below). A poll that asks for political opinions, health status or other sensitive data is removed by LinkedIn, so it is not drafted.
9. **Show it for approval** with the lint line.
10. **Hand over the copy-paste block.** The bundle's write layer does not create polls, so the author builds it in LinkedIn's composer: question, options, duration, post text. Say that plainly; nothing was scheduled.
11. **Offer the follow-through:** `linkedin-first-hour` for the launch window, and a reminder of the date the poll closes so the results post gets written.

## After the poll closes

The results post is where a poll pays for itself. Ask the author for the final numbers (total votes and the share per option), read from LinkedIn. Then hand to `linkedin-post-writer` with: the question, the numbers exactly as given, what the author expected, and their reading of the gap. The writer owns the draft; this skill only assembles the spine.

- Report the vote count next to every percentage. "62%" of 21 votes is thirteen people.
- A poll of the author's followers describes the author's followers. Never write it up as what "the industry" or "founders" think.
- Under about 30 votes, the honest post is about the comments, not the split.
- Log the poll with `linkedin-post-retro` (`--format poll`) so the planner learns whether polls work for this author.

## LinkedIn's poll rule

LinkedIn does not allow polls that request political opinions, health status or other sensitive data, and removes them. Sensitive covers the categories a person could be treated differently for: politics, health, religion, sexual orientation, ethnicity, union membership, finances that identify someone. A poll author can also see who voted for what, so a poll is never a way to collect an answer people would not give with their name on it. When a topic is close to the line, write it as a question post instead.

## Hard rules

Global voice rules: `../../references/voice-rules.md`. Additional skill-specific rules:

- Question: 140 characters at most. Options: 2 to 4, 30 characters each at most. Duration: one of LinkedIn's four.
- The options cover the positions people hold. No option exists to make another look good, and no "Yes / No / See results".
- No poll whose answer the author already knows and only wants agreed with.
- Never invent, estimate or round poll results. The numbers come from the author, with the vote count.
- At most one poll a week unless the author's own retro shows otherwise: `../../references/industry-benchmarks.md` marks polls "use sparingly".
- The post text carries no link and no comment-gate.
- A poll script with a lint error is not shown for approval.

## Files

- `SKILL.md` - this file
- `references/poll-patterns.md` - five poll patterns, option-writing rules, bias checks, the results post spine
- `../../scripts/format_lint.py` - the lint CLI (standard library only)
- `../../lib/formats.py` - what it runs: the parser and every limit, in one place

## Related skills

- `linkedin-content-planner` - assigns the Poll days this skill writes
- `linkedin-post-writer` - writes the results post from the spine this skill assembles
- `linkedin-first-hour` - the launch window after the author posts the poll
- `linkedin-reply-handler` - replies to the comments a poll draws
- `linkedin-post-retro` - logs the poll's reach and tells you whether polls earn their slot
