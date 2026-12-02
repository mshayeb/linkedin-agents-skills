# The claim ledger

What `linkedin-claim-checker` produces and how to read it.

## Contents

- Format
- Statuses
- The fix menu
- Worked example
- What the extractor reads and skips

## Format

One table, blocking rows first, then one line per fix. The script prints the
table; you add `manual` rows and the fixes.

```
Claim check: **blocked** (2 blocking, 3 to read, 5 backed; sources: notes, story-bank)

| # | Claim | Kind | Status | Backed by / what to do | In the draft |
|---|---|---|---|---|---|
| 1 | 3x | multiple | unbacked | not in any source | Teams with a cap ship 3x faster. |
| 2 | Acme Corp | never-name | unbacked | on the author's never-name list: describe them instead | Acme Corp was first. |
| 3 | 15k | count | rounded | notes says 15,240; confirm the rounding is the author's | We grew to 15k users. |
...
```

After the table:

```
Fixes
1. "3x faster" has no source. Options: give me where it comes from, or I cut the sentence.
2. Acme Corp is on your never-name list. Proposed: "our first enterprise client".
3. Notes say 15,240 users. Keep "15k", or use the exact figure?
```

Close with the verdict line and, once everything is settled, what was confirmed
by whom:

```
Verdict: clear. Confirmed by you today: "15k is fine", "cut the 3x line".
```

## Statuses

| Status | Meaning | Blocks approval |
|---|---|---|
| `backed` | present in a named source, the Story Bank, or confirmed by the author | no |
| `rounded` | a source figure rounds to the draft's figure | no, but ask |
| `self` | the number counts the post's own items ("7 lessons") | no, but count them |
| `review` | an absolute, an unnamed authority, or an ask-first name | no, but read it |
| `unbacked` | a figure, date or quote with nothing behind it, or a never-name hit | **yes** |
| `manual` | a row you added by hand; give it one of the statuses above | as that status |

"Backed" is narrow on purpose. It means the same number appears in a source and
the units do not contradict each other. `47%` in the draft is backed by "47
percent" or a bare "47" in the notes, and not by "$47": that row comes back
`unbacked` with the note "same number, different unit". A bare number in the
notes backs any unit because notes are written in shorthand, which is why step
4 has you quote the line: read it and see that it is the same 47.

## The fix menu

Offer the author these, in this order, for each open row:

1. **Source it.** They point at where it comes from; you quote the line.
2. **Confirm it.** They state it in their own words now. Record it as backed by
   `author`, with today's date, and offer to add it to the Story Bank so the
   next draft does not ask again (the interviewer owns writing the bank).
3. **Replace it** with the figure the source actually has.
4. **Cut it.** Rewrite the sentence without the specific, or drop the sentence.

Not on the menu: rounding a figure until it feels safe, swapping a number for
"significant" or "many", or keeping a quote and removing the quote marks while
leaving the attribution. Each of those keeps the claim and hides the gap.

## Worked example

Draft (from a voice memo):

> We cut deploy time from 22 minutes to 9 in Q2 2025.
>
> That saved $14,200 on the March invoice. Studies show teams like ours ship
> 3x faster once the pipeline is under ten minutes.

Notes: "Deploy went from 22 min to 9 min, Q2 2025. March invoice: $14,200 saved."

Ledger:

| # | Claim | Kind | Status | Backed by / what to do |
|---|---|---|---|---|
| 1 | 3x | multiple | unbacked | not in any source |
| 2 | Studies show | authority | review | name the study or cut the phrase |
| 3 | 22 | count | backed | notes |
| 4 | 2025 | year | backed | notes |
| 5 | $14,200 | money | backed | notes |
| 6 | "under ten minutes" | manual | unbacked | number word; the notes say 9 minutes, not ten |

Rows 1, 2 and 6 are one sentence the memo never contained. The fix is to cut
it, which loses nothing the author said. The verdict is `clear` after that
with no question asked, because nothing the author claimed was in doubt.

## What the extractor reads and skips

Reads: currency amounts, percentages, multiples (`3x`), counts of 10 or more,
magnitudes (`15k`, `1.2 million`), years, dates with a month name or in ISO
form, quotes of three words or more, a short list of absolutes and
unnamed-authority phrases, and the Story Bank's never-name and ask-first lists.

Skips on purpose, because they are not claims: times of day and ratios
(`8:00`, `9:16`), links, hashtags and handles, formula and version codes,
numbers inside words, list markers, and bare single digits.

Does not parse, so you add them by hand: number words, named entities outside
the Story Bank's lists, causal and comparative claims.
