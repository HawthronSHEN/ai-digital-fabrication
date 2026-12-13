---
id: LSN-0031
title: "非凸圆弧质心扇形封盖堵桨、单件 STL 浮空脱节与微型无人机领域门禁缺口（test9）"
type: lesson
source_experiments: []
source_projects: ["02-guarded-micro-drone (test9 external run)"]
skills: []
applies_to_process: [3d-printing, cad-qa, electronics, uav]
applies_to_hardware: [betafpv-f4-1s-5a-aio, motor-0802se, lipo-1s]
applies_to_tools: [dfm_gate, primitives, render_wiring, budget_gate, manifold3d]
lifecycle: draft
evidence: E1
created: 2026-12-13
last_reused: 2026-12-13
supersedes: []
---

# 非凸圆弧质心扇形封盖堵桨、单件 STL 浮空脱节与微型无人机领域门禁缺口（test9）

## 一句话经验

仅靠 `open_edges == 0` 水密门禁，既抓不住**非凸 C 形圆弧用质心扇形 `loft()` 封盖变成“实心吃豆人圆饼”堵死桨盘**，也抓不住**单件 STL 内部护圈与机臂悬空脱节 10 mm**；同时，对于微型多旋翼等强物理约束门类，缺少领域物理知识包（Domain Pack）与气动/推重比专用门禁会让小模型写出“文档全绿、实物飞不起来”的设计。

## 来源与上下文

- **外部实测项目**：`test9/ai-digital-fabrication/projects/02-guarded-micro-drone`（室内护圈微型四轴「小蜂鸟 GMQ-85」，使用 DeepSeek V4.1 Flash 端到端跑完 Stage 0–5B）。
- **证据级别**：`E1`（针对 `generators/frame.py` 源码、`15-3d-final.png`、`dfm-multiview.png`、`04b-section.png`、`prd.md`、`bom.csv` 的逐行代码与视觉复审）。

## 预期与实际

1. **非凸圆弧质心扇形封盖把 4 个中空护圈封成“实心吃豆人圆饼”**：
   - `generators/frame.py` 用 `arc_tube()` 构造 300° C 形圆环 `outer + reversed(inner)`，直接传给手写 `loft()`；`loft()` 以顶点均值质心连扇形三角面封顶底。由于 C 形环的质心落在空心桨盘正中央，整个桨盘进排气通道被完全封死，却因修复后 `open_edges == 0` 顺利通过 `dfm_gate.py`。
2. **护圈悬空 10 mm 与机臂物理脱节**：
   - 机臂与连接腹板位于 `z = 11.0..14.0 mm`，而 4 个护圈本体位于 `z = 24.0..32.6 mm`，中间 `z = 14.0..24.0 mm` 全为空气。整件 `frame-body.stl` 实际上包含多个独立悬空壳体，切片打印会直接空中炒面，但水密检查依然报 `PASS`。
3. **微型无人机领域物理常识缺失**：
   - 纯 FDM PETG 壳体（机身 22.5 g + 顶罩 7.7 g + 抽屉 3.9 g = **34.26 g**）把 1S 0802 19500KV + 40 mm 桨的起飞重量推到 **67.7 g**（真实 1S Whoop 机架仅 4.5–6.5 g、AUW 35–45 g；1S 电池带载压降到 3.5–3.6 V 后几乎无法起飞，68 g 级 85 mm 机需 2S + 1103）。
   - 为微型机设计了 3.9 g 塑料电池抽屉与机械卡舌（Whoop 标配 `< 0.5 g` 一体槽 + 橡皮筋/魔术贴）。
   - `bom.csv` 误写无刷电机为 `2 CW + 2 CCW`（无刷电机不分正反，只分桨叶 CW/CCW），且把 470 µF 电解电容重量低估为 `0.1 g`（实际约 `0.8–1.2 g`）。
4. **可吸收的正向发现**：
   - **AIO 易混孔距（PIT-001）**：BetaFPV F4 1S 5A AIO 是 `26×26 mm`，Matrix 1S / Happymodel X12 是 `25.5×25.5 mm`，均为十字板极易混淆，必须以官方页建档核验。
   - **`render_wiring.py` 线标锚点 Bug**：原先线标挂在连线中段偏 MCU 侧，容易让 `BZ+`/`1S+` 看似连在 MCU 邻脚；锚定到外围模块端水平段即可彻底解决。
   - **跨文件账目核对（`check_budget.py`）**：对 `genome.json`、`constraints.yaml`、`prd.md`、`bom.csv` 做交叉核对能立刻抓出多轮改版后的重量与成本漂移。

## 根因与替代解释

- **拓扑门禁缺连通性维度**：`open_edges == 0` 只说明“每个壳体各自封闭”，不保证“整件 STL 是单一连通实体”。
- **手写 `loft()` 缺少非凸保护**：轻量模型容易写简单的质心扇形封盖，对凸多边形有效，对环形/C 形/L 形非凸截面必然灾难性封死中空孔洞。
- **缺少领域插件包（Domain Pack）**：通用机电门禁无法自动拦截强物理约束门类（多旋翼气动通道、带载推重比、重心偏移）的方案级硬伤。

## 修复与复测

主仓 Phase 1 已先完成通用底座补洞（后续 Phase 2–3 将落地 `knowledge/domains/micro-uav.md` 与 `tools/fab_gates/uav_gate.py`）：

1. **`tools/fab_gates/dfm_gate.py`**：新增基于并查集（DSU）的 `connected_components` 连通壳体计数；单件 STL 出现 `> 1` 个独立悬空体直接 `FAIL`（可选 `--allow-multi-body` 豁免），在 `test9` `frame-body.stl` 上实测立即抓出脱节。
2. **`tools/fab_cad/primitives.py`**：新增 `make_arc_ring()` 安全圆弧护圈原语（纯环形四边形带 + 径向端盖，杜绝质心扇形封盖），并在 docstring 写明非凸 `loft()` 红线。
3. **`tools/fab_wiring/render_wiring.py`**：升级线标定位逻辑，自动识别外围模块端（无论 `from`/`to` 谁是 MCU）并将线标锚定在外围水平段。
4. **`tools/fab_gates/budget_gate.py`**：新增通用零依赖跨文件账目一致性门禁，自动核对 `design/exports/*.stl` 实测体积 ↔ `genome.json` ↔ `bom.csv` 行小计与 catalog 卡存在性。

## 可复用规则

1. **单件 STL 必须单连通**：`dfm_gate.py` 默认强制 `connected_components == 1`，杜绝悬空浮岛或脱节零件通过水密门禁。
2. **禁止对非凸截面使用质心扇形 `loft()`**：凡 C 形护圈、圆弧槽、L 形/U 形非凸拉伸，必须使用 `primitives.make_arc_ring()` 或 `manifold3d.CrossSection` 2D 布尔后再拉伸。
3. **跨文件预算单源核对**：每次修改 3D 结构或 BOM 后运行 `python3 tools/fab_gates/budget_gate.py <project_dir>`，杜绝 `genome.json`、`constraints.yaml` 与 `bom.csv` 口径漂移。
4. **强物理门类必须先加载 Domain Pack**：进入多旋翼等强物理规律门类前，先锁定经过真实机型标定的重量/推重比/工艺可行性红线，再生成外观概念图。

## 复用记录

| 日期 | 实验／项目 | 条件是否相同 | 结果 | 对规则的修改 |
|---|---|---|---|---|
| 2026-12-13 | `02-guarded-micro-drone (test9)` | 首次微型无人机外部全流程实测（DS V4.1 Flash） | 暴露非凸封盖、浮空护圈与多旋翼物理红线缺口，已落主仓通用门禁 | 首次沉淀为 `LSN-0031` |
