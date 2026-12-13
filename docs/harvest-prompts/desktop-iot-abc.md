# Wave 1-3 `desktop-iot`（桌面 IoT 交互终端）A/B/C 三路并发收割提示词

> **适用阶段**：[技能树路线图](../skill-tree-roadmap.md) Wave 1 第三个（收官）领域包。  
> **使用方式**：将下方 **Track A / Track B / Track C** 分别在 `tmp/iot-a-rules-cots/`、`tmp/iot-b-gate-cad/`、`tmp/iot-c-benchmark/` 中并发执行；三路交卷后统一做交叉裁决与主仓入库。

---

## 公共契约（三路共享，严禁擅自更改编号前缀）

- **领域 ID**：`desktop-iot`
- **器件目录目标路径**：`catalog/desktop-iot/*.yaml`（严格遵循 `scripts/validate_catalog.py` Schema，证据等级用 `E1_wiki_only` / `E2_cad_verified` / `E3_physical_verified`；**注意复用** `catalog/seeed-cots/` 中已有的 `xiao-esp32c3` / `xiao-esp32s3` / `xiao-rp2040` / `grove-oled-0p96-ssd1315` / `ec11-rotary-encoder` / `switch-tact-6x6` / `connectors-2mm-jst-grove`，不要重复造轮子）
- **规则编号体系（共 15 条）**：
  - `IOT-PIN-01` ~ `IOT-PIN-05`（MCU 引脚与电气避坑）：
    - `IOT-PIN-01`：ESP32-S3 / ESP32-C3 Strapping 引脚防误拉（C3 GPIO2/8/9、S3 GPIO0/3/45/46 严禁接强下拉或开机冲突外设，防止上电误入下载模式）
    - `IOT-PIN-02`：Wi-Fi 启用时禁止使用 ADC2 采集模拟量（ESP32 系列 ADC2 与 Wi-Fi 射频硬件互斥，模拟采样必须落在 ADC1）
    - `IOT-PIN-03`：I2C 总线 7-bit 地址零冲突与上拉电阻校核（同总线地址唯一；等效上拉阻值 2.2–10 kΩ）
    - `IOT-PIN-04`：板载 3.3V LDO 电流预算红线（Wi-Fi 峰值 + 外设峰值 ≤ 80% LDO 额定输出，大脉冲器件如 SCD41/WS2812B 需就近退耦或独立供电）
    - `IOT-PIN-05`：GPIO 复用零冲突与下载调试口保护（同一物理引脚严禁分配给 ≥2 个外设；USB D+/D- 或 UART0 下载口不得被强占用）
  - `IOT-HMI-01` ~ `IOT-HMI-05`（屏幕、旋钮、按键与声光交互）：
    - `IOT-HMI-01`：屏幕可视区（AA Active Area）与壳体开窗对齐（开窗必须 100% 露出 AA，且四周压边/遮挡玻璃黑边与 FPC 焊盘 ≥ 1.0 mm，严禁顶压玻璃边导致碎屏）
    - `IOT-HMI-02`：FPC 软排线最小弯曲半径与让位槽（最小弯曲半径 R ≥ 1.5 mm，严禁 180° 死折或顶在锐边筋条上，排线出线区预留 ≥ 3.0 mm 让位）
    - `IOT-HMI-03`：旋钮/按键人体工学操作净空与按键帽间隙（EC11 旋钮外径四周净空 ≥ 8.0 mm；相邻按键中心距 ≥ 12.0 mm；按键帽单边防卡死间隙 0.25–0.40 mm）
    - `IOT-HMI-04`：状态 LED 导光与蜂鸣器出音孔对齐（导光漫射壁厚 ≤ 1.2 mm；蜂鸣器出音孔同轴偏差 ≤ 1.0 mm 且开孔面积 ≥ 音孔面积 80%）
    - `IOT-HMI-05`：EC11/按键消抖与上拉声明（所有机械触点必须显式声明上拉方式与 RC/软件消抖策略）
  - `IOT-ENCL-01` ~ `IOT-ENCL-05`（桌面壳体、天线、热隔离与人体工学）：
    - `IOT-ENCL-01`：USB-C 线缆插头注塑外包络让位（开口须容纳线缆注塑头 ≥ 14.0 × 8.2 mm，且插口沉孔壁厚 ≤ 2.0 mm 避免插头顶壳插不到底）
    - `IOT-ENCL-02`：2.4 GHz Wi-Fi/BLE 天线净空区（天线正上方与周围 ≥ 5.0 mm 严禁布置金属螺钉、铜柱、电池、大面积覆铜或金属件）
    - `IOT-ENCL-03`：温湿度/CO2 传感器热隔离与通气红线（传感器距 ESP32/LDO/屏幕热源 ≥ 15.0 mm，或具备独立隔热槽 + 上下对流百叶孔，防止自发热漂移 +3–5 °C）
    - `IOT-ENCL-04`：免胶水可维护拆装结构（卡扣悬臂长厚比 L/t ≥ 5 且倒扣 0.6–1.2 mm，或 M2.5/M3 螺钉+热熔螺母锁紧，严禁纯胶水封死）
    - `IOT-ENCL-05`：桌面终端倾角与重心防倾倒（推荐面板倾角 15°–45°；重心水平投影须落在底面支撑多边形内且距边界 ≥ 10.0 mm，插线不翘头）
- **单位与坐标系**：`mm`、`deg`、`mA`、`kOhm`，3D 装配用右手 Z 轴朝上；100% 纯 Python 3.9 标准库（**严禁使用 Python 3.12 同引号嵌套 f-string**）；严禁编造 `E3_physical_verified` 实测数据。

---

## Track A 提示词：物理红线、引脚避坑与 COTS 器件目录

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1-3 领域包 `desktop-iot`（桌面 IoT 交互终端），负责 **Track A（工程知识红线 + COTS 器件卡）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/iot-a-rules-cots/`）下，严禁修改主仓文件。

### 交付物 1：`rules.md`（目标入库 `knowledge/domains/desktop-iot/rules.md`）
严格按公共契约编写 15 条可机检硬规则（`IOT-PIN-01..05`、`IOT-HMI-01..05`、`IOT-ENCL-01..05`）。
每条必须包含：`规则 ID`、`硬阈值（可写进 Python if 语句）`、`物理机理`、`典型创客踩坑反例`、`证据等级`。
请在 `IOT-PIN-01/02` 中明确列出 Seeed XIAO ESP32C3 与 XIAO ESP32S3 的具体引脚映射对照表（D0–D10 对应 GPIO 编号、Strapping 脚与 ADC1/ADC2 归属）。

### 交付物 2：8 张新增 COTS 桌面 IoT 器件卡（`catalog/*.yaml`，目标入库 `catalog/desktop-iot/*.yaml`）
先读取 `../../scripts/validate_catalog.py` 确保 100% 符合必填字段 Schema（`evidence_level` 填 `E1_wiki_only`，严禁编造 E3；且不要重复已有 `catalog/seeed-cots/` 中的 XIAO / 0.96" OLED / EC11 / 6x6 正按开关）：
1. `display-oled-1p3-sh1106.yaml`（1.3" SH1106 128×64 I2C OLED 模块：35.4×33.5 mm 外框、AA 29.42×14.7 mm、SH1106 列偏移 +2 提醒）
2. `display-epaper-2p9-ssd1680.yaml`（2.9" 296×128 黑白墨水屏模块：含 FPC 排线位置、最小弯曲半径 R≥1.5 mm 与背胶禁压区）
3. `sensor-sht40-breakout.yaml`（Sensirion SHT40/SHT41 I2C 温湿度模块：地址 0x44、发热敏感需 ≥15 mm 热隔离）
4. `sensor-scd41-co2.yaml`（Sensirion SCD41 光声 CO2 传感器模块：地址 0x62、峰值电流 205 mA、需通气与防直射光）
5. `switch-tact-side-6x6.yaml`（侧按式 90° 轻触按键 6×6 mm：侧壁按键帽行程与导向间隙参数）
6. `connector-usb-c-cable-overmold.yaml`（标准 USB-C 线缆注塑插头外包络参考卡：典型 12.5×6.8 mm，壳体开口 ≥14.0×8.2 mm、沉孔壁厚 ≤2.0 mm）
7. `buzzer-passive-12095.yaml`（Ø12×9.5 mm 无源蜂鸣器：7.6 mm 针距、顶面 Ø3.0 mm 出音孔、需三极管/续流二极管驱动）
8. `fastener-m2p5-heatset-insert.yaml`（M2.5×4.0 mm 黄铜热熔螺母：推荐熔孔 Ø3.6–3.8 mm、最小支柱外径 Ø7.0 mm、最小壁厚 1.6 mm）
```

---

## Track B 提示词：确定性 Python 门禁 `iot_gate.py` 与桌面壳体原语

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1-3 领域包 `desktop-iot`（桌面 IoT 交互终端），负责 **Track B（确定性 Python 门禁 + 参数化桌面 IoT 壳体原语 + 单元测试）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/iot-b-gate-cad/`）下，严禁修改主仓文件。

### 硬约束
- 100% 纯 Python 标准库（零第三方依赖），且必须兼容 macOS **Python 3.9**（严禁使用 Python 3.12 嵌套同引号 f-string，如 `f"{d['a']}"` 内套同引号）。
- 规则 ID 严格对齐公共契约全部 15 条：`IOT-PIN-01..05`、`IOT-HMI-01..05`、`IOT-ENCL-01..05`。
- 禁止静默 PASS：缺失关键输入字段必须报 `FAIL` 或 `WARN`。

### 交付物 1：`iot_gate.py`（目标入库 `tools/fab_gates/iot_gate.py`）
CLI：`python3 iot_gate.py <iot-spec.json> [--out report.json]`
输入 `iot-spec.json` 包含：
- `mcu`（`board` 如 `xiao_esp32c3` / `xiao_esp32s3` / `xiao_rp2040`、`wifi_enabled`、`ldo_max_ma`、`pin_map` 列表 `[{gpio, role, peripheral, pull_mode, debounce}]`、`i2c_devices` 列表 `[{name, addr_hex, bus_id}]`、`i2c_pullup_kohm`、`power_budget_ma: {mcu_peak_ma, peripherals_peak_ma}`）
- `hmi`（`displays` 列表 `[{name, aa_mm: [w, h], glass_mm: [w, h], window_mm: [w, h], offset_mm: [dx, dy], fpc_bend_radius_mm, fpc_clearance_mm}]`、`rotary_encoders` 列表 `[{name, knob_dia_mm, radial_clearance_mm, pull_mode, debounce}]`、`buttons` 列表 `[{name, pos_mm: [x, y], cap_gap_mm, pull_mode, debounce}]`、`indicators` 列表 `[{name, type, wall_mm, offset_mm, area_ratio}]`）
- `enclosure`（`usb_c_cutout` `{w_mm, h_mm, wall_thickness_mm}`、`antenna_keepout` `{min_metal_dist_mm, overhead_metal}`、`thermal_sensors` 列表 `[{name, dist_to_heat_source_mm, isolated_chamber, vent_holes}]`、`fastening` `{method, snap_length_mm, snap_thickness_mm, undercut_mm, screw_size, glue_sealed}`、`ergonomics` `{panel_tilt_deg, cg_xy_mm: [x, y], footprint_rect_mm: [xmin, ymin, xmax, ymax]}`）

确定性检查逻辑必须涵盖全部 15 条规则，输出标准 JSON：`{status, failure_count, warning_count, failures, warnings, metrics}`，FAIL 退出码 1，PASS 退出码 0。

### 交付物 2：`iot_primitives.py`（目标入库 `tools/fab_cad/iot_primitives.py`）
提供纯标准库参数化几何辅助函数（返回标准字典规格，便于直接驱动 `profiles.py`/3D 壳体生成或 `iot_gate.py` 复核）：
- `screen_bezel_spec(aa_w_mm, aa_h_mm, glass_w_mm, glass_h_mm, bezel_margin_mm=1.2, fpc_edge="bottom", fpc_clearance_mm=3.5)`：生成屏幕开窗、内侧定位台阶与 FPC 让位槽参数；
- `usb_c_recess_spec(wall_mm=2.0, plug_w_mm=14.4, plug_h_mm=8.6, outer_wall_mm=3.5)`：生成带外侧沉孔让位的 USB-C 接口阶梯开口规格；
- `snap_fit_cantilever_spec(beam_len_mm=10.0, root_t_mm=1.6, undercut_mm=0.9, material="pla")`：校核并生成免胶水卡扣悬臂几何与最大应变估算；
- `sensor_vent_louver_spec(chamber_w_mm=20.0, chamber_h_mm=16.0, slot_w_mm=1.6, slot_pitch_mm=3.2)`：生成温湿度/CO2 隔热腔上下对流百叶孔阵列坐标。

### 交付物 3：`test_iot_gate.py`（目标入库 `tools/fab_gates/test_iot_gate.py`）
兼容同目录与合入后的 `../fab_cad/iot_primitives.py` 布局，至少 1 个全绿 `PASS` 夹具 + 8 个定点 `FAIL` 反例（Strapping 脚误拉、Wi-Fi 下用 ADC2、I2C 地址冲突、LDO 电流超限、FPC 弯曲半径不足、USB-C 插头开口过小/壁厚过厚、天线净空被金属侵入、温湿度传感器距热源过近无隔离）+ 原语函数单测，运行 `python3 test_iot_gate.py` 全绿。
```

---

## Track C 提示词：最小闭环标杆项目 PRD 与种子避坑账本

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 1-3 领域包 `desktop-iot`（桌面 IoT 交互终端），负责 **Track C（最小闭环标杆项目 + 种子避坑账本）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/iot-c-benchmark/`）下，严禁修改主仓文件。

### 目标
设计一个柴火创客空间 1 天工作坊内即可完成、且能一次性触发 `iot_gate.py` ≥80% 门禁的最小闭环标杆项目：**`06-desktop-env-hub`（基于 XIAO ESP32C3 + 1.3" OLED + SHT40 + EC11 的桌面环境监测与快捷控制终端）**。

### 交付物 1：`desktop-iot-benchmark-prd.md`（目标入库 `docs/benchmarks/desktop-iot-benchmark-prd.md`，参照 `../../templates/project-prd-template.md`）
必须明确：
1. **产品定位与 MVP 边界**：Seeed XIAO ESP32C3 主控 + 1.3" SH1106 I2C OLED + SHT40 温湿度传感器 + EC11 旋转编码器 + Ø12 无源蜂鸣器 + 25° 倾斜免胶水桌面壳体（3D 打印，卡扣或 4×M2.5 热熔螺母可快拆）；明确不做内置锂电池（USB-C 桌面常电，若扩展可叠加 `power-battery` 包）、不做语音/摄像头、不做多页复杂触控。
2. **使用状态与交互（4 态）**：`MONITOR 实时监测` / `MENU 旋钮切页` / `ALERT 阈警提示` / `SERVICE 开壳维护`（2 分钟内无损开壳可直插 USB-C 刷机）。
3. **关键电学与结构约束**：XIAO ESP32C3 引脚分配表（零 Strapping 冲突、零 ADC2 冲突、I2C 地址 `0x3C` 与 `0x44` 唯一）、SHT40 独立下沉隔热腔 + 上下百叶通气孔（距 ESP32 ≥ 18 mm）、USB-C 14.5×8.6 mm 阶梯沉孔（口壁厚 1.6 mm）、Wi-Fi 天线正上方 ≥ 6 mm 无金属净空、25° 倾角重心防倾倒校核。
4. **Stage 4 完整门禁命令链**：`iot_gate.py`（核心）+ `dfm_gate.py` + `budget_gate.py` + `package_gate.py`，并附 15 条 `IOT-*` 规则覆盖矩阵（≥12/15 触发）。

### 交付物 2：`seed-pitfalls.yaml`（目标入库 `knowledge/domains/desktop-iot/seed-pitfalls.yaml`，参照 `../../templates/pitfalls.yaml`）
编写 6 条创客空间桌面 IoT 终端最高频真实踩坑项（每条含 `id`, `title`, `symptom`, `root_cause`, `prevention`, `check_rule_id` 对应公共契约 ID）：
1. `IOT-PIT-001`：把按键或传感器下拉接到 ESP32-C3/S3 的 Strapping 脚，导致上电进不了主程序
2. `IOT-PIT-002`：开启 Wi-Fi 后读取 ADC2 引脚，读数直接报错或死机
3. `IOT-PIT-003`：SHT40 温湿度传感器紧贴 ESP32 与屏幕背后，实测温度长期偏高 4–6 °C
4. `IOT-PIT-004`：USB-C 只按 9×3.5 mm 金属母座开口，线缆注塑头顶在壳体上根本插不到底
5. `IOT-PIT-005`：OLED/墨水屏 FPC 排线贴着加强筋 180° 死折，装壳一压即断线黑屏
6. `IOT-PIT-006`：金属螺柱或大面积铺铜紧贴 XIAO 陶瓷天线，Wi-Fi 信号掉 20 dB 频繁断连
```
