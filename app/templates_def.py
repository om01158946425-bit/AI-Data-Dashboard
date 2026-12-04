"""Dashboard templates. Each template decides which widgets to build."""

TEMPLATES = {
    "executive": {"name": "Executive Summary", "description": "KPIs + trend + top categories"},
    "sales": {"name": "Sales", "description": "Totals, trend over time, breakdown by category"},
    "minimal": {"name": "Minimal", "description": "KPIs and one chart"},
}
