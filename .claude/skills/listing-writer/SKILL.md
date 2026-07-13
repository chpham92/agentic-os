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
  tags from it first, never use anything under "avoid."

## The one hard rule this skill exists to enforce

Etsy tags: **exactly 13, each ≤20 characters including spaces.** The old skill
*told* the model this and it still failed — because models can't reliably count
characters. So this is **mechanical, not advisory**:

- After drafting tags, **actually count each tag's length** (a tiny Python pass
  is the reliable way — do not eyeball it), and fix any that exceed 20, aren't
  exactly 13 total, or duplicate.
- Every later Alura swap gets run back through the same count before it's used.
- Title: ≤140 chars — also checked, not eyeballed.

Validated 2026-07-11: the husky-hat tag set passed a real character-count gate;
that gate is the deliverable, not a suggestion.

## Voice & structure (match Chris's existing listings)

**Title** — pipe-separated segments, main keyword front-loaded, ≤140 chars:
`[Breed] Embroidered [Product] | [Breed] Gift | Dog Mom Cap | Embroidered Baseball Hat | Adjustable`

**Description** — his voice, in this order:
1. A punchy, funny, second-person hook (2–3 sentences) with an emoji or two.
2. What it is, one line — the design + "stitched in real thread."
3. The quality callout, verbatim: **"Real embroidery. Real quality. Not a printed hat."**
4. An emoji "🐾 Perfect for:" bullet list — audience + gift occasions.
5. A short close.
6. The made-to-order note (below), verbatim, last.

**Do NOT by default:**
- **List the colors.** The color-chart *image* conveys them, and many items have
  too many colors to list. Include colors only when it genuinely helps (few
  colors, no chart) — and then only *offered* variant colors, never invented ones.
- **State sizing/specs in text.** The size-chart *image* covers it.

**Tags** — a single comma-separated line, copy-paste ready. Prefer multi-word
long-tail phrases over single words. Cover: what it is, breed, audience
(mom/dad/owner/lover), gift angle, product type. Pass the character gate above.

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

## Worked example (validated 2026-07-11)

Husky Embroidered Dad Hat — full title/description/tags in Chris's voice; the 13
tags passed a real ≤20-char count. Copy: `aios/listing-writer/2026-07-11-husky-hat.md`.
