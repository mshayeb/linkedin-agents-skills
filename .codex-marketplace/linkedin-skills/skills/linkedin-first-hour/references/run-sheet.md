# The run sheet

The launch window for one post, the first comment that goes with it, and what
to do when the plan slips.

## Contents

- The template
- Where the timings come from
- First-comment patterns
- When the plan slips
- The handover

## The template

Fill in clock times from the go-live time and the author's timezone. Show it
as a table; the author works down it.

```
Post: <first line of the post>
Goes live: <weekday, date, time, timezone>
Author present: <from - to>

| When | Clock | What | Who does it | Skill |
|---|---|---|---|---|
| T-15 | 08:15 | 3 real comments on other people's posts | author approves each | linkedin-comment-drafter |
| T0   | 08:30 | post goes live; copy its URL | author / scheduler | (the skill that wrote it) |
| T+1  | 08:31 | first comment posted (approved text below) | agent, or author by paste | linkedin-first-hour |
| T+15 | 08:45 | reply to every comment so far | author approves the batch | linkedin-reply-handler |
| T+30 | 09:00 | second pass on replies | author approves the batch | linkedin-reply-handler |
| T+75 | 09:45 | late-comment pass | author approves the batch | linkedin-reply-handler |
| T+90 | 10:00 | typo fixes are safe from here | author | |
| T+180| 11:30 | edit window over; larger edits possible | author | |
| +1 day | | who engaged, and who to follow up with | agent | linkedin-engager-analytics |
| +3 days | | log the numbers | author reads them out | linkedin-post-retro |

First comment (approved <time>):
<exact text>
```

Shorten it honestly. An author with ten minutes gets T0, T+1 and one reply
pass, and is told that the rest is being skipped, not done for them.

## Where the timings come from

All from `../../../references/algorithm-heuristics.md`:

| Row | Source line | Standing |
|---|---|---|
| T-15 warm-up | "Warm-up: 15 min before publishing" | reported benchmark |
| replies inside 30 min | "Critical: first 30 min after publishing" | reported benchmark |
| passes to T+90 | "60-90 min momentum window" | reported benchmark |
| no edits before T+180 | "Edits within first 3 hours trigger a re-evaluation" | reported benchmark |
| typo fixes after T+90 | "Typo fixes safe after the 90-min momentum window" | reported benchmark |

"Reported benchmark" means measured on other accounts and not confirmed by
LinkedIn. Once `linkedin-post-retro` has enough of the author's own posts, its
slot and format medians outrank this table for that author.

## First-comment patterns

One or two sentences, in the author's voice.

| Situation | Shape | Example |
|---|---|---|
| A source the post cites | what it is, then the link | "The numbers are from our own Q3 invoices. Method and the full table: <link>" |
| The author's longer piece | what the long version adds | "The full write-up has the three configs we tried before this one: <link>" |
| Someone else's work | credit first, then the link | "This builds on Dana Okafor's teardown, which is better than my summary: <link>" |
| A tool or template | what it is and what it costs | "The checklist as a sheet, free, no email: <link>" |
| A correction or caveat | the caveat, plainly | "One caveat: this is 14 customers, all B2B. I would not stretch it further." |

Check before it is shown:

- The link opens, and goes where the sentence says.
- No tracking parameters the author did not put there.
- A named person is on the Story Bank's free-to-name list, or the author says yes.
- No figure that is not in the post or the source material.
- It is not a second call to action.

Not a first comment: "Link in bio", a hashtag block, tagging people to pull
them in, "Follow for more", an emoji string, or the author agreeing with
themselves.

## When the plan slips

| What happened | Do |
|---|---|
| Post went live late or early | shift every row by the difference; keep the gaps |
| First comment missed the first five minutes | post it anyway, as soon as it is approved; late beats absent |
| The write layer returned an error on the comment | give the author the copy-paste block at once; do not retry in a loop |
| A 404 on the post URN | the URL may carry an `activity` id where the canonical one differs: see the gotchas in `../../../references/operating-rules.md` |
| No comments by T+30 | nothing to sweep; do not manufacture any. Keep the T+75 pass |
| A hostile or bad-faith comment | it still goes through `linkedin-reply-handler`, whose filter decides whether it earns a reply |
| A wrong fact is spotted | fix it now, in the post, and say so in a comment if people have replied. The edit window does not apply |
| The author has to leave | say which rows are dropped. Nothing runs unattended |

## The handover

When the window closes, three lines and two dates:

```
Live since <time>. First comment posted at <time>. <N> replies approved and sent.
Not done: <rows skipped, if any>.
Edits: <none / typo at T+95 / correction at T+20, noted in a comment>.

Tomorrow: engager report (linkedin-engager-analytics).
<date, 3 days on>: log the numbers (linkedin-post-retro).
```

Do not report reach, impressions or "how it is doing". Those numbers are the
author's to read from LinkedIn, and they are not settled yet.
