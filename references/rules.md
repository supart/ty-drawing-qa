# 规则包 / Rule pack

首版规则编号以 `ARCH`、`MODEL`、`CONV` 和 `DATA` 开头。规则结果使用 `PASS`、`WARN`、`FAIL`、`NEEDS_REVIEW` 或 `NOT_APPLICABLE`。

## 建筑图纸和模型

| 规则 | 检查内容 | 失败或待复核条件 |
|---|---|---|
| `ARCH.OPENING.PLAN_ELEVATION_PAIR` | 平面门窗与立面轮廓双向配对 | 平面有立面无，或立面有平面无 |
| `ARCH.OPENING.SIZE_LEVEL` | 中心、宽度、高度、窗底和标高 | 偏差超过项目容差，或来源视图互相矛盾 |
| `ARCH.OPENING.ELEVATION_MULLION` | 按立面矩形实线读取门窗分格 | 仅有块名或平面符号，缺少立面实线依据 |
| `ARCH.GRID.REAR_WALL_WINDOW` | 在立面、剖面、图例或详图明确格栅为开敞外挑框时，检查其与后方直墙窗关系 | 有明确设计依据时，窗落在斜面，或斜面被建成封闭墙/玻璃 |
| `ARCH.GRID.CONDENSATE` | 在图例、详图或连续立面线明确该竖线是空调排水时，检查内管与金属方通连续性 | 有明确排水依据时，图纸有线而模型缺构件，或位置、截面、标高不一致 |
| `ARCH.OPENING.OCCLUSION` | 女儿墙或返墙对完整窗体的遮挡 | 窗自身几何缺失，或图纸表达与模型正投影不一致 |
| `ARCH.LEVEL.CROSS_VIEW` | 平面、立面、剖面和详图标高 | 同一构造出现不同标高，必须 `NEEDS_REVIEW` |
| `ARCH.COMPONENT.GEOMETRY` | 墙、柱、楼板、洞口和构件完整性 | 存在空群组、断边、漏面或几何与标签不符 |
| `ARCH.BLOCK.GEOMETRY` | 图块名称与实测宽高、位置和分格 | 名称与几何不一致，不能只相信块名 |

## 转换和来源

| 规则 | 检查内容 | 失败或待复核条件 |
|---|---|---|
| `CONV.SU.SLAB_GEOMETRY` | Blender/IFC 到 SketchUp 的楼板面积、厚度、洞口和开边 | 源有几何而目标缺面，或楼板面被短边过滤整面跳过 |
| `CONV.SU.READBACK` | 目标文件实际面循环和包围盒回读 | 仅有群组或标签，缺少实际几何证据 |
| `DATA.SOURCE_TRACE` | 图号、CAD 句柄、模型 GlobalId、证据图和运行编号 | 任何来源缺失都记录 `legacy_data_gap` |

## 归因判断

1. 只有在图纸图例、详图、立面实线、平面洞口或用户明确标注提供了足够依据时，才把模型缺失或位置/分格错误使用 `model_error`。
2. 多个图纸视图给出互相矛盾的事实时使用 `drawing_conflict`，不要自动选择一个视图覆盖另一个。
3. 源模型有几何、目标模型缺失或损坏时使用 `conversion_error`。
4. 为了展示采用未获设计确认的尺寸或材质时使用 `display_assumption`。
5. 由于流程没有执行必要的交叉检查时使用 `process_gap`。
6. 证据不足以判定原因时使用 `NEEDS_REVIEW`，并把事实、推测和待确认项分开写。
