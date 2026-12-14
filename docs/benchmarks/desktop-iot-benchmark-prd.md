# 标杆项目一页纸 PRD｜06-desktop-env-hub（桌面环境监测与快捷控制终端）

> **领域包**：`desktop-iot`（桌面 IoT 交互终端）· Wave 1 Track C 最小闭环标杆
> **目标入库路径**：`docs/benchmarks/desktop-iot-benchmark-prd.md`（本稿产出于 `tmp/iot-c-benchmark/`，由总控交叉裁决后合并）
> **复刻门槛**：普通创客空间（Bambu A1 + 焊台 + 烙铁，无需 CNC/激光/回流焊），1 天；一次性触发 `iot_gate.py` ≥80% 检查项（本设计 15/15，见 §7 覆盖矩阵）。
> **证据诚实**：本 PRD 所有数值为 `E1_datasheet`（Wiki/数据手册，待卡尺复核项已标注）或 `E2_calc`；`E3_measured` 一律留待复刻实测后回写，严禁预填。

## 1. 产品一句话与使用场景

- **项目名称**：`06-desktop-env-hub`
- **解决什么问题**：一个放桌面就能用、不折腾的小终端——实时显示室内温湿度，旋一下 EC11 切页看阈值/快捷项，越限时屏幕反白 + 蜂鸣器提醒；同时作为 `desktop-iot` 领域包的最小闭环标杆与低成本模型盲测考题（Stage 0→5 全门禁），用一个极简项目把 15 条 `IOT-*` 红线全部踩过一遍。
- **目标使用者**：创客空间会员 / 工作坊学员（1 天复刻）；后续作为领域包盲测基准项目。

## 2. 核心交互与状态机（4 态）

| 状态 | 触发条件（传感器/旋钮） | 屏幕/声音反馈 | 机械动作 | 待机功耗与噪声要求 |
|---|---|---|---|---|
| **MONITOR 实时监测**（默认） | 上电即入 | OLED 大字温湿度 + 时钟/联机状态 | 无 | 待机 ≈75 mA（Wi-Fi active）；OLED 常亮，无风扇 0 dB |
| **MENU 旋钮切页** | EC11 旋转或按下 | OLED 切页高亮当前项（阈值查看/快捷控制） | EC11 旋转翻页、按下确认/返回 | 同上 |
| **ALERT 阈警提示** | SHT40 读数越限（阈值可设） | OLED 反白闪烁 + 蜂鸣器 2 kHz 间歇音 | 无 | 蜂鸣器瞬态 ≈25 mA（5V 轨，非 3.3V LDO） |
| **SERVICE 开壳维护** | 拆下后盖 4×M2.5 | 屏幕断电/待刷机 | USB-C 直插刷机，2 分钟内无损开壳 | 0 |

**迁移规则**：MONITOR↔MENU 由 EC11（旋转=翻页、按下=确认/返回）；任意态→ALERT 由阈值越限（ALERT 蜂鸣若干拍后回落或按旋钮静音）；任意态→SERVICE 由断电 + 拆后盖（硬件操作，非软件状态）。**ALERT 不打断采样**（SHT40 周期 1 Hz 继续跑），静音不改变阈值判定。

## 3. 功能边界（做与不做）

- **本期必做（MVP）**：
  - [ ] Seeed XIAO ESP32C3 主控（2.4 GHz Wi-Fi + BLE 5.0，USB-C 常电）
  - [ ] 1.3" SH1106 128×64 I2C OLED（地址 `0x3C`，列偏移 +2）实时大字显示
  - [ ] SHT40 I2C 温湿度传感器（地址 `0x44`），1 Hz 采样 + 可设阈值
  - [ ] EC11 旋转编码器（带按压开关）实现切页 + 确认/返回
  - [ ] Ø12×9.5 mm 无源蜂鸣器（NPN 低边驱动 + 续流二极管）越限提示
  - [ ] 25° 倾斜免胶水桌面壳体（FDM 3D 打印，4×M2.5 热熔螺母快拆）
- **本期明确不做（防范围蔓延）**：
  - [ ] **不做内置锂电池**（USB-C 桌面常电；若扩展可叠加 `power-battery` 领域包，不得在本包内引入锂电安全项）
  - [ ] 不做语音 / 摄像头 / 触控屏
  - [ ] 不做多页复杂触控 / 应用市场 / 后台云平台（仅本地显示 + 可选 Wi-Fi 校时/上报）
  - [ ] 不做 PCB 定制（COTS 模块 + 飞线/洞洞板信号级焊接 + FDM 即可复刻）
  - [ ] 不做 CO2/颗粒物等额外传感器（SCD41 等属后续扩展，本 MVP 不引入 205 mA 级脉冲负载）

## 4. 物理、供电与制造工艺约束

- **整体尺寸**：≈ 64 × 52 × 48 mm（底壳 + 25° 斜面板 + 后盖三件式）；面板 STL 一律按平板落底（`Z=0`）打印姿态导出，`25°` 倾角作为装配属性（`ergonomics.panel_tilt_deg = 25`）声明，底壳配重使重心投影落于底面支撑多边形内且距边界 ≥10 mm（`IOT-ENCL-05`）。
- **供电预算（E2_calc）**：USB-C 5V 常电输入；板载 3.3V LDO 按 **500 mA** 额定（catalog E2，Wiki 另注 3V3 可抽 700 mA，Stage 2 以 Track A 卡 + XIAO 原理图核定，此处取保守值）。80% 红线 = 400 mA：
  - MCU 峰值（Wi-Fi TX 突发）≈ 350 mA（catalog E2_cad_verified）
  - 3.3V 外设峰值 ≈ 25 mA（OLED ≈20 mA + SHT40 测量脉冲 ≈3.2 mA + EC11 上拉 ≈1 mA）
  - **3.3V 峰值合计 ≈ 375 mA = 75% ≤ 80% ✓**（`IOT-PIN-04`）
  - 蜂鸣器线圈电流 ≈25 mA 走 **5V 轨**（NPN 低边开关 + 续流二极管，不计入 3.3V LDO），避免把 3.3V 预算顶到临界。
- **引脚分配表（XIAO ESP32C3，零 Strapping / 零 ADC2 模拟冲突）**：

| XIAO 脚 | ESP32-C3 GPIO | 本机功能 | 模式 / 上下拉 | 备注 |
|---|---|---|---|---|
| D4 | GPIO6 | I2C SDA | 开漏，4.7 kΩ 上拉 | OLED `0x3C` + SHT40 `0x44` |
| D5 | GPIO7 | I2C SCL | 4.7 kΩ 上拉 | 同上（单总线双设备） |
| D2 | GPIO4 | EC11 A | 输入，内部上拉 + RC 消抖 | 非 Strapping，ADC1（不用模拟） |
| D3 | GPIO5 | EC11 B | 输入，内部上拉 + RC 消抖 | ADC2_CH0，**仅数字**；Wi-Fi 下禁模拟采样 |
| D10 | GPIO10 | EC11 SW（按压） | 输入，内部上拉 + 消抖 | 单按键，无相邻按键间距问题 |
| D1 | GPIO3 | 蜂鸣器驱动 | 输出，PWM → NPN 基极 | 非 Strapping/非调试口，蜂鸣器接 5V 轨 + 续流二极管 |
| D0 / D8 / D9 | GPIO2 / 8 / 9 | 保留（无外部负载） | 内部弱上拉（`pull_up`），无下拉 | **Strapping 脚，严禁接按键/强下拉** |
| D6 / D7 | GPIO21 / 20 | 预留（UART0） | — | 保留 UART0 TX/RX 下载调试口，不接外部负载 |

  - **Strapping**：`GPIO2/8/9`（D0/D8/D9）无外部负载与下拉，在 `iot-spec.json` 中显式声明 `pull_mode: pull_up`（片上弱上拉），与 `IOT-PIN-01` 门禁一致。
  - **ADC2**：`D3=GPIO5=ADC2_CH0` 仅作 EC11 数字输入，全机零模拟采样（`IOT-PIN-02`）。
  - **I2C**：单总线 `0x3C`（OLED）与 `0x44`（SHT40）地址唯一；SDA/SCL 4.7 kΩ 上拉（2.2–10 kΩ 内）（`IOT-PIN-03`）。
  - **GPIO/下载口**：一物理引脚一外设，无复用冲突；USB 原生 D+/D-（GPIO18/19）与 UART0（D6/D7）不受强占用，USB-C 直插刷机保持可用（`IOT-PIN-05`）。
- **SHT40 热隔离（`IOT-ENCL-03`）**：SHT40 独立下沉隔热腔 + 上下对流百叶孔，**距 ESP32/屏幕热源 ≥18 mm**（红线 ≥15 mm，+3 mm 设计裕量），防自发热漂移 +3–5 °C。
- **USB-C 开口（`IOT-ENCL-01`）**：按 **14.5×8.6 mm 线缆注塑插头包络**设计，经 `usb_c_recess_spec` 单边加 0.2 mm 配合余量后外沉孔开口 **14.9×9.0 mm**（≥14.0×8.2 mm 红线），内层容纳金属母座，沉孔口壁厚 **1.6 mm ≤ 2.0 mm**，保证插头插到底。
- **天线净空（`IOT-ENCL-02`）**：板载陶瓷天线正上方与周围 **≥6 mm** 严禁金属螺钉/铜柱/大面积铺铜（红线 ≥5 mm，+1 mm 裕量）；4×M2.5 热熔螺母柱全部落在天线禁区外；可换 U.FL 外置天线贴片，外壳内预留非金属粘贴面。
- **免胶水快拆（`IOT-ENCL-04`）**：后盖 4×M2.5 热熔螺母 + 机螺钉，无胶水无超声焊，单螺丝刀 2 分钟内无损开壳（SERVICE 态）。
- **屏幕/FPC（`IOT-HMI-01/02`）**：OLED AA 29.42×14.7 mm 开窗 100% 露出，四周压边/遮黑边与 FPC 焊盘 ≥1.0 mm（设计取 1.2 mm）；FPC 出线区预留 ≥3.5 mm 让位槽，弯曲半径 R≥1.5 mm，严禁 180° 死折。
- **旋钮/按键（`IOT-HMI-03`）**：EC11 外径四周净空 ≥8 mm；单按压开关，无相邻按键中心距要求；按压行程留 0.25–0.40 mm 单边防卡死间隙。
- **声学/消抖（`IOT-HMI-04/05`）**：蜂鸣器 Ø3.0 mm 顶面出音孔与壳体开孔同轴偏差 ≤1.0 mm、开孔面积 ≥音孔面积 80%；EC11 A/B/SW 全部显式声明内部上拉 + RC 硬件消抖 + 软件消抖（`IOT-HMI-05`）。
- **制造设备**：Bambu A1（PLA 或 PETG，0.4 喷嘴 / 0.2 层高 / 3 壁，≈60–80 g）+ 焊台 + 烙铁。
- **体验红线**：待机 0 dB 静音；任何紧固件不得侵入天线 ≥6 mm 净空区；SHT40 距热源 ≥18 mm；USB-C 插头必须插到底；免胶水 2 分钟开壳。

**种子坑 → 本标杆对策**（详见 `knowledge/domains/desktop-iot/seed-pitfalls.yaml`）：

| 种子坑 | 对策 |
|---|---|
| IOT-PIT-001 Strapping 脚被拉低进下载模式 | 引脚表排除 D0/D8/D9（GPIO2/8/9），三脚全悬空、无下拉、无开机负载 |
| IOT-PIT-002 Wi-Fi 下读 ADC2 报错 | 全机零模拟采样；D3=GPIO5 只作数字输入 |
| IOT-PIT-003 SHT40 贴热源偏高温 | 独立隔热腔 + 上下百叶孔 + 距 ESP32 ≥18 mm |
| IOT-PIT-004 USB-C 只开金属母座口 | 14.5×8.6 mm 阶梯沉孔，容纳注塑头外包络 |
| IOT-PIT-005 FPC 180° 死折断线 | R≥1.5 mm 弯曲 + ≥3.5 mm 让位槽，禁贴锐边筋条 |
| IOT-PIT-006 金属柱贴陶瓷天线断连 | 天线 ≥6 mm 无金属净空，螺母柱全在天线禁区外 |

## 5. 初步硬件选型（catalog 卡以总控合并后 `catalog/desktop-iot/` 为准）

| 子系统 | 拟选型号 / SKU | catalog 核验 | 备注（电压/电流/接口） |
|---|---|---|---|
| 主控 MCU | Seeed XIAO ESP32C3（SKU 113991054） | `catalog/seeed-cots/xiao-esp32c3.yaml`（E2_cad_verified） | 5V USB-C IN / 3.3V ≤500 mA；Wi-Fi active ≈75 mA、TX 突发峰值 ≈350 mA |
| 显示屏 | 1.3" SH1106 128×64 I2C OLED | Track A `display-oled-1p3-sh1106.yaml`（E1，待卡尺复核） | AA 29.42×14.7 mm、外框 35.4×33.5 mm；`0x3C`，列偏移 +2 |
| 温湿度 | Sensirion SHT40 I2C 模块 | Track A `sensor-sht40-breakout.yaml`（E1，待复核） | `0x44`；测量脉冲 ≈3.2 mA；发热敏感需热隔离 |
| 旋钮 | ALPS EC11E 11 mm 旋转编码器（15 mm D 轴 + 按压） | `catalog/seeed-cots/ec11-rotary-encoder.yaml`（E1_wiki_only） | 5V/10 mA；D 轴插入旋钮盲孔深度 ≥5 mm（在 CAD 参数与 `iot-spec.json` 中显式声明核验） |
| 蜂鸣器 | Ø12×9.5 mm 无源蜂鸣器 | Track A `buzzer-passive-12095.yaml`（E1，待复核） | 5V 轨 ≈25 mA；NPN 低边 + 续流二极管；Ø3 mm 出音孔、7.6 mm 针距 |
| 紧固件 | M2.5×4.0 mm 黄铜热熔螺母 ×4 | Track A `fastener-m2p5-heatset-insert.yaml`（E1，待复核） | 熔孔 Ø3.6–3.8 mm、最小支柱外径 Ø7 mm、壁厚 1.6 mm |
| 反例教学件（不进 BOM） | 侧按轻触 6×6 按键接 D9、SHT40 贴屏幕背板 | Track A `switch-tact-side-6x6.yaml` 等 | 专供门禁 FAIL 反例夹具（IOT-PIT-001/003） |

## 6. Stage 1｜概念草图与系统框图（盲测时必出图，此处为文字基准）

- **结构分解**：三件式——底壳（配重 + 4×M2.5 螺母柱，螺母柱全在天线禁区外）+ 25° 斜面板（OLED 开窗 + EC11 过孔 + 蜂鸣器出音孔）+ 后盖（USB-C 14.5×8.6 mm 阶梯沉孔 + 上下百叶孔）。OLED 与 SHT40 分舱布置：屏幕在上、SHT40 在下沉隔热腔（≥18 mm 分离）。Stage 2 用 `iot_primitives.screen_bezel_spec / usb_c_recess_spec / sensor_vent_louver_spec / snap_fit_cantilever_spec` 生成开窗、沉孔、百叶与卡扣参数。
- **电源树与信号框图（文字）**：

```
USB-C 5V (VBUS) ── XIAO ESP32C3 板载稳压 ── 3.3V 轨（LDO 500 mA，预算 ≤80%）
  3.3V ── 4.7 kΩ 上拉 ── I2C SDA/SCL (D4=GPIO6 / D5=GPIO7)
      ├── OLED 1.3" SH1106（0x3C）
      └── SHT40 温湿度（0x44）
  3.3V ── EC11 A/B/SW（D2=GPIO4 / D3=GPIO5 / D10=GPIO10，内部上拉 + RC 消抖）
  5V(VBUS) ── 蜂鸣器 Ø12 ── NPN 低边开关（D1=GPIO3 PWM 驱动基极 + 续流二极管）
  Wi-Fi 2.4 GHz ── 板载陶瓷天线（≥6 mm 无金属净空；可选 U.FL 外置天线贴片）
```

## 7. Stage 4｜门禁验收命令链（硬门禁，全 PASS 才可 Stage 5）

前置：按 `projects/06-desktop-env-hub/` 建仓（`design/exports/*.stl`、`design/genome.json`、`design/iot-spec.json`、`bom.csv`、`guide/index.html`、`log/`）。`iot-spec.json` 必须含 `mcu / hmi / enclosure` 三段（字段契约见 Track B `iot_gate.py`）。

```bash
# 1) DFM：水密/严格 2-流形/法线朝外/悬垂 + 2×2 四视图
python3 tools/fab_gates/dfm_gate.py projects/06-desktop-env-hub/design/exports \
  --render projects/06-desktop-env-hub/design/exports/qa_views.png

# 2) 预算与 BOM 一致性（STL 体积 vs genome.json、bom.csv 行数学、catalog 卡存在性；PLA 密度 1.24）
python3 tools/fab_gates/budget_gate.py projects/06-desktop-env-hub --density 1.24

# 3) 桌面 IoT 领域门禁（本包核心；≥80% 检查项须被真实触发，failure_count == 0）
python3 tools/fab_gates/iot_gate.py projects/06-desktop-env-hub/design/iot-spec.json \
  --out projects/06-desktop-env-hub/log/iot_report.json

# 4) 驾驶舱链接 + 6 目录制造 ZIP 解压实测（0 断链）
python3 tools/fab_gates/package_gate.py projects/06-desktop-env-hub/guide/index.html
python3 tools/fab_gates/package_gate.py projects/06-desktop-env-hub/delivery.zip
```

**验收判据**：四条链退出码全 0；`iot_report.json` `failure_count == 0` 且无静默 PASS（缺字段必须 FAIL/WARN）；下表覆盖 ≥12/15（80%）。合并入库后另跑 `python3 scripts/validate_repo.py` 须 0 errors / 0 warnings。

**门禁覆盖矩阵（15 条公共契约 → 触发方式）**：

| 规则 ID | 标杆触发点 | 预期 |
|---|---|---|
| IOT-PIN-01 Strapping 防误拉 | 引脚表排除 D0/D8/D9（GPIO2/8/9），三脚悬空、无下拉、无开机外设 | PASS（反例：按键/下拉接 D9=GPIO9 → FAIL） |
| IOT-PIN-02 Wi-Fi 禁 ADC2 | `wifi_enabled=true`，D3=GPIO5 仅数字输入，全机零模拟采样 | PASS（反例：Wi-Fi 下读 D3 ADC2_CH0 → FAIL） |
| IOT-PIN-03 I2C 唯一 + 上拉 | 单总线 `0x3C` + `0x44` 唯一，4.7 kΩ 上拉（2.2–10 kΩ） | PASS（反例：两器件同地址或上拉缺失 → FAIL） |
| IOT-PIN-04 LDO 预算 ≤80% | 3.3V 峰值 ≈375 mA / 500 mA = 75% | PASS（反例：蜂鸣器也挂 3.3V → ≈400 mA=80% 越线） |
| IOT-PIN-05 GPIO 零冲突 + 下载口保护 | 一物理引脚一外设，USB D+/D- 与 UART0 不占用 | PASS |
| IOT-HMI-01 AA 开窗对齐 | OLED AA 29.42×14.7 mm 100% 露出 + 压边 1.2 mm ≥1.0 mm | PASS |
| IOT-HMI-02 FPC 弯曲半径 | FPC R≥1.5 mm + ≥3.5 mm 让位槽，禁 180° 死折 | PASS（反例：贴筋条 180° 死折 → FAIL） |
| IOT-HMI-03 旋钮/按键净空 | EC11 四周净空 ≥8 mm；单按压行程防卡死间隙 0.25–0.40 mm | PASS（相邻按键中心距子项 N/A，单按键） |
| IOT-HMI-04 出音孔对齐 | 蜂鸣器 Ø3 mm 孔同轴偏差 ≤1.0 mm、开孔面积 ≥80% | PASS（LED 导光子项 N/A，本机无状态 LED） |
| IOT-HMI-05 消抖与上拉声明 | EC11 A/B/SW 内部上拉 + RC 消抖 + 软件消抖显式声明 | PASS |
| IOT-ENCL-01 USB-C 注塑头让位 | 14.5×8.6 mm 阶梯沉孔，口壁厚 1.6 mm ≤2.0 mm | PASS（反例：仅按 9×3.5 mm 母座开口 → FAIL） |
| IOT-ENCL-02 天线无金属净空 | 陶瓷天线 ≥6 mm 净空，螺母柱全在禁区外 | PASS（反例：铜柱贴天线 → FAIL） |
| IOT-ENCL-03 热隔离 + 通气 | SHT40 ≥18 mm + 独立隔热腔 + 上下百叶孔 | PASS（反例：SHT40 贴屏幕背板 → FAIL） |
| IOT-ENCL-04 免胶水快拆 | 4×M2.5 热熔螺母 + 机螺钉，无胶水 | PASS |
| IOT-ENCL-05 倾角 + 防倾倒 | 面板 25°（15°–45° 内）+ 重心投影距底边 ≥10 mm | PASS |

**触发 15/15 = 100%**；HMI-03 的「相邻按键中心距」与 HMI-04 的「LED 导光」两个子检查项因本机单按键、无状态 LED 而 N/A，但对应规则本身均仍有真实触发点，不影响整体触发计数。保底要求 12/15 = 80% 亦远满足。

## 8. 复刻时间预算与成本（1 天）

- **上午**：领料 + PRD 签核 + 参数化 CAD（`iot_primitives`）+ 启动 A1 打印壳体（≈2.5–3.5 h）。
- **下午**：模块飞线焊接（I2C 总线 / EC11 / 蜂鸣器 NPN）+ 装配 + 固件烧录（MONITOR/MENU/ALERT 三态跑通）+ Stage 4 门禁链 + 驾驶舱 + 制造 ZIP。
- **BOM 预算**：≈¥90–130（E2 估算，以 `bom.csv` 实价为准）；打印 ≈60–80 g PLA/PETG。

## 9. 人类签核（Gate 0 & Gate 1）

- [ ] **PRD 签核**：目标、4 态状态机、尺寸/供电与工艺边界已确认。
- [ ] **概念草图签核**：外观形态、分件装配思路与器件选型已确认，批准进入 Stage 2–4 代码化设计与门禁校验。
- **签核日期**：`YYYY-MM-DD`
