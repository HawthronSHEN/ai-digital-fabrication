# 标杆项目一页纸 PRD｜05-laser-hybrid-organizer（3 mm 桦木板激光切割 + 3D 打印混合桌面工具与元件收纳盒）

> **领域包**：`laser-enclosure`（激光切割箱体与板材结构）· Wave 1-2 Track C 最小闭环标杆
> **目标入库路径**：`docs/benchmarks/laser-enclosure-benchmark-prd.md`（本稿产出于 `tmp/laser-c-benchmark/`，由总控三路交叉裁决后合并）
> **复刻门槛**：普通创客空间（≥300 × 300 mm 幅面 CO2 激光切割机 + 卡尺 + FDM 打印机 + 一把十字螺丝刀），1 天；一次性触发 `laser_gate.py` ≥80% 检查项（本设计 15/15，见 §7 覆盖矩阵）。
> **证据诚实**：本 PRD 所有数值为 `E1_datasheet`（板材/紧固件规格，待卡尺复核项已标注）或 `E2_calc`；`E3_measured` 一律留待复刻实测后回写，**严禁预填**。板厚、kerf 等来料相关参数在本稿中只给占位示例，不是实测值。
> **规则语义约定（供交叉裁决）**：Track A `rules.md` 尚未入库，本稿按派发提示词的列举顺序推定 15 条规则语义（见 §7 表首列），**编号前缀不变**；若 Track A 的最终切分不同，由总控同步改写本稿 §4/§7 与 `seed-pitfalls.yaml` 的 `check_rule_id`。

## 1. 产品一句话与使用场景

- **项目名称**：`05-laser-hybrid-organizer`
- **解决什么问题**：桌面上散放的精密螺丝刀、镊子、电子元件没有固定去处——一只 3 mm 桦木板激光切割的免胶水收纳盒，前墙透明可一眼看到内容，盖板可翻起、隔板可重排、拧下 4 颗螺钉即可还原成平板；同时作为 `laser-enclosure` 领域包的最小闭环标杆与低成本模型盲测考题（Stage 0→5 全门禁）。
- **目标使用者**：创客空间会员 / 工作坊学员（1 天复刻）；后续作为领域包盲测基准项目。

## 2. 核心交互与状态机（4 态）

| 状态 | 触发条件 | 视觉/触觉反馈 | 机械动作 | 约束与要求 |
|---|---|---|---|---|
| **CLOSED 合盖收纳**（默认） | 盖板绕后侧活页转回，前缘 2 颗 Ø8×3 磁铁与前墙磁铁吸合 | 磁铁吸合的轻微“嗒”声；盖板前缘与亚克力前墙上沿齐平；透过透明前墙可看到内部 | 盖板 4 个定位榫落入前墙/侧墙上沿榫槽，内容物与外界隔开 | 开盖力目标 3–10 N（E3 待回写）；盒内任意姿态倒置不自开；合盖后活页无可见裂纹 |
| **OPEN 掀盖取用** | 手指伸入前墙上沿 24 × 10 mm 指扣位上翻 | 活页弯曲处无发白、无断裂声 | 盖板绕活页向后翻开，开启角 ≥ 95° | 活页弯曲半径 ≥ 8 mm；盖板是否自撑取决于板材回弹（**不承诺**，E3 实测回写） |
| **MODULAR 隔板重组** | 取出或插入 3 mm 亚克力十字搭接隔板（1 长 + 2 短） | 隔板落到底、十字槽互锁到位，手晃无明显窜动 | 长隔板沿长度方向卡在左右侧墙内面之间，2 块短隔板与长隔板十字搭接，前部隔成 3 格 | 隔板与墙、隔板之间均为滑配（单侧间隙 0.10 mm），免工具；重复拆装 10 次不裂 |
| **SERVICE 拆解维护** | 十字螺丝刀卸下 4 颗 M3×12 螺钉 | 底板与四壁分离，无胶水拉丝 | 顺序：底板 → 四壁转角榫（手工分开）→ 隔板 → 后墙+盖板连体件，全部还原为平板 | 免胶水；单把螺丝刀 ≤ 5 分钟；拆装 10 次后榫槽不出现明显松旷（E3 待回写） |

**迁移规则**：CLOSED↔OPEN 由盖板翻转（活页是结构，不是耗材）；OPEN↔MODULAR 由隔板取放（必须先开盖）；任意态→SERVICE 需先取出内容物并卸 4 颗螺钉；SERVICE→CLOSED 逆序装回后复跑 `laser_gate.py` 的榫槽参数不必重切。**磁吸只负责保持闭合，定位由盖板定位榫承担**（保持与定位解耦）。

## 3. 功能边界（做与不做）

- **本期必做（MVP）**：
  - [ ] 3 mm 桦木胶合板主体：底板 + 左右侧墙 + 后墙与盖板连体件，共 4 件板件，外形 150 × 100 × 55 mm（不含角垫）
  - [ ] 四壁转角**指接榫**（免胶水滑配）：齿宽 8.0 mm、角部留肩 8.0 mm
  - [ ] **4 处 M3 T 型槽**免胶水锁紧底板（后墙 2 处 + 左右侧墙各 1 处），M3×12 机螺钉 + DIN562 方螺母
  - [ ] 后墙—盖板**活页弯折**一体成型 + 前缘 **2 颗 Ø8×3 磁吸**开合
  - [ ] 3 mm 浇铸亚克力：**透明前墙**（视窗）1 件 + 十字搭接**隔板** 3 件（1 长 2 短）
  - [ ] **2 种 3D 打印配件**：斜插螺丝刀架 ×1、防滑角垫 ×4（PLA，可换 TPU）
  - [ ] 1:1 毫米级分层 SVG（雕刻/内孔/外轮廓三色分层）+ `laser-spec` 两份（桦木、亚克力）
- **本期明确不做（防范围蔓延）**：
  - [ ] **不做 > 300 mm 的大尺寸箱体**：全部桦木板件必须能排入一张 300 × 300 mm 板材，任一板件外包络长边 ≤ 200 mm
  - [ ] **不做纯胶水死粘**：结构连接只允许榫槽摩擦、T 型槽螺钉、磁吸；仅磁铁固定允许 1 滴快干胶辅助
  - [ ] 不做 CNC、不做 PCB/固件、不做五金合页与外购铰链（活页断裂时的降级方案除外，见 §4）
  - [ ] 不做亚克力 T 型槽、亚克力活页、亚克力过盈压配
  - [ ] 不切任何 PVC / ABS / PC / 乙烯基 / 玻纤板（`LASER-MAT-01` 硬红线；门禁反例只用 JSON 夹具，实物严禁上机）

## 4. 物理、材料与制造工艺约束

- **整体尺寸（E2_calc）**：外形 150 × 100 × 55 mm，内腔 144 × 94 × 49 mm（3 mm 板 × 2 侧）；含角垫总高 59 mm。
- **来料实测锁参流程（LASER-KERF-01/03，先试片后整板）**：
  1. 卡尺在整板四角与中心 5 点测厚，取均值写入 `measured_thickness_mm`，极差 > 0.30 mm 的区域不得用于榫槽件；
  2. 先切一张 **50 × 50 mm kerf 梳尺试片**（5 条图面宽 3.00 mm 的槽，间距 8 mm），卡尺量槽宽取均值，`kerf_mm = 实测槽宽均值 − 3.00`；
  3. 再切一对 **30 × 30 mm 指接榫试配片**验证滑配手感，锁参后才允许切整板。
  - 占位示例（**非实测，严禁照抄**）：标称 3.0 mm → 实测均值 2.86 mm；kerf 0.15 mm。
- **指接榫（LASER-JOINT-01/02）**：齿宽 8.0 mm（≥ max(4.0, 1.5 × t_meas) = 4.8 mm）；齿距 16.0 mm；每边先留两端 8.0 mm 留肩（≥ max(6.0, 2 × t_meas) = 6.4 mm）再按齿距布齿，余量并入留肩。
- **配合与 kerf 补偿（LASER-KERF-02）**：全部榫槽为滑配，成品单侧间隙目标 0.10 mm（总 0.20 mm）。切缝使凸榫变窄、榫槽变宽各一个 kerf，故补偿公式为「图面凸榫宽 − 图面榫槽宽 = 2 × kerf − 目标总间隙」；kerf 0.15 mm 时即凸榫图面 = t_meas + 0.05 mm、榫槽图面 = t_meas − 0.05 mm。`laser-spec.joints.finger_joints[].kerf_applied_mm` 必须等于实测 kerf。
- **T 型槽（LASER-JOINT-03）**：仅用于 3 mm 桦木板。螺杆槽颈宽 3.4 mm（≥ 螺杆 3.2 mm），螺杆槽总长 6.0–8.0 mm，螺母让位窗 6.0 × 2.2 mm（DIN562 方螺母 5.5 × 5.5 × 1.8 mm + 0.2–0.6 mm 装配余量；注意 `laser_gate.py` 的 `slot_depth_mm` 字段指螺母窗高度/沉槽深度 2.2–2.3 mm，而非螺杆槽总长）。螺钉行程校核（E2_calc）：3.0（底板）+ 6.0（槽）+ 1.8（螺母）= 10.8 mm，M3×12 露出螺母 1.2 mm（要求 0.5–3.0 mm）。
- **活页弯折（LASER-JOINT-04）**：活页带宽度 8.0 mm；切缝间距 2.0 mm；缝端桥宽 2.5 mm（≥ 2.0 mm 红线）；弯曲半径 ≥ 8 mm；**切缝长轴必须与木纹平行**（即铰链轴线垂直于木纹），连体件排料时按此旋转。
- **亚克力（LASER-JOINT-05）**：所有内角（榫槽根部、隔板十字槽端、指扣位）加 Ø3.0 mm 释放孔，**内角 R ≥ 1.5 mm**；配合一律滑配，**禁止敲击过盈**；磁铁孔用 Ø8.2 mm 通孔 + 1 滴快干胶辅助，不做 Ø7.9 mm 压配。
- **排料与切割顺序（LASER-NEST-01..04）**：单张 300 × 300 mm 桦木板排 4 件板件，四周留白 ≥ 10 mm，板件间距 ≥ 4.0 mm（红线 2.0 mm）；亚克力件排入 ≥ 200 × 180 mm 零料。SVG 零重线、零非闭合路径；共边处只保留一条切割线；图层顺序固定为**雕刻绿线 → 内孔蓝线 → 外轮廓红线**。本稿约定坐标原点在板材左下角，单位 mm。
- **材料与木纹（LASER-MAT-02/03）**：桦木板纹理沿板材长边，上机前目视面板确认并在 `material.grain_axis` 声明；亚克力双面贴膜切完再撕；蜂窝刀模床垫高，细小件下方不得垫铝板等反光面。
- **3D 打印配件**：PLA（密度 1.24 g/cm³，0.4 喷嘴 / 0.2 层高 / 3 壁）。① 斜插螺丝刀架 138 × 38 × 24 mm，5 个 Ø7 斜孔，倾角 15°，放在后格（净空 144 × 42 × 49 mm）；适配螺丝刀全长 ≤ 140 mm（E2_calc：150 − 2 × 3 = 144 mm 内腔长）。斜置包络校核：140 × sin 15° + 8 ≈ 44 mm < 49 mm ✓。② 防滑角垫 25 × 25 × 4 mm ×4，粘于底板四角下面，内高 4.0 mm 需容纳螺钉头（盘头高 2.0 + 外露 1.2 = 3.2 mm）。
- **体验红线**：榫槽靠手推到位、不敲不打；亚克力件零裂纹；活页弯折 50 次无断裂（E3 待回写）；拆 4 颗螺钉即可全部平板化；整机不开裂、不翘边。

**种子坑 → 本标杆对策**（详见 `knowledge/domains/laser-enclosure/seed-pitfalls.yaml`）：

| 种子坑 | 对策 |
|---|---|
| LASER-PIT-001 按标称板厚画榫槽 | 5 点卡尺测厚锁参 + 30 × 30 mm 榫头试配片，试片通过才切整板 |
| LASER-PIT-002 忘 kerf / 亚克力敲过盈 | kerf 梳尺试片实测并写入 `kerf_applied_mm`；亚克力只做滑配，内角 R ≥ 1.5 mm |
| LASER-PIT-003 共边重线起火 | 共边去重 + `laser_gate.py --svg` 零重线检查后才上机 |
| LASER-PIT-004 外轮廓先切 | 三色分层，雕刻 → 内孔 → 外轮廓；`cut_order` 写入排料单 |
| LASER-PIT-005 活页一折即断 | 切缝平行木纹 + 桥宽 2.5 mm + 弯曲半径 ≥ 8 mm；断裂时降级为 30 mm 小合页 |
| LASER-PIT-006 误切 PVC/ABS | 领料只领桦木板与浇铸亚克力；`laser_gate.py` 对 `material.type` 硬拦截 |

## 5. 初步材料与五金选型（catalog 卡以总控合并后 `catalog/laser-enclosure/` 为准）

| 子系统 | 拟选规格 / SKU | catalog 核验 | 备注 |
|---|---|---|---|
| 桦木板 | 3 mm 桦木胶合板，300 × 300 mm 一张 | Track A `sheet-birch-plywood-3mm.yaml`（E1，待卡尺复核） | 实测厚度漂移 2.7–3.2 mm，必须锁参 |
| 亚克力 | 3 mm 浇铸亚克力零料 ≥ 200 × 180 mm，双面贴膜 | Track A `sheet-cast-acrylic-3mm.yaml`（E1，待复核） | 不用挤出板；只做滑配 |
| 螺钉 | M3 × 12 十字盘头机螺钉 ×4 | 通用件（**待建卡**或并入紧固件通用卡） | 行程校核见 §4 |
| 螺母 | DIN562 M3 方形薄螺母 5.5 × 5.5 × 1.8 mm ×4 | Track A `fastener-m3-square-nut-din562.yaml` | 专配 T 型槽 |
| 磁铁 | Ø8 × 3 mm 钕磁铁 ×4（盖板 2 + 前墙 2） | Track A `hardware-magnetic-catch-d8x3.yaml` | 同极相对会排斥，装配前标 N/S |
| 打印耗材 | PLA（角垫可换 TPU） | 通用件 | 密度 1.24，仅用于 `budget_gate.py` 估重 |
| 活页降级件（不进 MVP BOM） | 30 mm 小合页 | Track A `hardware-butt-hinge-acrylic-30mm.yaml` | 仅活页断裂时的维修方案 |

## 6. Stage 1｜概念草图与结构分解（盲测时必出图，此处为文字基准）

- **侧视分件（由后向前）**：后墙（桦木，高 55）— 活页带（宽 8）— 盖板（桦木，深 100）三段为同一张连体件，展开尺寸 150 × 163 mm；盖板前缘嵌 2 颗磁铁。前墙为亚克力透明视窗（高 55），上沿开指扣位并嵌 2 颗磁铁。底板四角下方各贴 1 件防滑角垫。
- **俯视分区（内腔 144 × 94）**：

```
      ← 144 →  后墙 + 活页 + 盖板（桦木连体件）
   ┌────┬──────────────────────────────┬────┐
   │侧墙│ 后格：斜插螺丝刀架（3D 打印） │侧墙│   后格净深 ≈ 42
   │桦木├──────────────────────────────┤桦木│
   │    │ 短隔板  │ 短隔板  │            │    │   前格由 2 块亚克力短隔板分 3 格
   └────┴───┬────┴────┬────┴────────────┴────┘
           亚克力前墙 150 × 55（透明视窗 + 指扣位 + 2 × Ø8.2 磁铁孔）
   长隔板（亚克力 144 × 45）横贯左右侧墙内面，与两块短隔板十字搭接
   底板（桦木 150 × 100）：4 × Ø3.4 通孔 ↔ 四壁下缘 T 型槽（后墙 2 + 侧墙各 1）
```

- **分件与连接**：底板与四壁 = T 型槽螺钉（4 颗）；四壁转角 = 指接榫滑配；盖板 = 活页一体 + 定位榫 + 磁吸；隔板 = 十字搭接滑配；角垫、螺丝刀架 = 自由放置，螺丝刀架底部加 2 条 1 mm 防滑筋。无胶水、无自攻钉。
- **桦木板排料（300 × 300，原点左下，E2_calc）**：连体件 163 × 150 置于 (10, 10)；底板 150 × 100 置于 (10, 164)；侧墙 100 × 55 两件置于 (177, 10) 与 (177, 69)。最小留白 10 mm，最小间距 4 mm。
- **亚克力排料（≥ 200 × 180 零料）**：前墙 (10, 10)；长隔板 (10, 69)；短隔板两件并排于 (10, 118) 与 (60, 118)。

## 7. Stage 4｜门禁验收命令链（硬门禁，全 PASS 才可 Stage 5）

前置：按 `projects/05-laser-hybrid-organizer/` 建仓（`design/laser/*.svg`、`design/laser-spec-birch.json`、`design/laser-spec-acrylic.json`、`design/exports/*.stl`、`design/genome.json`、`bom.csv`、`guide/index.html`、`log/`）。两份 `laser-spec` 各含 `material / machine / joints / nesting` 四段（字段契约见 Track B）：桦木份声明 4 处 T 型槽与 1 处活页，亚克力份不声明 T 型槽与活页、`inner_fillet_r_mm = 1.5`。

```bash
# 1) 激光领域门禁（本包核心；两种材料各跑一次，≥80% 检查项须被真实触发，failure_count == 0）
python3 tools/fab_gates/laser_gate.py projects/05-laser-hybrid-organizer/design/laser-spec-birch.json \
  --svg projects/05-laser-hybrid-organizer/design/laser/panels-birch.svg \
  --out projects/05-laser-hybrid-organizer/log/laser_report_birch.json
python3 tools/fab_gates/laser_gate.py projects/05-laser-hybrid-organizer/design/laser-spec-acrylic.json \
  --svg projects/05-laser-hybrid-organizer/design/laser/panels-acrylic.svg \
  --out projects/05-laser-hybrid-organizer/log/laser_report_acrylic.json

# 2) 3D 打印配件 DFM：水密/严格 2-流形/法线朝外/悬垂 + 2×2 四视图
python3 tools/fab_gates/dfm_gate.py projects/05-laser-hybrid-organizer/design/exports \
  --render projects/05-laser-hybrid-organizer/design/exports/qa_views.png

# 3) 预算与 BOM 一致性（STL 体积 vs genome.json、bom.csv 行数学、catalog 卡存在性；PLA 密度 1.24）
python3 tools/fab_gates/budget_gate.py projects/05-laser-hybrid-organizer --density 1.24

# 4) 驾驶舱链接 + 6 目录制造 ZIP 解压实测（0 断链）
python3 tools/fab_gates/package_gate.py projects/05-laser-hybrid-organizer/guide/index.html
python3 tools/fab_gates/package_gate.py projects/05-laser-hybrid-organizer/delivery.zip
```

**验收判据**：四条链退出码全 0；两份 `laser_report_*.json` 合并去重后 `failure_count == 0` 且无静默 PASS（缺字段必须 FAIL/WARN）；下表覆盖 ≥12/15（80%）。合并入库后另跑 `python3 scripts/validate_repo.py` 须 0 errors / 0 warnings。

**门禁覆盖矩阵（15 条公共契约 → 触发方式）**：

| 规则 ID（语义为推定） | 标杆触发点 | 预期 |
|---|---|---|
| LASER-KERF-01 kerf 实测声明 | 梳尺试片实测后写入 `kerf_mm = 0.15`（占位），在合理区间 [0.08, 0.35] | PASS（反例：`kerf_mm` 缺失或 = 0.50 → FAIL/WARN） |
| LASER-KERF-02 配合补偿公式 | 指接榫 `fit_mode = slip`，`kerf_applied_mm` = 实测 kerf，按 §4 公式分配凸榫/榫槽 | PASS（反例：`kerf_applied_mm = 0` → FAIL） |
| LASER-KERF-03 板厚漂移锁参 | `measured_thickness_mm` 由 5 点卡尺回写，榫槽按实测值而非 3.0 生成 | PASS（反例：只给 `nominal_thickness_mm` → FAIL/WARN） |
| LASER-JOINT-01 指接榫齿宽 | `finger_width_mm = 8.0` ≥ max(4.0, 1.5 × 3.2) | PASS（反例：3.0 mm 齿宽 → FAIL） |
| LASER-JOINT-02 角部留肩 | `corner_shoulder_mm = 8.0` ≥ 2 × t_meas | PASS |
| LASER-JOINT-03 T 型槽 | 后墙 2 处 + 侧墙各 1 处：颈宽 3.4 / 槽深 6.0 / 螺钉露出 1.2 mm | PASS（反例：槽深 4.0 → FAIL） |
| LASER-JOINT-04 活页弯折 | 间距 2.0 / 桥宽 2.5 / 半径 8.0 / `grain_parallel = true` | PASS（反例：桥宽 1.0 或 `grain_parallel = false` → FAIL） |
| LASER-JOINT-05 亚克力内角与防过盈 | 亚克力件 `inner_fillet_r_mm = 1.5`，全部滑配 | PASS（反例：R = 0 或 `fit_mode = press` → FAIL） |
| LASER-NEST-01 闭合与零重线 | `closed_paths = true`、`duplicate_segments = 0`，`--svg` 静态解析复核 | PASS（反例：共边保留双线 → FAIL） |
| LASER-NEST-02 图层分离与顺序 | `cut_order`：雕刻 → 内孔 → 外轮廓，三色分图层 | PASS（反例：外轮廓 order 最小 → FAIL） |
| LASER-NEST-03 板件间距 | 桦木板件最小间距 4.0 mm ≥ 2.0 mm | PASS（反例：间距 1.0 mm → FAIL） |
| LASER-NEST-04 幅面留白 | `bed_mm = [300, 300]`、`edge_margin_mm = 10`，最小留白 10 mm | PASS（反例：板件越界 → FAIL） |
| LASER-MAT-01 禁切材料 | `material.type = birch_plywood` / `cast_acrylic` | PASS（反例夹具：`type = pvc` → FAIL） |
| LASER-MAT-02 木纹与受力方向 | 连体件按切缝∥木纹旋转排料，`grain_axis` 显式声明 | PASS（按 Track B 实现，可能为声明式 WARN） |
| LASER-MAT-03 贴膜与蜂窝床 | `protective_film = true`、`honeycomb_bed = true` | PASS（按 Track B 实现，可能为声明式 WARN） |

**设计触发 15/15 = 100%（保底 12/15 = 80%）**。若 Track B 把 MAT-02/03 实现为声明式检查，仍为 13–15 条 PASS，不影响达标。活页若在复刻中降级为外购合页，LASER-JOINT-04 转为 N/A，覆盖 14/15，仍达标。

## 8. 复刻时间预算与成本（1 天）

- **上午**：领料与 PRD 签核（30 min）→ 卡尺测厚 + kerf 梳尺试片 + 榫头试配片（40 min）→ 参数化出图 + `laser_gate.py`（80 min）；3D 打印配件在测厚期间先行开机。
- **下午**：切割桦木板与亚克力（90 min）→ 去膜、装配、开合与隔板重组实测（60 min）→ E3 回写 `log/` + 四条门禁链 + 驾驶舱 + 制造 ZIP（60 min）→ 人类验收（30 min）。
- **BOM 预算**：≈ ¥15–25（E2 估算，以 `bom.csv` 实价为准）；桦木板 300 × 300 mm 一张、亚克力零料一张、PLA ≈ 40–60 g（薄壁/掏空打印；若螺丝刀架采用实心实体，按 `budget_gate.py` 100% STL 体积估算可达 ≈ 150 g）。
- **整机重量**：≈ 0.22–0.33 kg（E2_calc，桦木板 ≈ 96 g + 亚克力 ≈ 67 g + PLA ≈ 40–150 g + 五金 ≈ 15 g；以 `budget_gate.py` 实测 STL 体积与实物实称为准）。

## 9. 人类签核（Gate 0 & Gate 1）

- [ ] **PRD 签核**：目标、4 态状态机、尺寸/材料与工艺边界已确认。
- [ ] **概念草图签核**：外观形态、分件装配思路与材料选型已确认，批准进入 Stage 2–4 代码化设计与门禁校验。
- [ ] **上机前签核**：实测板厚与 kerf 已回写 `laser-spec`，试片试配通过，`laser_gate.py` 0 FAIL，操作者已目视确认板材为桦木与浇铸亚克力。
- **签核日期**：`YYYY-MM-DD`
