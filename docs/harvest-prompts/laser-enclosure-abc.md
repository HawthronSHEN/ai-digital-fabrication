# Wave 1-2 `laser-enclosure`（激光切割箱体与板材结构）A/B/C 三路并发收割提示词

> **适用阶段**：[技能树路线图](../skill-tree-roadmap.md) Wave 1 第二个领域包。  
> **使用方式**：将下方 **Track A / Track B / Track C** 分别在 `tmp/laser-a-rules-cots/`、`tmp/laser-b-gate-cad/`、`tmp/laser-c-benchmark/` 中并发执行；三路交卷后统一做交叉裁决与主仓入库。

---

## 公共契约（三路共享，严禁擅自更改编号前缀）

- **领域 ID**：`laser-enclosure`
- **器件目录目标路径**：`catalog/laser-enclosure/*.yaml`（严格遵循 `scripts/validate_catalog.py` Schema，证据等级用 `E1_wiki_only` / `E2_cad_verified` / `E3_physical_verified`）
- **规则编号体系（共 15 条）**：
  - `LASER-KERF-01` ~ `LASER-KERF-03`：切缝补偿（CO2 激光 3 mm/5 mm 椴木/桦木胶合板与亚克力典型 kerf 0.12–0.22 mm；紧配过盈与滑配间隙补偿公式；实测板厚公差漂移——标称 3.0 mm 胶合板实测 2.7–3.2 mm、亚克力 2.7–3.3 mm 的卡尺实测锁参规则）
  - `LASER-JOINT-01` ~ `LASER-JOINT-05`：指接榫（Finger Joint）齿宽/最小齿宽（≥ 1.5× 板厚且 ≥ 4.0 mm）与角落留肩（≥ 2× 板厚防崩角）；T 型槽螺母（T-slot M3 十字锁紧结构）颈宽、槽深与螺母退刀余量；亚克力禁敲击过盈（压裂防呆）；活页弯折（Living Hinge）切缝间距、桥宽与最小弯曲半径红线；内角应力集中防裂圆角（亚克力内角 R ≥ 1.0 mm）
  - `LASER-NEST-01` ~ `LASER-NEST-04`：DXF/SVG 路径闭合与零重线（严禁双线重复切割烧焦起火）；切割/雕刻图层颜色或属性分离（外轮廓最后切、内孔先切）；排料零件最小间距（≥ 2.0 mm 防热变形与烧断细筋）；板材幅面与有效加工区边界留白（≥ 10 mm）
  - `LASER-MAT-01` ~ `LASER-MAT-03`：严禁激光切割含氯/有毒材料硬红线（PVC/ABS/聚碳酸酯 PC 熔化冒毒烟直接 FAIL）；木板木纹方向与细长梁/活页受力方向对齐；亚克力贴膜保护与防回火蜂窝床垫高规范
- **单位与坐标系**：`mm`、`deg`，2D 排料用 XY 平面（原点左下或左上统一声明），3D 装配用右手 Z 轴朝上；严禁编造 `E3_physical_verified` 实测数据。

---

## Track A 提示词：物理红线、工艺参数与 COTS 板材/紧固件目录

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1-2 领域包 `laser-enclosure`（激光切割箱体与板材结构），负责 **Track A（工程知识红线 + COTS 板材/紧固件器件卡）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/laser-a-rules-cots/`）下，严禁修改主仓文件。

### 交付物 1：`rules.md`（目标入库 `knowledge/domains/laser-enclosure/rules.md`）
严格按公共契约编写 15 条可机检硬规则（`LASER-KERF-01..03`、`LASER-JOINT-01..05`、`LASER-NEST-01..04`、`LASER-MAT-01..03`）。
每条必须包含：`规则 ID`、`硬阈值（可写进 Python if 语句）`、`物理机理`、`典型创客踩坑反例`、`证据等级`。

### 交付物 2：6–8 张 COTS 板材与激光紧固件卡（`catalog/*.yaml`，目标入库 `catalog/laser-enclosure/*.yaml`）
先读取 `../../scripts/validate_catalog.py` 确保 100% 符合必填字段 Schema（`evidence_level` 填 `E1_wiki_only`，严禁编造 E3）：
1. `sheet-birch-plywood-3mm.yaml`（3 mm 桦木/椴木激光胶合板：实测厚度漂移 2.7–3.2 mm、典型 kerf 0.15 mm）
2. `sheet-birch-plywood-5mm.yaml`（5 mm 桦木胶合板：实测厚度 4.7–5.2 mm、典型 kerf 0.18 mm）
3. `sheet-cast-acrylic-3mm.yaml`（3 mm 浇铸亚克力板：厚度公差 ±0.3 mm、典型 kerf 0.16 mm、禁暴力过盈）
4. `sheet-cast-acrylic-5mm.yaml`（5 mm 浇铸亚克力板：厚度公差 ±0.3 mm、典型 kerf 0.20 mm）
5. `fastener-m3-square-nut-din562.yaml`（DIN562 M3 方形薄螺母 5.5×5.5×1.8 mm，专配 T-slot 激光锁紧）
6. `fastener-m3-hex-standoff-nylon.yaml`（M3 尼龙/黄铜六角隔离柱 10/15/20 mm，多层亚克力堆叠）
7. `hardware-magnetic-catch-d8x3.yaml`（Ø8×3 mm 钕磁铁沉孔/过盈安装，掀盖/门板磁吸）
8. `hardware-butt-hinge-acrylic-30mm.yaml`（30 mm 亚克力/小型金属合页或 3D 打印铰链配接参数）
```

---

## Track B 提示词：确定性 Python 门禁 `laser_gate.py` 与参数化板材原语

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1-2 领域包 `laser-enclosure`（激光切割箱体与板材结构），负责 **Track B（确定性 Python 门禁 + 参数化板材/榫卯原语 + 单元测试）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/laser-b-gate-cad/`）下，严禁修改主仓文件。

### 硬约束
- 100% 纯 Python 标准库（零第三方依赖）。
- 规则 ID 严格对齐公共契约全部 15 条：`LASER-KERF-01..03`、`LASER-JOINT-01..05`、`LASER-NEST-01..04`、`LASER-MAT-01..03`。
- 禁止静默 PASS：缺失关键输入字段必须报 `FAIL` 或 `WARN`。

### 交付物 1：`laser_gate.py`（目标入库 `tools/fab_gates/laser_gate.py`）
CLI：`python3 laser_gate.py <laser-spec.json> [--svg <nesting.svg>] [--out report.json]`
输入 `laser-spec.json` 包含：
- `material`（`type` 如 `birch_plywood`/`cast_acrylic`/`mdf`/`pvc`/`abs`/`pc`、`nominal_thickness_mm`、`measured_thickness_mm`、`kerf_mm`、`grain_axis`、`protective_film`）
- `machine`（`bed_mm: [W, H]`、`edge_margin_mm`、`honeycomb_bed`）
- `joints`（指接榫列表：`[{name, finger_width_mm, corner_shoulder_mm, fit_mode, kerf_applied_mm, inner_fillet_r_mm}]`；T-slot 列表：`[{name, screw_d_mm, nut_w_mm, nut_t_mm, slot_neck_mm, slot_depth_mm}]`；活页列表：`[{name, slit_pitch_mm, bridge_width_mm, bend_radius_mm, grain_parallel}]`）
- `nesting`（面板外包络列表：`[{name, x_mm, y_mm, w_mm, h_mm, cut_order, closed_paths, duplicate_segments}]`，可选配合 `--svg` 对真实 SVG 路径做重线/闭合/幅面静态解析）

确定性检查逻辑必须涵盖：
1. 禁切材料硬拦截（`pvc`/`abs`/`pc`/`vinyl`/`fiberglass` 直接 `LASER-MAT-01 FAIL`）；
2. 板厚实测与 kerf 校验（`measured_thickness_mm` 缺失报 WARN/FAIL；kerf 超出合理区间 `[0.08, 0.35]` 或亚克力暴力过盈 `kerf_applied > kerf + 0.08` 报 FAIL）；
3. 指接榫齿宽（`< max(4.0, 1.5 * t)` FAIL）、角落留肩（`< 2.0 * t` FAIL）、亚克力内角圆角（`< 1.0 mm` FAIL）、T-slot 螺母槽尺寸校验、活页桥宽/弯曲半径校验；
4. 排料校验（零件超出 `bed_mm - 2*edge_margin_mm` FAIL、两面板 AABB 最小间距 `< 2.0 mm` FAIL、存在重线 `duplicate_segments > 0` 或非闭合路径 FAIL、外轮廓先于内孔切割 FAIL）。

输出标准 JSON：`{status, failure_count, warning_count, failures, warnings, metrics}`，FAIL 退出码 1，PASS 退出码 0。

### 交付物 2：`laser_primitives.py`（目标入库 `tools/fab_cad/laser_primitives.py`）
提供纯标准库 2D 参数化生成函数，返回标准几何点列与可直接保存的干净 SVG 片段：
- `finger_joint_panel_spec(w_mm, h_mm, thickness_mm, kerf_mm=0.15, finger_w_mm=8.0, edges=("top","bottom","left","right"))`：生成带 kerf 补偿与角落留肩的闭合指接榫板材轮廓；
- `tslot_cutout_spec(screw_d_mm=3.2, nut_w_mm=5.6, nut_t_mm=2.0, screw_len_mm=12.0, thickness_mm=3.0)`：生成标准 M3 T 型槽螺母十字切口轮廓；
- `living_hinge_pattern_spec(bend_len_mm, width_mm, slit_pitch_mm=1.8, bridge_mm=2.0)`：生成交错活页弯折切缝阵列；
- `export_panels_to_svg(panels, bed_mm, out_svg_path)`：按「内孔蓝线先切、外框红线后切、雕刻绿线」分层输出 1:1 毫米级 SVG。

### 交付物 3：`test_laser_gate.py`（目标入库 `tools/fab_gates/test_laser_gate.py`）
兼容同目录与合入后的 `../fab_cad/laser_primitives.py` 布局，至少 1 个全绿 `PASS` 夹具 + 5 个定点 `FAIL` 反例（PVC 禁切、排料间距 <2mm、存在重线、亚克力内角尖角/过盈、指接榫齿宽过窄）+ SVG 导出自检，运行 `python3 test_laser_gate.py` 全绿。
```

---

## Track C 提示词：最小闭环标杆项目 PRD 与种子避坑账本

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1-2 领域包 `laser-enclosure`（激光切割箱体与板材结构），负责 **Track C（最小闭环标杆项目 + 种子避坑账本）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/laser-c-benchmark/`）下，严禁修改主仓文件。

### 目标
设计一个柴火创客空间 1 天工作坊内即可完成、且能一次性触发 `laser_gate.py` ≥80% 门禁的最小闭环标杆项目：**`05-laser-hybrid-organizer`（3 mm 桦木板激光切割 + 3D 打印混合桌面工具与元件收纳盒）**。

### 交付物 1：`laser-enclosure-benchmark-prd.md`（目标入库 `docs/benchmarks/laser-enclosure-benchmark-prd.md`，参照 `../../templates/project-prd-template.md`）
必须明确：
1. **产品定位与 MVP 边界**：3 mm 桦木胶合板激光切割主体（指接榫 + 4 处 M3 T 型槽免胶水锁紧 + 顶盖活页弯折或磁吸掀盖）+ 3 mm 亚克力透明前视窗/隔板 + 2 件 3D 打印件（斜插螺丝刀架/防滑角垫）；明确不做大尺寸 >300 mm 超幅面、不做纯胶水死粘、不做 CNC。
2. **使用状态与交互（4 态）**：`CLOSED 合盖收纳` / `OPEN 掀盖取用` / `MODULAR 隔板重组` / `SERVICE 拆解维护`（拆 4 颗 M3 螺钉即可平板还原）。
3. **关键工艺约束**：实测板厚卡尺锁参流程（先切 50×50 mm kerf 梳尺试片再切整板）、指接榫留肩 ≥6 mm、亚克力内角 R≥1.5 mm、SVG 零重线与内孔先切排料单。
4. **Stage 4 完整门禁命令链**：`laser_gate.py`（核心）+ `dfm_gate.py`（3D 打印配附件）+ `budget_gate.py` + `package_gate.py`，并附 15 条 `LASER-*` 规则覆盖矩阵（≥12/15 触发）。

### 交付物 2：`seed-pitfalls.yaml`（目标入库 `knowledge/domains/laser-enclosure/seed-pitfalls.yaml`，参照 `../../templates/pitfalls.yaml`）
编写 6 条创客空间激光切割最高频真实踩坑项（每条含 `id`, `title`, `symptom`, `root_cause`, `prevention`, `check_rule_id` 对应公共契约 ID）：
1. `LASER-PIT-001`：按标称 3.0 mm 画榫槽，实测胶合板 2.75 mm 或 3.2 mm 导致松垮/插不进
2. `LASER-PIT-002`：忘记 kerf 补偿或把亚克力按木板过盈敲击，当场压裂
3. `LASER-PIT-003`：排料共边未去重导致双线重切，板材起火碳化变形
4. `LASER-PIT-004`：外轮廓先于内孔切割，零件掉落移位导致内孔全偏
5. `LASER-PIT-005`：活页弯折切缝垂直于木纹或桥宽过窄，一折即断
6. `LASER-PIT-006`：误把 PVC / ABS 板放进 CO2 激光机，释放氯化氢毒气腐蚀光路镜片
```
