---
name: ty-drawing-qa
description: "校核建筑图纸、Blender/IFC 模型与 SketchUp 转换结果，建立可追溯的问题、证据和归因记录。用户要求查图纸、图模对照、模型反查图纸或排查转换缺失时使用。"
metadata:
  version: "0.1.0"
---

# TY Drawing QA

把图纸和模型检查变成可复核的工程记录。首版覆盖建筑专业的 DWG/DXF、Blender/Bonsai、IFC 和 SketchUp 转换结果，支持从图纸发现模型错误，也支持从模型反查图纸冲突。

随附脚本负责文件指纹、问题迁移和数据校验，不会替代 DWG、IFC、Blender 或 SketchUp 几何解析器。执行几何检查时使用项目已有工具或接入可用解析器，并把解析器版本和证据写进运行记录。

## 工作边界

- 默认只读分析并生成报告、manifest、问题台账和证据索引。不要直接修改 DWG、DXF、Blender、IFC 或 SketchUp 源文件。
- 图纸互相冲突时保留各视图的事实和证据，使用 `NEEDS_REVIEW`，不要把暂定模型取值写成设计确认。
- 模型错误、图纸冲突、转换错误、展示取值和流程缺口必须分开归因。不要用填面、隐藏对象或群组存在掩盖差异。
- 缺少 CAD 句柄、模型 GlobalId、坐标或证据时显式写 `null`，并在 `legacy_data_gap` 或问题的 `data_gaps` 中说明，不要猜造来源。

## 标准流程

1. 先阅读项目交接、图纸来源索引、已有问题和转换报告，确定项目根、资料库根、单位、坐标系和版本。
2. 运行 `scripts/build_manifest.py` 固化输入文件的相对路径、类型、大小、SHA-256 和角色。把 manifest 作为本次运行的输入快照。
3. 解析图纸和模型，建立平面、立面、剖面、详图、模型对象和转换结果之间的来源关系。
4. 执行双向校核。重点检查门窗配对、中心/宽高/标高、立面实线分格、格栅后墙窗、排水内管与金属方通、女儿墙遮挡、墙柱板洞口完整性，以及 Blender 到 SketchUp 的大面回读。
5. 为每个发现生成规则编号、检查状态、归因、预期值、实测值、差值、容差、来源和证据。图纸与模型存在冲突时同时记录窗自身几何和正投影遮挡。
6. 使用 `scripts/normalize_issues.py` 将旧项目 `issues.json` 转成 canonical schema，再用 `scripts/validate_issues.py` 检查唯一性、枚举、证据路径和数据缺口。

如果只需要执行首版只读流水线，可以运行 `scripts/run_drawing_qa.py`。它会依次生成 manifest、规范化问题记录、校验结果和 `run.json`，不会执行或修改项目建模脚本。

## 参考资料

- 需要定义输入、运行、实体、问题和证据字段时，阅读 [references/schema.md](references/schema.md)。
- 需要选择检查项、归因和 `NEEDS_REVIEW` 条件时，阅读 [references/rules.md](references/rules.md)。
- 需要生成或审查图纸、模型和转换证据时，阅读 [references/evidence.md](references/evidence.md)。

## 交付

交付至少包含 `run.json` 或等价运行信息、canonical `issues.json`、证据路径、验证输出和仍待设计确认的清单。报告应说明未解析的文件、未完成的人工界面验收，以及任何历史数据缺口。
