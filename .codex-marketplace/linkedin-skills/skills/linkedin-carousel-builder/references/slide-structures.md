# Slide structures

Six shapes a LinkedIn deck can take, what each slide is for, and how to open
and close one. Pick by what the material is, not by what performed last week.

## Contents

- Choosing a structure
- The six structures
- Cover patterns
- The close
- Converting a text post
- A complete example

## Choosing a structure

| The material is | Structure | Typical goal |
|---|---|---|
| a process someone can follow | Steps | saves |
| things people get wrong | Mistakes | reach, comments |
| a change with a measurable result | Before and after | authority |
| a model you use to decide | Framework | saves, authority |
| numbers that tell a story | Data story | reach, authority |
| one real example taken apart | Teardown | leads |

If two fit, take the one with the stronger cover. If none fits, the material is
probably a story, and a story is a text post.

## The six structures

Slide counts assume the 6-9 range in `../../../references/algorithm-heuristics.md`.

### Steps

1. Cover: the outcome and how many steps
2. Why the usual way fails (one line)
3-7. One step per slide: the action as the headline, the reason or the catch as the body
8. The whole sequence on one slide (the slide people save)
9. Close

### Mistakes

1. Cover: the cost of getting it wrong
2-7. One mistake per slide: the mistake as the headline, what to do instead as the body
8. The one that matters most, and why
9. Close

Order by how common the mistake is, most common first. A reader who recognises
slide 2 keeps swiping.

### Before and after

1. Cover: the result, as a number
2. Where it started (the before, with its number)
3. What everyone assumed the problem was
4. What it actually was
5-7. What changed, one change per slide
8. The after, with the same measure as slide 2
9. Close

Slides 2 and 8 use the same unit. A before in hours and an after in dollars is
two claims, not a comparison.

### Framework

1. Cover: the decision the framework makes easier
2. The framework on one slide (name plus its parts)
3-6. One part per slide, each with a concrete case
7. Where it breaks
8. Close

Slide 7 is what separates a framework from a slogan. Keep it.

### Data story

1. Cover: the most surprising number
2. Where the data comes from (sample, period, who counted)
3-6. One finding per slide, the number as the headline
7. What the numbers do not show
8. What you are doing about it
9. Close

Every number here goes through `linkedin-claim-checker`. Slide 2 is not
optional: a number with no origin reads as invented.

### Teardown

1. Cover: what is being taken apart and the verdict
2. The thing itself (screenshot, quote, or description)
3-6. One observation per slide, pointing at something specific
7. What you would change
8. Close

Tearing down someone else's work: check the Story Bank's names list first, and
describe rather than name when in doubt.

## Cover patterns

The cover is read at thumbnail size in a moving feed. It gets about eight
words of attention.

| Pattern | Shape | Use when |
|---|---|---|
| Number first | `<specific number> <unit> <what happened>` | you have a real, non-round figure |
| Plain claim | `<a statement someone could disagree with>` | the deck argues a position |
| Count | `<N> <things> <for whom or from what>` | a list deck; N must match the slide count |
| Time anchor | `<period> of <activity> taught me <result>` | experience is the credential |

Avoid a question (the reader has no reason to answer yet), a title that only
names the topic ("Thoughts on onboarding"), and anything that needs the caption
to make sense. Formulas and their evidence: `../../../references/hook-formulas.md`.

## The close

The last slide does one job. Choose:

- **The takeaway:** the deck in one line, phrased so it survives a screenshot.
- **One specific question:** answerable from the reader's own work in a
  sentence. "Which of these did you learn the expensive way?" works; "Thoughts?"
  does not.

Not on the last slide: a follow request, "repost if useful", a comment-gate, a
link. The first three are the templated asks LinkedIn's 2026 updates name as
demoted, and the link cannot be clicked.

## Converting a text post

1. Mark where a reader would pause. Those are the slide breaks.
2. The hook becomes the cover, shortened to thumbnail length.
3. Each beat becomes a headline. Supporting detail becomes the body or is cut.
4. Whatever does not fit a slide goes to the caption or is dropped. Do not shrink the type.
5. Run the claim check against the original post: same figures, same names, nothing new.

A post that converts into fewer than five slides was not a carousel.

## A complete example

```
Title: Where our agent budget went
Format: document

## Slide 1 · cover
Headline: 9 months of agent ops cost us $41,870
Visual: the number, large, on a plain background

## Slide 2
Headline: Where the data comes from
Body: Our own invoices, January to September.

## Slide 3
Headline: 38% was retries
Body: Not the model. The loop around it.
Visual: one bar split 38 / 62

## Slide 4
Headline: One retry loop ran 11 days
Body: The dashboard only showed successes.

## Slide 5
Headline: Fix 1: a spend cap per task
Body: The loop now stops itself.

## Slide 6
Headline: Fix 2: alert on cost per success
Body: Failures now page us.

## Slide 7
Headline: What this does not show
Body: Engineer time. We never tracked it.

## Slide 8 · close
Headline: Cap the task, not the month
Body: What was your costliest silent failure?

## Caption
We added up nine months of agent invoices.

The total was less interesting than where it went.

Eight slides: the split, the one loop that did the damage, and the two changes that stopped it.
```

Lint result: no errors, no warnings. Every figure ($41,870, 38%, 11 days, the
months) has to be in the author's notes before slide 1 is rendered.
