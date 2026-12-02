# Poll patterns

Five kinds of poll that produce an answer worth having, how to write options
that do not decide the result, and what to do when it closes.

## Contents

- The five patterns
- Writing options
- Bias checks
- The results post spine
- Complete example

## The five patterns

| Pattern | Asks | Example question | Good for |
|---|---|---|---|
| Trade-off | which of two or three costs you would accept | "Cash is tight. What goes first?" | comments: people explain their choice |
| Practice census | what people actually do today | "How does your team review AI-written code?" | a data post afterwards |
| Prediction | what people expect to happen | "Where will most support tickets be answered in 2 years?" | a follow-up when it resolves |
| Threshold | where people draw a line | "At what team size did you hire your first manager?" | benchmarks readers want |
| Forced priority | the one thing, when all matter | "One metric for the board. Which?" | positioning: the author then argues theirs |

Choose by what the author will do with the result. A census feeds a data post.
A trade-off feeds a discussion. A prediction needs a date on which the author
comes back.

Not a pattern: the quiz (the author knows the answer), the loaded question (one
option is obviously right), the engagement poll (the answer changes nothing).

## Writing options

- **Mutually exclusive.** A voter fits one option. "Weekly" and "A few times a
  month" overlap; "Weekly" and "Monthly or less" do not.
- **Exhaustive enough.** The positions most of the audience hold are present. If
  a large group has no option, they skip the poll or pick at random, and the
  split means nothing.
- **Parallel.** Same grammar, same level of detail. One long careful option
  among three short ones draws votes for being careful.
- **In their words.** Use the term the audience uses, even where the author
  prefers another.
- **30 characters each.** LinkedIn counts every character. Write the short
  version first; do not trim a long one until it is ambiguous.
- **Ranges that tile.** For numbers: "1-10", "11-50", "51-200", "200+". No gaps,
  no overlaps, and put the expected majority in the middle options, not the
  first.
- **"Other (comment)"** only when a real position exists that you cannot name.
  It is also the only honest "see results" option, and it invites the comments
  that carry the post.

## Bias checks

Read the draft against each before linting:

| Check | Fails when |
|---|---|
| Leading wording | the question contains a judgement ("still", "really", "just", "outdated") |
| Option order | the author's own answer is first and worded best |
| Missing middle | only the extremes are offered |
| Double question | "Do you use X and does it help?" needs two answers |
| Unanswerable | most of the audience has no experience of the thing asked |
| Known answer | the author would be surprised by no possible result |

The lint catches the mechanical part of the first and nothing else. The rest
needs reading.

## The results post spine

Assemble this when the poll closes and hand it to `linkedin-post-writer`. Fill
it from what the author gives; leave a line empty rather than guess.

```
Question asked:
Votes: <total>
Result: <option>: <share>, <option>: <share>, ...
What I expected:
What surprised me:
What the comments added: <one or two, quoted word for word>
What I am doing with this:
```

Rules the write-up keeps:

- The vote count appears beside the percentages.
- The claim is about the people who voted, not about a market or a profession.
- A quoted comment is word for word and credited; a commenter on the author's
  never-name list is described instead.
- A close split is reported as close. Two points on 60 votes is one person.

## Complete example

```
Question: How does your team review AI-written code today?
- Same review as human code
- Extra review step
- Tests only, no line review
- We don't allow it yet
Duration: 1 week

## Post text
We changed how we review AI-written code twice this quarter.

I still do not know if we landed in the right place.

Curious where other teams are. I will share the split and what we change because of it.

## Results plan
Most say "same review": write about why we stopped doing that.
Most say "extra step": write up our step and ask what theirs costs.
Split: the disagreement is the post.
```

Lint result: no errors, no warnings. Question 48 characters; options 25, 17, 26
and 21.
