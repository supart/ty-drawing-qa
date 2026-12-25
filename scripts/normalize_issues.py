#!/usr/bin/env python3
"""Normalize the project's legacy issues.json into the TY Drawing QA schema."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


CATEGORY_MAP = {
    "model_error": "model_error",
    "drawing_conflict": "drawing_conflict",
    "drawing_inconsistency": "drawing_conflict",
    "drawing_missing_detail": "drawing_conflict",
    "conversion_error": "conversion_error",
    "display_assumption": "display_assumption",
    "process_gap": "process_gap",
    "external_reference": "external_reference",
}

PRIORITY_MAP = {
    "高": "P1",
    "紧急": "P1",
    "P1": "P1",
    "中": "P2",
    "一般": "P2",
    "P2": "P2",
    "低": "P3",
    "P3": "P3",
}


def check_status(status: str) -> str:
    value = status or ""
    if "展示取值" in value or "隐藏延伸" in value or "差异" in value:
        return "WARN"
    if "修复" in value:
        return "PASS"
    if "待" in value or "核对" in value or "开发" in value:
        return "NEEDS_REVIEW"
    if "未覆盖" in value:
        return "NOT_APPLICABLE"
    return "NEEDS_REVIEW"


def infer_rule(record: dict[str, Any]) -> str:
    if is_external_reference(record):
        return "EXTERNAL.REFERENCE"
    text = " ".join(str(record.get(key) or "") for key in ("title", "component_type", "description"))
    category = record.get("category")
    if "女儿墙" in text and ("标高" in text or "冲突" in text):
        return "ARCH.LEVEL.CROSS_VIEW"
    if "格栅" in text and "后墙窗" in text:
        return "ARCH.GRID.REAR_WALL_WINDOW"
    if "排水" in text or "方通" in text:
        return "ARCH.GRID.CONDENSATE"
    if "分隔" in text or "门窗" in text:
        return "ARCH.OPENING.ELEVATION_MULLION"
    if "楼板" in text and category == "conversion_error":
        return "CONV.SU.SLAB_GEOMETRY"
    if "柱" in text:
        return "ARCH.COMPONENT.GEOMETRY"
    if category == "process_gap":
        return "DATA.SOURCE_TRACE"
    return "LEGACY.UNCLASSIFIED"


def is_external_reference(record: dict[str, Any]) -> bool:
    text = " ".join(
        str(record.get(key) or "")
        for key in ("category", "floor", "source_file", "source_group", "decision", "notes")
    )
    return record.get("category") == "external_reference" or "外部参考" in text or "用户提供截图" in text


def _candidate_paths(raw: str, project_root: Path) -> list[Path]:
    original = Path(raw).expanduser()
    candidates: list[Path] = []
    if original.is_absolute():
        candidates.append(original)
    else:
        candidates.extend(
            [
                project_root / original,
                project_root / "12_建模查图纸" / original,
            ]
        )
        prefix = Path("12_建模查图纸")
        if original.parts[: len(prefix.parts)] == prefix.parts:
            candidates.insert(0, project_root.joinpath(*original.parts))
    unique: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        key = str(candidate)
        if key not in seen:
            seen.add(key)
            unique.append(candidate)
    return unique


def resolve_evidence(raw: str, project_root: Path) -> dict[str, Any]:
    raw = raw.strip()
    candidates = _candidate_paths(raw, project_root)
    matches = [path for path in candidates if path.is_file()]
    if not matches and raw:
        basename_matches = list(project_root.rglob(Path(raw).name))
        if len(basename_matches) == 1:
            matches = basename_matches
        elif len(basename_matches) > 1:
            matches = basename_matches
    if len(matches) == 1:
        path = matches[0]
        try:
            relative = path.resolve().relative_to(project_root.resolve()).as_posix()
        except ValueError:
            relative = str(path)
        return {
            "path": relative,
            "original_path": raw,
            "role": "unknown",
            "exists": True,
            "ambiguous": False,
        }
    return {
        "path": raw,
        "original_path": raw,
        "role": "unknown",
        "exists": False,
        "ambiguous": len(matches) > 1,
    }


def normalize_record(record: dict[str, Any], project_root: Path, run_id: str) -> tuple[dict[str, Any], list[str]]:
    issue_id = str(record.get("issue_id") or "")
    legacy_category = str(record.get("category") or "")
    external = is_external_reference(record)
    category = "external_reference" if external else CATEGORY_MAP.get(
        legacy_category, "drawing_conflict" if legacy_category.startswith("drawing_") else legacy_category
    )
    status = str(record.get("status") or "未记录")
    title = record.get("title") or record.get("component_type") or issue_id
    description = record.get("description") or record.get("model_difference") or record.get("decision") or ""
    source_file = record.get("source_file")
    cad_handle = record.get("cad_handle")
    model_global_id = record.get("model_global_id")
    evidence_raw = str(record.get("evidence_images") or "")
    evidence = [resolve_evidence(item, project_root) for item in evidence_raw.split(";") if item.strip()]
    gaps: list[str] = []
    for field, value in (
        ("rule_id", infer_rule(record)),
        ("run_id", run_id),
        ("source_file", source_file),
        ("cad_handle", cad_handle),
        ("model_global_id", model_global_id),
    ):
        if field in {"rule_id", "run_id"}:
            continue
        if value in (None, ""):
            gaps.append(field)
    if not evidence:
        gaps.append("evidence")
    if any(item.get("ambiguous") for item in evidence):
        gaps.append("ambiguous_evidence_path")
    normalized = {
        "issue_id": issue_id,
        "run_id": run_id,
        "rule_id": infer_rule(record),
        "rule_version": "0.1.0",
        "category": category,
        "legacy_category": legacy_category if legacy_category != category else None,
        "check_status": "NOT_APPLICABLE" if external else check_status(status),
        "priority": PRIORITY_MAP.get(str(record.get("priority") or ""), str(record.get("priority") or "P2")),
        "legacy_priority": record.get("priority"),
        "status": status,
        "title": title,
        "description": description,
        "scope": "external_reference" if external else "project",
        "is_external_reference": external,
        "location": {
            "floor": record.get("floor"),
            "grid": record.get("grid"),
            "facade": record.get("facade"),
        },
        "refs": {
            "plan_ref": record.get("plan_ref"),
            "elevation_ref": record.get("elevation_ref"),
            "section_ref": record.get("section_ref"),
            "detail_ref": record.get("detail_ref"),
            "source_file": source_file,
            "cad_handle": cad_handle,
        },
        "subject": {
            "component_type": record.get("component_type"),
            "model_global_id": model_global_id,
            "entity_ids": [],
        },
        "expected": None,
        "measured": {
            "cad_size": record.get("cad_size"),
            "cad_elevation": record.get("cad_elevation"),
            "model_difference": record.get("model_difference"),
        },
        "delta": None,
        "tolerance": None,
        "confidence": None,
        "evidence": evidence,
        "decision": record.get("decision"),
        "history": [],
        "notes": [record.get("basis")] if record.get("basis") else [],
        "data_gaps": gaps,
        "model_action": record.get("action"),
        "design_confirmation": record.get("design_confirmation"),
        "source_group": record.get("source_group"),
        "raw_record": record,
    }
    return normalized, gaps


def normalize(input_path: Path, project_root: Path, run_id: str) -> dict[str, Any]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    if isinstance(payload, list):
        source_issues = payload
    elif isinstance(payload, dict):
        source_issues = payload.get("issues", [])
    else:
        raise ValueError("input JSON must be an object or an array of issue records")
    if not isinstance(source_issues, list):
        raise ValueError("input JSON must contain an 'issues' list")
    issues = []
    gaps = []
    for record in source_issues:
        item, item_gaps = normalize_record(record, project_root, run_id)
        issues.append(item)
        if item_gaps:
            gaps.append({"issue_id": item["issue_id"], "fields": item_gaps})
    return {
        "schema_version": "0.1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "run": {
            "run_id": run_id,
            "project_id": project_root.name,
            "project_name": "实训楼" if "实训楼" in str(project_root) or input_path.name == "issues.json" else project_root.name,
            "tool_version": "ty-drawing-qa 0.1.0",
            "rule_pack_version": "0.1.0",
            "source": str(input_path),
            "status": "completed_with_data_gaps" if gaps else "completed",
        },
        "issues": issues,
        "legacy_data_gaps": gaps,
        "migration": {
            "source_schema_version": payload.get("schema_version") if isinstance(payload, dict) else None,
            "source_issue_count": len(source_issues),
            "normalized_issue_count": len(issues),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--project-root", type=Path)
    parser.add_argument("--run-id")
    parser.add_argument("--allow-empty", action="store_true")
    args = parser.parse_args()
    input_path = args.input.expanduser().resolve()
    if not input_path.is_file():
        print(f"ERROR input does not exist: {input_path}")
        return 2
    project_root = (args.project_root or input_path.parents[2]).expanduser().resolve()
    try:
        raw = input_path.read_text(encoding="utf-8")
        payload = json.loads(raw)
        if isinstance(payload, list):
            source_issues = payload
        elif isinstance(payload, dict):
            source_issues = payload.get("issues", [])
        else:
            raise ValueError("input JSON must be an object or an array of issue records")
        if not isinstance(source_issues, list):
            raise ValueError("input 'issues' must be a list")
        if any(not isinstance(item, dict) for item in source_issues):
            raise ValueError("every issue record must be a JSON object")
        if not source_issues and not args.allow_empty:
            print("ERROR input contains no issue records; use --allow-empty only for an intentional empty run")
            return 2
        run_id = args.run_id or f"legacy-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
        result = normalize(input_path, project_root, run_id)
    except (OSError, json.JSONDecodeError, ValueError) as error:
        print(f"ERROR {error}")
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"normalized: {args.output} "
        f"({result['migration']['normalized_issue_count']} issues, "
        f"{len(result['legacy_data_gaps'])} records with data gaps)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
