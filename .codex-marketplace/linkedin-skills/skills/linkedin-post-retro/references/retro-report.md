# The retro report

What `scripts/performance.py report` prints, how to read each column, and how
a reading becomes a decision.

## Contents

- Where each number lives in LinkedIn
- The post table
- Verdicts
- The group tables
- From a reading to a decision
- Worked example
- The log file

## Where each number lives in LinkedIn

Open the post and choose "View analytics" under it.

| Number | In the panel as | Logged as |
|---|---|---|
| times the post was shown | Impressions | `--impressions` |
| reactions of any kind | Reactions | `--reactions` |
| comments, replies included | Comments | `--comments` |
| reposts, with or without text | Reposts | `--reposts` |
| saves | Saves (when LinkedIn shows it) | `--saves` |
| audience size that day | Followers, on the profile | `--followers` |

Leave out what the panel does not show. The report copes with gaps; it does
not cope with guesses, because a guess looks exactly like a measurement once
it is in the log.

## The post table

```
| Post | Posted | Format | Formula | Impr. | Eng. % | Comments % | Saves % | vs your median | vs band |
```

| Column | Meaning |
|---|---|
| Eng. % | (reactions + comments + reposts) / impressions, the rate defined in `../../../references/engagement-metrics-taxonomy.md` |
| Comments % | comments / impressions: the conversation the post started |
| Saves % | saves / impressions: whether people kept it. Empty when saves were not logged |
| vs your median | this post's Eng. % against the median of the author's other settled posts |
| vs band | Eng. % against the range `../../../references/industry-benchmarks.md` gives for the follower count |

## Verdicts

| `vs your median` | Means |
|---|---|
| `over` | at least 1.5 times the author's median |
| `within` | between half and 1.5 times |
| `under` | half the median or less: the "investigate" line in the metrics taxonomy |
| `early` | measured under 3 days after posting; not compared with anything |
| `no-baseline` | fewer than 5 other settled posts; nothing to compare with yet |
| `no-engagement-data` | impressions were logged, reactions and comments were not |

| `vs band` | Means |
|---|---|
| `in-band`, `above-band`, `below-band` | against the benchmark range for that follower count |
| `no-band` | followers not logged, or under 1,000 (the reference has no row) |

The two columns answer different questions. `vs your median` asks whether this
post was unusual for this author. `vs band` asks how the account sits against
a published benchmark. A post can be `over` and `below-band` at once, and for
planning the first column is the one that matters.

## The group tables

One table each for format, formula, pillar and slot, over settled posts only,
using medians.

| `Read as` | Means | You may say |
|---|---|---|
| `pattern` | 3 or more posts in the group | "the median F7 post did X; n=4" |
| `too few to rank` | 1 or 2 posts | "one carousel so far; worth a second before judging" |

Two groups can only be compared when both are patterns, and even then the
honest sentence carries both counts. Check what else the posts in a group
share before crediting the group: same topic, same week, same length.

## From a reading to a decision

Each decision has four parts. Write all four or drop the decision.

```
Keep / Change / Test: <what>
Evidence: <post ids and counts from the report>
Not shown by this: <the obvious alternative explanation>
Check on: <date> by <what number>
```

| The report shows | A fair decision |
|---|---|
| one group is a pattern and its median is clearly higher | **Keep**: schedule it again next week |
| one group is a pattern and its median is under half the baseline | **Change**: drop it for two weeks, or change one thing about it |
| a promising group is too few to rank | **Test**: run it twice more, same slot |
| slots differ and formats do not | **Test**: move one post to the better slot |
| nothing separates | no decision. Say so; a forced insight is worse than none |
| under 5 settled posts | no decision. Keep logging |

Three decisions at most. An author who changes five things in a week learns
nothing from the week after.

## Worked example

Seven posts logged, one of them yesterday.

```
your median over 6 settled post(s): 2.24% engagement, 4500 impressions

| Post | Posted | Format | Formula | Impr. | Eng. % | ... | vs your median | vs band |
| M-007 | 2026-11-30 | poll |  | 300 | 13.33 | ... | early | no-band |
| M-006 | 2026-11-06 | text | F1 | 6000 | 2.05 | ... | within | below-band |
| M-003 | 2026-11-03 | text | F7 | 9000 | 9.11 | ... | over | above-band |
...
By formula (settled posts, medians):
| F7 | 3 | 2.8 | 5000 | ... | pattern |
| F1 | 3 | 2.12 | 4000 | ... | pattern |
```

A fair reading:

- M-007 is one day old. Its 13% is the first hour of a poll and says nothing
  yet. Log it again on 3 December.
- M-003 is the only post over the median, and it is far over. One post; read it
  before crediting the formula.
- F7 (n=3) has a higher median than F1 (n=3), but M-003 is one of the three.
  Without it the two are close.

Decisions:

```
Test: two more F7 posts in the Tue 08 slot.
Evidence: F7 median 2.8% (n=3) vs F1 2.12% (n=3); M-003 alone accounts for most of the gap.
Not shown by this: M-003 was also the only post about pricing.
Check on: 2026-12-16 by the F7 median with n=5.
```

One decision, because the log supports one.

## The log file

**performance.md** in the memory folder, one entry per post:

```
## M-003
- post: https://www.linkedin.com/posts/...
- posted: 2026-11-03
- measured: 2026-11-25
- format: text
- formula: F7
- slot: Tue 08
- hook: "We spent $41,870 on agent ops in 9 months."
- followers: 4200
- impressions: 9000
- reactions: 700
- comments: 90
- reposts: 30
```

It is the author's file: readable, editable by hand, and private like the rest
of the memory folder (`../../../references/memory.md`). Delete an entry to
remove a post from every comparison.
