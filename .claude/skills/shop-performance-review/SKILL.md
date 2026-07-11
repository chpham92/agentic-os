---
name: shop-performance-review
description: >-
  Run a periodic review of the Etsy shop (Low Effort Club Studio) that no
  dashboard gives on its own: integrated profit, per-listing ad ROAS triage, and
  flagged decisions. Use when Chris says "run the shop review", "review last
  month/week", drops an Etsy Orders CSV + Stats/Ads screenshots, or on schedule.
  Reports and flags — the human decides. Never changes ads or listings itself.
---

# shop-performance-review

The shop had **no review process at all** before this — ads spent unattended
while each Etsy dashboard showed a rosy partial number. This skill stitches the
sources into the picture none of them show: **are you actually making money, and
where is ad spend leaking?**

## Inputs (Chris exports/screenshots these; no Etsy API in v1)

- **Orders CSV** — Shop Manager → Settings → Options → Download Data → Orders.
  Money truth: order value, discounts, net, geography, coupons, SKUs.
- **Shop Stats screenshot** — the Stats page for the period. Traffic truth:
  visits, conversion, favorites, follows, reviews (the CSV has none of these).
- **Etsy Ads screenshots** — the overall stats (spend, ROAS) AND the per-listing
  table (spend/orders/ROAS per listing). The per-listing table is where the real
  decision lives.
- Optional: Pinterest (Alura) traffic once there's enough history.

**Pull all sources for the SAME date range.** The June validation mixed a
calendar-month CSV with a rolling-30-day Stats window and the counts didn't tie
out — align the windows.

## The reconciliation rule (do not confuse the sources)

The CSV and Stats will never match line-for-line. Encode why:

- Etsy Stats **"Revenue" = Σ(order value − discount)** for orders it attributes
  to the window — NOT net, NOT what Chris keeps, NOT the CSV order totals.
  (Validated: June's $146.41 = Kalee+Rachel+Gary values minus their discounts.)
- Etsy's rolling window and the CSV's calendar range disagree on boundary orders
  (June: Etsy counted 3, CSV had 4 — Logan on the 12th fell outside Etsy's window).
- **Use CSV for money, Stats for traffic. Never force the order counts to agree**
  — note the discrepancy instead.

## Method

1. **Parse the CSV** → orders, item value, discounts, card fees, net collected,
   AOV, items, coupon usage, geography. A small Python pass is fine.
   - **Per-product attribution:** the order CSV's `SKU` is a variant id. Map it via
     the "Currently for Sale Listings" CSV (Download Data) — but that file's `SKU`
     column is a **comma-separated list of every variant** for the listing, so
     match by *membership in the split list*, not exact string equality (this is
     easy to get wrong — validated 2026-07-11). Skip the literal `unavailable_sku`.
     Gives units-sold per product, which is what cross-references against the
     per-listing ad table (a top seller with poor ad ROAS = cap the ad, keep the
     listing; the *ads* waste, not the product).
2. **Read the Stats screenshot** → visits, conversion, favorites, follows, reviews,
   traffic trend shape.
3. **Read the Ads screenshots** → overall spend + ROAS, and the per-listing table.
4. **Build the integrated P&L** — this is the headline:
   ```
   net collected (CSV Order Net)
     − ad spend
     − other Etsy fees (~6.5% transaction + listing, estimate if not itemized)
     − COGS (Printify product cost)
     = net profit
   ```
   **COGS:** pull real per-product cost from Printify via `lib/printify` when the
   SKU→product map exists; otherwise estimate and **label it ESTIMATED**. Never
   present an estimated profit as exact.
5. **Per-listing ad triage** — classify each advertised listing:
   - **Winner** (high ROAS, low spend) → recommend more budget.
   - **Drain** (high spend, ROAS near/below 1) → recommend cap or pause.
   - **Zero-return** (spend, 0 orders) → recommend off.
   - POD rule of thumb: **ROAS under ~3 likely loses money after COGS** — flag
     overall ad profitability, not just per-listing.
6. **Flag decisions, don't make them** (Prime rule 6 — ads/money are human gates).
   Report + flag; the human decides. Rank flags by dollar impact.

## Output

A dated review note to `"$VAULT_PATH/aios/shop-performance-review/YYYY-MM-review.md"`
(`VAULT_PATH="/Users/chrispham/Desktop/Chris P HQ"` — quote it). Structure:
headline profit verdict → reconciliation → traffic/engagement → ad ROAS triage →
flagged decisions (ranked by $) → data gaps → self-eval. Create the folder +
`_index.md` on first run; add each review to the index.

**Dual-write to Supabase is deferred** — Supabase isn't set up yet (Phase 0 TODO).
When it exists, also write metrics/approvals rows (dual-write rule). Until then,
the vault note is the record.

## Never fabricate

If a number is missing (COGS, a window that doesn't align, ad data not provided),
say so and estimate transparently — the weekly CSV/screenshots are the source of
truth (CLAUDE.md). A confident wrong P&L is worse than a flagged estimate.

## Worked example (validated 2026-06)

First run surfaced that June was **~break-even/loss** once discounts (6/6 orders,
~21% off), ad spend ($127.69 at ROAS 1.4), Etsy fees, and est. COGS were stacked
— and that the **America 250 Fighter Hat ate 54% of the ad budget at ROAS 1.06**
while the **Corgi hat at ROAS 8.13 was starved**. Full note:
`aios/shop-performance-review/2026-06-review.md`.
