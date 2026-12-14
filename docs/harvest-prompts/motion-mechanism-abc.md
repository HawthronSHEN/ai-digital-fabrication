# Wave 2-1 `motion-mechanism`（舵机/步进/连杆与齿轮传动）A/B/C 三路并发收割提示词

> **适用阶段**：[技能树路线图](../skill-tree-roadmap.md) Wave 2 第一个领域包。  
> **使用方式**：将下方 **Track A / Track B / Track C** 分别在 `tmp/mech-a-rules-cots/`、`tmp/mech-b-gate-cad/`、`tmp/mech-c-benchmark/` 中并发执行；三路交卷后统一做交叉裁决与主仓入库。

---

## 公共契约（三路共享，严禁擅自更改编号前缀）

- **领域 ID**：`motion-mechanism`
- **器件目录目标路径**：`catalog/motion-mechanism/*.yaml`（严格遵循 `scripts/validate_catalog.py` Schema，证据等级用 `E1_wiki_only` / `E2_cad_verified` / `E3_physical_verified`；**注意复用** `catalog/seeed-cots/` 中已有的 `grove-servo-es08a`、`motor-1218-n20-worm`、`drv8833-2x6-module`、`hall-sensor-ss49e-to92`、`xiao-esp32c3`，严禁重复建卡或 ID 撞车）
- **规则编号体系（共 15 条）**：
  - `MECH-TORQ-01` ~ `MECH-TORQ-05`（执行器扭矩、堵转电流与供电安全）：
    - `MECH-TORQ-01`：扭矩安全系数红线（`rated_torque_kgcm / load_torque_kgcm >= 2.0`，重力负载按最坏水平力臂 `L_max × m × g` 核算，步进电机失步边界同样 ≥ 2.0）
    - `MECH-TORQ-02`：并发堵转总电流与电源降额红线（并发堵转总电流 `<= 0.80 * supply_max_a`，防止舵机堵转拉塌 5V 导致 MCU 重启）
    - `MECH-TORQ-03`：执行器电源轨与 MCU 隔离红线（堵转电流 `> 300 mA` 的执行器严禁由 MCU 板载 5V/3.3V LDO 或 USB 数据口直供，必须独立供电、共地 `common_ground == true` 且就近配 `>= 220 uF` 储能电容）
    - `MECH-TORQ-04`：堵转与硬限位保护策略（非自锁传动承受持续重力负载或存在机械硬限位时，必须显式声明软件角度限幅、限位开关、电流保护或自锁蜗杆 `self_locking: true`）
    - `MECH-TORQ-05`：执行器安装耳壁厚与输出轴防滑连接（FDM 安装耳/固定座壁厚 `>= 2.0 mm` 且至少 2 颗螺钉防转；输出轴连接必须为 `spline` / `d_shaft_setscrew` / `keyed`，严禁光圆轴纯胶水粘接传扭）
  - `MECH-GEAR-01` ~ `MECH-GEAR-05`（渐开线齿轮、模数、中心距与 FDM 打印公差）：
    - `MECH-GEAR-01`：FDM 最小模数与最小齿数红线（0.4 mm 喷嘴 FDM 正齿轮模数 `module_mm >= 1.0`，标准 20° 压力角未变位外齿轮齿数 `z >= 12`，12–16 给 WARN 提示轻微根切，推荐 `z >= 17`）
    - `MECH-GEAR-02`：啮合中心距与 FDM 侧隙（Backlash）补偿（理论中心距 `a_nom = m * (z1 + z2) / 2` 外啮合或 `m * |z2 - z1| / 2` 内啮合；实取偏移 `delta_a = actual_center_dist_mm - a_nom` 须在 `[0.10, 0.40] mm` 内，`< 0.08 mm` 卡死 FAIL，`> 0.50 mm` 跳齿 FAIL）
    - `MECH-GEAR-03`：齿轮齿宽与轴向限位红线（齿宽 `face_width_mm >= max(4.0, 3.0 * module_mm)`；必须声明轴向限位且轴向窜动间隙在 `[0.20, 0.60] mm` 内）
    - `MECH-GEAR-04`：轴承座与转轴配合公差（FDM 光轴滑配孔单侧间隙 `0.10–0.20 mm` 即直径余量 `0.20–0.40 mm`；嵌入 608ZZ/MR105ZZ 轴承时外圈压配余量 `0.05–0.25 mm` 且轴承座外圈壁厚 `>= 2.4 mm`）
    - `MECH-GEAR-05`：单级传动比与齿面匹配红线（单级圆柱齿轮传动比 `ratio <= 6.0`，超限须改两级或蜗杆；禁止金属小齿轮直接高冲击啮合薄壁 `< 4 mm` PLA 大齿）
  - `MECH-SWEEP-01` ~ `MECH-SWEEP-05`（运动行程、连杆奇异点与扫掠零干涉）：
    - `MECH-SWEEP-01`：执行器工作角留边红线（工作范围 `[min_deg, max_deg]` 须严格落在物理可达角 `[phys_min_deg, phys_max_deg]` 内且两端各留 `>= 5.0°` 裕量，防零点漂移顶死内部限位块）
    - `MECH-SWEEP-02`：全行程扫掠包络零干涉（运动件与固定壳体/其他运动件最小净距 `min_sweep_clearance_mm >= 1.5 mm`，`< 1.0 mm` 硬 FAIL，`1.0–1.5 mm` WARN）
    - `MECH-SWEEP-03`：四杆连杆闭环可达性与最小传动角红线（若存在 `linkages`，须满足三角形闭环可达条件，且全行程最小传动角 `min_transmission_angle_deg >= 30.0°`，`< 25.0°` 死点卡死硬 FAIL）
    - `MECH-SWEEP-04`：悬臂轴双端支撑红线（承重旋转轴悬臂跨度 `> 35.0 mm` 或径向载荷 `> 1.5 N` 时，必须配置对侧副轴轴承双端支撑 `dual_support == true`，严禁舵机单轴吃全部弯矩）
    - `MECH-SWEEP-05`：过轴线束防绞断与弯曲余量红线（非滑环旋转关节最大单向转角 `<= 270°`，过轴线束松弛余量 `slack_mm >= 15.0 mm` 且最小弯曲半径 `>= 8.0 mm`）
- **单位与坐标系**：`mm`、`deg`、`kg·cm`（内部可同步核算 `N·m`）、`A`、`N`、`uF`；100% 纯 Python 3.9 标准库（**严禁使用 Python 3.12 同引号嵌套 f-string**）；严禁编造 `E3_physical_verified` 实测数据。

---

## Track A 提示词：机构物理红线与 COTS 运动器件目录

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 2-1 领域包 `motion-mechanism`（舵机/步进/连杆与齿轮传动），负责 **Track A（工程知识红线 + COTS 器件卡）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/mech-a-rules-cots/`）下，严禁修改主仓文件。

### 交付物 1：`rules.md`（目标入库 `knowledge/domains/motion-mechanism/rules.md`）
严格按公共契约编写 15 条可机检硬规则（`MECH-TORQ-01..05`、`MECH-GEAR-01..05`、`MECH-SWEEP-01..05`）。
每条必须包含：`规则 ID`、`硬阈值（可写进 Python if 语句）`、`物理机理`、`典型创客踩坑反例`、`证据等级`。
请在 `MECH-TORQ-01/02` 中给出常见创客执行器（ES08A / MG90S / MG996R / 28BYJ-48 / N20 减速电机）的额定电压、堵转扭矩、堵转电流速查表，并在 `MECH-GEAR-02` 中给出 0.4 mm 喷嘴 FDM 打印渐开线齿轮的推荐模数、中心距侧隙补偿与打印方向建议。

### 交付物 2：8 张新增 COTS 运动与传动器件卡（`catalog/*.yaml`，目标入库 `catalog/motion-mechanism/*.yaml`）
先读取 `../../scripts/validate_catalog.py` 确保 100% 符合必填字段 Schema（`evidence_level` 填 `E1_wiki_only`，严禁编造 E3；且严禁重复已有 `catalog/seeed-cots/` 中的 `grove-servo-es08a`、`motor-1218-n20-worm`、`drv8833-2x6-module`）：
1. `servo-mg90s-metal-gear.yaml`（MG90S 14g 金属齿微舵机：22.8×12.2×28.5 mm、堵转扭矩 1.8–2.2 kg·cm @ 4.8–6V、堵转电流 ~0.75 A、21T 花键、独立 5V 供电）
2. `servo-mg996r-standard.yaml`（MG996R 55g 标准金属齿舵机：40.7×19.7×42.9 mm、堵转扭矩 9.4–11 kg·cm、堵转电流 2.0–2.5 A、25T 金属花键）
3. `stepper-28byj48-5v.yaml`（28BYJ-48 5V 减速步进电机：Ø28×19 mm、~1:64 减速比、D 型双扁轴 Ø5 mm / 扁宽 3.0 mm、35 mm 安装耳孔距）
4. `driver-uln2003-28byj48.yaml`（ULN2003 步进电机驱动板：35×32 mm、4×Ø3.0 mm 安装孔、XH-5P 电机接口与 5–12V 供电跳线帽）
5. `motor-n20-micro-metal-gear.yaml`（N20 微型金属减速电机直出轴版：12×10×24 mm、Ø3 mm D 轴 / 扁位 2.5 mm、6V 堵转电流 ~0.8 A；区别于 `motor-1218-n20-worm` 蜗杆版）
6. `bearing-608zz-deep-groove.yaml`（608ZZ 深沟球轴承：ID 8 mm × OD 22 mm × W 7 mm、FDM 压配孔径与防撑裂壁厚参数）
7. `bearing-mr105zz-miniature.yaml`（MR105ZZ 微型深沟球轴承：ID 5 mm × OD 10 mm × W 4 mm、适配 Ø5 mm 副轴与连杆铰链）
8. `hardware-shaft-d5-m3-coupler.yaml`（Ø5 mm 光轴/D 轴刚性联轴器与 M3 顶丝固定规范卡：OD 14 mm × L 20 mm、M3 顶丝垂直压紧 D 轴扁位）
```

---

## Track B 提示词：确定性 Python 门禁 `mech_gate.py` 与传动原语

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 2-1 领域包 `motion-mechanism`（舵机/步进/连杆与齿轮传动），负责 **Track B（确定性 Python 门禁 + 参数化齿轮/连杆/舵机安装座原语 + 单元测试）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/mech-b-gate-cad/`）下，严禁修改主仓文件。

### 硬约束
- 100% 纯 Python 标准库（零第三方依赖），且必须兼容 macOS **Python 3.9**（严禁使用 Python 3.12 同引号嵌套 f-string）。
- 规则 ID 严格对齐公共契约全部 15 条：`MECH-TORQ-01..05`、`MECH-GEAR-01..05`、`MECH-SWEEP-01..05`。
- 禁止静默 PASS：缺失关键输入字段必须报 `FAIL` 或 `WARN`。

### 交付物 1：`mech_gate.py`（目标入库 `tools/fab_gates/mech_gate.py`）
CLI：`python3 mech_gate.py <mech-spec.json> [--out report.json]`
输入 `mech-spec.json` 包含：
- `power_rail`（`voltage_v`、`supply_max_a`、`common_ground`、`bulk_cap_uf`、`concurrent_stall_count`）
- `actuators` 列表（每项含 `name`、`type` 如 `servo`/`stepper`/`dc_gear`、`rated_torque_kgcm`、`load_torque_kgcm`、`stall_current_a`、`powered_from_mcu_rail`、`stall_protection` 如 `soft_limit`/`limit_switch`/`current_sense`/`self_locking`/`none`、`mount_wall_mm`、`mount_screw_count`、`shaft_coupling` 如 `spline`/`d_shaft_setscrew`/`keyed`/`glue_only`、`phys_min_deg`、`phys_max_deg`、`work_min_deg`、`work_max_deg`、`cantilever_span_mm`、`radial_load_n`、`dual_support`）
- `gear_pairs` 列表（每项含 `name`、`mesh_type` 如 `external`/`internal`、`module_mm`、`z1`、`z2`、`actual_center_dist_mm`、`face_width_mm`、`axial_retention`、`axial_play_mm`、`pinion_material`、`gear_material`）
- `bearings_and_shafts` 列表（每项含 `name`、`fit_type` 如 `fdm_shaft_slide`/`bearing_press`、`nominal_d_mm`、`hole_d_mm`、`housing_wall_mm`）
- `linkages` 列表（每项含 `name`、`type` 如 `four_bar`、`ground_mm`、`crank_mm`、`coupler_mm`、`rocker_mm`、`crank_min_deg`、`crank_max_deg`；门禁内用解析几何采样计算全行程闭环可达性与最小传动角 `min_transmission_angle_deg`！）
- `sweeps_and_cables`（`min_sweep_clearance_mm`、`cable_passages` 列表 `[{name, max_rotation_deg, slip_ring, slack_mm, min_bend_radius_mm}]`）

确定性检查逻辑必须涵盖全部 15 条规则，输出标准 JSON：`{status, failure_count, warning_count, failures, warnings, metrics}`，FAIL 退出码 1，PASS 退出码 0。

### 交付物 2：`mech_primitives.py`（目标入库 `tools/fab_cad/mech_primitives.py`）
提供纯标准库参数化几何辅助函数（返回标准字典规格，可直接驱动 2D/3D 生成与 `mech_gate.py` 复核）：
- `involute_spur_gear_spec(module_mm, teeth, pressure_angle_deg=20.0, face_width_mm=6.0, backlash_mm=0.15, bore_d_mm=5.0, points_per_flank=6)`：生成完整闭合的渐开线正齿轮 2D 齿廓坐标（含基圆、分度圆、齿顶圆、齿根圆与侧隙缩齿）；
- `gear_pair_center_distance_spec(module_mm, z1, z2, backlash_clearance_mm=0.25, mesh_type="external")`：计算理论中心距、FDM 补偿中心距、传动比与干涉检查；
- `four_bar_kinematics_spec(ground_mm, crank_mm, coupler_mm, rocker_mm, angle_min_deg, angle_max_deg, steps=36)`：解析求解四杆机构全行程轨迹、摇杆输出角范围、最大/最小传动角与死点预警；
- `servo_mount_pocket_spec(servo_type="mg90s", clearance_mm=0.3, wall_mm=2.5, wire_slot_w_mm=4.5)`：生成 MG90S / MG996R / ES08A 舵机安装窗、螺钉耳孔位与出线避让槽规格；
- `bearing_housing_spec(bearing_type="608zz", press_clearance_mm=0.15, wall_mm=3.0, retention_lip_mm=1.2)`：生成 608ZZ / MR105ZZ 轴承座孔径、止口台阶与外圈壁厚规格。

### 交付物 3：`test_mech_gate.py`（目标入库 `tools/fab_gates/test_mech_gate.py`）
兼容同目录与合入后的 `../fab_cad/mech_primitives.py` 布局，至少 1 个全绿 `PASS` 夹具（触发 15/15 规则）+ ≥10 个定点 `FAIL` 反例（扭矩安全系数不足、堵转总电流超电源 80%、舵机接 MCU 5V 轨、光轴胶粘、FDM 模数 < 1.0、齿轮中心距无侧隙卡死、单级传动比 > 6、舵机工作角贴近物理限位 < 5°、扫掠间隙 < 1.0 mm、四杆传动角 < 25°、长悬臂无双端支撑、过轴线束转角 > 270° 无滑环）+ 原语函数单测，运行 `python3 test_mech_gate.py` 全绿。
```

---

## Track C 提示词：最小闭环标杆项目 PRD 与种子避坑账本

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 2-1 领域包 `motion-mechanism`（舵机/步进/连杆与齿轮传动），负责 **Track C（最小闭环标杆项目 + 种子避坑账本）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/mech-c-benchmark/`）下，严禁修改主仓文件。

### 目标
设计一个柴火创客空间 1 天工作坊内即可完成、且能一次性触发 `mech_gate.py` ≥80%（目标 15/15）门禁的最小闭环标杆项目：**`07-dual-axis-desktop-gimbal`（双轴桌面联动云台：MG90S 1:2 齿轮偏航 + MG90S 双端轴承支撑俯仰 + 四杆机械俯仰刻度指针）**。

### 交付物 1：`motion-mechanism-benchmark-prd.md`（目标入库 `docs/benchmarks/motion-mechanism-benchmark-prd.md`，参照 `../../templates/project-prd-template.md`）
必须明确：
1. **产品定位与 MVP 边界**：
   - 偏航轴（Yaw）：1× MG90S 金属齿舵机 + 1:2 FDM 渐开线外啮合正齿轮副（`m=1.5 mm`, `z1=16`, `z2=32`, 理论中心距 36.0 mm，实取 36.25 mm 含 0.25 mm 侧隙，齿宽 6.0 mm，608ZZ 主轴承支撑）；
   - 俯仰轴（Pitch）：1× MG90S 金属齿舵机 + 对侧 MR105ZZ 副轴轴承双端支撑（U 型叉架，跨度 44 mm，消除单轴悬臂弯矩）+ 四杆联动机械俯仰指针（将俯仰角映射到外侧物理刻度盘，全行程传动角 ≥ 40°）；
   - 控制与供电：Seeed XIAO ESP32C3（复用 `catalog/seeed-cots/xiao-esp32c3.yaml`，PWM 分配 `D2=GPIO4` / `D3=GPIO5`，避开 Strapping 与 UART0）；2× MG90S 由独立 5V/3A 电源轨供电（共地 + 470 µF 储能电容，严禁从 XIAO 5V 直取电）；
   - 明确不做闭环编码器、不做 360° 导电滑环、不做高负载相机云台（有效载荷 ≤ 80 g，如轻量指示激光头/模拟载荷块）。
2. **使用状态与交互（4 态）**：`HOME 归零待机` / `SWEEP 双轴巡检` / `TRACK 指向定位` / `SERVICE 拆解校准`（免胶水快拆，5 分钟拆下齿轮与舵机复零）。
3. **关键动力学与机构校核（E2_calc，严禁编造 E3）**：偏航/俯仰峰值负载扭矩与安全系数（≥ 2.0）、2×MG90S 并发堵转电流 vs. 5V/3A 电源 80% 裕量、齿轮中心距与齿宽校核、四杆杆长与传动角闭环校核、过轴线束转角（≤ 160°）与弯曲余量（≥ 20 mm）。
4. **Stage 4 完整门禁命令链**：`mech_gate.py`（核心）+ `dfm_gate.py` + `budget_gate.py --density 1.24 --catalog-dir catalog` + `package_gate.py`，并附 15 条 `MECH-*` 规则覆盖矩阵（目标 15/15）。

### 交付物 2：`seed-pitfalls.yaml`（目标入库 `knowledge/domains/motion-mechanism/seed-pitfalls.yaml`，参照 `../../templates/pitfalls.yaml`）
编写 6 条创客空间运动与机构项目最高频真实踩坑项（每条含 `id`, `title`, `symptom`, `root_cause`, `prevention`, `check_rule_id` 对应公共契约 ID）：
1. `MECH-PIT-001`：把 MG90S/MG996R 直接接到开发板 5V 引脚，舵机一动 MCU 就掉电反复重启
2. `MECH-PIT-002`：按理论中心距 0 侧隙打印 FDM 渐开线齿轮，装上直接咬死转不动
3. `MECH-PIT-003`：舵机工作角直接写 `0°–180°`，因个体零点漂移顶死内部限位块导致堵转烧齿
4. `MECH-PIT-004`：长悬臂云台支架只靠舵机单侧塑料轴支撑，运行几分钟后舵机轴晃动甚至扫齿
5. `MECH-PIT-005`：四杆连杆机构传动角跌破 20° 进入死点自锁，舵机大力硬顶掰断连杆
6. `MECH-PIT-006`：过轴舵机线未留松弛余量或无软件限位，反复转动后把排线根部绞断短路
```
