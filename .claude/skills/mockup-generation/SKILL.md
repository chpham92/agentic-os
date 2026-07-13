---
name: mockup-generation
description: >-
  Produce the set of listing mockup images for an embroidered product — Claude as
  the prompt-and-checklist partner, not the mockup-maker. Use when Chris says
  "make the mockups for [design]", "mockup the [breed] [product]", or has an
  approved design ready for listing images. Hands over the right prompt for each
  shot, enforces placement + offered-color rules, and can batch-generate via the
  image MCP when credits allow.
---

# mockup-generation

Third skill in the Etsy pipeline. Takes an approved design (from
`design-brief-generation`) and produces the ~6 listing mockups. This is a
**craft Chris already has a working system for** — the skill's job is to make it
repeatable and mistake-proof, not to automate the art away.

## The one rule that makes mockups faithful

**Never let the generator redraw the design.** Distortion (the dog mutating,
non-palette colors) happens only when Nano Banana is asked to *create* the design
as part of a scene. The fix, validated 2026-07-11:

1. Make the thread-textured **`emb.png` once** (prompt 0 in the library).
2. Feed `emb.png` as a **reference image** in every mockup, with a **placement**
   instruction ("add this embroidery to the center, do not make it too big"),
   never a redraw instruction.

That reframes the task from "invent a husky on a hat" to "position this exact
patch" — and the design stays faithful. Prompt library:
`references/mockup-prompt-library.md`.

## Hard rules (enforce every time)

- **Offered colors only.** Before generating, pull the product's real variant
  colors from `lib/printify` (see below) and prompt **only** those, matched to
  what the color actually looks like. Never render a color Chris doesn't sell —
  it misleads customers. This is Chris's rule, not a suggestion.
- **Placement:** hats = **centered** on the front panel above the brim; shirts /
  sweatshirts = **left chest**. (The only exception to centered is left-chest
  apparel.)
- **Publishing stays gated** — mockups feed `listing-publish`, which is human-
  gated. This skill never publishes.

### Pulling offered colors

```
set -a; source ~/Desktop/mockup-engine/.env; set +a
PYTHONPATH=~/Projects/agentic-os uv run --with httpx python - <<'PY'
import asyncio, os
from lib.printify.printify_client import PrintifyClient
async def main():
    c = PrintifyClient()
    try:
        for v in await c.get_variants(BLUEPRINT_ID, PRINT_PROVIDER_ID):
            print(v["title"])   # e.g. "Black / One size"
    finally:
        await c.aclose()
asyncio.run(main())
PY
```
(Dad hat 1729/pp99, verified: Dark Navy, Black, Khaki, Charcoal Grey.)

## The 6-photo listing set

A listing has ~6 photos, but only ~4 are *mockups* — the other two are utility
**charts** Chris reuses across listings: a **color chart** (which is why the
listing copy doesn't list colors) and a **size chart** (why the copy has no
sizing text). So this skill produces ~4 mockups, not 6. Chris's balance for the
4 (library prompt in parens):
1. Product, straight-on front (2)
2. Product at an angle (1 placement)
3. Worn / lifestyle on a person (2)
4. Flat lay with props (3) — or multi-color folded stack (4) / rack (5)

Plus (reused assets, not generated fresh each time): **color chart + size chart**.
A thread-texture close-up (6) is an optional swap-in.

## How to make each shot

- **Straight-on shots (foolproof sizing):** composite `emb.png` in **Adobe
  Express** — Chris resizes/places by hand, exact every time. Zero distortion,
  no generation needed.
- **Angled / worn / scene shots:** Nano Banana with `emb.png` as reference +
  the placement/scene prompt. Faithful; only watch size ("do not make it too
  big"). Run in Gemini directly, or batch here (below).

## Batch-generate mode (optional accelerator)

Fire several prompts at once via the image MCP (`nano_banana_pro` — same Nano
Banana model). **Credit-gated and optional:** when higgsfield credits run out,
this degrades gracefully — hand Chris the same prompts to run in Gemini himself.
The skill's value (prompts, rules, checklist) does not depend on credits.

Procedure (validated 2026-07-11):
1. `media_upload` (filename `emb.png`) → PUT the bytes to the presigned URL →
   `media_confirm` → get the `media_id`.
2. For each chosen prompt: `generate_image` model `nano_banana_pro`, with
   `medias:[{value: media_id, role:"image"}]`, filling offered colors + placement.
3. `job_display` to poll each job; download the `rawUrl` when completed.
4. Cost: 2 credits/image on the free tier — check the balance and warn Chris
   before a big batch.

## Verify before handing off

For each mockup: design faithful to `emb.png`? placement correct (centered hat /
left-chest shirt)? color an actual offered variant, rendered true? size not too
big? Reject and re-roll anything that fails — a faithful mockup is the point.

## Log the run

Write a dated note (design, colors used, which prompts, which mockups kept) to
`"$VAULT_PATH/aios/mockup-generation/YYYY-MM-DD-<desc>.md"`
(`VAULT_PATH="/Users/chrispham/Desktop/Chris P HQ"` — quote it). Create the
folder + `_index.md` on first run.

## Worked example (validated 2026-07-11)

Husky hat. Made `emb.png` (embroidered husky patch, thread texture, no bg). Fed
it as reference via the MCP with "add this husky embroidery to the center of a
[Black / Khaki] dad hat, don't make it too big" — got faithful, centered,
premium mockups on both offered colors (product-on-table + worn-on-person),
batched two at once. The earlier engine-composite approach was tried and
rejected — zero distortion but looked pasted-on; the reference+placement prompt
wins. Both saved to `~/Desktop/Printify/Husky/`.
