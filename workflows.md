# Workflow Audit — Etsy shop ops (Low Effort Club Studio)

## Audit metadata

- **Domain:** Etsy shop ops — embroidered pet-breed apparel, Printify fulfillment, Low Effort Club Studio
- **Date:** 2026-07-10
- **Passes run:** session mining (attempted, no usable evidence) / interview (full) / calendar walk (full)
- **Evidence base:** 0 usable sessions (see note below); interview: yes (6 questions + follow-ups); calendar walk: yes
- **Auditor notes:** Session mining came up empty — the only Claude Code history on this machine is 4 sessions total, none of which are actual Etsy work (keyword hits were false positives from memory-file context, e.g. "Chris's projects overview"). The niche research → Claude chat → design work happens in **claude.ai in a browser, not Claude Code**, so it isn't captured in local session logs at all. This audit is built entirely on the interview and calendar walk — treat frequency/time estimates as self-reported, not measured, and revisit at re-audit once real session/run history exists.

## Inventory

| # | Workflow | Description | F | T | D | Score |
|---|----------|-------------|---|---|---|-------|
| 1 | mockup-generation | Generate embroidery-first design, align on blank product mockups (Nano Banana/Firefly + Adobe Express), catch distorted renders by eye, iterate to 6 good mockups/listing | 5 | 5 | 2 | 50 |
| 2 | design-brief-generation | Feed Alura keyword screenshots + embroidery-constraints PDF to Claude; get design direction + an image-gen prompt | 5 | 3 | 3 | 45 |
| 3 | listing-publish | Generate title/description, pick 13 Alura-vetted keywords (≤20 chars each), set price, publish via Printify | 5 | 3 | 3 | 45 |
| 4 | shop-performance-review | Weekly review of ad spend, sales, and (new) Pinterest traffic against the 30-day protocol | 4* | 3 | 3 | 36 |
| 5 | niche-research | Pick next breed/product via Alura (keyword volume, competition, conversion) cross-referenced against Printify's catalog | 4 | 4 | 2 | 32 |

*F for shop-performance-review is the *intended* cadence from PLAN.md — in practice this currently runs at F0 (see Conflicts, below). Scored at the intended frequency because the gap itself is the finding.

## Codification queue

Ranked by score, with #4 pulled forward ahead of #5 despite the lower score — see rationale under its entry. All five mirror PLAN.md Phase 2's expected skill set almost exactly, which is a good sign the plan's assumptions were sound going in.

### 1. mockup-generation — score 50

- **Trigger phrase:** "Generate mockups for [product/design]"
- **Inputs:** the embroidered design file (already resolved against Printify's embroidery constraints), the blank product image(s), any winning reference mockups from competitor listings
- **Outputs:** ≥6 aligned mockup images per listing, saved to a per-listing folder
- **Tools / APIs:** Adobe Firefly / Nano Banana (image gen), Adobe Express (resize/align on the blank), human eye (no automated distortion check exists yet)
- **Human gates:** final visual approval before any mockup is used in a listing — embroidery distortion is currently only caught by eye, so this gate cannot be removed until (if ever) a distortion check is built
- **Promotion path:** skill (prompt templates + the Adobe Express alignment steps codified) → on-demand only, never scheduled (it's reactive to a specific design, not time-based) → no loop; this stays human-in-the-loop indefinitely given D2
- **Validate-first step:** run the current manual process once inside a session with Claude coaching the prompt iteration, confirm which prompt/reference-image pattern actually reduces attempts below the reported 1–10 range, before writing anything down as "the" method
- **Note:** this is the dreaded step and the highest-scoring one, but also the lowest-delegability of the five (D2) — a skill here should target *cutting iteration count*, not full automation. Don't overpromise a hands-off mockup pipeline.

### 2. design-brief-generation — score 45

- **Trigger phrase:** "Here's this week's Alura data for [breed] — help me design"
- **Inputs:** Alura keyword/competition/conversion screenshots, the embroidery-constraints PDF (see Conflicts — should become a shared reference file, not part of this skill)
- **Outputs:** a design direction + a ready-to-use image-gen prompt for Nano Banana/Firefly
- **Tools / APIs:** none beyond Claude itself (screenshots are pasted in manually — no Alura API)
- **Human gates:** none required before generation; human picks the winning design from the generated candidates
- **Promotion path:** skill → could be semi-scheduled (fire when a new niche is queued from niche-research) → no autonomous loop; design taste stays human-judged
- **Validate-first step:** do one full design-brief session manually, confirm the resulting prompt actually produces a usable embroidery-safe design on the first or second try, before locking the skill's prompt template

### 3. listing-publish — score 45

- **Trigger phrase:** "Write the listing for [design/product]"
- **Inputs:** approved mockups, design name/niche, Alura keyword shortlist, price
- **Outputs:** a draft Etsy listing (title, description, ≤13 keywords ≤20 chars each, price) created via the vendored `lib/printify` `EtsyClient`
- **Tools / APIs:** `lib/printify.EtsyClient` (already vendored, Phase 0), Alura (manual keyword lookup — no API)
- **Human gates:** publish is a hard gate (CLAUDE.md Prime rule 6) — this skill should stop at a Printify/Etsy **draft**, never call publish itself
- **Promotion path:** skill → human-gated draft pipeline (matches PLAN.md's "listing-pipeline" loop) → Sonnet 5 draft, human approves, no autonomous publish ever
- **Validate-first step:** run one listing through Claude by hand and specifically check the keyword output against the 20-character-per-keyword constraint — this is a known, named failure mode (see Conflicts) and must be fixed and confirmed before the skill is trusted with it

### 4. shop-performance-review — score 36 (queued ahead of niche-research despite lower score)

- **Trigger phrase:** "Run this week's shop review" (or scheduled)
- **Inputs:** hybrid weekly drop (decided 2026-07-10, see PLAN.md Phase 1) — Etsy's native Orders/Order Items CSV (Shop Manager → Settings → Options → Download Data; free, no Alura upgrade) for sales/revenue, plus a screenshot of Etsy's Stats page for visits/views/conversion rate (no CSV export exists for that data at any tier), plus Pinterest traffic/conversion data (new — only ~2 weeks of data as of this audit, set up via Alura's automation)
- **Outputs:** a vault review note + flagged decisions + metrics rows to Supabase (dual-write rule)
- **Tools / APIs:** watched drop folder (CSV + screenshot), Supabase (Phase 3+)
- **Human gates:** report + flag only — human decides on protocol adjustments (per PLAN.md's Open Questions default); human also does the weekly CSV download + screenshot by hand, this isn't API-automatable without Etsy app approval
- **Promotion path:** skill → weekly scheduled loop (Opus 4.8, per model policy) → self-improving per CLAUDE.md Prime rule 3 (self-eval appended each run, proposed skill edits go to approval queue)
- **Validate-first step:** do one review manually against a real weekly CSV + Stats screenshot pair before scheduling anything — confirm Claude can actually read both formats reliably in one pass
- **Why queued ahead of #5:** this isn't a low-value workflow that happens to score lower — it's a workflow that **isn't happening at all** right now while money is actively being spent on Etsy Ads with zero oversight. The score reflects intended cadence, not current practice; the gap itself is the priority signal, not the raw F×T×D math.

### 5. niche-research — score 32

- **Trigger phrase:** "Help me find the next breed/product to make"
- **Inputs:** Alura screenshots (keyword volume, competition, conversion, yearly performance), Printify's product catalog
- **Outputs:** a shortlisted breed + product combination to hand to design-brief-generation
- **Tools / APIs:** none beyond Claude (Alura is screenshot-only, no API access)
- **Human gates:** none — this is exploratory, human picks from Claude's shortlist
- **Promotion path:** skill only for now — no scheduling, since this happens "whenever I get around to it" by the user's own account; revisit scheduling at re-audit if a cadence emerges
- **Validate-first step:** run one research session where Claude is explicitly asked to cross-reference Printify's full catalog against Alura data (the user named this as the current gap — under-researched relative to what's possible) and confirm the output is actually more useful than the current ad hoc process before calling it a skill

## Parking lot

| Workflow | Score | Reason not queued |
|----------|-------|-------------------|
| Pinterest ad monitoring | — | Already automated via Alura, not a manual workflow; only ~2 weeks of data exists, too early to judge effectiveness. Fold into shop-performance-review as a tracked metric once there's enough history to be meaningful. |
| Etsy Ads active management | — | Currently just defaulted on at listing creation with no active decisions made; taste/experimentation-dominant (D1) with no track record yet to codify against. Revisit once shop-performance-review has run a few cycles and surfaced real ad-performance patterns. |
| Description "polish pass" | — | Low frequency (sometimes skipped, done on a feeling), taste-dominant. Folded into listing-publish as an optional step rather than scored separately. |

## Conflicts and observations

- **Pinterest discrepancy:** PLAN.md's assumed pipeline included a manual "Pinterest" posting step. The interview surfaced that this is actually automated through Alura already (set up ~2 weeks ago), not a manual task at all — the plan's assumption was wrong on *mechanism* (automated, not manual) though right that Pinterest is part of the funnel. Corrected above; no Pinterest skill is needed, only a metrics hook into shop-performance-review.
- **Session evidence gap:** the plan's Phase 1 language assumed 10–20 sessions would exist to mine. They don't — the actual design/research conversations happen in claude.ai's browser interface, not Claude Code, so there's no local transcript trail. If session-mining evidence matters going forward, doing this work in Claude Code (or exporting claude.ai history) would close that gap before the next audit.
- **Known defect, not a workflow:** Claude reliably fails to respect the 20-character-per-keyword Etsy constraint even when told explicitly. This isn't a candidate workflow — it's a named acceptance-test requirement for the listing-publish skill (candidate #3) and should be verified fixed during that skill's validate-first pass, not assumed away.
- **Shared reference file, not a skill:** the embroidery-constraints PDF is re-explained/re-attached in most design sessions. Per CLAUDE.md naming conventions ("shared context goes in a reference file skills point to — not a second skill"), this should become a reference file that both design-brief-generation and mockup-generation point to, likely during Phase 2 skill-building rather than the audit itself.
- **Frequency reality check:** 5 listings/week is near-daily, which raises every pipeline workflow's F score close to the ceiling. This means mockup-generation's D2 (not F or T) is the real constraint on how much this domain can be automated — worth remembering when Phase 2 scopes what "done" looks like for that skill.

## Re-audit

- **Next audit:** 2026-10-10 (one quarter out), or sooner if shop-performance-review starts running and produces enough weekly data to re-score niche-research and the Pinterest/ads parking-lot items with real numbers instead of self-report.
