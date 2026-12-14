# 标杆项目一页纸 PRD｜07-dual-axis-desktop-gimbal（双轴桌面联动云台：MG90S 1:2 齿轮偏航 + MG90S 双端轴承俯仰 + 四杆机械俯仰刻度指针）

> **领域包**：`motion-mechanism`（舵机/步进/连杆与齿轮传动）· Wave 2-1 Track C 最小闭环标杆
> **目标入库路径**：`docs/benchmarks/motion-mechanism-benchmark-prd.md`（本稿产出于 `tmp/mech-c-benchmark/`，由总控三路交叉裁决后合并）
> **复刻门槛**：普通创客空间（0.4 mm 喷嘴 FDM 打印机 + 卡尺 + 十字/内六角螺丝刀 + 5V/3A 台式电源或 5V/3A 适配器 + 烙铁），1 天；一次性触发 `mech_gate.py` ≥80% 检查项（本设计 15/15，见 §7 覆盖矩阵）。
> **证据诚实**：本 PRD 所有数值为 `E1_datasheet`（器件/轴承/舵机规格，待实物复核项已标注）或 `E2_calc`（扭矩/中心距/传动角解析推导）；`E3_measured` 一律留待复刻实测后回写，**严禁预填**。堵转扭矩、堵转电流等以 Track A 器件卡 datasheet 为准，本稿仅取保守下界做安全系数。
> **规则语义约定（供交叉裁决）**：Track A `rules.md` 尚未入库，本稿按派发提示词公共契约的 15 条语义（见 §7 表首列）推定，**编号前缀不变**；若 Track A 最终切分不同，由总控同步改写本稿 §4/§7 与 `seed-pitfalls.yaml` 的 `check_rule_id`。

## 1. 产品一句话与使用场景

- **项目名称**：`07-dual-axis-desktop-gimbal`
- **解决什么问题**：一只掌心大小的桌面双轴云台，用两颗最便宜的 MG90S 金属齿舵机实现「偏航 1:2 齿轮增扭 + 俯仰双端轴承支撑」，并外挂一个纯机械四杆指针，把俯仰角实时映射到外侧刻度盘——不接屏幕也能「看见」角度。既是 1 天可复刻的桌面互动小装置，也是 `motion-mechanism` 领域包的最小闭环标杆与低成本模型盲测考题（Stage 0→5 全门禁）。
- **目标使用者**：创客空间会员 / 工作坊学员（1 天复刻）；后续作为领域包盲测基准项目；可夹轻量指示激光头 / 模拟载荷块（≤ 80 g）做指向演示。

## 2. 核心交互与状态机（4 态）

| 状态 | 触发条件 | 视觉/触觉反馈 | 机械动作 | 约束与要求 |
|---|---|---|---|---|
| **HOME 归零待机**（默认） | 上电自检后回中位；或任意态按复位键 | 双轴回中、指针指向刻度盘 0 位；到位后舵机 `detach()` 断脉，0 dB 静音 | 偏航转回 ±0°、俯仰回 0°；四杆指针随动回 0 | 上电不得瞬间甩轴；到位前先软限幅，不顶机械限位 |
| **SWEEP 双轴巡检** | 按键进入演示模式 | 双轴按正弦轨迹缓慢扫掠，指针在刻度盘上往复 | 偏航 ±40°、俯仰 −45°~+60° 连续扫掠 | 全行程无干涉、无卡滞；扫掠角速度 ≤ 60°/s |
| **TRACK 指向定位** | 按键/串口给定目标（偏航角, 俯仰角） | 双轴转到目标角，指针停在对应刻度 | 偏航 ±40°、俯仰 −45°~+60° 内任意指向 | 到位误差目标 ≤ ±2°（E3 待回写）；到位后 `detach()` 静音 |
| **SERVICE 拆解校准** | 取下齿轮/舵机维护，或重新标零点 | 齿轮、舵机、叉架可免胶水快拆 | 顺序：拆输出齿轮 → 拆舵机 → 复零重装 | 免胶水，≤ 5 分钟拆下齿轮与舵机并复零；重装后复跑 `mech_gate.py` 机械参数不变 |

**迁移规则**：HOME↔SWEEP↔TRACK 由按键/串口指令切换；任意态→SERVICE 先断电再拆（不拆线带电操作）；SERVICE→HOME 装回后先跑软限幅自检再上电演示。**机械硬限位只做最后兜底，正常停位靠软限幅**（保护与动作解耦，避免反复撞限位块烧齿）。

## 3. 功能边界（做与不做）

- **本期必做（MVP）**：
  - [ ] **偏航轴**：1× MG90S 金属齿舵机 + 1:2 FDM 渐开线外啮合正齿轮副（`m=1.5 mm`、`z1=16`、`z2=32`、理论中心距 36.0 mm、实取 36.25 mm 含 0.25 mm 侧隙、齿宽 6.0 mm），输出齿轮套在 Ø5 mm D 轴上由 608ZZ 主轴承支撑
  - [ ] **俯仰轴**：1× MG90S 金属齿舵机 + 对侧 MR105ZZ 副轴轴承双端支撑（U 型叉架，跨度 44 mm，消除单轴悬臂弯矩）+ 四杆联动机械俯仰指针（全行程传动角 ≥ 40°）
  - [ ] **控制与供电**：Seeed XIAO ESP32C3（复用 `catalog/seeed-cots/xiao-esp32c3.yaml`，PWM 分配 `D2=GPIO4`/`D3=GPIO5`）；2× MG90S 由独立 5V/3A 电源轨供电（共地 + 470 µF 储能电容）
  - [ ] **交互**：2 个轻触按键（SWEEP / TRACK）+ 复位；外挂刻度盘 + 四杆机械指针（俯仰角物理映射）
  - [ ] 全套 FDM 打印件 + `mech-spec.json`（15 条 `MECH-*` 规则全覆盖）
- **本期明确不做（防范围蔓延）**：
  - [ ] **不做闭环编码器 / 磁编码器 / 电位计角度反馈**（开环舵机 + 软限幅即可）
  - [ ] **不做 360° 导电滑环**（偏航机械工作角仅 ±40°，过轴线束直接走松弛余量）
  - [ ] **不做重型相机云台 / 大惯量负载**（有效载荷 ≤ 80 g，如轻量指示激光头/模拟载荷块）
  - [ ] 不做步进电机、不做金属小齿轮直接啮合薄壁 PLA 大齿（双齿轮均为 PLA，负载极轻）
  - [ ] 不做闭环 PID 姿态控制、不做上位机视觉跟踪（后续可扩，不进本期 MVP）

## 4. 物理、供电与机构校核（E2_calc）

- **整体尺寸（E2_calc）**：底座 92 × 92 × 12 mm；转台 Ø62 × 6 mm；U 叉架跨度 44 mm、高 50 mm；含刻度盘总高约 115 mm。整体打印质量 ≈ 90–130 g（PLA，密度 1.24 g/cm³，以 `budget_gate.py` 实测 STL 体积为准）。
- **执行器额定（E1_datasheet，保守取下界）**：MG90S 额定电压 4.8–6 V，堵转扭矩 1.8–2.2 kg·cm（本稿按 1.8 kg·cm 保守核算），堵转电流 ≈ 0.75 A，21T 花键，外形 22.8 × 12.2 × 28.5 mm。
- **峰值负载扭矩与安全系数（MECH-TORQ-01，E2_calc）**：
  - **俯仰轴**：最坏水平力臂 `L_max = 35 mm`、有效载荷 `m = 80 g`，重力负载 `τ_pitch = m·g·L_max = 0.080 × 9.80665 × 0.035 ≈ 0.0275 N·m ≈ 0.28 kg·cm`；再计入四杆与轴承摩擦余量按 0.32 kg·cm 核算。安全系数 `SF = 1.8 / 0.32 ≈ 5.6 ≥ 2.0` ✓。
  - **偏航轴**：竖直轴无重力力矩，负载由 608ZZ 轴承摩擦 + 塑料齿轮啮合损耗 + 旋转惯量加速构成。旋转件 `m_rot ≈ 0.30 kg`、等效半径 `R ≈ 0.035 m`，`I ≈ m_rot·R² ≈ 3.7×10⁻⁴ kg·m²`；从 0 加速到 60°/s（1.047 rad/s）用时 0.25 s，`α ≈ 4.19 rad/s²`，`τ_acc = I·α ≈ 1.5×10⁻³ N·m ≈ 0.016 kg·cm`；加摩擦合计转台端 ≈ 0.046 kg·cm，经 1:2 齿轮折算到舵机端 ≈ 0.03 kg·cm。安全系数 `SF = 1.8 / 0.03 ≈ 60 ≫ 2.0` ✓（MG90S 对本项目负载严重富余，属刻意选择：用最便宜的金属齿舵机换取耐用性与堵转兜底）。
- **并发堵转电流 vs. 电源 80% 裕量（MECH-TORQ-02/03，E2_calc）**：2× MG90S 并发堵转 `I_stall = 2 × 0.75 = 1.5 A`；5V/3A 电源 80% 裕量 `= 2.4 A`，`1.5 ≤ 2.4` ✓。MG90S 堵转电流 > 300 mA，**严禁**从 XIAO 5V/3.3V LDO 或 USB 数据口直供；独立 5V/3A 轨 + 共地 + 470 µF 储能电容（≥ 220 µF）✓。
- **齿轮中心距与齿宽（MECH-GEAR-01/02/03/05，E2_calc）**：`m=1.5 ≥ 1.0` ✓；`z1=16`、`z2=32`（均 ≥ 12；`z1=16` 落入 12–16 轻微根切提示带，为 WARN 非 FAIL——负载极轻可接受，若追求 0 根切可升 `z1=17` 并同步重算中心距）。理论中心距 `a_nom = m(z1+z2)/2 = 1.5×48/2 = 36.0 mm`，实取 `a_actual = 36.25 mm`，侧隙补偿 `Δa = 0.25 mm ∈ [0.10, 0.40]` ✓。齿宽 `face_width = 6.0 ≥ max(4.0, 3×1.5=4.5)` ✓；轴向限位声明 + 窜动间隙 `0.30 mm ∈ [0.20, 0.60]` ✓。单级传动比 `2.0 ≤ 6.0` ✓；双齿轮均 PLA、非金属小齿轮啮合薄壁 PLA 大齿 ✓。
- **轴承座与转轴配合（MECH-GEAR-04，E2_calc）**：608ZZ（ID 8 × OD 22 × W 7）压配入底座，孔 `21.90 mm`（压配余量 0.10 ∈ 0.05–0.25）、轴承座外圈壁厚 `3.0 ≥ 2.4` ✓；MR105ZZ（ID 5 × OD 10 × W 4）压配入 U 叉架对侧，孔 `9.92 mm`（压配余量 0.08）、壁厚 `3.0 ≥ 2.4` ✓；刻度盘指针铰链 Ø3 光轴滑配孔 `3.20 mm`（单侧 0.10 ∈ 0.10–0.20）✓。
- **四杆指针（MECH-SWEEP-03，E2_calc）**：`ground=55 / crank=20 / coupler=50 / rocker=40 mm`。Grashof 判据：`s+l = 20+55 = 75 ≤ p+q = 50+40 = 90` 且最短杆为曲柄、与机架相邻 → 曲柄摇杆机构，曲柄可整周转。全行程最小传动角取曲柄与机架共线两个极位：折叠位 `d=|g−a|=35`，`μ = arccos((b²+c²−d²)/(2bc)) = arccos(2875/4000) ≈ 44.0°`；延伸位 `d=g+a=75`，`μ ≈ 112.4°`。故全行程最小传动角 `μ_min ≈ 44° ≥ 40°`（设计目标）且 `≥ 30°`（硬红线）✓。
- **扫掠包络与悬臂（MECH-SWEEP-02/04，E2_calc）**：运动件（U 叉架、指针、转台）与固定壳体最小净距 `2.0 ≥ 1.5 mm` ✓；俯仰轴跨度 `44 mm > 35 mm`，必须双端支撑，`dual_support = true`（MG90S 花键一侧 + MR105ZZ 副轴一侧）✓，消除舵机单轴吃全部弯矩。
- **过轴线束（MECH-SWEEP-05，E2_calc）**：偏航为无滑环旋转关节，机械工作角仅 ±40°（80° 全摆），过轴线束按手动过旋 `max_rotation = 160°` 设计（`≤ 270°` ✓）；松弛余量 `slack = 25 mm ≥ 15 mm`（且 ≥ 20 mm 目标）✓；最小弯曲半径 `10 mm ≥ 8 mm` ✓。
- **舵机工作角留边（MECH-SWEEP-01，E2_calc）**：偏航舵机物理 `[0°, 180°]`、工作 `[10°, 170°]`（两端各留 ≥ 10°，经 1:2 输出 ±40°）；俯仰舵机物理 `[0°, 180°]`、工作 `[45°, 150°]`（俯仰 = 舵机角 − 90° = −45°~+60°），两端留边 ≥ 30° ✓，防个体零点漂移顶死内部限位块。
- **安装耳与轴连接（MECH-TORQ-04/05，E2_calc）**：FDM 舵机安装耳壁厚 `2.5 ≥ 2.0 mm`，每侧 `M2 × 2` 螺钉防转 ✓；输出轴连接为 21T 花键（舵机侧）与 Ø5 D 轴 + M3 顶丝（输出齿轮侧），**严禁光圆轴纯胶水粘接传扭** ✓；堵转保护采用 `soft_limit`（软件角度限幅）+ 机械硬限位兜底 ✓。

**种子坑 → 本标杆对策**（详见 `knowledge/domains/motion-mechanism/seed-pitfalls.yaml`）：

| 种子坑 | 对策 |
|---|---|
| MECH-PIT-001 舵机直接接 MCU 5V 掉电重启 | 2× MG90S 独立 5V/3A 轨 + 共地 + 470 µF，`mech_gate.py` 对 `powered_from_mcu_rail` 硬 FAIL |
| MECH-PIT-002 理论中心距 0 侧隙打印齿轮咬死 | 实取中心距 36.25 mm（Δa=0.25），侧隙 0.25 mm |
| MECH-PIT-003 工作角写死 0–180 漂移顶限位烧齿 | 工作角留边 ≥ 10°/30°，软限幅 + 机械硬限位兜底 |
| MECH-PIT-004 长悬臂单侧塑料轴支撑扫齿晃动 | 俯仰跨度 44 mm 双端支撑（花键 + MR105ZZ） |
| MECH-PIT-005 四杆传动角跌破 20° 死点掰断连杆 | 四杆 μ_min = 44°，几何闭环可达 |
| MECH-PIT-006 过轴线束无松弛余量绞断排线 | 160° 转角上限 + 松弛 25 mm + 弯径 10 mm，无滑环 |

## 5. 初步硬件选型（优先查 `catalog/seeed-cots/` 实测库）

| 子系统 | 拟选型号 / SKU | catalog 核验 | 备注 |
|---|---|---|---|
| 主控 MCU | Seeed XIAO ESP32C3（SKU 113991054） | `catalog/seeed-cots/xiao-esp32c3.yaml`（E2_cad_verified，已核验） | PWM：`D2=GPIO4`/`D3=GPIO5`（避开 Strapping 与 UART0） |
| 执行器 | MG90S 金属齿微舵机 ×2 | Track A `catalog/motion-mechanism/servo-mg90s-metal-gear.yaml`（E1） | 22.8×12.2×28.5 mm，21T 花键，堵转 ≈0.75 A |
| 主轴承 | 608ZZ 深沟球轴承 ×1 | Track A `bearing-608zz-deep-groove.yaml`（E1） | ID 8 × OD 22 × W 7，支撑偏航输出齿轮 |
| 副轴轴承 | MR105ZZ 微型轴承 ×1 | Track A `bearing-mr105zz-miniature.yaml`（E1） | ID 5 × OD 10 × W 4，俯仰对侧支撑 |
| 转轴/联轴 | Ø5 mm D 轴 + M3 顶丝联轴 | Track A `hardware-shaft-d5-m3-coupler.yaml`（E1） | 输出齿轮 D 轴扁位 + M3 顶丝传扭 |
| 参考舵机（可选） | Grove Servo ES08A | `catalog/seeed-cots/grove-servo-es08a.yaml`（E2，已核验） | 仅作 9g 小舵机对照，不用于本标杆主载荷 |
| 打印耗材 | PLA | 通用件 | 密度 1.24，仅用于 `budget_gate.py` 估重 |
| 供电 | 5V/3A 台式电源或适配器 + 470 µF | 通用件 | 独立执行器轨，共地；**不从 XIAO 5V 取电** |

## 6. Stage 1｜概念草图与结构分解（盲测时必出图，此处为文字基准）

- **底到顶分解（自下而上）**：底座（92×92×12，内嵌 608ZZ 轴承座 + XIAO 座 + 按键 + 刻度盘支架）→ 输出齿轮（z2=32，套 Ø5 D 轴 + 顶丝，D 轴过 608ZZ）→ 转台（Ø62×6，与输出齿轮螺钉固连）→ U 叉架（跨度 44，一侧抱 MG90S 花键、对侧嵌 MR105ZZ 副轴）→ 俯仰载荷支架（夹 80 g 载荷块/激光头）→ 四杆指针（曲柄固连俯仰轴，摇杆拨动刻度盘指针）。
- **偏航传动链**：MG90S 花键轴 → z1=16 小齿轮（花键套，非胶粘）→ 啮合 z2=32 大齿轮 → Ø5 D 轴 + M3 顶丝 → 转台。传动比 2:1，舵机 160° 扫掠 → 转台 80°（±40°）。
- **俯仰与指针传动链**：MG90S 花键轴（一侧）驱动俯仰载荷；对侧 Ø5 副轴入 MR105ZZ。曲柄（20 mm）固连俯仰轴随动，经 coupler（50 mm）拨动 rocker（40 mm）→ 刻度盘指针（ground 55 mm），俯仰 −45°~+60° 映射到刻度盘 0–60° 弧段。
- **分件与连接**：全部 PLA FDM 打印，无胶水；舵机/轴承/转轴均为螺钉或压配可拆。输出齿轮用 M3 顶丝锁 D 轴（免胶水快拆）；小齿轮用 21T 花键套插舵机花键（免胶水）；俯仰叉架两耳各 M2×2 锁舵机。
- **走线**：舵机线从底座经中空转台芯孔上穿，绕偏航轴留 25 mm 松弛圈（半径 ≥ 10 mm）后分叉到两颗舵机；信号线（XIAO PWM）与执行器电源线（5V/3A）分开走，共地在电源轨汇流。
- **系统框图（电源树与信号）**：

```
  5V/3A 电源 ──┬── [470µF] ──┬── MG90S(偏航)  V+/GND
              │             └── MG90S(俯仰)  V+/GND
              └── USB-C ── XIAO ESP32C3 (3.3V 逻辑)
                              ├─ D2/GPIO4 → 偏航舵机信号
                              ├─ D3/GPIO5 → 俯仰舵机信号
                              ├─ 2× 轻触按键 → SWEEP/TRACK/复位
                              └─ 共地（与 5V 轨同一点汇流）
```

## 7. Stage 4｜门禁验收命令链（硬门禁，全 PASS 才可 Stage 5）

前置：按 `projects/07-dual-axis-desktop-gimbal/` 建仓（`design/mech-spec.json`、`design/exports/*.stl`、`design/genome.json`、`bom.csv`、`guide/index.html`、`log/`）。`mech-spec.json` 按 Track B 字段契约填齐 `power_rail / actuators / gear_pairs / bearings_and_shafts / linkages / sweeps_and_cables` 六段（数值即 §4 所列）。

```bash
# 1) 机构领域门禁（本包核心；≥80% 检查项须被真实触发，failure_count == 0）
python3 tools/fab_gates/mech_gate.py projects/07-dual-axis-desktop-gimbal/design/mech-spec.json \
  --out projects/07-dual-axis-desktop-gimbal/log/mech_report.json

# 2) 3D 打印 DFM：水密/严格 2-流形/法线朝外/悬垂 + 2×2 四视图
python3 tools/fab_gates/dfm_gate.py projects/07-dual-axis-desktop-gimbal/design/exports \
  --render projects/07-dual-axis-desktop-gimbal/design/exports/qa_views.png

# 3) 预算与 BOM 一致性（STL 体积 vs genome.json、bom.csv 行数学、catalog 卡存在性；PLA 密度 1.24）
python3 tools/fab_gates/budget_gate.py projects/07-dual-axis-desktop-gimbal --density 1.24 --catalog-dir catalog

# 4) 驾驶舱链接 + 6 目录制造 ZIP 解压实测（0 断链）
python3 tools/fab_gates/package_gate.py projects/07-dual-axis-desktop-gimbal/guide/index.html
python3 tools/fab_gates/package_gate.py projects/07-dual-axis-desktop-gimbal/delivery.zip
```

**验收判据**：四条链退出码全 0；`mech_report.json` 的 `failure_count == 0` 且无静默 PASS（缺字段必须 FAIL/WARN）；下表覆盖 15/15（≥80%）。合并入库后另跑 `python3 scripts/validate_repo.py` 须 0 errors / 0 warnings。

**门禁覆盖矩阵（15 条公共契约 → 触发方式）**：

| 规则 ID（语义为推定） | 标杆触发点 | 预期 |
|---|---|---|
| MECH-TORQ-01 扭矩安全系数 | 俯仰 load 0.32 kg·cm、偏航折算 load 0.03 kg·cm vs 额定 1.8 kg·cm，SF ≥ 5.6 | PASS（反例：载荷 1.0 kg·cm → SF < 2 → FAIL） |
| MECH-TORQ-02 并发堵转 ≤ 80% | 2×0.75=1.5 A ≤ 5V/3A×0.80=2.4 A | PASS（反例：4 舵机 3.0 A > 2.4 A → FAIL） |
| MECH-TORQ-03 电源轨隔离 | MG90S 独立 5V/3A、共地、470 µF，`powered_from_mcu_rail=false` | PASS（反例：`powered_from_mcu_rail=true` → FAIL） |
| MECH-TORQ-04 堵转/限位保护 | `stall_protection=soft_limit` + 机械硬限位兜底 | PASS（反例：`stall_protection=none` → FAIL） |
| MECH-TORQ-05 安装耳壁厚与轴连接 | 耳壁 2.5 mm、M2×2；21T 花键 + D 轴顶丝 | PASS（反例：`shaft_coupling=glue_only` → FAIL） |
| MECH-GEAR-01 模数与齿数 | m=1.5、z1=16/z2=32 | PASS + WARN（z1=16 轻微根切提示，不 FAIL） |
| MECH-GEAR-02 中心距侧隙 | a_actual=36.25，Δa=0.25 ∈ [0.10, 0.40] | PASS（反例：Δa=0 → 卡死 FAIL） |
| MECH-GEAR-03 齿宽与轴向限位 | face_width=6.0、轴向窜动 0.30 ∈ [0.20, 0.60] | PASS（反例：齿宽 3.0 → FAIL） |
| MECH-GEAR-04 轴承与转轴配合 | 608ZZ 压配 0.10、MR105ZZ 压配 0.08、壁厚 3.0；Ø3 滑配 0.10/侧 | PASS（反例：滑配孔 = 名义值 → FAIL） |
| MECH-GEAR-05 传动比与齿面 | ratio=2.0 ≤ 6.0，双 PLA 啮合 | PASS（反例：ratio=8 或金属小齿啮合薄壁 PLA → FAIL） |
| MECH-SWEEP-01 工作角留边 | 偏航伺服 [10,170]、俯仰 [45,150]，留边 ≥ 10° | PASS（反例：工作角 0–180 → FAIL） |
| MECH-SWEEP-02 扫掠零干涉 | min_sweep_clearance=2.0 ≥ 1.5 | PASS（反例：0.8 → FAIL） |
| MECH-SWEEP-03 四杆传动角 | ground/crank/coupler/rocker=55/20/50/40，μ_min≈44° | PASS（反例：μ_min < 25 → FAIL） |
| MECH-SWEEP-04 悬臂双端支撑 | 俯仰跨度 44 > 35，`dual_support=true` | PASS（反例：跨度 44 且 `dual_support=false` → FAIL） |
| MECH-SWEEP-05 过轴线束 | 160° ≤ 270、slack 25 ≥ 15、弯径 10 ≥ 8、无滑环 | PASS（反例：slack 5 或弯径 5 → FAIL） |

**设计触发 15/15 = 100%（保底 12/15 = 80%）**。唯一 WARN 为 MECH-GEAR-01 的 `z1=16` 轻微根切提示（负载极轻可接受）；若追求 0 WARN 可将 `z1` 升到 17 并重算中心距，但会改变派发提示词锁定的 16/32 参数，本稿保持原参数并如实标注。若 Track B 把 MECH-GEAR-01 的 12–16 区间实现为 WARN，本设计仍为 15 条全触发、0 FAIL。

## 8. 复刻时间预算与成本（1 天）

- **上午**：领料与 PRD 签核（30 min）→ 打印齿轮试片 + 卡尺测 Ø5 轴/轴承配合（40 min，打印期间并行）→ 参数化建模出 `mech-spec.json` + `mech_gate.py`（80 min）。
- **下午**：FDM 打印全部件（90 min，可提前开打）→ 去支撑、装配、四态交互与扫掠实测（60 min）→ E3 回写 `log/` + 四条门禁链 + 驾驶舱 + 制造 ZIP（60 min）→ 人类验收（30 min）。
- **BOM 预算**：≈ ¥55–80（E2 估算，以 `bom.csv` 实价为准）；MG90S ×2 ≈ ¥24、XIAO ESP32C3 ≈ ¥30、608ZZ + MR105ZZ ≈ ¥3、Ø5 D 轴/联轴 + M2/M3 五金 ≈ ¥5、PLA ≈ 100 g ≈ ¥6、470 µF 电容与导线 ≈ ¥2（5V/3A 电源复用创客空间台式电源）。
- **整机重量**：≈ 0.15–0.22 kg（E2_calc，PLA 90–130 g + 舵机 28 g + 轴承/轴/五金 ≈ 30 g；以 `budget_gate.py` 实测 STL 体积与实物实称为准）。

## 9. 人类签核（Gate 0 & Gate 1）

- [ ] **PRD 签核**：目标、4 态状态机、尺寸/供电与机构边界已确认。
- [ ] **概念草图签核**：外观形态、分件装配思路与器件选型已确认，批准进入 Stage 2–4 代码化设计与门禁校验。
- [ ] **上机前签核**：Ø5 轴/轴承/花键实测配合已回写 `mech-spec`，齿轮试片啮合顺滑，`mech_gate.py` 0 FAIL，操作者已确认 2× MG90S 走独立 5V/3A 轨且共地。
- **签核日期**：`YYYY-MM-DD`
