# Wave 1-1 `power-battery`（通用电源与锂电安全）A/B/C 三路并发收割提示词

> **适用阶段**：[技能树路线图](../skill-tree-roadmap.md) Wave 1 首个领域包。  
> **使用方式**：将下方 **Track A / Track B / Track C** 三段提示词分别发给三个独立的 AI 会话并发执行；三路交卷后统一做交叉裁决与主仓入库。

---

## 公共契约（三路共享，严禁擅自更改编号前缀）

- **领域 ID**：`power-battery`
- **规则编号体系**：
  - `PWR-SAFE-01` ~ `PWR-SAFE-06`：电气安全红线（充放电拓扑/Load-Sharing、防反接/极性防呆、过流保护/保险丝或 PTC、欠压保护 UVLO 滞回、多串电芯均衡/BMS 必选、5V/3.3V 稳压器压差与瞬态冲击）
  - `PWR-THERM-01` ~ `PWR-THERM-03`：线径压降、PCB 铜箔载流与温升裕量、线性稳压/充电 IC 功耗散热上限
  - `PWR-MECH-01` ~ `PWR-MECH-04`：电池仓防螺钉穿刺径向/轴向隔离距离（≥ 3.0 mm 硬红线）、软包 LiPo 膨胀预留（厚度 ≥ +10%）、18650 弹片/卡槽轴向行程与防脱约束、电源线出线应变消除（Strain Relief）与耐磨倒角
  - `PWR-BOM-01` ~ `PWR-BOM-02`：BOM 供电额定值（电流/耐压/功率 ≥ 1.25× 最坏工况）与接插件极性标准标注（明确标注 JST-PH 常见两种反极性风险）
- **单位与坐标系**：`mm`、`g`、`mA`、`V`、`°C`，右手 Z 轴朝上；证据等级显式标 `E1_datasheet` / `E2_calc` / `E3_measured`。

---

## Track A 提示词：物理红线、失效模式与 COTS 电源器件目录

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1 领域包 `power-battery`（通用电源与锂电安全），负责 **Track A（工程知识红线 + COTS 器件卡）**。

请严格按以下要求交付文件（只输出可直接入库的完整文件内容，严禁编造 E3 实测数据）：

### 交付物 1：`knowledge/domains/power-battery/rules.md`
按统一编号体系编写 15 条可机器校验的硬规则：
- `PWR-SAFE-01` ~ `PWR-SAFE-06`（重点覆盖：TP4056 直接带载导致无法截止充电的反模式与 P-MOS+肖特基 Load-Sharing 解法；JST-PH 2P 不同厂商正负极相反防反接设计；自恢复保险丝 PTC 选型；锂电单节 3.0V 截止与 3.2V 恢复滞回；2S+ 必配带均衡 BMS；大电容/水泵/舵机上电浪涌防 MCU 复位）
- `PWR-THERM-01` ~ `PWR-THERM-03`（AWG 线径与 1 oz 铜箔载流/压降速查公式；LDO 功耗 `(Vin-Vout)*I` 热阻估算红线；充电板/DCDC 与 PLA 壳体最小隔热间距）
- `PWR-MECH-01` ~ `PWR-MECH-04`（电池仓与所有紧固螺钉/热熔螺母 ≥3.0 mm 隔离红线；软包 LiPo 膨胀 +10% 腔体余量；18650 电池盒安装与防反装防呆；电源线应变消除与出线口 R≥1.5 mm 防割线）
- `PWR-BOM-01` ~ `PWR-BOM-02`（电容耐压 ≥1.5× 工作电压、器件电流裕量 ≥1.25×、接插件极性显式标注）

每条规则必须包含：`规则 ID`、`硬阈值（可写进 Python if 语句）`、`物理机理`、`典型创客踩坑反例`、`证据等级`。

### 交付物 2：6–8 张 COTS 电源器件卡（`hardware-catalog/power/*.yaml`）
请先参考仓库 `scripts/validate_catalog.py` 与现有 `hardware-catalog/` 的 YAML Schema，产出以下高频创客电源器件卡（均标明 `E1_datasheet` 及待卡尺复核项）：
1. `cell-18650-flat-top.yaml`（18650 平头单节电芯包络、质量、放电与电压窗口）
2. `holder-18650-2s-pcb.yaml`（2S 18650 卧式电池盒外包络、焊针间距、取放拔出方向净空）
3. `ic-module-tp4056-usbc.yaml`（常见 USB-C TP4056+DW01A 充电保护模块尺寸、发热与禁用边充边放提醒）
4. `ic-module-ip5306-powerbank.yaml`（IP5306 5V 充放一体模块关键特性与轻载自动关断坑）
5. `module-usbc-pd-trigger-12v.yaml`（USB-C PD 诱骗板 9V/12V 尺寸与协议回落风险）
6. `conn-xt30u-pair.yaml`（XT30U 公/母头尺寸、持续 30A 额定与防反插键位）
7. `conn-jst-ph-2p-2mm.yaml`（JST-PH 2P 2.0mm 座子尺寸、2A 额定与红黑线序反极性警示）
8. `dcdc-mp1584-buck.yaml`（MP1584 降压模块尺寸、纹波、电位器漂移与固定分压电阻替代建议）
```

---

## Track B 提示词：确定性 Python 门禁 `power_gate.py` 与参数化电池仓原语

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1 领域包 `power-battery`（通用电源与锂电安全），负责 **Track B（确定性 Python 门禁 + 参数化 CAD 原语）**。

### 硬约束
- 100% 纯 Python 标准库（零第三方依赖），可直接在 macOS/Linux 命令行运行。
- 规则 ID 严格对齐公共契约：`PWR-SAFE-01..06`、`PWR-THERM-01..03`、`PWR-MECH-01..04`、`PWR-BOM-01..02`。
- 禁止静默 PASS：缺失关键输入字段必须报 `FAIL` 或 `WARN`。

### 交付物 1：`tools/fab_gates/power_gate.py`
实现 CLI 工具：`python3 tools/fab_gates/power_gate.py <power-spec.json> [--out report.json]`
输入 `power-spec.json` 包含：
- `battery`（化学体系 `lipo`/`lihv`/`18650`/`none`、串数 `cells_s`、容量 `capacity_mah`、最大放电倍率 `max_c`、尺寸 `bbox_mm`、装配中心 `center_mm`、是否带 BMS `has_bms`、电池仓实测净腔 `chamber_inner_mm`）
- `power_path`（输入源 `usb_5v`/`usb_pd`/`solar`/`dc_jack`、充电 IC、是否具备 `load_sharing`、防反接机制 `reverse_polarity_protection`、过流保护 `fuse_or_ptc_a`、UVLO 截止/恢复电压 `uvlo_cut_v`/`uvlo_recover_v`）
- `rails`（各路电源轨：输入/输出电压、稳态与峰值电流 `i_typ_ma`/`i_peak_ma`、稳压器类型 `ldo`/`buck`/`boost`、额定电流 `rated_ma`、热阻 `theta_ja_c_per_w`）
- `harness`（主供电线径 `awg`、单程长度 `length_mm`、峰值电流 `i_peak_a`、接插件类型与额定电流）
- `fasteners`（机壳所有螺钉/热熔螺母圆柱包络列表：`[{name, center_xy, z_min, z_max, radius_mm}]`，用于计算到电池包络的真实 3D 最小距离）

确定性检查逻辑必须涵盖：
1. 功率/电流裕量校验（电源轨额定 ≥ 1.25× 峰值、电池最大放电电流 ≥ 1.25× 整机峰值）；
2. 线径压降计算（内置 AWG 14–28 铜线电阻表，验证满载往返压降 ≤ 3% 且不超载流上限）；
3. LDO 功耗温升估算（`P = (Vin - Vout) * I`，估算温升超 45°C 报 FAIL，PLA 邻近报 WARN）；
4. 电池安全拓扑检查（2S+ 无 BMS 报 FAIL；支持边充边放但 TP4056 无 `load_sharing` 报 FAIL；无防反接报 FAIL；UVLO 无滞回 `recover - cut < 0.15V` 报 FAIL）；
5. 电池仓机械隔离校验（真实 3D 距离计算：任一螺钉/螺母到电池包络 < 3.0 mm 报 `PWR-MECH-01 FAIL`；软包 LiPo 厚度余量 < 10% 报 `PWR-MECH-02 FAIL`）。

输出标准 JSON：`{status, failure_count, warning_count, failures, warnings, metrics}`，FAIL 时退出码为 1，PASS 为 0。

### 交付物 2：参数化电池仓与应变消除原语（`tools/fab_cad/power_primitives.py`）
基于仓库现有 `tools/fab_cad/` 风格，提供可复用参数化几何辅助函数（返回严格 2-流形几何参数或网格描述）：
- `battery_chamber_spec(cell_bbox, chemistry, wall_mm=2.0)`：自动计算含膨胀余量与 ≥3.0 mm 螺钉禁区的电池仓内外尺寸与禁区边界；
- `strain_relief_channel_spec(cable_od_mm, wall_mm=2.0)`：生成 S 形迷宫压线槽与 R≥1.5 mm 出线倒角参数。

### 交付物 3：自测夹具与单元测试（`tools/fab_gates/test_power_gate.py`）
至少包含 1 个全绿 `PASS` 夹具和 4 个定点触发 `FAIL` 的反例（螺钉穿刺 <3mm、2S 无 BMS、TP4056 无 Load-Sharing、细线压降超标），运行 `python3 tools/fab_gates/test_power_gate.py` 全部断言通过。
```

---

## Track C 提示词：最小闭环标杆项目 PRD 与种子避坑账本

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1 领域包 `power-battery`（通用电源与锂电安全），负责 **Track C（最小闭环标杆项目 + 种子避坑账本）**。

### 目标
设计一个可在普通创客空间（Bambu A1 + 焊台 + 万用表，无需复杂 CNC）1–2 天内复刻、且能一次性触发 `power_gate.py` 80% 以上门禁的最小闭环标杆项目：**`04-portable-2s-bench-power`（便携 2S 18650 USB-C 充放稳压桌面小电源）**。

### 交付物 1：`docs/benchmarks/power-battery-benchmark-prd.md`
参照仓库 `templates/project-prd-template.md` 编写 1 页纸标杆 PRD，必须明确：
1. **产品定位与 MVP 边界**：2S 18650 供电 + USB-C 充电（含 2S BMS 均衡保护）+ 一路 5V/2A 固定输出（USB-A/接线柱）+ 一路可调/切换 3.3V/5V/9V 创客调试输出 + 物理总开关 + 电压/电量指示；明确不做快充协议芯片自研、不做高压 >12V。
2. **5 态状态机**：`OFF 硬断开` / `CHARGE 充电中` / `IDLE 待机` / `OUTPUT 正常供电` / `FAULT 欠压或过流保护锁存`。
3. **关键物理约束**：2S 18650 独立隔舱（四颗外壳 M3 螺柱径向距离 ≥ 3.5 mm）、大电流路径线径与压降目标、降压模块散热通风槽（PETG 壳体）、免胶水快拆维护。
4. **Stage 4 门禁验收命令**：明确列出 `dfm_gate.py`、`budget_gate.py`、`power_gate.py`、`package_gate.py` 的完整校验链路。

### 交付物 2：`knowledge/domains/power-battery/seed-pitfalls.yaml`
参照仓库 `templates/pitfalls.yaml` 格式，编写 6 条创客空间锂电/电源最高频真实踩坑项（每条含 `id`, `title`, `symptom`, `root_cause`, `prevention`, `check_rule_id` 对应公共契约 ID）：
1. `PWR-PIT-001`：JST-PH 2P 红黑线序反极性瞬间烧板
2. `PWR-PIT-002`：M3 螺柱/自攻钉侵入电池仓刺穿电芯
3. `PWR-PIT-003`：TP4056 边充边放无 Load-Sharing 导致永不截止与过热
4. `PWR-PIT-004`：18650 串联无均衡 BMS 导致单节过充/过放鼓包
5. `PWR-PIT-005`：细杜邦线跑 2A 负载导致端电压跌落 MCU 反复重启
6. `PWR-PIT-006`：IP5306 等移动电源方案轻载（<50 mA）自动断电导致低功耗 IoT 节点失联
```
