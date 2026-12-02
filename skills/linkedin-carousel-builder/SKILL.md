---
name: linkedin-carousel-builder
description: "Build a LinkedIn carousel (document post) or a 2-10 image grid from a topic, notes or an existing post. Produces a slide-by-slide script with a cover hook, one idea per slide, a closing slide, the caption and the document title, lints it against LinkedIn limits, then renders the slides as images. Use for carousel, document post, PDF post, slides, swipe post, or a planner day marked Carousel. Not for a text post (use linkedin-post-writer)."
license: MIT
metadata:
  author: linkedin-skills contributors
---

# LinkedIn Carousel Builder

The content planner assigns carousels; this skill builds them. The output is a **slide script**: what each slide says, what it shows, the caption that sits above the deck and the title LinkedIn asks for. The script is the thing the author approves, and it is complete enough to build in any design tool when no image layer is connected.

A carousel is a text post that has been cut where a reader would pause. It works when each cut leaves something that stands on its own. It fails when a paragraph is sliced into nine pieces and the reader has to swipe to finish a sentence.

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

- "Make a carousel about X", "turn this post into slides", "document post", "PDF post", "swipe post"
- A content-plan day whose format is Carousel
- A post that is a sequence, a comparison or a checklist and reads as a wall in text

Say so, and offer a text post instead, when the material is one story or one argument. A story cut into slides loses the voice that carried it. Hand that to `linkedin-post-writer`.

## Input

- **Topic, notes, or an existing post** to convert. For a conversion, the original is the source: no slide may say more than it did.
- **Goal** (reach, saves, leads): it decides the structure. See `references/slide-structures.md`.
- **Delivery:** `document` (the swipeable carousel; default) or `grid` (2-10 images in one post). See "Two ways to ship" below.

## Output

One slide script in this exact format. The lint parses it, so the field names matter:

```
Title: <document title, shown above the deck; required for a document>
Format: document

## Slide 1 · cover
Headline: <the hook; reads at thumbnail size>
Body: <optional second line>
Visual: <what the slide shows: a number, a diagram, a screenshot, nothing>
Alt: <one sentence for a screen reader; required for a grid image>

## Slide 2
Headline: ...
Body: ...

## Slide 8 · close
Headline: <the takeaway in one line>
Body: <one specific question>

## Caption
<the post text above the deck>
```

## Steps

1. **Check there is a carousel in it.** List the beats. Fewer than five that stand alone means a text post or an image; say so before drafting.
2. **Pick the structure** from `references/slide-structures.md` (steps, mistakes, before and after, framework, data story, teardown). One structure per deck.
3. **Write the cover.** It is the hook and the thumbnail at once. Use the formulas in `../../references/hook-formulas.md`; a number or a plain claim, 12 words at most, no question.
4. **Write the slides.** One idea per slide. The default budget is 12 words a slide (headline plus body), from `../../references/algorithm-heuristics.md`: it is a benchmark and loses to clarity, so a slide that needs 18 words gets them and the lint is told (`--slide-words 18`). Every slide must make sense if it is the only one screenshotted.
5. **Write the close.** The takeaway, then one question a reader could answer from their own work. No "follow for more", no "comment X to get it".
6. **Write the caption** in the author's voice: two to five lines that say why the deck exists and what is in it, in different words from the cover. No link in it; a source link goes to the first comment through `linkedin-first-hour`.
7. **Lint.** Save the script in the user's working folder and run:
   ```bash
   python3 "${CLAUDE_SKILL_DIR}/../../scripts/format_lint.py" carousel deck.md
   ```
   Outside a Claude Code plugin: `python3 <bundle root>/scripts/format_lint.py carousel deck.md`. Fix every error. Read each warning and either fix it or say why it stands.
8. **Check the facts.** Any figure, date, name or quote on a slide goes through `linkedin-claim-checker` with the source material. A number on a slide gets screenshotted and travels without its context, so it has to be right there.
9. **Show the script for approval** with the lint line and the claim verdict. Nothing is rendered or published before the author approves the words: rendering costs credits, and words are cheaper to change than slides.
10. **Render.** Follow "Rendering" below.
11. **Ship.** Follow "Two ways to ship".

## Two ways to ship

| | Document (swipeable) | Grid (2-10 images) |
|---|---|---|
| What the reader sees | one slide at a time, swipe to advance | a collage; tap to open |
| Best for | 6-9 slides read in order | 2-4 visuals that work side by side |
| Publishing | **manual.** The bundle's write layer attaches images, not documents, so the author uploads the PDF in LinkedIn's composer and types the title | `lib.publish("post", caption, target_url, media_urls=urls)` after approval |
| Alt text | add the document title; LinkedIn reads the PDF text if it has any | one `Alt:` line per image, pasted in the composer |

For a document: render the slides, have the author combine them into one PDF in slide order (any tool that exports PDF), then give them the copy-paste block: caption, title, and the first-comment text if there is one. Say plainly that the upload is theirs to do; do not imply the post was scheduled.

## Rendering

The rendering rules (backends, cost guard, brand overlay, manual mode, refine instead of regenerate) are owned by `../linkedin-humanizer/sub-skills/illustration.md`. Read it; this section only adds what is specific to a deck.

- **Slides are text-led, so use templates, not an image model.** `lib.available_templates()` lists the live templates with their slots, sizes and prices. Pick one that has a headline and a body slot and render each slide with `lib.card(template, slots, size="4:5", style="brand")`.
- **One look for the whole deck.** Pass the same `style` to every call: `"brand"`, or one explicit style dict. Never `"auto"` here, because it rotates the look between calls and the deck stops reading as one piece.
- **Size 4:5** for every slide. Mixed sizes break the document viewer's rhythm.
- **Say the total before rendering.** Slides times the template's price, from `lib.available_templates()`. Render the cover first, show it, and continue on a yes.
- **A `Visual:` that needs art** (a scene, an illustration) is one `lib.illustrate(prompt, kind="carousel")` call for that slide, with the words kept in the overlay as the sub-skill says.
- **No image layer:** the script is the design brief. Hand it over as is; each slide block already says what goes on it.

## Hard rules

Global voice rules: `../../references/voice-rules.md`. Additional skill-specific rules:

- The cover and the caption follow the hook rules; the cover is never a question and never the caption repeated.
- One idea per slide. A sentence never continues onto the next slide.
- Nothing on a slide that the source material or the author did not say. A conversion never adds a figure the original lacked.
- No link on a slide: it cannot be clicked in the document viewer.
- The last slide asks one specific question or states the takeaway. No follow-request, no comment-gate.
- The caption stays under 3000 characters and carries no link.
- A slide script with a lint error is not shown for approval.
- Never attach or publish a rendered slide the author has not seen.

## Files

- `SKILL.md` - this file
- `references/slide-structures.md` - six deck structures with slide-by-slide roles, cover patterns, the close
- `../../scripts/format_lint.py` - the lint CLI (standard library only)
- `../../lib/formats.py` - what it runs: the parser and every limit, in one place

## Related skills

- `linkedin-content-planner` - assigns the Carousel days this skill builds
- `linkedin-post-writer` - the text post, and the better choice for a single story
- `linkedin-claim-checker` - backs every figure before a slide is rendered
- `linkedin-humanizer` - scrubs the caption; its illustration sub-skill owns rendering
- `linkedin-first-hour` - the first comment (source link) and the launch window
- `linkedin-post-retro` - log the result with `--format carousel` to learn whether decks earn their cost for this author
