# desktop-iot 领域工程红线（Desktop IoT Interactive Terminal Domain Pack · Wave 1-3 · Track A）

> 目标入库路径：`knowledge/domains/desktop-iot/rules.md`。编号前缀为三路公共契约，**严禁擅自更改**。
> 本包为 Wave 1-3 领域包 `desktop-iot`（桌面 IoT 交互终端）的工程知识红线部分，与 `catalog/desktop-iot/*.yaml` 下 8 张新增 COTS 器件卡配套（Track A 交付物 2）。

- **适用范围**：以 XIAO ESP32C3 / ESP32S3 类 Wi-Fi 主控为核心，带屏（OLED / 墨水屏）、旋钮、侧按键、LED、蜂鸣器、温湿度 / CO₂ 传感器，装在 3D 打印外壳里、由 USB-C 供电的桌面交互终端。
- **关联资产**：
  - COTS 器件卡（同包，8 张，目标入库 `catalog/desktop-iot/`）：`display-oled-1p3-sh1106`、`display-epaper-2p9-ssd1680`、`sensor-sht40-breakout`、`sensor-scd41-co2`、`switch-tact-side-6x6`、`connector-usb-c-cable-overmold`、`buzzer-passive-12095`、`fastener-m2p5-heatset-insert`
  - 已有主仓器件卡（`catalog/seeed-cots/`，本包不重复）：`xiao-esp32c3.yaml`、`xiao-esp32s3.yaml`、`grove-oled-0p96-ssd1315.yaml`、`ec11-rotary-encoder.yaml`、`switch-tact-6x6.yaml`
  - 主仓器件卡规范：`scripts/validate_catalog.py`、`catalog/seeed-cots/RESEARCH-PROTOCOL.md`
- **单位与坐标系**：`mm`、`g`、`mA`、`V`、`Ω`、`dB`、`°C`，右手 Z 轴朝上，外壳底面为 Z=0。
- **证据等级（诚实声明）**：**本包 15 条规则与 8 张器件卡一律为 `E1_wiki_only`**——阈值来自原厂 Wiki / 数据手册文字与行业通行设计惯例，**未做任何实物卡尺复测或装机验证，严禁标注或推断为 `E3_physical_verified`**。凡涉及具体模块的玻璃外廓、孔位、引脚间距，入库字段均写明「待卡尺复核」；按 RESEARCH-PROTOCOL，`E1_wiki_only` 的器件只能做开放式 / 可调公差支架，不得直接出紧配腔体。
- **阈值来源标记**：`◆` 行业通行设计惯例（工程经验值，非数据手册直证）｜`★` 原厂文档 / 规范直证。
- **机器校验约定**：每条规则给出可直接写入 Python `if` 语句的硬阈值表达式；门禁脚本建议命名 `iot_gate.py`，输入为网表 / BOM / 引脚分配表与结构 CAD 导出的 JSON 字段，见各规则的 `if` 代码块。

---

## 0. 硬规则速查总表（15 条）

| 规则 ID | 类别 | 硬阈值（摘要） | 证据等级 |
|---|---|---:|---|
| `IOT-PIN-01` | 电气 / 引脚 | Strapping 脚复位瞬间电平必须等于启动所需电平：C3 `D9(GPIO9)=高`、`D8(GPIO8)≠低`；S3 `D2(GPIO3)` 不外加强上/下拉 | E1_wiki_only |
| `IOT-PIN-02` | 电气 / 引脚 | Wi-Fi 工作时模拟输入只能接 ADC1；C3 仅 `D0–D2`，S3 为 `D0–D5`；`D3(A3)` 在 C3 上禁做模拟 | E1_wiki_only |
| `IOT-PIN-03` | 电气 / 总线 | 同一 I²C 总线 7-bit 地址唯一；上拉等效电阻 `2.2 kΩ ≤ Rp ≤ 10 kΩ` | E1_wiki_only |
| `IOT-PIN-04` | 电气 / 电源 | 峰值电流总和 `ΣI_peak ≤ 0.8 × I_LDO_rated` | E1_wiki_only |
| `IOT-PIN-05` | 电气 / 引脚 | 每个引脚仅一个功能；UART0 下载 / 日志脚保留；USB D+/D− 串 22–33 Ω | E1_wiki_only |
| `IOT-HMI-01` | 结构 / 显示 | 开窗 `≥ 可视区 + 2×0.2 mm` 且 `≤ 玻璃外廓 − 2×1.0 mm`（压边 ≥1.0 mm） | E1_wiki_only |
| `IOT-HMI-02` | 结构 / 显示 | FPC 弯曲半径 `R ≥ 1.5 mm`；距连接器 / 补强板 `≥3.0 mm` 内不得起弯 | E1_wiki_only |
| `IOT-HMI-03` | 结构 / 人机 | 旋钮净空 `≥8.0 mm`；按键中心距 `≥12.0 mm`；键帽单边间隙 `0.25–0.40 mm` | E1_wiki_only |
| `IOT-HMI-04` | 结构 / 人机 | LED 导光柱壁厚 `≤1.2 mm`；蜂鸣器出音孔同心偏差 `≤1.0 mm`、开口面积 `≥80%` | E1_wiki_only |
| `IOT-HMI-05` | 电气 / 固件 | 按键必须上拉（开关接 GND）并声明消抖 `10–100 ms` | E1_wiki_only |
| `IOT-ENCL-01` | 结构 / 外壳 | USB-C 插头让位开口 `≥14.0 × 8.2 mm`；母座前端到外壳外壁 `≤2.0 mm` | E1_wiki_only |
| `IOT-ENCL-02` | 结构 / 射频 | 天线区到任何金属件净空 `≥5.0 mm` | E1_wiki_only |
| `IOT-ENCL-03` | 结构 / 传感 | 温湿度 / CO₂ 传感器距热源 `≥15.0 mm`，或置于独立隔热通气腔 | E1_wiki_only |
| `IOT-ENCL-04` | 结构 / 装配 | 禁胶水；卡扣 `L/t ≥ 5` 且倒扣 `0.6–1.2 mm`，或 M2.5 / M3 热熔螺母 | E1_wiki_only |
| `IOT-ENCL-05` | 结构 / 稳定 | 屏面倾角 `15°–45°`；重心投影到底边 `≥10.0 mm` | E1_wiki_only |

---

## 1. 电气与引脚红线（`IOT-PIN-01` ~ `IOT-PIN-05`）

### `IOT-PIN-01`｜Strapping 脚防误拉：复位瞬间被拉错电平就进不了程序或烧不了录

- **规则 ID**：`IOT-PIN-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # strapping 表：引脚 -> 复位释放瞬间必须满足的条件
  STRAP = {
      "xiao-esp32c3": {  # D9/D8/D0/D10 = GPIO9/GPIO8/GPIO2/GPIO10
          "D9":  "must_be_high",      # 内部弱上拉 + 板载 BOOT 键；拉低 = 进下载模式
          "D8":  "must_not_be_low",   # GPIO8=0 且 GPIO9=0 为非法组合；拉低会挡住下载模式
          "D0":  "prefer_pullup",     # GPIO2 不决定启动模式，但原厂建议上拉防毛刺
          "D10": "no_external_bias",  # 仅选择 JTAG 信号源，默认浮空
      },
      "xiao-esp32s3": {   # 排针上唯一 strapping 脚：D2 = GPIO3
          "D2": "no_external_bias",   # 仅选择复位后 JTAG 信号源
      },
  }
  for pin, req in STRAP[board].items():
      net = netlist.pin_to_net(pin)
      if req == "must_be_high" and net.has_path_to_gnd_at_reset(ohms=10000):
          raise GateFail(f"IOT-PIN-01: {board} {pin} 复位瞬间可被拉低，将进入下载模式")
      if req == "must_not_be_low" and net.has_path_to_gnd_at_reset(ohms=10000):
          raise GateFail(f"IOT-PIN-01: {board} {pin} 复位瞬间被拉低，阻断下载模式")
      if req in ("no_external_bias",) and net.has_external_pullup_or_pulldown(ohms=100000):
          raise GateFail(f"IOT-PIN-01: {board} {pin} 为 strapping 脚，禁止外加上下拉")
      if req == "prefer_pullup" and net.has_path_to_gnd_at_reset(ohms=10000):
          gate.warn(f"IOT-PIN-01: {board} {pin} 复位瞬间被外部电路拉低，原厂建议保持高电平")
  ```
- **物理机理**：ESP32 在复位释放的瞬间会采样若干「strapping 脚」的电平并锁存，用来决定启动模式、ROM 日志、JTAG 信号来源等；锁存之后这些脚才恢复为普通 GPIO<sup>★</sup>。所以一块板「接线在运行时完全正确」仍可能开不了机：只要外设在复位那几毫秒把 strapping 脚拉到了错误电平，芯片就去错了模式。ESP32-C3 的启动模式由 GPIO2 / GPIO8 / GPIO9 共同决定，正常 SPI 启动要求 GPIO9 = 1（内部弱上拉），下载模式要求 GPIO8 = 1 且 GPIO9 = 0<sup>★</sup>；ESP32-S3 的 strapping 脚是 GPIO0 / GPIO3 / GPIO45 / GPIO46<sup>★</sup>，XIAO ESP32S3 只把 GPIO3 引到了排针（D2）。
- **典型创客踩坑反例**：把按键或分压电阻接在 XIAO ESP32C3 的 D9（GPIO9）与 GND 之间且没有上拉——上电时 GPIO9 被拉低，板子一直停在 `waiting for download`，按复位也没用；或在 D8（GPIO8）接了开机即导通的负载把电平拉低，结果想手动进下载模式也进不去；用万用表量「运行时是 3.3 V」来证明接线无误，是最常见的误判。

#### 附表 A｜Seeed XIAO ESP32C3 `D0–D10` 引脚避坑速查（E1_wiki_only）

| XIAO 引脚 | 芯片 GPIO | 丝印功能 | 复位时 strapping 状态 | 避坑结论 |
|---|---|---|---|---|
| D0 | GPIO2 | A0 / ADC1_CH2 | strapping 脚，默认浮空；不决定启动模式，原厂建议上拉防毛刺 | 可做模拟输入，但外部分压不得在复位瞬间把它拉到 GND；模拟优先用 D1 / D2 |
| D1 | GPIO3 | A1 / ADC1_CH3 | 普通 IO | **模拟输入首选** |
| D2 | GPIO4 | A2 / ADC1_CH4 / JTAG MTMS | 普通 IO | 模拟输入次选 |
| D3 | GPIO5 | A3 / ADC2_CH0 / JTAG MTDI | 普通 IO，但属于 **ADC2** | **联网时禁做模拟输入**（见 `IOT-PIN-02`） |
| D4 | GPIO6 | SDA | 普通 IO | 默认 I²C 数据 |
| D5 | GPIO7 | SCL | 普通 IO | 默认 I²C 时钟 |
| D6 | GPIO21 | TX（UART0） | 普通 IO | 串口日志 / 下载占用（见 `IOT-PIN-05`） |
| D7 | GPIO20 | RX（UART0） | 普通 IO | 串口日志 / 下载占用（见 `IOT-PIN-05`） |
| D8 | GPIO8 | SCK | strapping 脚，默认浮空；还决定 ROM 日志是否打印 | **复位时不得为低**；不要接开机即导通的负载 |
| D9 | GPIO9 | MISO | strapping 脚，内部弱上拉；板载 BOOT 键 | **复位时必须为高**：禁止下拉、禁止并大电容 |
| D10 | GPIO10 | MOSI | strapping 脚（仅选择 JTAG 信号源），默认浮空 | 按普通 IO 使用，不外加上下拉 |

### `IOT-PIN-02`｜Wi-Fi 占用 ADC2：联网的板子模拟输入只能用 ADC1

- **规则 ID**：`IOT-PIN-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  ADC1_PINS = {  # 7-bit ADC 通道归属，Wi-Fi 开启时仅这些脚可做模拟输入
      "xiao-esp32c3": {"D0", "D1", "D2"},                       # GPIO2/3/4 = ADC1_CH2/3/4
      "xiao-esp32s3": {"D0", "D1", "D2", "D3", "D4", "D5"},      # GPIO1–6 = ADC1_CH0–5
  }
  for net in netlist.nets(role="analog_in"):
      pin = netlist.mc_pin_of(net)
      if wifi_enabled and pin not in ADC1_PINS[board]:
          raise GateFail(f"IOT-PIN-02: {board} {pin} 不是 ADC1 脚，Wi-Fi 工作时无法读取模拟量")
  # I²C 复用脚做模拟输入时，同一引脚不得再挂 I²C 总线
  if wifi_enabled and pin in {"D4", "D5"} and pin in i2c_bus_pins:
      raise GateFail("IOT-PIN-02: D4/D5 已作 I2C，不能再分配为模拟输入")
  ```
- **物理机理**：ESP32 的 SAR ADC 分 ADC1 与 ADC2 两部分，Wi-Fi 驱动在工作时占用 ADC2，应用只能在 Wi-Fi 驱动未启动时使用 ADC2<sup>★</sup>。ESP32-C3 只有一个 ADC（ADC1，对应 GPIO0–GPIO4）；ESP32-S3 的 ADC1 对应 GPIO1–GPIO10、ADC2 对应 GPIO11–GPIO20<sup>★</sup>。落到 XIAO 板上：ESP32C3 的 `D0–D2`（A0–A2）是 ADC1，`D3`（A3，GPIO5 = ADC2_CH0）不是<sup>★</sup>；ESP32S3 的 `D0–D5` 均在 ADC1 范围内<sup>★</sup>。
- **典型创客踩坑反例**：在 XIAO ESP32C3 上按「A0–A3 都能读」的印象把光敏电阻分压接到 D3（A3），不联网时读数正常，一连 Wi-Fi 读数就恒为 0 或乱跳；或照搬 ESP32 DevKit 教程，把电位器接在 GPIO25 / 26 / 27 等 ADC2 脚上，联网后 `analogRead` 失败。

#### 附表 B｜Seeed XIAO ESP32S3 `D0–D10` 引脚避坑速查（E1_wiki_only）

| XIAO 引脚 | 芯片 GPIO | 丝印功能 | 复位时 strapping 状态 | 避坑结论 |
|---|---|---|---|---|
| D0 | GPIO1 | A0 / ADC1_CH0 | 普通 IO | **模拟输入首选** |
| D1 | GPIO2 | A1 / ADC1_CH1 | 普通 IO | 模拟输入可用 |
| D2 | GPIO3 | A2 / ADC1_CH2 | **strapping 脚**（仅选择复位后 JTAG 信号来源），默认浮空 | 可做模拟输入；不外加上下拉电阻 |
| D3 | GPIO4 | A3 / ADC1_CH3 | 普通 IO | 模拟输入可用 |
| D4 | GPIO5 | SDA（芯片侧 ADC1_CH4） | 普通 IO | 默认 I²C 数据；做了 I²C 就不要再当模拟脚 |
| D5 | GPIO6 | SCL（芯片侧 ADC1_CH5） | 普通 IO | 默认 I²C 时钟；做了 I²C 就不要再当模拟脚 |
| D6 | GPIO43 | TX（UART0） | 普通 IO | 串口日志 / 下载占用（见 `IOT-PIN-05`） |
| D7 | GPIO44 | RX（UART0） | 普通 IO | 串口日志 / 下载占用（见 `IOT-PIN-05`） |
| D8 | GPIO7 | 数字 GPIO（芯片侧 ADC1_CH6） | 普通 IO | 按数字口使用 |
| D9 | GPIO8 | 数字 GPIO（芯片侧 ADC1_CH7） | 普通 IO | 按数字口使用 |
| D10 | GPIO9 | 数字 GPIO（芯片侧 ADC1_CH8） | 普通 IO | 按数字口使用 |

> 备注：XIAO ESP32S3 的 BOOT 键接 GPIO0，GPIO45 / GPIO46 未引到排针，所以排针上不存在「拉低就进下载模式」的脚；但这不改变「D2 是 strapping 脚、不外加上下拉」的结论<sup>★</sup>。

### `IOT-PIN-03`｜I²C 地址必须唯一，上拉等效电阻 2.2–10 kΩ

- **规则 ID**：`IOT-PIN-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 1) 同一条总线上的 7-bit 地址必须两两不同（除非器件有地址选择脚且已配置成不同值）
  addrs = [d.i2c_7bit_addr for d in bom.devices_on(i2c_bus="i2c0")]
  if len(addrs) != len(set(addrs)):
      raise GateFail(f"IOT-PIN-03: I2C 地址冲突: {[hex(a) for a in addrs]}")
  # 2) 板上 + 模块上的上拉电阻并联后，等效值必须落在 2.2k–10k
  rp_eq = 1.0 / sum(1.0 / r for r in bom.i2c_pullup_ohms(bus="i2c0"))   # 无上拉时为无穷大 → FAIL
  if not (2200 <= rp_eq <= 10000):
      raise GateFail(f"IOT-PIN-03: I2C 等效上拉 {rp_eq:.0f} Ω 不在 2.2k–10k 区间")
  # 3) 总线电容上限 400 pF（I²C 规范），估算 0.1 pF/mm 线缆 + 每个器件 10 pF
  if 0.1 * cable_len_mm + 10 * len(addrs) > 400:
      raise GateFail("IOT-PIN-03: I2C 总线电容估算超过 400 pF")
  ```
- **物理机理**：I²C 是开漏总线，靠上拉电阻把 SDA / SCL 拉回高电平，上升时间由 `Rp × C_bus` 决定：上拉太弱（等效阻值偏大）上升沿变缓，高速时读不到数据；上拉太强（多个模块各自带 4.7 kΩ / 10 kΩ 并联后等效值很小）器件拉低时电流超标、低电平抬高。把各模块的上拉电阻并联后控制在 2.2–10 kΩ 是通行取值<sup>◆</sup>。地址方面，每条总线上的 7-bit 地址必须唯一，两个同地址器件会同时应答、互相干扰<sup>★</sup>。
- **典型创客踩坑反例**：0.96" OLED 和 1.3" OLED 默认都是 `0x3C`，想接两块屏却接在同一条总线上，结果两块都花屏或都不亮；买了带 10 kΩ 上拉的转接板 ×4 再加主控自带的 10 kΩ，等效只剩 2 kΩ，通信偶发出错；SHT40（`0x44`）与 SCD41（`0x62`）同总线没问题，但又并了一块地址相同的第二只 SHT40 就扫不到。

### `IOT-PIN-04`｜3.3 V LDO 电流预算：峰值总和不得超过额定值的 80%

- **规则 ID**：`IOT-PIN-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 按各器件「峰值电流」求和，而不是按平均值
  i_peak_sum = sum(d.peak_current_ma for d in bom.devices_on(rail="3V3"))
  if i_peak_sum > 0.8 * ldo.rated_current_ma:
      raise GateFail(f"IOT-PIN-04: 3V3 峰值 {i_peak_sum} mA > 0.8×{ldo.rated_current_ma} mA")
  # 平均电流也不能超过额定（用于温升校核）
  if sum(d.avg_current_ma for d in bom.devices_on(rail="3V3")) > ldo.rated_current_ma:
      raise GateFail("IOT-PIN-04: 3V3 平均电流超过 LDO 额定")
  ```
- **物理机理**：LDO 的额定电流是在特定压差与散热条件下给出的，实际可用电流随输入输出压差和环境温度下降，因此负载只用到额定的 80%<sup>◆</sup>。预算要按「峰值相加」：Wi-Fi 发射是突发大电流（XIAO ESP32C3 / S3 器件卡记为 350 mA 峰值），SCD41 在 3.3 V 下峰值电流最大 205 mA<sup>★</sup>，两者叠加再加上屏幕、蜂鸣器，很容易超过开发板 onboard 3.3 V 稳压器的输出能力。按主仓 XIAO 器件卡，3.3 V 输出上限为 500 mA，其 80% 只有 400 mA——单是一只 XIAO 的峰值就已占满，SCD41 不能从 XIAO 的 3V3 引脚取电。
- **典型创客踩坑反例**：把 SCD41 的 VDD 接到 XIAO 的 3V3 引脚，CO₂ 每次测量时板子重启或 Wi-Fi 掉线；或只看「平均 15 mA」觉得余量很大，忽略了 205 mA 的测量峰值；用 3.3 V LDO 同时带 ESP32 + 墨水屏 + 蜂鸣器，刷新屏幕时蜂鸣器变调。

### `IOT-PIN-05`｜GPIO 零冲突与下载口保护

- **规则 ID**：`IOT-PIN-05`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 1) 每个引脚只能分配给一个功能
  owners = collections.defaultdict(list)
  for f in pin_assignments:
      owners[f.pin].append(f.function)
  for pin, funcs in owners.items():
      if len(funcs) > 1:
          raise GateFail(f"IOT-PIN-05: {pin} 被重复分配: {funcs}")
  # 2) 使用 UART 下载 / 串口日志时，UART0 的 TX/RX 不得挪作他用
  if uses_uart0 and (owners[board.uart0_tx] or owners[board.uart0_rx]):
      raise GateFail("IOT-PIN-05: UART0 TX/RX 与其他功能冲突")
  # 3) 自绘 ESP32-C3/S3 板：USB D+/D- 必须串 22–33 Ω
  if custom_esp_board:
      for net in ("USB_D+", "USB_D-"):
          if not netlist.has_series_resistor(net, ohms_range=(22, 33)):
              raise GateFail(f"IOT-PIN-05: {net} 缺少 22–33 Ω 串联电阻")
  ```
- **物理机理**：一个 GPIO 同一时刻只能承担一个外设功能，重复分配在编译期往往不报错，运行时表现为「两个功能都不正常」。UART0 的 TX / RX 是芯片 ROM 下载与启动日志的默认通道，若被其他外设占用，就失去了最基本的排错与烧录手段。USB D+/D− 上串联小电阻是原厂给出的抗干扰 / 阻尼建议，初始值可取 22 Ω 或 33 Ω<sup>★</sup>。
- **典型创客踩坑反例**：把蜂鸣器接到 D6（TX），开机日志里全是杂音，之后想串口烧录也失败；引脚表里同一个 D8 既写了「LED」又写了「按键编码器」,装配完两个都不响应；自己画 XIAO 载板时把 USB 走线拉得很长又不串电阻，枚举时好时坏。

---

## 2. 人机界面红线（`IOT-HMI-01` ~ `IOT-HMI-05`）

### `IOT-HMI-01`｜屏幕开窗对齐可视区，压边 ≥1.0 mm

- **规则 ID**：`IOT-HMI-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  OPEN_MARGIN = 0.2   # 开窗每边至少比可视区大 0.2 mm（公差余量）
  BEZEL_MIN  = 1.0    # 压边（面板遮住玻璃非显示区的宽度）每边至少 1.0 mm
  if open_w < aa_w + 2 * OPEN_MARGIN or open_h < aa_h + 2 * OPEN_MARGIN:
      raise GateFail("IOT-HMI-01: 开窗小于可视区，显示内容被裁切")
  if open_w > glass_w - 2 * BEZEL_MIN or open_h > glass_h - 2 * BEZEL_MIN:
      raise GateFail("IOT-HMI-01: 压边 <1.0 mm，面板遮不住玻璃边缘")
  # 开窗中心与可视区中心的对齐误差（含装配公差）
  if abs(open_cx - aa_cx) + tol_pos > (open_w - aa_w) / 2 - OPEN_MARGIN:
      raise GateFail("IOT-HMI-01: 开窗与可视区对齐误差超出余量")
  if abs(open_cy - aa_cy) + tol_pos > (open_h - aa_h) / 2 - OPEN_MARGIN:
      raise GateFail("IOT-HMI-01: 开窗与可视区对齐误差超出余量")
  ```
- **物理机理**：面板开窗是「可见」与「遮丑」之间的折中：开窗比可视区（AA，Active Area）小，就会把最外圈的像素裁掉；开窗大到玻璃边缘以外，就会露出玻璃的黑边、排线粘接区和缝隙。FDM 打印件孔位有 ±0.2–0.3 mm 量级的误差，屏幕在腔体里也会晃动，所以开窗每边比 AA 放大 ≥0.2 mm、同时每边压住玻璃非显示区 ≥1.0 mm<sup>◆</sup>。这要求玻璃外廓比可视区每边至少宽 1.2 mm。
- **典型创客踩坑反例**：按「29.42 × 14.7 mm」的 1.3" OLED 可视区开了 29.4 × 14.7 的窗，装上后发现四边各被吃掉一列像素；或者为了让屏幕好装把窗开到 33 × 18 mm，结果玻璃黑边和排线胶全露在外面。2.9" 墨水屏可视区 66.896 × 29.056 mm、外廓 79 × 36.7 mm<sup>★</sup>，左右余量 6 mm 左右，开窗可以放宽，但上下只有约 3.8 mm 余量，压边仍然不能少于 1.0 mm。

### `IOT-HMI-02`｜FPC 弯曲半径 R ≥ 1.5 mm，连接器旁 ≥3.0 mm 让位

- **规则 ID**：`IOT-HMI-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  R_MIN        = 1.5   # mm，FPC 任何位置的最小弯曲半径
  RELIEF_MIN   = 3.0   # mm，连接器 / 补强板端部起，不得起弯的直段长度
  for seg in fpc_path.segments():
      if seg.is_bend and seg.radius_mm < R_MIN:
          raise GateFail(f"IOT-HMI-02: FPC 弯曲半径 {seg.radius_mm} mm < 1.5 mm")
      if seg.is_bend and seg.start_distance_from_connector_mm < RELIEF_MIN:
          raise GateFail("IOT-HMI-02: FPC 在连接器/补强板 3.0 mm 内起弯")
  # 外壳在该直段区域不得有凸起 / 螺柱侵入
  if enclosure.solid_intersects(cylinder_along(fpc_straight_zone, height=RELIEF_MIN)):
      raise GateFail("IOT-HMI-02: 外壳未给 FPC 预留 ≥3.0 mm 直段让位")
  ```
- **物理机理**：FPC 是在聚酰亚胺基材上蚀刻铜箔做成的，铜箔很薄，反复弯折或半径过小时会疲劳开裂；排线根部通常贴有一段补强板（stiffener），补强板端部是刚度突变点，在这里弯折最容易折断铜箔。单次装配的静态弯折半径取 ≥1.5 mm、连接器附近留 ≥3.0 mm 直段，是业内通行的做法<sup>◆</sup>。
- **典型创客踩坑反例**：把 2.9" 墨水屏平贴在面板背面，FPC 一出 24 pin 连接器就立刻 90° 折回去插转接板，装完屏幕亮线；或者腔体深度算得刚好，只能把 FPC 硬压成直角才合得上盖。

### `IOT-HMI-03`｜旋钮净空 ≥8.0 mm，按键中心距 ≥12.0 mm，键帽间隙 0.25–0.40 mm

- **规则 ID**：`IOT-HMI-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  KNOB_CLEAR_MIN, KEY_PITCH_MIN = 8.0, 12.0
  GAP_LO, GAP_HI = 0.25, 0.40
  # 1) 旋钮外缘到最近障碍（侧壁 / 其他旋钮 / 屏幕）的距离
  for knob in enclosure.knobs:
      d = enclosure.min_distance_from_circle(knob.center, knob.radius)
      if d < KNOB_CLEAR_MIN:
          raise GateFail(f"IOT-HMI-03: 旋钮 {knob.ref} 净空 {d:.1f} mm < 8.0 mm")
  # 2) 相邻按键中心距
  for a, b in itertools.combinations(enclosure.keys, 2):
      if math.dist(a.center, b.center) < KEY_PITCH_MIN:
          raise GateFail("IOT-HMI-03: 按键中心距 < 12.0 mm")
  # 3) 键帽与面板开孔的单边间隙
  for k in enclosure.keys:
      gap = (k.hole_w - k.cap_w) / 2
      if not (GAP_LO <= gap <= GAP_HI):
          raise GateFail(f"IOT-HMI-03: 键帽 {k.ref} 单边间隙 {gap:.2f} mm 不在 0.25–0.40 mm")
  ```
- **物理机理**：旋钮需要手指捏住旋转，旋钮外缘到侧壁或其他控件之间要留出一指宽度的操作空间，8 mm 是不夹手指的下限<sup>◆</sup>。相邻按键的中心距决定会不会「按一个带响一个」，12 mm 大约对应 6×6 mm 侧按键加两侧间隙后的最小排布<sup>◆</sup>。键帽与面板开孔的间隙过小会因打印收缩卡死，过大则键帽歪斜、侧边漏光，FDM 件取 0.25–0.40 mm<sup>◆</sup>。
- **典型创客踩坑反例**：旋钮紧贴侧壁装，手指伸不进去只能用指甲拧；三颗按键排成一排间距 8 mm，戴手套无法单按；键帽按 6.0 mm 开 6.0 mm 的孔，装上后按不下去，扩孔到 6.5 mm 后键帽左右晃动并卡住。

### `IOT-HMI-04`｜LED 导光柱壁厚 ≤1.2 mm，蜂鸣器出音孔对齐（偏差 ≤1.0 mm、面积 ≥80%）

- **规则 ID**：`IOT-HMI-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  LIGHTPIPE_WALL_MAX = 1.2    # mm
  HOLE_OFFSET_MAX    = 1.0    # mm，出音孔中心与蜂鸣器出音口中心的偏差
  HOLE_AREA_RATIO    = 0.80   # 出音孔开口总面积 / 蜂鸣器出音口面积
  for lp in enclosure.lightpipes:
      if lp.wall_mm > LIGHTPIPE_WALL_MAX:
          raise GateFail(f"IOT-HMI-04: 导光柱壁厚 {lp.wall_mm} mm > 1.2 mm")
      if lp.wall_mm < 0.8:
          gate.warn("IOT-HMI-04: 导光柱壁厚 <0.8 mm，FDM 打印易透光 / 易断")
  for bz in enclosure.buzzers:
      off = math.dist(bz.sound_outlet_center, bz.panel_hole_center)
      if off > HOLE_OFFSET_MAX:
          raise GateFail(f"IOT-HMI-04: 出音孔偏差 {off:.2f} mm > 1.0 mm")
      ratio = bz.panel_hole_open_area / bz.sound_outlet_area
      if ratio < HOLE_AREA_RATIO:
          raise GateFail("IOT-HMI-04: 出音孔开口面积 <80%")
  ```
- **物理机理**：导光柱靠 PMMA / 树脂内壁全反射把 LED 的光送到面板，壁太厚会让一部分光在柱体内散射漏出，面板上出现光晕，壁太薄又难打印，取 ≤1.2 mm<sup>◆</sup>。蜂鸣器是靠正面出音口向外辐射声音，面板开孔与出音口错位或开口面积不足，声音会被面板挡住、声压级明显下降，同时对准还能避免形成啸叫的驻波<sup>◆</sup>。
- **典型创客踩坑反例**：把 LED 直接贴在面板背面，面板是 2 mm 厚的 PLA，结果指示灯只在很小的角度可见、周围一片暗红；面板开了一个 Ø1 mm 的孔对 Ø12 mm 蜂鸣器，声音比裸装小了一半。

### `IOT-HMI-05`｜按键触点上拉 + 消抖声明

- **规则 ID**：`IOT-HMI-05`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  DEBOUNCE_MIN, DEBOUNCE_MAX = 10, 100   # ms
  for k in firmware_inputs(kind="tact_switch"):
      if k.pull not in ("up_internal", "up_external"):
          raise GateFail(f"IOT-HMI-05: 按键 {k.ref} 未使用上拉，断开时引脚浮空")
      if k.active_level != "low":
          raise GateFail(f"IOT-HMI-05: 按键 {k.ref} 应为开关接 GND、低电平有效")
      if k.debounce_ms is None or not (DEBOUNCE_MIN <= k.debounce_ms <= DEBOUNCE_MAX):
          raise GateFail(f"IOT-HMI-05: 按键 {k.ref} 未声明 10–100 ms 消抖")
  ```
- **物理机理**：机械触点闭合时会在几毫秒内弹跳多次，若不做消抖，一次按压会被识别成多次；若输入脚没有上拉，触点断开时引脚处于高阻态，会被周围的 Wi-Fi 射频与开关电源噪声随机触发。用上拉电阻 + 开关接 GND、再在固件里声明消抖时间，是最稳妥的做法<sup>◆</sup>。
- **典型创客踩坑反例**：把按键接在 3V3 与 GPIO 之间且不接下拉，没按的时候 Wi-Fi 一发包就触发一次；或按钮逻辑里直接读电平，按一下屏幕跳了三页。

---

## 3. 外壳红线（`IOT-ENCL-01` ~ `IOT-ENCL-05`）

### `IOT-ENCL-01`｜USB-C 注塑插头让位开口 ≥14.0 × 8.2 mm，母座前端到外壳外壁 ≤2.0 mm

- **规则 ID**：`IOT-ENCL-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  OPEN_W_MIN, OPEN_H_MIN = 14.0, 8.2   # mm，外壳上供 USB-C 插头让位的开口
  WALL_MAX = 2.0                       # mm，沉孔壁厚（母座前端面到外壳外壁）
  if usb_open_w < OPEN_W_MIN or usb_open_h < OPEN_H_MIN:
      raise GateFail("IOT-ENCL-01: USB-C 插头让位开口 < 14.0×8.2 mm")
  if wall_between_receptacle_face_and_outer_wall > WALL_MAX:
      raise GateFail("IOT-ENCL-01: 母座到外壳外壁 > 2.0 mm，插头插不到底")
  ```
- **物理机理**：USB Type-C 插头的金属壳之外还有一圈注塑外包络（overmold），USB-IF 规范给出的外包络上限是宽 12.35 mm × 高 6.5 mm<sup>★</sup>，2023 年的规范修订又放宽到 12.85 × 7.0 mm<sup>★</sup>；外包络从插头尖端算起至少在 6.51 mm 之外才开始<sup>◆</sup>。外壳开口若小于外包络，插头会被外壳挡住插不到底，出现「能充电但传不了数据」的间歇故障；开口取 14.0 × 8.2 mm 是对放宽后上限再加约 1 mm 的打印公差<sup>◆</sup>。母座缩在外壳里面太深同样会让插头插不到底，因此母座前端到外壁控制在 2.0 mm 以内<sup>◆</sup>。
- **典型创客踩坑反例**：按 XIAO 板载 USB-C 母座的外廓开了 11 × 6 mm 的孔，用 Apple 细线能插，用 Anker 线插不到底，串口反复断连；或者把 XIAO 往壳体里缩了 3 mm，插上后只露出 1 mm，稍微碰一下就掉。

### `IOT-ENCL-02`｜2.4 GHz 天线 ≥5.0 mm 无金属净空

- **规则 ID**：`IOT-ENCL-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  ANT_CLEAR_MIN = 5.0   # mm，天线区到任何金属件的最近距离
  antenna = pcb.antenna_region(board="xiao")          # XIAO 板端天线所在矩形
  for part in assembly.metal_parts():                  # 螺钉、热熔螺母、电池、铜箔、屏蔽罩、金属支架
      d = part.min_distance_to(antenna)
      if d < ANT_CLEAR_MIN:
          raise GateFail(f"IOT-ENCL-02: {part.ref} 距天线 {d:.1f} mm < 5.0 mm")
  if enclosure.material(antenna_projection).is_metal:
      raise GateFail("IOT-ENCL-02: 天线正上方为金属壳体")
  ```
- **物理机理**：2.4 GHz 的波长约为 125 mm，天线周围的金属会吸收与反射电磁波，还会改变天线的谐振，使驻波变差、辐射效率下降；靠近天线的任何金属件（包括螺钉、电池、大面积铜箔和含金属颜料的贴纸）都会造成这种影响，所以天线周围要留出一块无金属的净空区<sup>◆</sup>。XIAO ESP32C3 的天线在板子一端，板端不能被壳体的金属件或电池遮挡<sup>★</sup>。
- **典型创客踩坑反例**：为了结实把 XIAO 用一片铝片压在壳体里，Wi-Fi 信号掉到原来的三分之一；把锂电池贴在 XIAO 天线一端的正上方，联网后频繁重连；用带金属光泽的贴纸盖住天线区，RSSI 低了 10 dB。

### `IOT-ENCL-03`｜温湿度 / CO₂ 传感器距热源 ≥15.0 mm，或独立隔热通气腔

- **规则 ID**：`IOT-ENCL-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  HEAT_CLEAR_MIN = 15.0   # mm
  for s in pcb.sensors(kind=("rh_temp", "co2")):
      near = min(pcb.heat_sources(), key=lambda h: h.distance_to(s))
      d = near.distance_to(s)
      if d < HEAT_CLEAR_MIN and not enclosure.has_isolated_vented_chamber(s):
          raise GateFail(f"IOT-ENCL-03: {s.ref} 距热源 {near.ref} {d:.1f} mm < 15.0 mm")
      if not enclosure.has_vent_opening(s):
          raise GateFail(f"IOT-ENCL-03: {s.ref} 无通气开口，测不到环境空气")
  ```
- **物理机理**：温湿度传感器测的是贴在芯片上的薄层空气，PCB 又是热的良导体，几厘米外的稳压器或 Wi-Fi 模组会把板子整体加热，使温度读数偏高、相对湿度偏低；CO₂ 传感器同样内置温湿度补偿，且需要环境空气扩散到腔体内。把传感器放到远离热源的位置，或给它做一个与主腔隔热、对外通气的独立小腔，才能测到真实环境<sup>◆</sup>。15 mm 是板级布局中避开热源的常用下限<sup>◆</sup>。
- **典型创客踩坑反例**：SHT40 离 XIAO 只有 5 mm，读数比室温高 3 °C、湿度低 8%；CO₂ 传感器封在完全不透气的壳体里，读数长期不动；或传感器正对着 LDO 的散热孔。

### `IOT-ENCL-04`｜免胶水快拆：卡扣 `L/t ≥ 5`、倒扣 `0.6–1.2 mm`，或 M2.5 / M3 热熔螺母

- **规则 ID**：`IOT-ENCL-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  UNDERCUT_MIN, UNDERCUT_MAX = 0.6, 1.2   # mm，卡扣倒扣高度
  L_OVER_T_MIN = 5                        # 卡扣悬臂长度 / 根部厚度
  ALLOWED_THREADS = {"M2.5", "M3"}
  for j in enclosure.joints:
      if j.type == "glue":
          raise GateFail(f"IOT-ENCL-04: {j.ref} 使用胶水，不可拆")
      if j.type == "snap_fit":
          if j.L / j.t < L_OVER_T_MIN:
              raise GateFail(f"IOT-ENCL-04: 卡扣 {j.ref} L/t={j.L/j.t:.1f} < 5")
          if not (UNDERCUT_MIN <= j.undercut <= UNDERCUT_MAX):
              raise GateFail(f"IOT-ENCL-04: 卡扣 {j.ref} 倒扣 {j.undercut} mm 不在 0.6–1.2 mm")
      elif j.type == "heatset":
          if j.thread not in ALLOWED_THREADS:
              raise GateFail(f"IOT-ENCL-04: {j.ref} 热熔螺母规格 {j.thread} 非 M2.5/M3")
          if j.hole_d_mm != j.insert.maker_hole_d_mm:
              raise GateFail(f"IOT-ENCL-04: {j.ref} 热熔孔未按螺母厂商孔径")
      else:
          raise GateFail(f"IOT-ENCL-04: {j.ref} 连接方式 {j.type} 不在允许清单")
  ```
- **物理机理**：PLA 等打印件的卡扣靠悬臂梁弯曲时产生变形、越过倒扣后回弹来锁定。倒扣太大会超过材料断裂伸长率，卡扣一插就断；太小则锁不住。悬臂长度与根部厚度的比值决定弯曲应变，比值越大越容易弯曲、应变越小，`L/t ≥ 5` 与倒扣 0.6–1.2 mm 是打印卡扣的常用范围<sup>◆</sup>。热熔螺母则是把黄铜嵌件烫进打印孔里形成可反复拆装的金属螺纹，孔径必须按螺母厂商的表取值（不同品牌差别很大）<sup>★</sup>。
- **典型创客踩坑反例**：上下壳用 502 粘死，换电池只能撬开；卡扣倒扣做到 1.5 mm，第一次合盖就断；用自攻螺丝直接拧进 PLA 打印孔，拆两次就滑丝；买了 M2.5 热熔螺母却按 M3 的 4.0 mm 孔径打孔，螺母一拧就跟着转。

### `IOT-ENCL-05`｜倾角 15°–45°，重心投影距底边 ≥10.0 mm

- **规则 ID**：`IOT-ENCL-05`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  TILT_MIN, TILT_MAX = 15.0, 45.0      # 度，屏幕法线与水平面的夹角
  CG_EDGE_MIN = 10.0                   # mm，重心投影到底面各边的最小距离
  if not (TILT_MIN <= screen_tilt_deg <= TILT_MAX):
      raise GateFail(f"IOT-ENCL-05: 屏幕倾角 {screen_tilt_deg}° 不在 15°–45°")
  cx, cy = assembly.center_of_mass_xy(with_cable_torque=True)
  for edge in enclosure.base_footprint_edges():   # 底面四条边
      d = edge.signed_distance((cx, cy))
      if d < CG_EDGE_MIN:
          raise GateFail(f"IOT-ENCL-05: 重心投影距底边 {d:.1f} mm < 10.0 mm")
  ```
- **物理机理**：桌面终端的屏幕若完全竖直，坐姿时视线与屏幕夹角大、反光明显；若过于后仰又容易看不清上方内容，15°–45° 后仰是常见的桌面可视角度<sup>◆</sup>。物体是否倾倒取决于重心投影是否落在支撑面内：投影越靠近底边，被线缆拉拽或按压按键所需的倾覆力矩越小。把投影到四条底边的距离都控制在 10 mm 以上，是留出抗倾覆余量的经验值<sup>◆</sup>。
- **典型创客踩坑反例**：电池和屏幕都装在上半部分，底座做得很窄，插拔 USB 线时整机向后翻；按一下侧面的按键，终端就朝按键一侧倾倒；为了好看把底面收得很小，重心投影离后边只有 3 mm。
