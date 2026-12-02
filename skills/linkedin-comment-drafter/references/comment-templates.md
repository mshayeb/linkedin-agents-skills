# 7 Comment Templates (2026)

Each template has a fill-in skeleton, a psychological reason it works, and an illustrative example.

## Contents

- T1 - Missing-Piece
- T2 - Answer-the-Closing-Question
- T3 - Data-First
- T4 - Practitioner Observation
- T5 - Counter-with-Concession
- T6 - Quotable-Reframe
- T7 - Ask-a-Sharper-Question
- Anti-patterns (never ship these)
- Reaction type heuristics
- Length & Weight Rules
- High-Weight Comment Structure (4-part)
- Sales-oriented templates (new)

## T1 — Missing-Piece

**Skeleton:**
```
[Name] the [their-thesis] argument misses one piece.. [what-moved].

when [their-condition], the real differentiator is [specific-skill], not [their-focus].
```

**Why it works:** Agrees on the premise, then sharpens it with one piece the author didn't name. Authors reply because you've extended their thinking, not restated it.

**Example:**
> the speed argument holds for drafting, but it skips review.. the bottleneck moved from writing to judging.
>
> when every team can generate ten versions in a minute, the advantage goes to whoever can tell which one the customer will actually read.

**Hit rate:** highest in 2026 testing. Author-reply probability ~15%.

---

## T2 — Answer-the-Closing-Question

**When to use:** The post ends with a question. Any question.

**Skeleton:**
```
[direct answer, not a hedge].

[one concrete example OR number]. [why this matters for their framing].
```

**Why it works:** Authors LOVE when someone actually answers the question instead of pivoting to their own hot take. You become memorable as "the person who engaged with my actual question."

**Example:**
> seeing this in internal tooling too.. a three-person platform team with decent automation now covers what used to need a dedicated ops group, and the request queue disappeared.

---

## T3 — Data-First

**Skeleton:**
```
half the [population] I see now [specific-behavior].

the [old-assumption] broke around [date/event]. [new-rule].
```

**Why it works:** Opens with a number the author can't argue with. Contextualizes against a dated event so the claim is falsifiable. High quotability.

> most discovery calls I join now, the buyer has already read our docs before we talk.
>
> the old intro deck stopped earning its slot about a year ago. the docs run the first meeting for us.

---

## T4 — Practitioner Observation

**Skeleton:**
```
[Name] when [condition-A] the [system] does X, when [condition-B] it does Y.

[the rule behind it].. that's when [desirable outcome] kicks in.
```

**Why it works:** Shows you've actually operated the thing the author is theorizing about. Concrete operational knowledge beats abstract framework.

> we saw the same thing with retrieval tools. exposed raw, the agent called search on every turn. wrapped in a task like "check the spec", it called it only when it needed to.
>
> naming the tool after the goal did more than any prompt change we tried.

---

## T5 — Counter-with-Concession

**Skeleton:**
```
agree on [point-1 from their post]. the part I'd push on is [point-2].

[one reason rooted in a specific case or number].
```

**Why it works:** Concession earns the disagreement. The author reads past the first line because they're getting credit first. The push-back is then taken seriously.

> agree on the healthcare specifics, but I'd draw the line somewhere else.
>
> regulation slowed everyone equally.. what separated the winners was who built the audit trail before anyone asked for it.

---

## T6 — Quotable-Reframe

**Skeleton:**
```
[one short quotable line, under 12 words, standalone].

[expansion: why this is true now, one concrete cause].
```

**Why it works:** Third parties screenshot and quote the first line. The author can re-share the line back to their own audience.

> we kept our evaluation harness thin for the same reason.
>
> every rule we added ended up encoding what we already expected, and the surprises stopped showing up.

---

## T7 — Ask-a-Sharper-Question

**When to use:** The post is 60% of a big idea — the author left something unresolved.

**Skeleton:**
```
[Name] the harder version of this question is.. [reframed question that assumes their premise and goes one level deeper].

curious if you've seen [specific case].
```

**Why it works:** Founders in discovery mode engage with sharper questions. Low-effort for them (they like the question), high-visibility for you (they reply publicly).

> the harder question is who owns the fix when the model that found the bug is the same one that wrote it.
>
> curious whether buyers are asking about that yet.

---

## Anti-patterns (never ship these)

- "Great post, [Name]!" — dead on arrival
- "This." / "100%" / "Couldn't agree more" — zero signal
- Emoji-only replies
- Tagging a third party to farm reach
- Any comment mentioning your own product by name on a third-party post
- Em dashes (`—`), rule-of-three lists, "it's not X, it's Y"
- Comments over 500 chars unless answering a direct question with depth

## Reaction type heuristics

| Template | Default reaction |
|---|---|
| T1 Missing-Piece | `INTEREST` |
| T2 Answer-the-Closing-Question | `APPRECIATION` |
| T3 Data-First | `INTEREST` |
| T4 Practitioner Observation | `INTEREST` |
| T5 Counter-with-Concession | `INTEREST` (never `LIKE` — reads passive) |
| T6 Quotable-Reframe | `APPRECIATION` |
| T7 Ask-a-Sharper-Question | `INTEREST` |

React before commenting, pause 8-15s, then comment. Spacing makes the interaction look human.

---

## Length & Weight Rules

- **Minimum length:** comments under 10 words get near-zero algorithmic weight. Target 12+ words for any comment meant to drive reach. "Great post!" and single-emoji replies are functionally invisible to the ranker.
- **High-weight sweet spot:** 200-350 chars (~25-50 words), 2 short paragraphs.
- **Upper bound:** over 500 chars reads as a thread hijack and depresses the parent post's Depth Score.

## High-Weight Comment Structure (4-part)

All four elements together trigger the "in-depth comment" algorithmic signal:

1. **Reference a specific point** from the original post (quote or paraphrase one line)
2. **Add your own data / test result / personal experience** with a number
3. **Introduce a new keyword or angle** the post didn't cover
4. **End with a genuine question** that invites thread depth

**Worked example:**

> The point about dwell time hit me - I tested this last month by adding 3 line breaks every 2 sentences. Impressions went from ~800 to 2,400 on two consecutive posts. One thing I'm still figuring out: does this work the same way for carousels?

## Sales-oriented templates (new)

### SALES-T1 — Account Engagement Warmup

**When to use:** On posts from target-account prospects, before any outreach. Goal: build familiarity so your name is recognized on the first call.

**Skeleton:**
```
[React to a specific point from prospect's post].
[Add one insight from your industry that reinforces their thesis].
```

No pitch. No link. The recognition on the first call is the entire value.

### SALES-T2 — Expertise-Building Comment

**When to use:** On industry/peer posts where you can "position yourself as someone worth listening to".

**Skeleton:**
```
[Industry insight from your own experience tied to OP's point].
[One specific case or number that proves the insight isn't borrowed].
```

**Cadence:** 2-3 comments per day on target-account posts (not all at once — spread across morning/afternoon).
