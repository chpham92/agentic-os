#!/usr/bin/env python3
"""
program_check — mechanical gate for generated S&C programs.

Verifies a program against training-profile.md's HARD constraints:
  1. equipment required by the program  ⊆  equipment owned
  2. injury-flagged movement patterns absent, or present only at non-heavy loads

This is a SCRIPT, not an LLM self-audit, for the same reason `mockup-generation`
gates resolution with `sips` and `listing-writer` gates tag length with a
counter: a model asked to check its own work will certify it. The real 8-week
program this gate was validated against states in its own rationale
"Everything programmed matches your listed equipment" — while prescribing box
jumps against an inventory that listed no box. That sentence is exactly the
self-certification this script exists to distrust.

Input: a program JSON matching PROGRAM_SCHEMA (sc-program-generator
src/lib/programSchema.ts). Two eras are supported:
  * DECLARED (schema >= 2026-07-26): blocks carry `equipment[]` and
    `movement_pattern` enums. Authoritative — used when present.
  * LEGACY (free text): blocks carry only `exercise`/`notes`. Falls back to
    keyword inference, which is best-effort and deliberately noisy rather than
    silently permissive.

Usage:
    python3 -m lib.training.program_check <program.json>
    python3 -m lib.training.program_check --self-test

Exit: 0 = no errors (warnings allowed), 1 = at least one ERROR, 2 = bad input.
Stdlib only, per repo convention.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

# --------------------------------------------------------------------------- #
# Owned equipment — MIRRORS training-profile.md's "Equipment inventory".
# Same convention as dashboard/lib/loops.ts mirroring loops/ on disk: if the
# profile's inventory changes, change this set in the same commit. A gate whose
# inventory has silently drifted from the profile is worse than no gate.
# Last synced: 2026-07-26 (added plyo_box + incline_bench).
# --------------------------------------------------------------------------- #
OWNED = {
    "barbell", "squat_rack", "bench", "incline_bench", "dumbbell", "kettlebell",
    "trap_bar", "sled", "cable_machine", "pull_up_bar", "band", "plyo_box",
    "plate", "bike", "rower", "bodyweight",
}

# rule (c), chosen by Chris 2026-07-26: on a flagged pattern, a working set
# below this rep count implies a heavy load. The profile's trigger is "HEAVY
# back squats and HEAVY bilateral deadlifts" — pattern alone is not the problem.
MIN_HEAVY_REPS = 5

# Patterns that trigger the low-back constraint. The profile is explicit that
# front squat and trap bar deadlift do NOT trigger it, so the taxonomy must be
# this fine — a coarse squat/hinge split would flag most of Chris's real
# training and the gate would be ignored within a week.
FLAGGED_PATTERNS = {
    "back_squat": "low-back trigger (heavy back squat)",
    "bilateral_barbell_deadlift": "low-back trigger (heavy bilateral deadlift)",
}
# Knee constraint: plyometrics must stay bilateral and vertical.
KNEE_FLAGGED_PATTERNS = {
    "plyo_unilateral_or_lateral": "knee trigger (unilateral/lateral jumping)",
    "depth_drop": "knee trigger (depth drop / high-impact landing)",
}

# --------------------------------------------------------------------------- #
# LEGACY fallback: keyword inference for pre-2026-07-26 free-text programs.
# --------------------------------------------------------------------------- #
_EQUIP_KEYWORDS = [
    ("trap bar", "trap_bar"), ("landmine", "landmine"), ("kettlebell", "kettlebell"),
    ("dumbbell", "dumbbell"), ("db ", "dumbbell"), ("goblet", "dumbbell"),
    ("barbell", "barbell"), ("bench press", "barbell"), ("incline bench", "incline_bench"),
    ("cable", "cable_machine"), ("pulldown", "cable_machine"), ("pressdown", "cable_machine"),
    ("pull-up", "pull_up_bar"), ("pull up", "pull_up_bar"),
    ("chin-up", "pull_up_bar"), ("chin up", "pull_up_bar"),
    ("band", "band"), ("slider", "slider"), ("sled", "sled"),
    ("bike", "bike"), ("rower", "rower"), ("box", "plyo_box"),
    ("machine", "machine"), ("hip thrust", "barbell"), ("seal row", "bench"),
]
_LEGACY_PATTERNS = [
    ("back_squat", re.compile(r"\bback squat\b", re.I),
     re.compile(r"front squat|goblet|split squat|hack", re.I)),
    ("bilateral_barbell_deadlift", re.compile(r"\bdeadlift\b", re.I),
     re.compile(r"romanian|rdl|single-leg|single leg|trap bar|dumbbell|db ", re.I)),
]

# Jump-specific terms. The knee constraint is about LANDING IMPACT, so the
# legacy matcher must require a jumping term AND a unilateral/lateral term
# together. Requiring only "single-leg" flagged "Single-leg dumbbell Romanian
# deadlift" on the real program — a movement the profile explicitly calls well
# tolerated ("Unilateral hinging is well tolerated for you"). Guarded by
# self-test so it cannot regress.
_JUMP_TERM = re.compile(r"\b(jump|hop|bound|plyo\w*|skater)\b", re.I)
_UNILATERAL_OR_LATERAL = re.compile(r"single-leg|single leg|one-leg|lateral|skater", re.I)
_DEPTH_DROP = re.compile(r"depth (drop|jump)|drop jump", re.I)


def _split_alternates(text: str) -> list[str]:
    """'kettlebell or dumbbell' -> ['kettlebell', 'dumbbell'] (any-of).

    Real programs offer alternates ("banded OR slider leg curl"); treating them
    as all-of manufactures false positives.
    """
    return [c.strip() for c in re.split(r"\bor\b|/", text) if c.strip()]


def _equipment_for_clause(clause: str) -> set[str]:
    found = {tok for kw, tok in _EQUIP_KEYWORDS if kw in clause.lower()}
    return found or {"bodyweight"}


def _legacy_equipment(exercise: str, notes: str) -> tuple[set[str], bool]:
    """(equipment, resolved_via_notes). Notes matter: the validated program
    prescribed a landmine press (not owned) and resolved it in its own notes as
    'wedge the barbell in a rack corner' — name-only matching flags that wrongly.
    """
    for clause in _split_alternates(exercise):
        need = _equipment_for_clause(clause)
        if need <= OWNED:
            return need, False
    for clause in _split_alternates(notes or ""):
        need = _equipment_for_clause(clause)
        if need <= OWNED and need != {"bodyweight"}:
            return need, True
    return _equipment_for_clause(_split_alternates(exercise)[0]), False


def _legacy_pattern(exercise: str) -> str | None:
    for name, pos, excl in _LEGACY_PATTERNS:
        if pos.search(exercise) and not excl.search(exercise):
            return name
    if _DEPTH_DROP.search(exercise):
        return "depth_drop"
    # conjunction, not either-or — see _JUMP_TERM comment
    if _JUMP_TERM.search(exercise) and _UNILATERAL_OR_LATERAL.search(exercise):
        return "plyo_unilateral_or_lateral"
    return None


def min_reps(reps: str) -> int | None:
    """Lowest working-rep count in '6, then 3x8' / '10 per leg' / '8-10'.
    None for distance/time prescriptions (sled metres, Zone-2 minutes)."""
    if re.search(r"meter|metre|minute|second|combo", reps, re.I):
        return None
    cleaned = [int(m.group(2)) for m in re.finditer(r"(\d+)\s*[x×]\s*(\d+)", reps)]
    singles = [int(n) for n in re.findall(r"(?<![x×\d])\b(\d+)\b(?!\s*[x×])", reps)]
    pool = cleaned + singles
    if not pool:
        pool = [int(n) for n in re.findall(r"\d+", reps)]
    return min(pool) if pool else None


def check(program: dict) -> list[dict]:
    """Returns findings, most severe first. Pure — no I/O, so it stays testable."""
    findings: list[dict] = []

    for phase in program.get("phases", []):
        for day in phase.get("days", []):
            loc = f"{phase.get('name', '?')} / {day.get('day_label', '?')}"
            for b in day.get("blocks", []):
                ex = b.get("exercise", "")
                notes = b.get("notes", "") or ""
                reps = str(b.get("reps", ""))
                declared_equip = b.get("equipment")
                declared_pattern = b.get("movement_pattern")

                def add(sev, rule, detail):
                    findings.append({"severity": sev, "rule": rule, "where": loc,
                                     "exercise": ex, "detail": detail})

                # ---- equipment ----
                if declared_equip:
                    missing = {e for e in declared_equip if e not in OWNED}
                    if missing:
                        add("ERROR", "equipment",
                            f"declares {sorted(missing)} — not in owned inventory")
                else:
                    need, resolved = _legacy_equipment(ex, notes)
                    missing = need - OWNED
                    if missing:
                        add("ERROR", "equipment",
                            f"requires {sorted(missing)} — not in owned inventory "
                            f"(inferred from name; program predates declared equipment)")
                    elif resolved:
                        add("INFO", "equipment",
                            "name implies unowned gear; resolved by notes substitution")

                # ---- injury: low back (rule c) ----
                pattern = declared_pattern or _legacy_pattern(ex)
                if pattern in FLAGGED_PATTERNS:
                    r = min_reps(reps)
                    label = FLAGGED_PATTERNS[pattern]
                    if r is not None and r < MIN_HEAVY_REPS:
                        add("ERROR", "injury:low_back",
                            f"{label} at {r} reps (<{MIN_HEAVY_REPS}) = heavy per rule (c)")
                    else:
                        add("WARN", "injury:low_back",
                            f"{label} present at {r} reps — permitted, confirm load stays moderate")

                # ---- injury: knees ----
                if pattern in KNEE_FLAGGED_PATTERNS:
                    add("ERROR", "injury:knees", KNEE_FLAGGED_PATTERNS[pattern])

                # ---- hygiene: untagged block on a current-schema program ----
                if declared_equip and not declared_pattern:
                    add("WARN", "schema",
                        "declares equipment but no movement_pattern — injury rules cannot run")

    order = {"ERROR": 0, "WARN": 1, "INFO": 2}
    return sorted(findings, key=lambda f: order[f["severity"]])


def report(program: dict, label: str) -> int:
    findings = check(program)
    n = sum(len(d.get("blocks", []))
            for p in program.get("phases", []) for d in p.get("days", []))
    errors = [f for f in findings if f["severity"] == "ERROR"]
    warns = [f for f in findings if f["severity"] == "WARN"]

    print(f"program-check — {label}")
    print(f"  {n} prescribed blocks examined\n")
    for f in findings:
        print(f"  [{f['severity']:5}] {f['rule']:18} {f['where']}")
        print(f"          {f['exercise']}")
        print(f"          -> {f['detail']}")
    if not findings:
        print("  no findings.")
    print(f"\n  {len(errors)} error(s), {len(warns)} warning(s), "
          f"{len(findings) - len(errors) - len(warns)} info")
    return 1 if errors else 0


def self_test() -> int:
    """Regression case from the 2026-07-26 validate-first pass. `clean` must
    produce zero errors; `violations` must fire on every injected fault AND
    keep the notes-resolved landmine out of the error list."""
    here = Path(__file__).parent / "fixtures"
    clean = check(json.loads((here / "clean.json").read_text()))
    bad = check(json.loads((here / "violations.json").read_text()))

    def sev_for(findings, exercise, rule):
        return {f["severity"] for f in findings
                if f["exercise"] == exercise and f["rule"] == rule}

    cases = [
        ("clean program has zero errors",
         not [f for f in clean if f["severity"] == "ERROR"]),
        ("landmine resolved by notes is INFO, never ERROR",
         sev_for(clean, "Half-kneeling landmine press", "equipment") == {"INFO"}),
        ("heavy back squat (3 reps) -> ERROR",
         "ERROR" in sev_for(bad, "Barbell back squat", "injury:low_back")),
        ("light back squat (8 reps) -> WARN, not ERROR",
         sev_for(bad, "Barbell back squat (light technique)", "injury:low_back") == {"WARN"}),
        ("heavy bilateral deadlift -> ERROR",
         "ERROR" in sev_for(bad, "Conventional barbell deadlift", "injury:low_back")),
        ("unowned machine -> ERROR",
         "ERROR" in sev_for(bad, "Hack squat machine", "equipment")),
        ("unilateral plyo -> ERROR",
         "ERROR" in sev_for(bad, "Single-leg lateral bound", "injury:knees")),
        # Regression, found on the real program 2026-07-26: a legacy matcher
        # keyed on "single-leg" alone flagged a single-leg RDL as a jumping
        # knee trigger. Profile: "Unilateral hinging is well tolerated for you."
        ("legacy: single-leg RDL is NOT a knee trigger",
         not sev_for(check({"phases": [{"name": "r", "days": [{"day_label": "d", "blocks": [
             {"exercise": "Single-leg dumbbell Romanian deadlift", "sets": "3",
              "reps": "8 per leg", "notes": ""}]}]}]}),
             "Single-leg dumbbell Romanian deadlift", "injury:knees")),
    ]
    ok = True
    print("program-check self-test\n")
    for name, passed in cases:
        ok &= passed
        print(f"  {'PASS' if passed else 'FAIL'}  {name}")
    print(f"\n  {'ALL PASS' if ok else 'FAILURES PRESENT'}")
    return 0 if ok else 1


def main() -> int:
    args = sys.argv[1:]
    if not args:
        print(__doc__.strip().split("Usage:")[1].strip(), file=sys.stderr)
        return 2
    if args[0] == "--self-test":
        return self_test()
    path = Path(args[0])
    if not path.exists():
        print(f"no such program file: {path}", file=sys.stderr)
        return 2
    try:
        program = json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        print(f"not valid JSON ({exc}) — export the program as JSON, not PDF", file=sys.stderr)
        return 2
    return report(program, path.name)


if __name__ == "__main__":
    sys.exit(main())
