---
name: listing-writer
description: >-
  Write ready-to-publish Etsy listing copy (title, description, 13 tags) in
  Chris's voice for an embroidered product, with Etsy's tag limits mechanically
  enforced. Use when Chris says "write the listing for [product]", "listing copy
  for [breed] [product]", or has an approved design + mockups ready to list.
  Produces copy only — publishing is gated (listing-publish). Replaces the old
  etsy-listing-writer.
---

# listing-writer

Last skill in the pipeline: turn a finished product (design + mockups) into
paste-ready Etsy copy. Its real value is speed — getting the copy done fast so
the time goes to mockups (the actual bottleneck).

## Inputs

- Product, breed, design, and **offered variant colors** — from the pipeline
  (niche-research / design-brief / mockup), or pull colors from `lib/printify`.
- Optional **Alura keyword handoff** — if Chris pastes keyword research, it is
  the SEO source of truth: front-load the primary in the title, pull long-tail
  tags from it first, never use anything under "avoid." Note Alura's **Score
  column is not the quality signal** — a 99-scoring tag can still be flagged low
  quality (see the 10-char floor below).

## The hard rules this skill exists to enforce

Mechanical, not advisory — models cannot reliably count characters, and the old
skill *told* the model the tag rule and it still failed. **Run a real Python
count** over every tag and the title; never eyeball. Re-run it after any later
Alura swap.

**Tags: exactly 13, each 10–20 characters** (including spaces), no duplicates.
- **≤20** is Etsy's limit.
- **≥10** is Alura's: it flags every tag of **9 chars or fewer** as *low quality*.
  Measured across 26 tags on two live listings, the split is perfectly clean and
  the boundary is exactly 9/10 — `husky hat`(9) and `shiba inu`(9) flagged;
  `husky gift`(10) and `dog mom cap`(11) clean. It is **not** word count
  (`dog dad` fails, `japanese dog` passes) and **not** Alura's Score column
  (`shiba inu` scores 99 *and* is flagged low quality — they measure different
  things; do not pick tags by Score alone).

**Title: ≤140 chars and NO REPEATED WORDS.** The repeat check is what actually
limits title length in practice — not a character budget. Use every non-repeating
word you can earn; don't pad with words you've already spent.

## How Alura scores this (write against the model, not vibes)

**A focus keyword = a tag that appears verbatim and contiguous in the title,
inside roughly the first 50 characters.** All three parts matter:

- *Verbatim + contiguous:* "Husky **Embroidered** Dad Hat" matches neither
  `husky hat` nor `husky dad hat` — the inserted word breaks both.
- *Within ~50 chars:* measured — a tag at chars 41–54 counted; one at 50–60 did
  **not**, despite being a real tag sitting right there in the title. Anything
  past that window earns no focus keyword (it may still feed Etsy's own search,
  which is why a longer title isn't wrong — it just isn't scored).
- *Overlaps are free:* `Siberian Husky Embroidered Hat` yields BOTH
  `siberian husky` (0–13) and `embroidered hat` (15–29) off one shared span.
  **Chaining tags so they abut is the whole technique.**

**So design tags and title together, not in sequence:**
1. Pick the 13 tags first (10–20 chars each).
2. Build the title by chaining the strongest ones so they abut, best at char 0.
3. If the title needs a phrase to work, **add that phrase as a tag** so it counts.
4. Python-check: no repeated words, ≤140, and each intended focus keyword really
   is verbatim inside the first ~50 chars.

## Voice & structure (Chris's voice, under Alura's constraints)

His voice is the point of this skill — Alura's own generator already writes
competent generic copy, and using it trades the shop's personality for nothing.
The constraints and the voice do **not** conflict; satisfy both.

**Title** — pipe-separated, built by the chaining rule above. No fixed template:
a template bakes in repeated words. Worked example (scored 89):
`Siberian Husky Embroidered Hat | Dog Breed Cap` → 3 focus keywords in 46 chars,
zero repeats.

**Description** — his voice, in this order:
1. A punchy, funny, second-person hook (2–3 sentences) with an emoji or two.
   **The focus keyword must appear here, inside the first 160 characters** —
   Alura checks it, and burying it deep fails the check. This costs nothing:
   "Some dogs are calm. Your **Siberian Husky** has two ice-blue eyes…" keeps the
   joke and puts the keyword at char 20.
2. What it is, one line — the design + "stitched in real thread."
3. The quality callout, verbatim: **"Real embroidery. Real quality. Not a printed hat."**
4. An emoji "🐾 Perfect for:" bullet list — audience + gift occasions.
5. A short close.
6. The made-to-order note (below), verbatim, last.

**Plain text only.** Etsy renders no markdown — no `**bold**`, no `*italics*`.
Alura's own house style also avoids em dashes (an AI tell); prefer commas and
periods. Emojis sparingly, as above.

**Do NOT by default:**
- **List the colors.** The color-chart *image* conveys them, and many items have
  too many colors to list. Include colors only when it genuinely helps (few
  colors, no chart) — and then only *offered* variant colors, never invented ones.
- **State sizing/specs in text.** The size-chart *image* covers it.

**Tags** — a single comma-separated line, copy-paste ready. Multi-word long-tail
phrases; the 10-char floor rules out the short broad ones anyway. Cover: what it
is, breed, audience (mom/dad/owner/lover), gift angle, product type — plus any
phrase the title needs to earn a focus keyword. Pass the character gate above.

## Hand-off: what happens after the copy (Alura, Chris's step)

The copy is not the whole score. After pasting into Alura, Chris:
- **Generates the listing video** (Listing video generator → Gallery glide /
  Gentle reveal / Rapid showcase, built from the mockups). **Worth +5 points** —
  it is not optional polish.
- Checks the remaining flags. **High-resolution images is the one this pipeline
  still fails** — every husky mockup was flagged. That's a `mockup-generation`
  problem (output resolution), not a copy problem; it is the next real gap.

## Made-to-order note (verbatim, always last)

```
Because this item is made to order, returns and exchanges are not accepted.
Please review your order carefully before purchasing. If there is a problem
with your item when it arrives, please reach out and I'll do my best to help.
```

## Listing photo context (so the copy doesn't duplicate images)

A listing has ~6 photos: **~4 mockups + a color chart + a size chart** (see
`mockup-generation`). Colors and sizing live in those charts — which is why the
description doesn't repeat them.

## Log the run

Write the final copy to `"$VAULT_PATH/aios/listing-writer/YYYY-MM-DD-<desc>.md"`
(`VAULT_PATH="/Users/chrispham/Desktop/Chris P HQ"` — quote it). Create the
folder + `_index.md` on first run.

## Worked example — and the failure that produced these rules (2026-07-14)

The husky hat went live from this skill's v1 output and **scored 67 in Alura**.
Chris's hand-fixed version scored **89**. What v1 got wrong, and why:

| | v1 output (67) | Chris's fix (89) |
|---|---|---|
| title | `Husky Embroidered Dad Hat \| Siberian Husky Gift \| Dog Mom Cap \| Embroidered Baseball Hat \| Adjustable` (101 ch) | `Siberian Husky Embroidered Hat \| Dog Breed Cap` (46 ch) |
| focus keywords | 2 — and the leading 25 chars earned **none** | 3, starting at char 0 |
| repeated words | husky, embroidered, hat ✗ | none ✓ |
| tags | `husky hat` (9 ch) flagged low quality | swapped for `dog breed cap` (13 ch) |
| description | focus keyword ~450 chars deep ✗ | keyword inside first 160 ✓ |

**The v1 title came from a fixed template in this very skill** — which hard-coded
"Embroidered" twice and padded past the 50-char window. The model followed
instructions perfectly; the instructions were wrong. That's why the title rule
above is a *technique* (chain exact tags, no repeats), never a template.

Chris made exactly ONE tag swap (`husky hat` → `dog breed cap`) and added that
tag specifically so his new title's second half would score — the co-design step.

Live listing: Etsy 4538085504. Copy: `aios/listing-writer/2026-07-11-husky-hat.md`
(pre-fix; the published listing carries Chris's corrected copy).
