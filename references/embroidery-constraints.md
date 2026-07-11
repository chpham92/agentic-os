# Printify embroidery constraints (governing design standard)

Source: `~/Desktop/Printify/Printify Embroidery Guidelines.pdf` (Printify's
official embroidery guidelines). This is the **governing standard** for every
design in the shop — `design-brief-generation` bakes these into every image
prompt, and `mockup` checks renders against them. When the two disagree with a
"cool" design idea, these win: a design the machine can't stitch cleanly is
worthless no matter how good the concept.

## The two hard numbers that shape every design

1. **≤ 6 thread colors per design**, chosen from Printify's fixed **15-color
   palette** below. Not "roughly solid colors" — a specific, countable limit
   from a fixed set. Design to it explicitly.
2. **Everything must be bold and chunky.** Min line thickness 0.05" (~1.3 mm),
   min text height 0.25" (~6 mm), shape thickness 0.05"–0.5". Anything finer is
   auto-enlarged or dropped during digitization — i.e. the design changes out
   of your control.

## Thread palette (the only 15 colors that exist)

| Name | Hex | Thread # |
|---|---|---|
| White | #FFFFFF | 1801 |
| Black | #000000 | 1800 |
| Grey | #96A1A8 | 1718 |
| Navy | #333366 | 1966 |
| Aqua/Teal | #3399FF | 1695 |
| Purple | #6B5294 | 1832 |
| Maroon | #660000 | 1784 |
| Red | #CC3333 | 1839 |
| Flamingo | #CC3366 | 1910 |
| Orange | #E25C27 | 1987 |
| Gold | #FFCC00 | 1951 |
| Old Gold | #A67843 | 1672 |
| Kiwi Green | #7BA35A | 1848 |
| Kelly Green | #01784E | 1751 |
| Royal | #005397 | 1842 |

A design's colors should be picked from this list by name up front — then the
render, the thread, and the mockup all agree. No teal-that-isn't-#3399FF.

## Do / Don't (from the guidelines)

| Aspect | Do | Don't |
|---|---|---|
| **Color** | Solid, contrasting fills; ≤6 palette colors | Gradients, blends, subtle shading |
| **Negative space** | Clear separation between elements | Tiny gaps / thin empty slivers (fill in when stitched) |
| **Imagery** | Simple shapes, bold outlines (think icon/sticker) | Photographs, complex illustrations, thin repeating patterns |
| **Text** | ≥0.25" tall, medium-to-thick strokes, letter spacing | Thin/small fonts, fine serifs, scripts |
| **Lines** | ≥0.05" thick everywhere | Extremely fine lines, distressed textures |
| **Detail** | Simplify; strip small decorative elements | Intricate detail that won't read in thread |
| **Background** | Transparent | Solid / photographic / patterned backgrounds |

## File output

- Transparent background (PNG).
- High resolution: ≥1200×675 px or 300 DPI.
- Bold fonts, clear letter spacing.
- Printify's own advice: order a physical sample before listing a new product
  type — thread behaves differently than the screen suggests.

## The one-line mental model

**Design like it's a vinyl sticker or a simple app icon:** a handful of flat
palette colors, bold shapes, thick outlines, generous spacing, transparent
background. If it would work as a 2-inch sticker, it'll stitch.
