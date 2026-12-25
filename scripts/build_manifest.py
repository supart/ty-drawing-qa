#!/usr/bin/env python3
"""Build a read-only project file manifest for TY Drawing QA."""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


EXTENSIONS = {
    ".dwg", ".dxf", ".ifc", ".blend", ".skp", ".json", ".csv", ".png",
    ".jpg", ".jpeg", ".webp", ".mp4", ".mov", ".exr", ".md", ".txt",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def guess_role(relative: Path) -> str:
    text = relative.as_posix().lower()
    suffix = relative.suffix.lower()
    if suffix in {".dwg", ".dxf"} or "cad" in text or "图纸" in text:
        return "drawing"
    if suffix in {".blend", ".ifc"} or "bim" in text or "模型" in text:
        return "source_model"
    if suffix == ".skp" or "sketchup" in text:
        return "target_model"
    if "report" in text or "报告" in text or "校核" in text:
        return "qa_record"
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".exr"}:
        return "evidence"
    if suffix in {".mp4", ".mov"}:
        return "media"
    return "project_data"


def build(
    project_root: Path,
    exclude: set[Path] | None = None,
    exclude_dirs: set[Path] | None = None,
) -> dict:
    exclude = exclude or set()
    exclude_dirs = exclude_dirs or set()
    files = []
    for path in sorted(project_root.rglob("*")):
        if (
            not path.is_file()
            or path.is_symlink()
            or path.resolve() in exclude
            or any(path.resolve().is_relative_to(directory) for directory in exclude_dirs)
            or any(part in {".git", ".venv", "__pycache__"} for part in path.parts)
            or path.suffix.lower() not in EXTENSIONS
        ):
            continue
        relative = path.relative_to(project_root)
        files.append(
            {
                "path": relative.as_posix(),
                "extension": path.suffix.lower().lstrip("."),
                "role": guess_role(relative),
                "size_bytes": path.stat().st_size,
                "sha256": sha256(path),
            }
        )
    return {
        "schema_version": "0.1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project_root": str(project_root),
        "file_count": len(files),
        "files": files,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    root = args.project_root.expanduser().resolve()
    if not root.is_dir():
        parser.error(f"project root does not exist: {root}")
    output_path = args.output.expanduser().resolve()
    exclude_dirs = set()
    if output_path.parent != root:
        exclude_dirs.add(output_path.parent)
    payload = build(root, {output_path}, exclude_dirs)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"manifest: {args.output} ({payload['file_count']} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
