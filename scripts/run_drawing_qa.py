#!/usr/bin/env python3
"""Run the read-only manifest, legacy migration, and validation pipeline."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def run(command: list[str]) -> str:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.stdout:
        print(result.stdout, end="")
    if result.returncode != 0:
        if result.stderr:
            print(result.stderr, file=sys.stderr, end="")
        raise SystemExit(result.returncode)
    return result.stdout


def display_path(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return str(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--data-root", type=Path, help="资料库根目录，默认是 project-root/12_建模查图纸")
    parser.add_argument("--issues", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--metrics", type=Path)
    args = parser.parse_args()

    root = args.project_root.expanduser().resolve()
    data_root = (args.data_root or (root / "12_建模查图纸")).expanduser().resolve()
    issues = (args.issues or (data_root / "07_结构化数据/issues.json")).expanduser().resolve()
    metrics = args.metrics.expanduser().resolve() if args.metrics else data_root / "07_结构化数据/metrics.json"
    output = args.output_dir.expanduser().resolve()
    output.mkdir(parents=True, exist_ok=True)
    manifest = output / "manifest.json"
    canonical = output / "issues.canonical.json"
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    command_base = [sys.executable]
    script_dir = Path(__file__).resolve().parent

    run(command_base + [str(script_dir / "build_manifest.py"), "--project-root", str(root), "--output", str(manifest)])
    run(
        command_base
        + [
            str(script_dir / "normalize_issues.py"),
            "--input",
            str(issues),
            "--project-root",
            str(root),
            "--output",
            str(canonical),
            "--run-id",
            run_id,
        ]
    )
    validate_command = command_base + [
        str(script_dir / "validate_issues.py"),
        "--input",
        str(canonical),
        "--project-root",
        str(root),
    ]
    if metrics.is_file():
        validate_command += ["--metrics", str(metrics)]
    validation_output = run(validate_command)

    run_payload = {
        "schema_version": "0.1.0",
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "tool_version": "ty-drawing-qa 0.1.0",
        "project_root": ".",
        "inputs": [display_path(issues, root), display_path(metrics, root) if metrics.is_file() else None],
        "outputs": [display_path(manifest, root), display_path(canonical, root)],
        "status": "completed_with_warnings" if "WARN " in validation_output else "completed",
        "read_only": True,
    }
    (output / "run.json").write_text(json.dumps(run_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"run: {output / 'run.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
