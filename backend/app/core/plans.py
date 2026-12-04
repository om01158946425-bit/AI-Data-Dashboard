"""Plan definitions. Edit this one table to change what each plan includes; the server enforces it."""
from __future__ import annotations

from dataclasses import dataclass

ALL_THEMES = {"ocean", "lagoon", "midnight", "business", "purple", "emerald", "sunset"}
FREE_THEMES = {"ocean", "lagoon", "business", "purple"}


@dataclass(frozen=True)
class Plan:
    id: str
    max_projects: int | None      # None = unlimited
    max_datasets: int | None
    max_upload_mb: int
    features: frozenset[str]      # export (Excel + report), custom_colors, all_themes, share
    themes: frozenset[str]


_PRO = {"export", "custom_colors", "all_themes"}
PLANS: dict[str, Plan] = {
    "free": Plan("free", 3, 10, 5, frozenset(), frozenset(FREE_THEMES)),
    "pro": Plan("pro", 50, 500, 50, frozenset(_PRO), frozenset(ALL_THEMES)),
    "business": Plan("business", 200, 5000, 100, frozenset(_PRO | {"share"}), frozenset(ALL_THEMES)),
    "enterprise": Plan("enterprise", None, None, 500, frozenset(_PRO | {"share"}), frozenset(ALL_THEMES)),
}


def get_plan(name: str | None) -> Plan:
    return PLANS.get(name or "", PLANS["free"])


def public_view(p: Plan) -> dict:
    return {"id": p.id, "max_projects": p.max_projects, "max_datasets": p.max_datasets, "max_upload_mb": p.max_upload_mb,
            "features": sorted(p.features), "themes": len(p.themes)}
