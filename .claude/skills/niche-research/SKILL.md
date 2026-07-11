---
name: niche-research
description: >-
  Find the next breed × product to launch in the Etsy embroidery shop (Low
  Effort Club Studio) by crossing Alura demand data against the live Printify
  embroidery catalog. Use when Chris says "help me find the next breed/product
  to make", "what should I make next", "run niche research on [breed]", or is
  deciding what to add to the shop. Produces a tiered, scored shortlist of
  breed×product candidates — it surfaces and ranks options, the human picks.
---

# niche-research

Surfaces what to make next. The shop's failure mode (found in the Phase 1
audit) is defaulting every idea to `[breed] + shirt/sweatshirt` — the most
saturated, least embroidery-flattering lane — while 50+ other embroidery
blueprints go untried. This skill forces the two axes to cross:

- **Demand axis** — Alura keyword data. Chris pastes screenshots; there is no
  Alura API, so you never fabricate these numbers. If a number you need wasn't
  provided, ask for that specific pull rather than guessing.
- **Product axis** — the live Printify embroidery catalog:
  `references/printify-embroidery-catalog.md` (56 blueprints as of 2026-07-10).
  Regenerate it if stale — never cite the catalog from memory:
  ```
  set -a; source ~/Desktop/mockup-engine/.env; set +a
  PYTHONPATH=~/Projects/agentic-os uv run --with httpx \
      python -m lib.printify.embroidery_catalog \
      -o references/printify-embroidery-catalog.md
  ```

## Input contract

For each candidate breed, the demand pull must span **product variants, not
just shirt**. The whole point is to test embroidery-flattering lanes. Ask Chris
to pull Alura for:

- `[breed] embroidered shirt` and `[breed] embroidered sweatshirt` (the baseline)
- `[breed] embroidered hat` (usually the strongest headwear term — see below)
- `[breed] embroidered beanie`
- `[breed] embroidered blanket`
- one more embroidery-flattering lane if relevant (polo, quarter zip, tote)

From each Alura screenshot, read all four tiles: **Search volume**,
**Competition** (+ its Low/Medium/High tag), **Conversion rate** (+ tag),
**Score** (0–100, Alura's own demand-vs-competition potential), and the
**trend chart** (this year's blue line vs last year's gray).

## How to read the data

Two layers, in order:

1. **Quick filter — Score + the three tiles.** Alura's Score is the fastest
   signal (Chris uses it as a first glance): 70+ High is a strong candidate,
   50s Medium is marginal, below ~40 is usually a pass. Then sanity-check
   volume vs competition (a rough demand/supply ratio >1 is favorable) and
   conversion (Very High / High means it sells when found).

2. **Trend interpretation — where it stands *right now*.** This is the part
   that beats a naive read. Classify the blue line's shape:
   - **Healthy repeating** (peaks that recur year over year, blue ≥ gray) →
     evergreen, make it as a staple. *(husky hat, husky sweatshirt)*
   - **Single spike** (one tall peak, flat otherwise) → seasonal; time the
     launch ~4–6 weeks before the peak so it's indexed, don't expect
     year-round pull. *(beagle sweatshirt, corgi beanie — both Sep/Oct spikes)*
   - **Softening** (blue below last year's gray, peak not repeating) → hold,
     add no new SKUs even if shop history liked it. Forward search demand
     outranks past sales for a *new* SKU decision. *(shih tzu, mid-2026)*
   - **Flat + low conversion + low Score** → dead, skip.

### The volume = 0 trap (do not skip this)

Alura "Search volume" is for the **exact phrase** typed. A product variant
reading 0 is NOT automatically worthless — read the 0 against conversion and
competition:

- **0 volume + 0% conversion + low Score → genuinely dead.** Skip.
  *(husky quarter zip: 0 / 0% / 25.)*
- **0 exact volume + high conversion + near-zero competition → untapped
  long-tail.** Nobody searches the exact phrase, but nobody's making it either
  and it converts when found. A "build it and rank instantly" experiment —
  make one, don't headline it. *(husky blanket: 0 vol but 7 competitors,
  2.40% Very High conversion.)*
- **Term mismatch:** the same physical product sells under different search
  words. `hat` (75 vol) vastly outsells `beanie` (0 vol) for the same knit cap.
  If you recommend a low-volume-term product, title it with the higher-volume
  synonym.

## Output contract

A **tiered, scored shortlist** of breed × product candidates. Tiers, not a flat
ranking, because the right action differs by type:

- **Tier 1 — Make now:** proven demand, converts, healthy repeating trend.
- **Tier 2 — Seasonal:** real demand but spike-shaped; give the launch-by date.
- **Tier 3 — Low-competition experiment:** untapped long-tail; "make one."
- **Tier 4 — Hold / skip:** softening or dead, with the reason.

For each candidate name the specific Printify blueprint id(s) from the catalog
reference so it hands cleanly to `design-brief-generation` (the next skill in
the pipeline). No human gate — this is exploratory; Chris picks from the tiers.

## Log the run

Per the OS's close-the-loop rule, write a short dated note of what was researched
and the shortlist produced so future runs (and the weekly review) can see what
was already considered. Path: `"$VAULT_PATH/aios/niche-research/YYYY-MM-DD-<desc>.md"`
where `VAULT_PATH="/Users/chrispham/Desktop/Chris P HQ"` (quote it — spaces). This
is the OS's designated machine-write folder (CLAUDE.md, Paths + Prime rule 7);
create `aios/niche-research/` on first run with an `_index.md`, and add each note
to that index. Do not write elsewhere in the vault.

## Worked example (the validated 2026-07-10 run)

Crossing husky/beagle/shih-tzu against the catalog surfaced **husky embroidered
hat** (3.51% conversion, healthy repeating trend) — a Tier-1 winner the old
breed→shirt process would never have found — flagged **shih tzu as softening**
(hold), and killed a **quarter-zip** guess on the data. Full session:
`scratchpad/niche-research-session.md` at validation time.
