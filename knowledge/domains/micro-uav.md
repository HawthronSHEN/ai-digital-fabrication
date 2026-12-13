# 微型多旋翼领域工程规范（Micro-UAV Domain Pack v0.9.0）

- **适用范围**：轴距 `65–120 mm`、桨径 `31–65 mm`、动力 `1S–3S`、电机 `0702–1204`、FDM/注塑机架、Betaflight `≥ 4.4` 的微型护圈机（Whoop / 涵道机 / 轻量 2.5 寸机）。
- **关联资产**：
  - 标准件数字孪生库：[catalog/micro-uav/README.md](../../catalog/micro-uav/README.md)（8 张官方核验 E1 YAML 卡）
  - 机型与推力基准调研：[RES-0017｜微型多旋翼重量、推重比与 FDM 工艺红线](../../research/RES-0017-micro-uav-benchmarks-and-thrust-data.md)
  - 历史踩坑复盘：[LSN-0031｜非凸放样封盘、悬空多壳体与微型无人机领域盲区](../lessons/LSN-0031-nonconvex-loft-disconnected-shells-and-uav-domain-pitfalls.md)
  - 零依赖自动门禁：`python3 tools/fab_gates/uav_gate.py`
- **置信度标记**：`★` 公开实测/原厂规格 ｜ `◆` 官方文档/固件默认 ｜ `▲` 工程红线（上线前须台架校准）。

---

## 0. 黄金选型入口（在画第一行 CAD 前先锁死）

| 构型级别 | 适用场景 | 轴距 / 桨径 | 动力组合 | 机架+护圈+紧固件上限 | AUW 设计入口 | 3.6V/节有效 T/W 红线 |
|---|---|---|---|---:|---:|---:|
| **1S 轻量极限级** | 室内微 Whoop（仅薄壁极限减重） | `65–75 mm` / `31–40 mm` | 1S 300–450 mAh + `0802SE 19500KV` | **`≤ 3.0 g`**（注塑 PP 参考 3.2–5.4 g） | **`≤ 40 g`**（理论 T/W=2.0 红线 `54.3 g`，室内 2.5 上限 `43.4 g`） | `≥ 2.0`（室内推荐 `≥ 2.5`） |
| **2S 桌面 FDM 首选级** | 桌面 FDM 护圈室内机（推荐起点） | `85–100 mm` / `45–50.8 mm` | 2S 450 mAh (`~25.8 g`) + `1103 11000KV` | **`≤ 10.0 g`**（优先 PET-CF / PA-CF / 薄壁 PETG） | **`≤ 85 g`**（样机硬上限 `100 g`） | `≥ 2.0`（室内推荐 `≥ 2.5`） |
| **2S/3S 2.5 寸轻量级** | 室内外轻量牙签 / 2.5 寸护圈 | `110–120 mm` / `65 mm` | 2S/3S + `1204 5000KV` 或 1S + `1103 15000KV` | **`≤ 14.0 g`**（PET-CF / PETG-CF） | 按 3.6V/节台架推力反算 | `≥ 2.0` |

> **硬结论**：严禁用默认厚壁（`≥ 1.6 mm`）FDM PETG/PLA 配合 1S `0802SE` + `40 mm` 桨硬做 `85 mm` 机（`test9` 实测仅打印件就达 `34.26 g`、AUW `67.7 g`，远超 `54.3 g` 理论升空极限）。桌面 FDM 做室内护圈机优先直接上 **2S `1103` + `45 mm` 桨** 构型。

---

## 1. 气动与护圈/涵道（`UAV-AERO-*`）

### `UAV-AERO-01`｜桨尖护圈间隙（防撞护圈 vs 涵道增推）
- **阈值（★/▲）**：FDM 防撞护圈径向间隙 `gap = (D_duct - D_prop) / 2` 须满足 **`1.0 ≤ gap ≤ 3.0 mm`**；`gap < 1.0 mm` 直接 `FAIL`（打印公差与轻撞变形下必打桨）。
- **禁止虚标涵道增推**：只有同时满足 `gap ≤ 0.5 mm`、入口唇半径 `≥ 4.7% D_duct` 且涵道高度 `≥ 60% D_prop`（通常仅注塑/CNC 可达）才允许在推力计算中计入 `+5%～+18%` 涵道增益；普通 FDM 护圈一律按 **0% 增推**核算。

### `UAV-AERO-02`｜桨盘上下进排气圆柱净空（兼防非凸放样封盘）
- **阈值（★/▲）**：每个电机轴心处，桨盘半径 `R_prop + 0.5 mm` 的上下圆柱区域内（**上方 `≥ 2.0 mm`、下方 `≥ 3.0 mm`**）必须完全贯通无实体阻挡。
- **防封盘硬禁令**：严禁对非凸 C 形护圈/环形多边形调用重心扇面 `loft()`（参见 [LSN-0031](../lessons/LSN-0031-nonconvex-loft-disconnected-shells-and-uav-domain-pitfalls.md)），必须使用 `tools/fab_cad/primitives.py` 的 `make_arc_ring()` / `make_tube()`。`uav_gate.py` 会沿桨盘内圈发射纯 Python 垂直射线检测，一旦命中顶/底封盘面或越界撑条立即判 `FAIL`。

### `UAV-AERO-03`｜下洗遮挡与撑条数量上限
- **阈值（★/▲）**：单桨盘下方撑条投影遮挡 **`≤ 15%`**，每圈撑条 **`≤ 4` 根**（顺气流窄截面布置）；机身中段在任一桨盘投影内遮挡 **`≤ 30%`**。

---

## 2. 质量分布、推重比与电池固定（`UAV-MASS-*`）

### `UAV-MASS-01`｜整机重心（CG）偏移上限
- **阈值（★/▲）**：整机 CG 相对四电机几何中心的水平偏移 **`≤ 5%` 轴距**（例如 85 mm 机 `≤ 4.25 mm`）；竖直 CG 必须位于桨平面**下方**（`-5.0 mm ≤ cg_z ≤ 0`），严禁头重脚轻置于桨面上方。

### `UAV-MASS-02`｜严禁“塑料抽屉 + 机械卡舌”电池快拆
- **阈值（★/▲）**：电池固定方案仅允许 **`elastic_band`（橡皮筋）、`velcro_strap`（硅胶防滑魔术贴绑带）或 `friction_slot`（三面全包裹摩擦槽，单边间隙 `≤ 0.3 mm`）**。
- **红线**：`drawer_latch` / `snap_hook` / `sliding_tray` 一律 `FAIL`（高频振动与撞击下极易脱扣断电丢机，且抽屉自重 `3–5 g` 纯属死重）。

### `UAV-MASS-03`｜电池质量占比红线（按电芯节数分级）
- **阈值（★/▲）**：
  - **1S 机型**：`m_battery / AUW ≤ 35%`（对标 Meteor65/Mobula6/Air65 实测 `28–33%`）。
  - **2S / 3S 机型**：`m_battery / AUW ≤ 45%`（对标 RES-0017 表 1：Meteor85 `37.4%`、Mobula8 `37.8%`、Pavo Pico `44.9%`）。

### `UAV-MASS-04`｜3.6 V/节带载有效 T/W 与悬停油门红线
- **阈值（★）**：严禁拿满电 4.2/4.35 V 峰值推力算推重比。必须按 **3.6 V/节带载有效推力**核算（若仅有端电压 $V_0$ 台架点，按 $T(3.6) \approx T(V_0)\cdot(3.6/V_0)^2$ 折算并标为估算）：
  - **硬红线（FAIL）**：`4 × T_motor(3.6V) / AUW < 2.0`（对应满油门仍难以可控悬停）。
  - **室内安全入口（PASS 目标）**：`T/W(3.6V) ≥ 2.5`，OSD 实测稳态悬停油门 **`≤ 50%`**。

---

## 3. FDM 轻量化与抗高频共振（`UAV-STRUCT-*`）

### `UAV-STRUCT-01`｜机架固有频率避开电机激励带
- **阈值（★/▲）**：机架首阶模态 `f1 ≥ 250 Hz` 且避开电机 1P / 桨叶通过频率（BPF）`±15%` 区间；无 FEM 工具时通过台架无桨扫频黑匣/陀螺频谱检验（`> 100 Hz` 频段无超过底噪 `+6 dB` 的尖峰）。

### `UAV-STRUCT-02`｜材料刚度与 Z 向受力红线
- **阈值（★）**：机臂材料 XY 杨氏模量 `E_XY ≥ 3.0 GPa`、密度 `ρ ≤ 1.30 g/cm³`（首选 **PET-CF / PA-CF / PLA-CF**；纯 PETG 韧但偏软须靠 T 形筋补刚度；纯 PLA 脆断仅限低速验证）。**严禁让 FDM 层间方向（Z 轴）承受机臂主弯拉载荷**。

### `UAV-STRUCT-03`｜机臂截面、根部圆角与单连通壳体
- **阈值（★/▲）**：机臂最小壁厚 `≥ 1.0 mm`（优先 T 形/桁架截面，禁用无筋薄板长悬臂）；机臂-机身根部内圆角 `R ≥ 2.0 mm`；电机座环壁厚 `≥ 2.0 mm`；**单个打印 STL 必须通过 `dfm_gate.py` 单连通壳体校验（`connected_components == 1`）**，护圈必须经实体撑条与机臂/机身可靠并体。

### `UAV-STRUCT-04`｜飞控硅胶减振球压缩净空（台架人工项）
- **阈值（★/▲）**：安装后减振球压缩率 **`≤ 30%`**（螺母拧至刚接触再半圈），飞控板与机架净空 `≥ 0.3 mm`，线束不得拉扯飞控板。

---

## 4. 电机与桨叶常识（`UAV-PROP-*`）

### `UAV-PROP-01`｜无刷电机不分 CW/CCW，仅桨叶分正反
- **规则（◆/★）**：三相无刷电机本身无正反转型号之分，转向通过 Betaflight Motors 页软件反向或对调任意两根相线实现。BOM 中严禁出现“CW 电机 ×2 + CCW 电机 ×2”错误写法，只能写“同型号无刷电机 ×4 + 2CW/2CCW 桨叶 1 套”。

### `UAV-PROP-02`｜Props-in vs Props-out 全机统一
- **规则（◆/★）**：`yaw_motors_reversed = OFF`（Props-in）或 `ON`（Props-out，Whoop 推荐以防撞墙卷入）必须与实际桨位分配表 100% 一致。

### `UAV-PROP-03`｜电机安装螺钉旋入深度防顶绕组红线
- **阈值（★/▲）**：螺钉伸出机臂上表面进入电机底座的深度 `p = L_screw - t_arm` 必须满足 **`0.8 mm ≤ p ≤ min(1.5 mm, base_depth - 0.3 mm)`**（0802SE 常用 M1.4×3，薄臂配 M1.4×2；1103 常用 M1.6×4）。装机通电前必须用万用表测三相线对电机壳/机架**完全开路**。

---

## 5. 电源、电容与线束（`UAV-PWR-*`）

### `UAV-PWR-01`｜电池接插件选型与电流上限
- **阈值（★）**：
  - `1S`（峰值 `≤ 15 A`）：必选 **`BT2.0` / `A30`**（9 A 持续 / 15 A 峰值，0.6 g）；**禁止 `PH2.0` 用于峰值 `> 4 A` 配置**（压降极大导致提前低电保护）。
  - `2S / 3S`：必选 **`XT30`**（15–20 A 持续 / 30 A 峰值，1.6 g）；1S 上用 XT30 报 `WARN`（白增 1 g 死重）。

### `UAV-PWR-02`｜低 ESR 滤波电容容值与真实克重
- **阈值（★/▲）**：
  - `1S`：推荐就近并 `100–220 µF / ≥ 10 V` 低 ESR 固态/钽电容（约 `0.3–0.6 g`，AIO 板载已配时缺失仅报 `WARN`）。
  - `2S / 3S`：必配 **`≥ 220 µF`**（3S 建议 `470 µF`）、耐压 **`≥ 2 × V_batt_max`**，且 BOM 中必须按真实克重计入（`470 µF/25 V` 铝电解约 `1.5–2.0 g`，禁止填 `0.1 g`）。

### `UAV-PWR-03`｜电源/电机/信号线径（硅胶多股线）
- **阈值（★/▲）**：主电源线 **`≤ 20 AWG`**（AWG 越小越粗，长度 `≤ 80 mm`）；电机相线 **`≤ 28 AWG`**（0802 原装 30 AWG 短线 `≤ 35 mm` 允许不加长）；信号/灯珠/蜂鸣器线 `28–32 AWG`。

### `UAV-PWR-04`｜单点接地与线束避让陀螺仪（装配审查项）
- **规则（★/▲）**：电源主线禁止跨越飞控陀螺仪芯片上方 `10×10 mm` 区域，正负电源线成对绞合并在机架锚点用扎带做应力释放，避免炸机直接拉脱焊盘。

---

## 6. Betaflight 首飞安全门禁（`UAV-SAFE-*`）

### `UAV-SAFE-01`｜拆桨限流台架顺序（强制流程）
- 顺序不可颠倒：① 拆全部四片桨 → ② USB 校准电压计与通道行程 → ③ 限流上动力电 → ④ Motors 页低转速（`≤ 1200`）逐电机确认序号与转向 → ⑤ 关控验证 Failsafe → ⑥ 全部 PASS 后装桨首飞。禁止 `enable_stick_arming = ON`。

### `UAV-SAFE-02`｜低电告警与降落阈值
- **阈值（◆/★）**：`vbat_warning_cell_voltage ≥ 340`（3.40 V）、`vbat_min_cell_voltage ≥ 320`（3.20 V）且 `min < warning`；LiPo `vbat_max_cell_voltage = 430`、LiHV `435`；`use_vbat_alerts = ON`。

### `UAV-SAFE-03`｜失控保护（Failsafe）
- **阈值（◆/★）**：无 GPS 微型机强制 `failsafe_procedure = DROP`、`failsafe_off_delay ≤ 15`（1.5 s）、`failsafe_throttle = 1000`、`failsafe_throttle_low_delay ≤ 100`；实测关控 `≤ 1 s` 四电机停转。

### `UAV-SAFE-04`｜失控起飞与翻倒保护
- **阈值（◆/★）**：`runaway_takeoff_prevention = ON`、`runaway_takeoff_deactivate_throttle_percent ≤ 25`、`runaway_takeoff_deactivate_delay ≤ 500`、`crash_recovery = OFF`。

---

## 7. 权威参考来源（Tier 1 / Tier 2）

- BetaFPV 官方器件与机型页：`betafpv.com`（见 [catalog/micro-uav/README.md](../../catalog/micro-uav/README.md) 与 [RES-0017](../../research/RES-0017-micro-uav-benchmarks-and-thrust-data.md)）
- Happymodel 官方器件与机型页：`happymodel.cn`
- Betaflight 官方 CLI 与安全配置文档：Betaflight Wiki（`vbat_*` / `failsafe_*` / `runaway_takeoff_*`）
- 微型电池连接器与滤波电容实测：Oscar Liang（`oscarliang.com/micro-battery-connectors-testing/`、`capacitors-mini-quad/`、`wires-connectors/`）
- 涵道气动效率研究：ICAS 2016 (`2016_0611_paper.pdf`)、Nature Scientific Reports 2024 (`s41598-024-54174-x`)
- 3D 打印材料力学数据：Polymaker PLA-CF TDS、MDPI Materials 2025 (`materials-18-02465`)
