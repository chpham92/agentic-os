---
name: program-check
description: >-
  Mechanically verify a generated S&C program against Chris's training profile —
  equipment he actually owns and his injury-flagged movement patterns — before he
  runs it. Use when Chris says "check this program", "does this program work for
  me", pastes or exports a generated program, or has just generated one in
  sc-program-generator. Runs a script, never an LLM self-audit. It reports and
  blocks; it never edits the program.
---

# program-check

The gate between a generated program and Chris actually loading a barbell.

**Why a script and not a careful read:** the 8-week program this skill was
validated against says, in its own rationale, *"Everything programmed matches
your listed equipment"* — while prescribing box jumps against an inventory that
listed no box. A model asked to check its own work certifies it. That sentence
is the reason this skill exists, and it's the same idiom as `mockup-generation`
gating resolution with `sips` and `listing-writer` counting tag characters:
**never let the LLM self-certify a hard constraint.**

## What it checks

Two hard constraints from `training-profile.md`, and only these. Everything else
(is the periodization sensible, is the volume appropriate) is coaching judgment
and stays with Chris — he's the CSCS, not this script.

1. **Equipment** — every piece the program requires must be in the owned
   inventory.
2. **Injury-flagged patterns** — the low-back triggers (heavy back squat, heavy
   bilateral barbell deadlift) and the knee triggers (unilateral/lateral jumping,
   depth drops).

### The "heavy" definition — rule (c), set 2026-07-26

The profile's trigger is *heavy* back squats and *heavy* bilateral deadlifts, not
the patterns themselves. "Heavy" is not mechanically knowable from a program, so
Chris chose a rep-range proxy: **a working set below 5 reps on a flagged pattern
counts as heavy → ERROR. The same pattern at 5+ reps → WARN.** Change
`MIN_HEAVY_REPS` if that proxy stops matching how he trains.

## Running it

```bash
cd ~/Projects/agentic-os
python3 -m lib.training.program_check <program.json>     # check a program
python3 -m lib.training.program_check --self-test        # regression suite
```

Exit `0` = no errors (warnings allowed), `1` = at least one ERROR, `2` = bad input.

**Input must be JSON** matching `PROGRAM_SCHEMA`. The app renders to PDF; the
JSON is what to export. If Chris only has a PDF, transcribe it to the schema
shape first rather than guessing — and say that's what you're doing.

## Severity contract

| Level | Meaning | Action |
|---|---|---|
| `ERROR` | A hard constraint is violated | Do not run the program as written. Report to Chris; he decides. |
| `WARN` | Flagged pattern present but within the rule-(c) allowance | Surface it; confirm load intent stays moderate. |
| `INFO` | Something looked wrong and resolved cleanly | No action; shown so the gate's reasoning is auditable. |

## Two eras of input

- **Declared** (schema ≥ 2026-07-26): blocks carry `equipment[]` and
  `movement_pattern` enums. Authoritative — the generator declares, the gate
  diffs. This is the robust path.
- **Legacy** (free text): older programs have only `exercise` and `notes`. The
  script falls back to keyword inference. It works — it was validated on a real
  72-block program — but it is best-effort. Prefer regenerating under the
  current schema when the program matters.

## The false positives that shaped this (do not undo them)

A gate that cries wolf gets ignored within a week, so these are guarded by
`--self-test`:

1. **Read `notes`, not just `exercise`.** The real program prescribes a
   "Half-kneeling landmine press" — Chris owns no landmine — and resolves it in
   its own notes: *"wedge the barbell in a rack corner."* Name-only matching
   flags a correct prescription.
2. **Alternates are any-of.** "Banded **or** slider leg curl", "kettlebell **or**
   dumbbell" — one owned option satisfies the block.
3. **Squat and hinge variants are not interchangeable.** The profile: back squat
   and bilateral barbell deadlift trigger pain; **front squat and trap bar
   deadlift do not.** A coarse squat/hinge taxonomy flags most of Chris's real
   leg training.
4. **Jumping is a conjunction.** Requiring only "single-leg" flagged
   *Single-leg dumbbell Romanian deadlift* as a knee trigger — a movement the
   profile explicitly calls well tolerated. A knee flag needs a jumping term
   **and** a unilateral/lateral term.

## Inventory sync — the one maintenance rule

`OWNED` in `lib/training/program_check.py` **mirrors** `training-profile.md`'s
Equipment inventory. Same convention as `dashboard/lib/loops.ts` mirroring
`loops/` on disk. **If the profile's inventory changes, change `OWNED` in the
same commit.** A gate whose inventory has silently drifted from the profile is
worse than no gate, because it is trusted.

Last synced 2026-07-26 (added `plyo_box`, `incline_bench` — both were flagged by
this gate's own first run against the real program; the profile was incomplete,
not the program).

## What this skill does NOT do

- **Does not edit the program.** Reports and blocks. Prime rule 6 — a human gate
  is a hard gate.
- **Does not judge programming quality.** Only the two hard constraints above.
- **Does not check load achievability.** Plate denominations for the sled pool
  and kettlebell sizes aren't catalogued in the profile, so the gate verifies
  equipment *type* ownership, not whether a specific load can be assembled.
- **Does not write to Supabase or the vault.** It's a pure check. If a
  `training-review` loop ever calls it, the runner owns the writes.

## Validation record

Built validate-first (Prime rule 2) on 2026-07-26 against the real approved
8-week program:

- **Positive:** 72 blocks, 0 errors after the profile inventory fix; landmine
  correctly resolved via notes rather than falsely flagged.
- **Negative:** five deliberate violations injected — heavy back squat (3 reps),
  conventional deadlift (3 reps), unowned machine, unilateral lateral bound, and
  a boundary case (back squat at 8 reps, which must WARN not ERROR). All fired
  correctly. Preserved as `lib/training/fixtures/` + `--self-test`.
- Fixtures are **synthetic**. Chris's real program contains injury detail and
  stays out of the git repo.
