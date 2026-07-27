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

**Two references beat one** (2026-07-14): pass `emb.png` **plus a base
hat/scene image**. The patch reference keeps the design exact; the scene
reference keeps the product and setting consistent shot to shot.

## Draft in Gemini, render finals in Firefly 4K

**Where you run Nano Banana decides the resolution, and resolution is a hard
gate (below).** Gemini's UI emits **1024×1024 only — you cannot change it**, and
that fails Etsy/Alura. Adobe Firefly runs the *same model*
(**Model: Gemini 3.1 w/ Nano Banana 2**) with a **Resolution: 4K** setting — so
the reference+placement technique carries over unchanged. It is the same
generator, not a substitute; nothing about the craft changes.

The catch is cost, so split the work:

| stage | where | why |
|---|---|---|
| **Iterate** — nail prompt, composition, patch size | **Gemini** | seconds per image, free. Burn the reps here. |
| **Final ~4 keepers** | **Firefly, 4K** | minutes per image + **60 credits each** (~240/listing). Only ever render a prompt you've already proven. |

Never iterate at 4K — it's minutes and credits per attempt to learn something a
free 1024 draft teaches in seconds.

## Hard rules (enforce every time)

- **Resolution: every mockup ≥2000px on the short side.** Etsy wants ~2000px+;
  Alura flags anything under it and it's a scored error. **Check mechanically,
  never by eye** — same discipline as `listing-writer`'s tag gate:
  ```sh
  cd ~/Desktop/Printify/<Design> && for f in *.png; do
    w=$(sips -g pixelWidth  "$f" | awk '/pixelWidth/{print $2}')
    h=$(sips -g pixelHeight "$f" | awk '/pixelHeight/{print $2}')
    s=$w; [ "$h" -lt "$w" ] && s=$h
    [ "$s" -ge 2000 ] && echo "OK   $f ${w}x${h}" || echo "LOW  $f ${w}x${h}"
  done
  ```
  A 1024 mockup is not done, however good it looks. **Do not "fix" it by
  upscaling** — interpolation softens the thread texture, and that texture is the
  entire proof of the listing's core claim ("Real embroidery. Not a printed
  hat."). Re-render at 4K instead.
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
  no generation needed. `emb.png` is 4096², so **export ≥2000px** and these
  clear the resolution gate for free.
- **Angled / worn / scene shots:** Nano Banana with `emb.png` + a base scene
  image as references, plus the placement/scene prompt. Faithful; only watch size
  ("do not make it too big"). **Draft in Gemini, final render in Firefly at 4K**
  (see above) — a Gemini keeper is a *proven prompt*, not a finished asset.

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

## The resolution miss (2026-07-14) — why the gate above exists

Those husky mockups shipped to Etsy (listing 4538085504) at **1024×1024** and
**every one of them is flagged low-resolution in Alura** — the single remaining
error on an otherwise-89 listing. The same flag sits on the older Sesame Shiba
shirt, so it was systemic, not a slip.

Nothing upstream was wrong: `emb.png` and `Husky.png` are both 4096². The loss
was purely **Gemini's fixed 1024 output**, and the skill never checked. Note the
irony worth resisting: Printify's *own* auto-mockups are 2048² and would pass the
check — but they're generic, which is the whole reason this skill exists. Don't
buy the pixels by giving up the craft; re-render the craft at 4K.

Firefly validated the same day: same model (Gemini 3.1 / Nano Banana 2),
`emb.png` + khaki-hat scene as the two references, "create a cohesive mockup that
places the embroidered husky design onto the center of the khaki colored hat. Do
not make the size of the embroidery too big." → faithful, centered, 4K.
