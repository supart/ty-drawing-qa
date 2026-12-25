#!/usr/bin/env python3
"""Validate canonical TY Drawing QA issue data.

Exit codes: 0 for PASS/WARN, 2 for schema or path failures.
Use --strict to promote warnings to failures.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ALLOWED_CATEGORIES = {
    "model_error",
    "drawing_conflict",
    "conversion_error",
    "display_assumption",
    "process_gap",
    "external_reference",
}
ALLOWED_CHECK_STATUS = {"PASS", "WARN", "FAIL", "NEEDS_REVIEW", "NOT_APPLICABLE"}
REQUIRED_ISSUE_FIELDS = {"issue_id", "run_id", "rule_id", "category", "check_status", "priority", "status", "title", "evidence"}
RULE_PREFIXES = ("ARCH.", "CONV.", "DATA.", "EXTERNAL.", "LEGACY.", "CUSTOM.")


def resolve_path(raw: str, project_root: Path) -> list[Path]:
    path = Path(raw)
    candidates = []
    if path.is_absolute():
        candidates.append(path)
    else:
        candidates.extend([project_root / path, project_root / "12_建模查图纸" / path])
        if path.parts[:2] == ("12_建模查图纸", "06_交接与校核"):
            candidates.append(project_root.joinpath(*path.parts))
    if not any(item.is_file() for item in candidates) and raw:
        candidates.extend(project_root.rglob(path.name))
    return list(dict.fromkeys(candidates))


def validate(payload: dict[str, Any], project_root: Path, metrics_path: Path | None) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if payload.get("schema_version") != "0.1.0":
        errors.append("schema_version must be 0.1.0")
    issues = payload.get("issues")
    if not isinstance(issues, list):
        return ["issues must be a list"], warnings
    seen: set[str] = set()
    for index, issue in enumerate(issues):
        prefix = f"issues[{index}]"
        if not isinstance(issue, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = sorted(REQUIRED_ISSUE_FIELDS - issue.keys())
        if missing:
            errors.append(f"{prefix} missing {', '.join(missing)}")
        issue_id = issue.get("issue_id")
        if not issue_id:
            errors.append(f"{prefix} issue_id must be non-empty")
        if issue_id in seen:
            errors.append(f"duplicate issue_id: {issue_id}")
        seen.add(issue_id)
        if issue.get("category") not in ALLOWED_CATEGORIES:
            errors.append(f"{prefix} invalid category: {issue.get('category')}")
        if issue.get("check_status") not in ALLOWED_CHECK_STATUS:
            errors.append(f"{prefix} invalid check_status: {issue.get('check_status')}")
        if not issue.get("title"):
            errors.append(f"{prefix} title must be non-empty")
        priority = issue.get("priority")
        if priority not in {"P1", "P2", "P3"}:
            errors.append(f"{prefix} invalid priority: {priority}")
        if not issue.get("run_id"):
            errors.append(f"{prefix} missing run_id")
        if not issue.get("rule_id"):
            errors.append(f"{prefix} missing rule_id")
        elif not str(issue.get("rule_id")).startswith(RULE_PREFIXES):
            errors.append(f"{prefix} invalid rule_id: {issue.get('rule_id')}")
        evidence = issue.get("evidence")
        if not isinstance(evidence, list):
            errors.append(f"{prefix}.evidence must be a list")
            continue
        for eidx, item in enumerate(evidence):
            ep = f"{prefix}.evidence[{eidx}]"
            if not isinstance(item, dict):
                errors.append(f"{ep} must be an object")
                continue
            for key in ("path", "role", "exists"):
                if key not in item:
                    errors.append(f"{ep} missing {key}")
            if item.get("role") not in {"drawing", "model", "comparison", "source_record", "conversion_report", "user_annotation", "unknown"}:
                errors.append(f"{ep} invalid role: {item.get('role')}")
            if item.get("ambiguous"):
                warnings.append(f"{issue_id}: ambiguous evidence path: {item.get('path')}")
            if item.get("exists"):
                raw = item.get("path") or ""
                candidates = resolve_path(raw, project_root)
                if not any(path.is_file() for path in candidates):
                    warnings.append(f"{issue_id}: evidence marked exists but file not found: {raw}")
            else:
                if not item.get("path"):
                    errors.append(f"{ep} missing unresolved path")
                warnings.append(f"{issue_id}: unresolved evidence: {item.get('path')}")
        if issue.get("data_gaps"):
            warnings.append(f"{issue_id}: data gaps: {', '.join(issue['data_gaps'])}")
    if metrics_path and metrics_path.is_file():
        try:
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            errors.append(f"metrics file is invalid: {error}")
            metrics = {}
        metric_ids = set(metrics.get("known_model_error_ids") or [])
        actual_ids = {
            item.get("issue_id")
            for item in issues
            if item.get("category") in {"model_error", "conversion_error"}
        }
        missing = sorted(actual_ids - metric_ids)
        extra = sorted(metric_ids - actual_ids)
        if missing:
            warnings.append("metrics known_model_error_ids missing: " + ", ".join(missing))
        if extra:
            warnings.append("metrics known_model_error_ids contains unknown IDs: " + ", ".join(extra))
    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--project-root", type=Path)
    parser.add_argument("--metrics", type=Path)
    parser.add_argument("--strict", action="store_true")
    parser.add_argument("--allow-empty", action="store_true")
    args = parser.parse_args()
    input_path = args.input.expanduser().resolve()
    if not input_path.is_file():
        print(f"ERROR input does not exist: {input_path}")
        return 2
    try:
        payload = json.loads(input_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        print(f"ERROR {error}")
        return 2
    if not isinstance(payload, dict):
        print("ERROR canonical input must be a JSON object")
        return 2
    if not isinstance(payload.get("issues"), list):
        print("ERROR canonical input 'issues' must be a list")
        return 2
    if not payload["issues"] and not args.allow_empty:
        print("ERROR canonical input contains no issue records; use --allow-empty only for an intentional empty run")
        return 2
    if args.metrics and not args.metrics.expanduser().is_file():
        print(f"ERROR metrics file does not exist: {args.metrics}")
        return 2
    project_root = (args.project_root or input_path.parents[1]).expanduser().resolve()
    try:
        errors, warnings = validate(payload, project_root, args.metrics.expanduser().resolve() if args.metrics else None)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"ERROR {error}")
        return 2
    for message in errors:
        print("ERROR", message)
    for message in warnings:
        print("WARN", message)
    if errors or (args.strict and warnings):
        print(f"FAIL errors={len(errors)} warnings={len(warnings)}")
        return 2
    print(f"PASS issues={len(payload.get('issues', []))} warnings={len(warnings)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
