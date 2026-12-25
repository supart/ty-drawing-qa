#!/usr/bin/env python3
"""Small, dependency-free smoke tests for the TY Drawing QA scripts."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path


HERE = Path(__file__).resolve().parents[1]
SCRIPTS = HERE / "scripts"


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, *args],
        cwd=HERE,
        text=True,
        capture_output=True,
        check=False,
    )


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="ty-drawing-qa-") as temp:
        root = Path(temp)
        (root / "drawing").mkdir()
        (root / "drawing" / "sample.dxf").write_text("DXF", encoding="utf-8")
        (root / "evidence.png").write_bytes(b"PNG")
        legacy = root / "issues.json"
        legacy.write_text(
            json.dumps(
                {
                    "schema_version": "legacy",
                    "issues": [
                        {
                            "issue_id": "DRW-TEST",
                            "category": "drawing_inconsistency",
                            "priority": "高",
                            "status": "待设计确认",
                            "floor": "F1",
                            "component_type": "标高",
                            "title": "测试冲突",
                            "evidence_images": "evidence.png",
                        }
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        manifest = root / "manifest.json"
        result = run(str(SCRIPTS / "build_manifest.py"), "--project-root", str(root), "--output", str(manifest))
        assert result.returncode == 0, result.stderr
        assert json.loads(manifest.read_text(encoding="utf-8"))["file_count"] >= 3

        normalized = root / "normalized.json"
        result = run(
            str(SCRIPTS / "normalize_issues.py"),
            "--input",
            str(legacy),
            "--output",
            str(normalized),
            "--project-root",
            str(root),
        )
        assert result.returncode == 0, result.stderr
        payload = json.loads(normalized.read_text(encoding="utf-8"))
        assert payload["issues"][0]["category"] == "drawing_conflict"
        assert payload["issues"][0]["check_status"] == "NEEDS_REVIEW"
        assert payload["issues"][0]["evidence"][0]["exists"] is True

        result = run(
            str(SCRIPTS / "validate_issues.py"),
            "--input",
            str(normalized),
            "--project-root",
            str(root),
        )
        assert result.returncode == 0, result.stdout + result.stderr
    print("PASS TY Drawing QA CLI smoke tests")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
