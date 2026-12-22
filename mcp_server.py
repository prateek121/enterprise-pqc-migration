"""Read-only local MCP server. Operators choose all inputs at launch."""
import argparse
import json
from pathlib import Path
from typing import Any

from .migration_review import assess, cbom_coverage, load, STAGES
from datetime import date, datetime, timezone


def summary(args):
    inventory = load(args.inventory)
    today = args.as_of or datetime.now(timezone.utc).date()
    rows = assess(inventory, load(args.evidence), args.artifacts, args.stage, today, args.max_days)
    gaps = {}
    for row in rows:
        for check, state in row["checks"].items():
            if state != "pass":
                reasons = gaps.setdefault(check, {})
                reasons[state] = reasons.get(state, 0) + 1
    result = {"stage": args.stage, "scopes": len(rows), "ready": sum(r["ready"] for r in rows),
              "gaps": gaps, "review_required": bool(gaps)}
    if args.cbom:
        coverage = cbom_coverage(inventory, json.loads(args.cbom.read_text(encoding="utf-8")))
        result["unmapped"] = len(coverage["unmapped"])
        result["stale_mappings"] = len(coverage["stale_mappings"])
        result["review_required"] |= not coverage["complete"]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--max-days", type=int, required=True)
    parser.add_argument("--as-of", type=date.fromisoformat)
    parser.add_argument("--cbom", type=Path)
    args = parser.parse_args()
    try:
        from mcp.server.fastmcp import FastMCP
        from mcp.types import ToolAnnotations
    except ImportError:
        parser.error("Install the mcp extra with Python 3.10 or newer")

    server = FastMCP("enterprise-pqc-migration")

    @server.tool(annotations=ToolAnnotations(readOnlyHint=True, destructiveHint=False,
                                             idempotentHint=True, openWorldHint=False))
    def review_pqc_evidence() -> dict[str, Any]:
        """Summarize missing, failed and stale PQC checks for configured scopes. Readiness is evidence only."""
        try:
            return summary(args)
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            raise ValueError("Check the configured inputs locally with pqc-review") from None

    server.run(transport="stdio")
