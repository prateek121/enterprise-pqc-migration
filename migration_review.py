"""Evaluate enterprise PQC change evidence against a scoped inventory."""
import argparse
import hashlib
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

BASE = {"inventory", "dependency_review", "baseline", "pilot_plan"}
PILOT = BASE | {"interop", "negative_test", "rollback_drill", "ownership_approval"}
STAGES = {"plan": BASE, "rollout": PILOT, "retire": PILOT | {"deployment_observation", "recovery_test", "retirement_approval"}}


def load(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError(f"{path.name} must hold a JSON array")
    return data


def text_field(record, key):
    if not isinstance(record, dict) or not isinstance(record.get(key), str) or not record[key].strip():
        raise ValueError(f"expected nonempty {key}")
    return record[key]


def artifact_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assess(inventory, evidence, directory, stage, today, max_days):
    if not inventory or max_days < 0:
        raise ValueError("supply a nonempty inventory and a nonnegative evidence age")
    assets = {}
    for item in inventory:
        ident = text_field(item, "scope")
        if ident in assets:
            raise ValueError("duplicate scope")
        assets[ident] = {k: text_field(item, k) for k in ("owner", "use", "target", "environment")}
        if assets[ident]["use"] not in {"key_establishment", "signature"}:
            raise ValueError("use must be key_establishment or signature")
    records = {}
    objects = directory.resolve(strict=True)
    if not objects.is_dir():
        raise ValueError("expected an artifact directory")
    for item in evidence:
        scope, kind, digest, outcome, observed = [text_field(item, k) for k in ("scope", "check", "sha256", "outcome", "date")]
        if scope not in assets or kind not in STAGES["retire"] or (scope, kind) in records:
            raise ValueError("unknown scope/check or duplicate evidence; supply one current decision per check")
        if outcome not in {"pass", "fail"} or not re.fullmatch(r"[a-f0-9]{64}", digest):
            raise ValueError("invalid outcome or SHA-256")
        observed_on = date.fromisoformat(observed)
        if observed_on > today:
            raise ValueError("future evidence date")
        if any(text_field(item, k) != assets[scope][k] for k in ("target", "environment", "use")):
            raise ValueError("evidence does not match scope target, environment and use")
        path = objects / digest
        state = outcome
        if path.is_symlink() or not path.is_file():
            state = "missing_artifact"
        elif artifact_digest(path) != digest:
            state = "digest_mismatch"
        elif state == "pass" and (today - observed_on).days > max_days:
            state = "stale"
        records[scope, kind] = state
    rows = []
    for scope, asset in sorted(assets.items()):
        checks = {k: records.get((scope, k), "missing") for k in sorted(STAGES[stage])}
        rows.append(dict(scope=scope, **asset, checks=checks, ready=all(v == "pass" for v in checks.values())))
    return rows


def cbom_coverage(inventory, document):
    """Compare explicitly mapped algorithm components in one CycloneDX document."""
    if (not isinstance(document, dict) or document.get("bomFormat") != "CycloneDX"
            or document.get("specVersion") not in ("1.6", "1.7")):
        raise ValueError("expected a CycloneDX 1.6 or 1.7 JSON BOM")
    metadata = document.get("metadata", {})
    if not isinstance(metadata, dict):
        raise ValueError("expected a metadata object")
    stack = [document]
    if "component" in metadata:
        stack.append({"components": [metadata["component"]]})
    seen = set()
    observed = set()
    while stack:
        children = stack.pop().get("components", [])
        if not isinstance(children, list):
            raise ValueError("expected a components array")
        for component in children:
            kind = text_field(component, "type")
            name = text_field(component, "name")
            if "bom-ref" in component:
                ref = text_field(component, "bom-ref")
                if ref in seen:
                    raise ValueError("duplicate component bom-ref")
                seen.add(ref)
            if kind == "cryptographic-asset":
                asset_type = text_field(component.get("cryptoProperties"), "assetType")
                if asset_type == "algorithm":
                    observed.add((text_field(component, "bom-ref"), name))
            stack.append(component)
    if not observed:
        raise ValueError("no algorithm components to review")

    mapped = set()
    for item in inventory:
        mappings = item.get("cbom_algorithms", [])
        if not isinstance(mappings, list):
            raise ValueError("expected a cbom_algorithms array")
        for mapping in mappings:
            mapped.add((text_field(mapping, "bom-ref"), text_field(mapping, "name")))

    def describe(pairs):
        return [{"bom-ref": ref, "name": name} for ref, name in sorted(pairs)]

    return {"algorithm_count": len(observed), "complete": mapped == observed,
            "unmapped": describe(observed - mapped),
            "stale_mappings": describe(mapped - observed)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("artifacts", type=Path)
    parser.add_argument("--cbom", type=Path, help="check mapped CycloneDX algorithm components")
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--max-days", type=int, required=True)
    parser.add_argument("--as-of", type=date.fromisoformat, default=datetime.now(timezone.utc).date())
    args = parser.parse_args()
    try:
        inventory = load(args.inventory)
        result = assess(inventory, load(args.evidence), args.artifacts, args.stage, args.as_of, args.max_days)
        report = {"stage": args.stage, "results": result}
        findings = any(not row["ready"] for row in result)
        if args.cbom is not None:
            document = json.loads(args.cbom.read_text(encoding="utf-8"))
            report["cbom"] = cbom_coverage(inventory, document)
            findings = findings or not report["cbom"]["complete"]
    except (OSError, ValueError, RecursionError) as exc:
        parser.exit(2, f"Input error: {exc}\n")
    print(json.dumps(report, indent=2))
    return int(findings)


if __name__ == "__main__":
    sys.exit(main())
