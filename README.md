# TY Drawing QA

把建筑图纸、模型和转换结果放进同一套可追溯的校核流程。

[![Version](https://img.shields.io/badge/version-0.1.0-blue)](VERSION)
[![License](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**中文为主，English summary below.**

## 这个 Skill 解决什么问题

建筑建模过程中，问题可能来自不同位置。图纸本身可能互相冲突，模型可能没有识别立面实线，转换器可能把楼板大面丢掉，展示模型也可能使用了未确认的暂定值。TY Drawing QA 让这些问题进入同一份带来源和证据的问题台账。

它支持两个方向的检查：

- 从平面、立面、剖面和详图发现模型错误。
- 从模型投影、对象属性和转换回读结果反查图纸冲突或转换错误。

首版聚焦建筑专业，并覆盖 DWG/DXF、Blender/Bonsai、IFC 和 SketchUp 转换质量。默认只读分析，不修改源文件。

随包脚本负责文件指纹、旧问题迁移和数据校验；DWG、IFC、Blender、SketchUp 的几何解析需要项目已有工具或另行接入的解析器，Skill 会要求把解析器版本和证据写入运行记录。

## 首版规则

- 平面—立面门窗双向配对。
- 门窗中心、宽度、高度、窗底和标高差异。
- 按立面实线核对门窗分格。
- 格栅外挑框与后方直墙窗关系。
- 格栅下空调排水内管和金属方通连续性。
- 女儿墙遮挡与完整窗体。
- 平面、立面、剖面和详图标高冲突。
- 墙、柱、楼板和洞口完整性。
- Blender 到 SketchUp 的楼板和大面回读。
- 图块名称与实测几何不一致。
- 图号、CAD 句柄、模型 GlobalId 和证据路径完整性。

没有足够依据时，结果必须是 `NEEDS_REVIEW`。图纸冲突不会被自动改成模型结论。

## 安装

如果仓库已经发布到 GitHub，可把仓库复制到 Codex Skill 目录：

```bash
git clone https://github.com/supart/ty-drawing-qa.git \
  "${CODEX_HOME:-$HOME/.codex}/skills/ty-drawing-qa"
```

本地发布包可直接从 `10_开源发布/ty-drawing-qa/` 安装。也可以将 `SKILL.md`、`agents/openai.yaml`、`references/` 和 `scripts/` 复制到：

```text
$CODEX_HOME/skills/ty-drawing-qa/
```

之后可以显式调用 `$ty-drawing-qa`，自动发现也保持开启。

## 命令行脚本

### 生成文件 manifest

```bash
python3 scripts/build_manifest.py \
  --project-root "/path/to/project" \
  --output "/path/to/project/qa/run_manifest.json"
```

脚本会记录文件相对路径、类型、大小、SHA-256 和推测角色，不修改输入资料。

### 迁移旧问题记录

```bash
python3 scripts/normalize_issues.py \
  --input "/path/to/project/12_建模查图纸/07_结构化数据/issues.json" \
  --project-root "/path/to/project" \
  --output "/path/to/project/qa/issues.canonical.json"
```

旧格式中的分号证据路径会拆成数组。无法定位的来源会保留原文并写入 `data_gaps`，脚本不会补造 CAD 句柄或模型 GlobalId。

### 校验问题记录

```bash
python3 scripts/validate_issues.py \
  --input "/path/to/project/qa/issues.canonical.json" \
  --project-root "/path/to/project" \
  --metrics "/path/to/project/12_建模查图纸/07_结构化数据/metrics.json"
```

默认情况下，历史资料缺口产生 `WARN` 并返回成功。使用 `--strict` 可以把警告升级为失败。

### 执行首版只读流水线

```bash
python3 scripts/run_drawing_qa.py \
  --project-root "/path/to/project" \
  --issues "/path/to/project/12_建模查图纸/07_结构化数据/issues.json" \
  --metrics "/path/to/project/12_建模查图纸/07_结构化数据/metrics.json" \
  --output-dir "/path/to/project/qa"
```

它会顺序生成 manifest、规范化问题记录、校验输出和 `run.json`，不会修改源资料。

## 实训楼案例依据

本 Skill 的规则和字段来自一个跨多个窗口完成的实训楼建模项目。项目原始资料和 21 条历史问题不随开源包发布。该案例中沉淀出的典型问题包括：

- 女儿墙平面 `11.200 m` 与立面 `10.500 m` 的图纸冲突。
- 格栅后墙窗误放到斜面。
- 格栅斜面被误建成封闭墙或玻璃。
- 格栅下空调排水管和金属方通漏建。
- 门窗立面实线分隔未正确识别。
- 女儿墙遮挡下的完整落地窗漏建。
- SketchUp 转换因短边过滤导致楼板整面丢失。
- 流程没有强制执行多视图交叉核对。

这些问题会作为事实、证据和处置状态被迁移，缺少来源的字段会显式保留为空。

## 数据契约

详细字段见：

- [`references/schema.md`](references/schema.md)
- [`references/rules.md`](references/rules.md)
- [`references/evidence.md`](references/evidence.md)

核心问题记录包括 `run_id`、`rule_id`、`category`、`check_status`、`refs`、`subject`、`expected`、`measured`、`delta`、`tolerance`、`confidence`、`evidence` 和 `data_gaps`。

## 测试

```bash
python3 tests/test_cli.py
python3 -m py_compile scripts/*.py tests/test_cli.py
```

## 版本与许可

当前版本为 `0.1.0`。Skill 和随附脚本使用 MIT License，见 [`LICENSE`](LICENSE)。

## English summary

TY Drawing QA is a Codex Skill for traceable QA across architectural drawings, Blender/IFC models, and SketchUp conversion results. It supports bidirectional checks, evidence-backed issue records, and explicit attribution between model errors, drawing conflicts, conversion errors, display assumptions, and process gaps.

The package includes a schema, rule pack, evidence guide, file manifest builder, legacy issue normalizer, and issue validator. It uses only the Python standard library and does not include private project assets.
