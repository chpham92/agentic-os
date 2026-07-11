---
name: design-brief-generation
description: >-
  Turn a breed × product pick into an embroidery-safe design concept and a
  ready-to-run image-gen prompt for Nano Banana (Gemini) / Adobe Firefly. Use
  when Chris says "help me design [breed]", "here's the Alura data for [breed]",
  "design brief for [breed] [product]", or hands over a pick from niche-research.
  Output is a concept + a prompt Chris runs himself — the human picks the winning
  generation.
---

# design-brief-generation

Second skill in the Etsy pipeline. Consumes a `niche-research` pick (breed ×
product + blueprint id) and the embroidery constraints, and emits a design the
Printify machine can actually stitch — plus the exact prompt to generate it.

**Governing standard:** `references/embroidery-constraints.md`. Read it every
run. The two hard limits it sets: **≤6 thread colors from a fixed 15-color
palette**, and **everything bold/thick/flat** (no gradients, fine lines, photos,
or fine detail). A design that violates these is worthless no matter how good it
looks on screen — Printify's auto-digitizer will silently change it.

## The three iteration-killers (why this skill exists)

The validated session surfaced what actually drives repeat attempts. Each has a
fix baked into the method below:

1. **The image model ignores the color spec.** Most common failure. → State the
   palette emphatically, and **verify the generated output actually used those
   colors** before moving on; if it drifted, re-prompt harder, don't proceed.
2. **Dogs come out cartoony instead of realistic.** Chris fixes this by swapping
   to breed-accurate palette colors (corgi orange #E25C27 → old gold #A67843). →
   **Pick breed-accurate palette colors up front**, so the first generation is
   already realistic.
3. **The prompt isn't creative / he wants other angles.** → **Offer 2–3 concepts
   or angles up front** (front-face icon, side profile, etc.) so Chris chooses
   rather than re-prompting from scratch.

## Method

1. **Confirm the pick.** Breed, product, blueprint id (from the niche-research
   shortlist in `aios/niche-research/`). Note the stitch area — a hat front is
   small (~3"), so favor a single bold subject over a busy scene.

2. **Map breed → palette up front (iteration-killer #2).** Translate the breed's
   real coloring to the nearest palette threads. Realistic, not cartoon-bright.
   ≤6 colors, usually 3–4 is plenty. Starters (extend as you learn):
   | Breed | Realistic palette threads |
   |---|---|
   | Husky | Grey #96A1A8, White #FFFFFF, Black #000000, Aqua eyes #3399FF |
   | Corgi | Old Gold #A67843, White #FFFFFF, Black #000000 (not Orange) |
   | Beagle | Old Gold #A67843, White #FFFFFF, Black #000000 |
   | Shih Tzu | Old Gold #A67843 or Grey #96A1A8, White, Black |
   Pull the palette (name/hex/thread#) from the constraints reference.

3. **Offer 2–3 concepts/angles (iteration-killer #3).** e.g. front-face mascot
   icon (default, reads best small), bold side profile, or head+shoulders. One
   line each, then a full prompt for the recommended one.

4. **Write the prompt with constraints baked in.** Use the template below. Name
   every color + hex explicitly (iteration-killer #1). Never say "sticker" or
   "die-cut" — that produces an unwanted white border ring that embroidery
   can't use; say "no white outline or border around the design."

5. **Verify the returned generation (iteration-killer #1).** When Chris pastes
   the result, check against the constraints before blessing it: exactly the
   named palette colors? no gradient/shading creeping in? no white border halo?
   bold enough lines to survive at stitch size? Flag anything borderline (fine
   internal lines near the 0.05" min) and suggest thickening or a Printify sample.

## Prompt template (Nano Banana / Firefly)

```
Flat vector embroidery design of a stylized [breed] [face / side profile],
[composition, e.g. front-facing symmetrical, friendly confident expression].
Bold minimal icon/patch style. Built from ONLY [N] solid flat colors, no
gradients or shading — [element: Color Name (#hex); repeat per element].
Thick uniform outlines, chunky simple shapes, generous negative space between
elements. No white outline or border around the design, no sticker cut-line.
No fur texture, no fine detail, no thin lines, no photographic realism.
Isolated on a transparent background, centered, high resolution. Must read
clearly at [stitch size, e.g. 3 inches] wide.
```

## Output contract

- 2–3 named concepts, one recommended.
- A ready-to-run prompt for the recommendation.
- The **thread-color map** (element → Name / #hex / thread#) — this hands
  cleanly to `mockup` (align the design on the blank) and `listing-writer`
  (color mentions in copy). Keeping colors named-from-palette means design,
  thread, and mockup all agree.
- No human gate before generating; Chris picks the winning image. Publishing is
  gated later (listing-publish).

## Generation workflow (Chris's tools)

Chris generates in **Nano Banana (Gemini)** then removes the background in
**Adobe Firefly** (no watermark). This skill outputs the prompt; it does not
generate. If a quick sanity preview is ever wanted before he spends attempts,
that's optional and separate — the real target is his tools.

## Log the run

Write a dated note (concept, final prompt, thread-color map, which generation
won) to `"$VAULT_PATH/aios/design-brief-generation/YYYY-MM-DD-<desc>.md"`
(`VAULT_PATH="/Users/chrispham/Desktop/Chris P HQ"` — quote it). Create the
folder + `_index.md` on first run. This is the OS's only automation-writable
path (CLAUDE.md, Prime rule 7).

## Worked example (validated 2026-07-10)

Husky hat → front-face mascot icon, 4 threads (Grey/White/Black + Aqua #3399FF
eyes). Prompt run in Nano Banana → Firefly bg removal produced an embroidery-safe
husky **first try** ("really impressed"). The only fixes were the sticker-border
removal (now in the template) and a note to thicken the finest muzzle lines. Full
session: `scratchpad/design-brief-session.md` at validation time.
