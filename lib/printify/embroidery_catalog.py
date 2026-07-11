"""
lib.printify.embroidery_catalog
===============================
Pull the live Printify catalog and emit the subset of blueprints that support
embroidery (Printify tags these with "(Embroidery)" in the blueprint title),
categorized, as a markdown snapshot.

This backs the `niche-research` skill's product axis. The method rule the skill
enforces: cross demand data against the LIVE catalog, never from memory — the
catalog grows over time (57 embroidery blueprints as of 2026-07-10, up from the
handful the shop actually uses). Regenerate the snapshot when it feels stale:

    set -a; source ~/Desktop/mockup-engine/.env; set +a
    PYTHONPATH=~/Projects/agentic-os uv run --with httpx \
        python -m lib.printify.embroidery_catalog \
        -o references/printify-embroidery-catalog.md

Read-only: this only calls GET /catalog/blueprints.json.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from collections import defaultdict
from datetime import date
from typing import Dict, List

from .net import ApiClient

BASE_URL = "https://api.printify.com/v1"

# Ordered so the embroidery-flattering / under-exploited categories lead.
CATEGORY_ORDER = [
    "Headwear",
    "Outerwear & Fleece",
    "Polos",
    "Blankets, Towels & Robes",
    "Bags & Backpacks",
    "Tops & Tees",
    "Bottoms",
    "Other",
]


def categorize(title: str) -> str:
    t = title.lower()
    if any(k in t for k in ("cap", "hat", "beanie", "snapback", "trucker", "bucket")):
        return "Headwear"
    if any(k in t for k in ("hoodie", "sweatshirt", "pullover", "crewneck",
                            "fleece", "quarter-zip", "jacket", "vest")):
        return "Outerwear & Fleece"
    if "polo" in t:
        return "Polos"
    if any(k in t for k in ("blanket", "throw", "towel", "robe", "scarf")):
        return "Blankets, Towels & Robes"
    if any(k in t for k in ("tote", "bag", "backpack", "sling")):
        return "Bags & Backpacks"
    if any(k in t for k in ("sweatpant", "jogger", "legging", "short")):
        return "Bottoms"
    if any(k in t for k in ("tee", "t-shirt", "shirt")):
        return "Tops & Tees"
    return "Other"


async def fetch_embroidery_blueprints() -> List[Dict]:
    token = os.environ.get("PRINTIFY_API_TOKEN")
    if not token:
        raise SystemExit("PRINTIFY_API_TOKEN not set — source your .env first.")
    api = ApiClient("printify", BASE_URL,
                    headers={"Authorization": f"Bearer {token}",
                             "Content-Type": "application/json"})
    try:
        blueprints = await api.request("GET", "/catalog/blueprints.json",
                                       action="list_blueprints")
    finally:
        await api.aclose()
    return [b for b in blueprints if "(embroidery)" in b.get("title", "").lower()]


def render_markdown(blueprints: List[Dict]) -> str:
    by_cat: Dict[str, List[Dict]] = defaultdict(list)
    for b in blueprints:
        by_cat[categorize(b["title"])].append(b)

    lines = [
        "# Printify embroidery catalog (snapshot)",
        "",
        f"- **Generated:** {date.today().isoformat()} via "
        "`lib.printify.embroidery_catalog` (live `GET /catalog/blueprints.json`)",
        f"- **Embroidery blueprints:** {len(blueprints)} "
        "(blueprints Printify tags `(Embroidery)`)",
        "- **Regenerate when stale** — the catalog grows; do not cite this from "
        "memory. Command is in the module docstring.",
        "",
        "Categories are ordered so embroidery-flattering, under-exploited lanes "
        "lead. Embroidery shows best on thick/structured items (Printify's own "
        "guidance: hats, jackets, polos) — which is also where Etsy is least "
        "saturated for a pet-breed niche. Tees are embroidery's weakest showcase "
        "and Etsy's most crowded category.",
        "",
    ]
    for cat in CATEGORY_ORDER:
        items = by_cat.get(cat)
        if not items:
            continue
        lines.append(f"## {cat} ({len(items)})")
        lines.append("")
        lines.append("| Blueprint ID | Title | Brand |")
        lines.append("|---|---|---|")
        for b in sorted(items, key=lambda x: x["id"]):
            title = b["title"].replace("(Embroidery)", "").strip()
            lines.append(f"| {b['id']} | {title} | {b.get('brand', '')} |")
        lines.append("")
    return "\n".join(lines)


async def _amain(out_path: str | None) -> int:
    blueprints = await fetch_embroidery_blueprints()
    md = render_markdown(blueprints)
    if out_path:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(md + "\n")
        print(f"Wrote {len(blueprints)} embroidery blueprints -> {out_path}")
    else:
        print(md)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Emit Printify embroidery catalog snapshot.")
    ap.add_argument("-o", "--out", help="write markdown to this path (default: stdout)")
    args = ap.parse_args()
    return asyncio.run(_amain(args.out))


if __name__ == "__main__":
    sys.exit(main())
