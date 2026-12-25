# TY Drawing QA 数据契约 / Data contract

版本 `0.1.0`。JSON 使用 UTF-8，长度和坐标必须注明单位。缺失值使用 `null`，未知的证据角色使用 `unknown`。

## 顶层文件

### `project.json`

保存项目身份和全局约定。

```json
{
  "project_id": "example",
  "project_name": "实训楼",
  "root": "/path/to/project",
  "default_unit": "m",
  "default_coordinate_system": "project-local",
  "levels": [{"name": "F1", "elevation": 0.0}],
  "axes": []
}
```

### `drawing_manifest.json`

每张图纸至少包含 `drawing_id`、`file_id`、`discipline`、`sheet_no`、`title`、`view_kind`、`floor`、`view_direction`、`unit`、`scale`、`revision`、`source_path`、`sha256`、`extractor_version` 和 `coordinate_transform`。

### `model_manifest.json`

每个模型至少包含 `model_id`、`file_id`、`format`、`version`、`unit`、`coordinate_system`、`storeys`、`source_path`、`sha256` 和 `extractor_version`。

### `conversion_manifest.json`

记录 `source_model`、`target_model`、`converter`、`version`、`settings`、`source_sha256` 和 `target_sha256`。转换检查必须能区分源模型缺失和转换器丢失。

### `run.json`

```json
{
  "schema_version": "0.1.0",
  "run_id": "2026-12-25T01-00-00Z",
  "project_id": "example",
  "project_name": "实训楼",
  "created_at": "2026-12-25T01:00:00Z",
  "tool_version": "ty-drawing-qa 0.1.0",
  "rule_pack_version": "0.1.0",
  "inputs": [],
  "config": {},
  "outputs": [],
  "status": "completed"
}
```

## 实体和来源

`entity` 使用 `entity_id`、`kind`、`source`、`geometry` 和 `properties`。`source` 可以包含 `drawing_id`、`cad_handle`、`layer`、`model_id`、`global_id` 和 `object_name`。

几何字段必须说明坐标系和单位。模型对象的 `global_id` 不可用时设为 `null`，不要使用对象序号冒充稳定 ID。

## 问题记录

```json
{
  "issue_id": "DRW-001",
  "run_id": "legacy-2026-12-18",
  "rule_id": "ARCH.ELEVATION.PARAPET_LEVEL",
  "rule_version": "0.1.0",
  "category": "drawing_conflict",
  "check_status": "NEEDS_REVIEW",
  "priority": "P1",
  "status": "待设计确认",
  "title": "女儿墙标高冲突",
  "location": {"floor": "F3", "grid": "东侧露台", "facade": "2-9 / G-A"},
  "refs": {
    "plan_ref": "2B9",
    "elevation_ref": "BBB, BBE",
    "section_ref": null,
    "detail_ref": null,
    "source_file": "00_原始资料/建模用建筑平立剖面图_t3.dwg",
    "cad_handle": "BBB, BBE"
  },
  "subject": {"component_type": "女儿墙与窗洞口", "entity_ids": []},
  "expected": null,
  "measured": {"plan": "11.200 m", "elevation": "10.500 m"},
  "delta": null,
  "tolerance": null,
  "confidence": 0.98,
  "evidence": [
    {"path": "06_交接与校核/立面校核/两窗遮挡复核/两窗遮挡对照.jpg", "role": "comparison", "exists": true}
  ],
  "decision": null,
  "history": [],
  "notes": [],
  "data_gaps": []
}
```

`category` 的首选值为 `model_error`、`drawing_conflict`、`conversion_error`、`display_assumption`、`process_gap` 和 `external_reference`。历史资料中的 `drawing_inconsistency`、`drawing_missing_detail` 可以保留在 `legacy_category`，规范化后归入 `drawing_conflict`。

`check_status` 只有 `PASS`、`WARN`、`FAIL`、`NEEDS_REVIEW` 和 `NOT_APPLICABLE`。`status` 保留工程台账中的原始中文状态，便于平台展示。

## 证据

证据数组元素至少有 `path`、`role` 和 `exists`。建议角色包括 `drawing`、`model`、`comparison`、`source_record`、`conversion_report`、`user_annotation` 和 `unknown`。路径相对于项目根或资料库根，不把绝对路径写入可公开包。
