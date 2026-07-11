# Mockup prompt library

Chris's proven Nano Banana (Gemini) prompts, templated. Source of truth for the
`mockup-generation` skill. `[slots]` get filled per listing. **Every prompt that
places the design carries a fidelity lock** ("do not change the design" / "exactly
like the reference image") and is fed the `emb.png` as a reference — that's what
keeps the design faithful instead of regenerated. Original: `~/Desktop/Printify/
Dog embroidery mockup prompts.docx`.

## 0. Make the embroidered design once (`emb.png`)

> create an embroidery version of this design. Focus on the thread texture. No background

Run once per design (feed the flat design). The result (`emb.png`) is the
thread-textured anchor reused as the reference in every mockup below.

## 1. Placement (the faithful-placement prompt — validated 2026-07-11)

> Using the reference image, add this [breed] embroidery to the center of the
> [offered-color] [product]. Keep it exactly as the reference — same colors and
> design — and do not make it too big. [scene]

- **Hats → center** of the front panel. **Shirts/sweatshirts → left chest.**
- The only failure mode is *size* (may come out too big) — hence "do not make it
  too big." For exact size, composite `emb.png` in Adobe Express instead.

## 2. Lifestyle — worn

> Create a high quality, hyper-realistic lifestyle mockup showing this [product]
> worn by a [woman/man] in [a cozy setting / outdoors]. Make sure the embroidery
> is [centered on the hat / on the left chest] exactly like the reference image.
> Do not change the original design of the embroidery.

## 3. Flat lay with props (size reference + editorial)

> Styled flat lay, shot directly overhead, natural window light from left.
> [Product] laid flat, [center chest / left chest] embroidery visible. [Breed]
> embroidery design clearly shown. Surrounding props: a worn leather dog leash
> coiled to the left, a tennis ball to the right, small dog treat bag top right
> corner, [autumn leaves / spring flower petals] scattered loosely around edges.
> Light cream wood surface underneath. Warm natural tones. No human hands, no
> shadows blocking embroidery, no cluttered props. Photorealistic, 4K.

## 4. Folded stack — multi-color (shows offered colors)

> Generate a hyper-realistic embroidery preview of these [product]s folded and
> stacked on a rustic wood table. Colors: [list ONLY offered variant colors].
> Focus on the thread texture. Do not change the design of the embroidery.

## 5. Clothing rack — multi-color

> Generate a hyper-realistic embroidery preview of these [product]s hanging on a
> clothing rack. Focus on the thread texture. Do not change the original design.
> Make sure the embroidery is [placement] exactly like the reference image.

## 6. Thread-texture close-up

> Generate a hyper-realistic embroidery preview of this [product]. Focus on the
> thread texture. Do not change the design of the embroidery.

## 7. Product video (optional)

> A 10-15 second product video of a [offered-color] [product] lying flat on a
> clean white surface. The camera slowly rotates clockwise in a smooth continuous
> motion from a slightly elevated front-facing angle. The [placement] embroidery
> comes into focus mid-rotation, revealing stitched thread texture. Soft natural
> light from a window to the left. No music, no text, no transitions. 4K. Clean,
> premium, handcrafted feel.

## Listing title format (hand-off to listing-writer)

> [Breed] Mom Embroidered [Product] | Dog Lover Gift
