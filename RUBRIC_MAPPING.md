# Rubric → implementation → self-check → evidence

Maps every scoring point in `task.md` §2 to the concrete script/rule that
implements it, the self-check that verifies it, and the deliverable that proves
it. Entries marked **boundary** are scored by the platform's base-agent vs
skill-agent comparison at run time; this Skill supplies the evidence that
comparison needs.

## 1. 实际效果 (40)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 任务完成度 15 — 读材料→定实体关系→定布局图例→出源文件导出件 | `SKILL.md` Step 0–6 + `run_case.py` 一键闭环 | `run_selfcheck` 全部项 | `figure.svg/pdf/png` + `result.json` + `*_spec.json` 复跑 |
| 结果正确性 15 — 部件名称/接口对应/上下游顺序/箭头方向/标注数值与来源一致 | `ENTITY_TYPES`(形状)、`RELATION_TYPES`(端点/线型)、`GROUP_KEY`(分区)、`references/*`；图表路径读回渲染柱高比对源值 + 显著性带来源；`entity_labels_in_svg` 确认每个实体标签真的画进 SVG | `entity_types_valid`、`relation_types_valid`、`arrow_matches_relation`、`relations_resolve_entities`、`steps_numbered`、`entity_labels_in_svg`、`bar_heights_match_source`、`significance_has_source`、`entity_types_distinguished`(warn)、`relation_types_distinguished`(warn) | `*_glyph_map.json`(每个图元带 source quote + 渲染编码) |
| 结果完整性 5 — 六类要素：科学实体/空间关系/数据编码/图例标注/可编辑源文件/导出格式 | `entities`/`relations` 模型；分区分组；自动图例；SVG+PDF+PNG；`outputs` 记录尺寸/分辨率/色彩/字体 | `entities_present`、`relations_present`、`checkpoints`(六类) | `result.json.checkpoints` + `outputs` 元数据 |
| 结果可核验性 5 — 图稿/源文件/渲染记录可独立复核与重绘 | 图元↔源映射；`<name>_spec.json` 保存；`tool_version`；`source_versions`(sha256) | `glyphs_have_source`、`entities_have_source`、`relations_have_source` | `result.json.source_versions` + `*_spec.json` + `*_glyph_map.json` |

## 2. 使用增益 (25)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 质量增益 15 — 科学准确性/结构清晰度/可读性稳定提升 | **boundary**：语义形状/箭头/分区约束 + 强制 source + 真预览 | 对照跑分由平台记录 | trace + 同 `apparatuslib` 同输入复跑 |
| 效率增益 5 — 耗时/返工/人工修改量下降 | **boundary**：`run_case.py` 一条命令；语义表避免手工画箭头 | — | `run_case.py` + `references/*` 复用 |
| 增益可验证性 5 — 公平对照 | `result.schema` 强制 `sources`/`source_versions`(hash)/`tool_version`/导出参数 | `result.json` 含上述字段 | `result.json` 逐字段复现 |

## 3. 创新增益 (15)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 新增能力 5 — 「实体—连接—步骤—流向」结构化中间表示 + 布图自检 | `ENTITY_TYPES`/`RELATION_TYPES`/`GROUP_KEY` 语义表；`render_figure` 三型分派；`render_bar_chart`/`render_line_chart`(误差棒+显著性)；`references/extraction-example.md` 逐句抽取 | `arrow_matches_relation`、`steps_numbered`、`legend_present`、`data_encoding_declared`、`svg_has_text`、`bar_heights_match_source`、`significance_has_source` | `*_glyph_map.json` + `*.svg`(文本可编辑) |
| 方法改进 5 — 布局/编号/图例/导出校验 | `references/*` 规则化 + `figure_spec`(JSON) 唯一作图接口 + `run_selfcheck` 程序化；布局：分区左→右 + 组内纵向堆叠 + **组间垂直居中**（缩短跨组连线、减少对角穿越）+ 标签自适应宽度/换行 + 步骤左徽章 | `run_selfcheck` 全部项（含 `entity_labels_in_svg`、`pdf_non_trivial` 字体引用） | `references/*` + `spec.json` |
| 创新证据 5 — 相对已有方案的边界与价值 | `README.md` Provenance and limits；本表 | — | 文档 |

## 4. 可靠体验 (10)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 调用与易用性 3 — 正确触发、按说明出图 | `SKILL.md` Fast path + `examples/README.md` | 示例可复跑 | 示例 |
| 运行稳定性 4 — 不同复杂度/结构/重复运行稳定 | 分区网格布局 + `render_figure` 无状态可重复（`svg.hashsalt` 固定 id）+ `find_cjk_font` 回退 | `run_selfcheck`(含空图/空值) | 本地验证：装置/流程/路线 + 图表 + CJK 全通过；同 spec 复跑一致 |
| 异常处理 3 — 部件参数缺失/描述歧义/接口冲突/字体缺失/导出失败/画布溢出 | `SKILL.md` Error handling；`relations_have_direction`、`entity_types_valid`、`relations_resolve_entities`；`inferred` 标记未知；`find_cjk_font` 回退；过密=显式 x/y + LLM 目检 | `relations_have_direction`、`relations_resolve_entities`、`png_not_blank`、`svg_has_text` | `result.json.limitations` 如实记录 |

## 5. 生态贡献 (10)

| 评分点 | 实现 | 自检项 | 证据 |
|---|---|---|---|
| 文档完整性 3 — 说明/输入约定/图元规范/导出参数/示例/限制 | `README.md` + `SKILL.md` + `references/*` | — | 文档 |
| 资源可复用性 4 — 图元库/布局模板/题集/金标准/导出脚本可复用 | `apparatuslib.py`(图元库+导出脚本)、`references/*`、`style_default.json`、`rubric16.json`、`verification.md`、`result.schema.md`、`examples/cases/`(题集)、`examples/golden/`(金标准) | — | 上述文件均可独立复用 |
| 分享推广价值 3 — 图例规范/布局经验/失败清单/真实价值 | 图例规范(`legend-coding.md`)、失败清单(`references/failures-and-lessons.md` 22 条)、金标准(`examples/golden/flow_reactor_golden.md`)、四套领域规范 | — | 文档与规范 |

## 明确边界（不假装覆盖）

- **实体/关系/步骤抽取本身**由 LLM 判断完成（Skill 用 `references/*` 引导），本 Skill 只编码语义语法并校验一致性；数据统计与实验方案合理性不在范围。
- **质量/效率增益的最终数值**由平台对照得出；本 Skill 通过 `source`/`source_versions`/`tool_version`/`spec` 记录使对照可行。
- **真实案例输入隐藏**；本地验证用合成示例，标注为示例，不冒充正式结果。
