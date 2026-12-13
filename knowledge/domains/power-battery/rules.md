# power-battery 领域工程红线（Power & Li-ion Safety Domain Pack v0.1 · Track A）

> 目标入库路径：`knowledge/domains/power-battery/rules.md`。编号前缀为三路公共契约，**严禁擅自更改**。
> 本包为 Wave 1 领域包 `power-battery`（通用电源与锂电安全）的工程知识红线部分，与 `catalog/` 下 8 张 COTS 器件卡配套（Track A 交付物 2）。

- **适用范围**：创客/课程项目中的单节与多串锂电（18650 / 软包 LiPo）、线充模块（TP4056 / IP5306 类）、DCDC 降压模块、PD 诱骗板、2.0 mm 板对线接插件与动力接插件的电气安全、热设计与结构集成红线。
- **关联资产**：
  - COTS 器件卡（同包）：`catalog/*.yaml`（8 张，目标入库 `catalog/power-battery/`）
  - 主仓器件卡规范：`scripts/validate_catalog.py`、`catalog/seeed-cots/RESEARCH-PROTOCOL.md`
- **单位与坐标系**：`mm`、`g`、`mA`/`A`、`V`、`W`、`°C`，右手 Z 轴朝上。
- **证据等级（本包专用三元组，与器件卡 E0–E3 分级不混用）**：
  - `E1_datasheet`：官方数据手册 / 原厂规格页直接核验（本包主要依据）。
  - `E2_calc`：基于 E1 参数按物理公式推导的工程计算红线。
  - `E3_measured`：台架/卡尺实测。**本包不包含任何 E3_measured 数据，严禁编造**；需要实测的字段一律标注「待卡尺/待实测复核」。
- **置信度标记**：`★` 数据手册直证 ｜ `◆` 行业通行设计惯例（E2 推导）｜ `▲` 安全红线（门禁 FAIL 级）。
- **机器校验约定**：每条规则给出可直接写入 Python `if` 语句的硬阈值表达式；门禁脚本建议按 `power_gate.py` 命名，输入为 BOM/网表/结构 CAD 导出的 JSON 字段，见各规则的 `if` 代码块。

---

## 0. 硬规则速查总表（15 条）

| 规则 ID | 类别 | 硬阈值（摘要） | 证据等级 |
|---|---|---:|---|
| `PWR-SAFE-01` | 电气安全 | 充电中电池轨负载电流 `≤ 0.1 × I_prog`，否则必须 Load-Sharing 拓扑 | E1_datasheet + E2_calc |
| `PWR-SAFE-02` | 电气安全 | JST-PH 2P 极性显式标注 + 防反接手段，禁止默认“红=+” | E1_datasheet + E2_calc |
| `PWR-SAFE-03` | 电气安全 | PTC 保持电流 `Ih ≥ 1.25 × I_load_max` 且耐压 `≥ V_rail_max` | E1_datasheet + E2_calc |
| `PWR-SAFE-04` | 电气安全 | 单节截止 `3.0 V`、恢复 `3.2 V`（滞回 `200 mV`） | E1_datasheet + E2_calc |
| `PWR-SAFE-05` | 电气安全 | `2S+` 必须带均衡 BMS（单节过压保护 `≤ 4.25 V`） | E1_datasheet + E2_calc |
| `PWR-SAFE-06` | 电气安全 | 任何负载阶跃 100 µs 窗口内轨压 `≥ 0.9 × V_nom`，防 MCU 掉电复位 | E2_calc + E1_datasheet |
| `PWR-THERM-01` | 热设计 | 线缆压降 `≤ 3% V_rail`；1 oz 铜箔走线按 IPC-2221 温升公式反算线宽 | E2_calc |
| `PWR-THERM-02` | 热设计 | LDO 功耗 `P=(Vin−Vout)·I`，`Tj = Ta + P·θJA ≤ Tj_max − 40°C` | E1_datasheet + E2_calc |
| `PWR-THERM-03` | 热设计 | 充电板/DCDC 与 PLA 壳体空气间隙 `≥ 2.0 mm`、散热开孔 `≥ 10%` | E1_datasheet + E2_calc |
| `PWR-MECH-01` | 结构安全 | 电池仓与所有导电紧固件隔离 `≥ 3.0 mm`（含螺钉尖端与热熔螺母熔池） | E2_calc |
| `PWR-MECH-02` | 结构安全 | 软包 LiPo 腔体厚度余量 `≥ +10%`，膨胀包络内无硬物侵入 | E2_calc |
| `PWR-MECH-03` | 结构安全 | 18650 电池盒须机械固定 + 防反装防呆 + 弹簧端压力复核 | E1_datasheet + E2_calc |
| `PWR-MECH-04` | 结构安全 | 出线口圆角 `R ≥ 1.5 mm`、应变消除锚点距焊点 `≤ 30 mm` | E2_calc |
| `PWR-BOM-01` | 器件降额 | 电容耐压 `≥ 1.5 × V_work`；器件电流额定 `≥ 1.25 × I_load_max` | E2_calc |
| `PWR-BOM-02` | 器件降额 | 接插件极性在原理图 + 丝印 + BOM 线色映射三处显式标注 | E1_datasheet + E2_calc |

---

## 1. 电气安全红线（`PWR-SAFE-01` ~ `PWR-SAFE-06`）

### `PWR-SAFE-01`｜TP4056 直接带载反模式：负载必须走 Load-Sharing（P-MOS + 肖特基）

- **规则 ID**：`PWR-SAFE-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 充电进行中且电池轨（BAT+/OUT+）上存在直接负载：
  if charging_active and (i_load_on_bat_rail > 0.1 * i_prog_set):
      raise GateFail("PWR-SAFE-01: TP4056 电池轨直接带载超过 C/10，无法截止充电")
  # 验收拓扑：Load-Sharing = P-MOS(源极=电池+, 漏极=系统负载) + 肖特基(5V→系统负载)
  if not (has_pmos_load_switch and has_schottky_from_5v):
      raise GateFail("PWR-SAFE-01: 缺少 Load-Sharing 拓扑（P-MOS + 肖特基）")
  ```
- **物理机理**：TP4056 的充电终止条件是「充电电流降至设定电流的 1/10（C/10）」<sup>★</sup>。若负载直接挂在 BAT+/OUT+（保护板后输出）上，充电时充电器同时给电池和负载供电，电池进入恒压段后充电电流会先被负载“吃掉”一部分——只要负载电流 > C/10，充电电流就永远降不到终止阈值，芯片不停充，电池长期浮充在 4.2 V，造成析气、鼓包与寿命骤减。正确拓扑是 Load-Sharing：P-MOS 串在电池与系统负载之间、栅极受 5V 输入控制；5V 在位时 P-MOS 关断、负载由 5V 经肖特基二极管供电（充电与负载完全解耦），5V 移除后 P-MOS 导通、电池无感接管负载。1 A 设定下 C/10 = 100 mA，即“边充边用 100 mA 以上负载”就是反模式。
- **典型创客踩坑反例**：给 ESP32 项目用 TP4056 模块的 OUT± 直接供电并插着充电器调试，电池鼓包；或在 TP4056 模块 B+/B- 上并联大电流负载（水泵），充电指示灯永不转蓝、电池发烫。部分商家宣称模块“支持边充边放”，实际只是保护板允许电流倒灌，并非 Load-Sharing，仍触发本红线。
- **证据等级**：E1_datasheet（TP4056 数据手册：C/10 终止、145°C 热调节）+ E2_calc（Load-Sharing 拓扑推导）。

### `PWR-SAFE-02`｜JST-PH 2P 不同厂商正负极相反：极性必须显式防反

- **规则 ID**：`PWR-SAFE-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 结构：极性注释缺失或无防反手段 → FAIL；禁止以“红=+、黑=−”作为唯一依据
  if not (schematic_polarity_annotated and silkscreen_polarity_annotated):
      raise GateFail("PWR-SAFE-02: JST-PH 2P 极性未在原理图与丝印显式标注")
  if reverse_polarity_protection not in {"keyed_connector", "series_diode", "pfet_gate", "polyfuse_plus_diode"}:
      raise GateFail("PWR-SAFE-02: 无防反接手段，跨厂商线束禁用盲插")
  # 跨厂商线束首次上电前必须做通断核验（人工项，门禁记 WARN 由人确认）
  assert continuity(harness_red, expected_plus) == True, "PWR-SAFE-02: 线序未核验"
  ```
- **物理机理**：JST-PH 2P（2.0 mm 间距、2 A/100 V AC·DC<sup>★</sup>）是摩擦锁扣、无极性防呆的板对线接插件，红黑线序**没有任何行业标准**：不同厂商的电池包/线束红黑对调极其常见。反接后 5V/3.3V 轨承受 −V_bat，轻则烧 LDO/MCU 的 ESD 与衬底二极管，重则电容反压爆裂。PH 头额定只有 2 A，且接触电阻 10 mΩ 量级，动力电流（>2 A）应换 XT30 类并同样做防反。
- **典型创客踩坑反例**：A 家电池包红+黑−、B 家红−黑+，学员直接互换电池包上电烧板；或只在文档里写“红线为正”，实物线束颜色做反、丝印也没有标，装配时无从核验。反接瞬间电流可超过 PH 端子 2 A 额定数倍，塑壳受热变形。
- **证据等级**：E1_datasheet（JST ePH 数据手册：2 A/100 V、PHR-2/B2B-PH-K 尺寸与无防呆结构）+ E2_calc（防反拓扑选型）。

### `PWR-SAFE-03`｜自恢复保险丝（PPTC）选型红线

- **规则 ID**：`PWR-SAFE-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 保持电流按最高环境温度降额后仍要 ≥1.25× 负载；动作电流 ≤ 后端可承受故障电流
  i_hold_derated = ptc.hold_current_a * ptc.derating_at_t_amb   # 60°C 常见降额 0.6~0.8
  if not (i_hold_derated >= 1.25 * i_load_max_a):
      raise GateFail("PWR-SAFE-03: PTC 保持电流不足（按最高环境温度降额）")
  if ptc.voltage_rating_v < v_rail_max_v:
      raise GateFail("PWR-SAFE-03: PTC 耐压低于母线最高电压")
  if not (ptc.trip_current_a <= 1.5 * ptc.hold_current_a and ptc.trip_current_a <= i_fault_withstand_a):
      raise GateFail("PWR-SAFE-03: 动作电流与后端承受能力不匹配")
  ```
- **物理机理**：PPTC 由聚合物+导电颗粒构成，过流发热使聚合物膨胀断开导电路径、冷却后自恢复。选型看三个量：保持电流 `Ih`（不动作的最大电流）、动作电流 `It`（典型 2×Ih）、额定电压。`Ih` 随环境温度显著降额（60°C 时通常只剩 60%~80%），装进发热腔体后必须在降额曲线上取值；电压超额定会在分断时打火击穿。PPTC 是“热”器件，靠自身温升动作，响应时间秒级，不能替代保险丝做短路速断，后端器件（MOSFET、二极管）仍需能扛 `It` 电流。
- **典型创客踩坑反例**：给 12V 2A 水泵配 2A PTC，夏天高温 + 腔体闷热下 1.6A 就误动作，水泵间歇停转；或 1A PTC 直接串在 3S 锂电输出上，短路时 PTC 分断但电压超额定拉弧烧毁；再或指望 PTC 保护 MOSFET——动作前 MOSFET 早已过热损坏。
- **证据等级**：E1_datasheet（PPTC 数据手册保持/动作电流与温度降额曲线）+ E2_calc（1.25× 裕量与耐压匹配推导）。

### `PWR-SAFE-04`｜单节锂电 3.0 V 截止 / 3.2 V 恢复（200 mV 滞回）

- **规则 ID**：`PWR-SAFE-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  V_CUTOFF, V_RECOVER = 3.00, 3.20        # V；滞回 = 200 mV
  if v_bat < V_CUTOFF:                    # 带载电压低于 3.0V → 立即卸载/关机
      load_enable = False
  if v_bat >= V_RECOVER:                  # 空载回弹后必须 ≥3.2V 才允许恢复
      load_enable = True
  if not (V_RECOVER - V_CUTOFF >= 0.20):
      raise GateFail("PWR-SAFE-04: 滞回不足 200mV，会开合振荡")
  # 裸电芯 2.5V 仅为数据手册绝对下限，不得作为日常工作截止点
  ```
- **物理机理**：锂电数据手册的放电截止电压（如 NCR18650B 为 2.5 V<sup>★</sup>）是“不立即损坏”的绝对下限，长期放到 3.0 V 以下会加速负极铜溶解/锂沉积，容量与安全性双降，因此工作截止定在 3.0 V。负载切断后电池开路电压会回弹 0.1~0.2 V（极化恢复），若恢复阈值也设 3.0 V，会形成“切断→回弹→上电→跌落→再切断”的振荡，必须用 ≥200 mV 滞回（3.2 V 恢复）解耦。保护板 DW01 类过放保护 2.4~2.5 V 是最后一道保险，不能当主控。
- **典型创客踩坑反例**：固件只做“<3.0V 关机、≥3.0V 开机”，电池在 3.0V 附近疯狂重启；或把 2.5V 当工作截止，半年后电芯内阻飙升、容量腰斩；或只依赖保护板 2.5V 硬保护，主控在 2.7V 时仍带载工作，系统行为不可控。
- **证据等级**：E1_datasheet（NCR18650B 2.5 V 截止；TP4056 2.9 V 涓流阈、DW01 保护阈值）+ E2_calc（回弹量与滞回取值推导）。

### `PWR-SAFE-05`｜2S 及以上串联必须带均衡 BMS

- **规则 ID**：`PWR-SAFE-05`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  if cells_in_series >= 2:
      if not (bms.present and bms.balancing_enabled):
          raise GateFail("PWR-SAFE-05: 2S+ 无均衡 BMS，禁止直接串联充放电")
      if bms.overvoltage_per_cell_v > 4.25:
          raise GateFail("PWR-SAFE-05: 单节过压保护阈值 >4.25V")
      if battery_holder_wiring != "balance_taps_to_bms":
          raise GateFail("PWR-SAFE-05: 串联电池盒未引出均衡抽头")
  ```
- **物理机理**：串联电芯的容量与内阻天生不一致，充放循环后差异放大：充电时总压没到上限、单节已过压（>4.25 V）；放电时总压没到底、单节已过放（<2.5 V）。无均衡保护的串联组里，过充的单节会热失控，过放的单节会反极，两者都可能起火。均衡 BMS 对每节独立采样，过压/欠压/过流/短路逐节保护，并通过被动均衡（电阻泄放）或主动均衡收敛差异。2S 18650 电池盒（如本包 `holder-18650-2s-pcb`）只是串联通路，**本身无任何保护**，必须外配。
- **典型创客踩坑反例**：用 2 节电池盒 + 8.4V 充电器直充“看起来是 8.4V 就没事”，其中一节早已 4.4V+；或自己点焊 2S 电池组却不引出均衡线，BMS 形同虚设；或混用新旧电芯（内阻差 50%+），均衡电流盖不住差异，充电时单节持续过压。
- **证据等级**：E1_datasheet（保护 IC/BMS 单节阈值规格）+ E2_calc（串联失配扩散推导）。

### `PWR-SAFE-06`｜大电容/水泵/舵机上电浪涌：100 µs 窗口轨压塌陷红线（防 MCU 复位）

- **规则 ID**：`PWR-SAFE-06`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 任何负载阶跃后 100µs 滑动窗口内，供电轨最低电压不得低于标称 90%
  if min(v_rail_in_window_100us) < 0.9 * v_rail_nominal:
      raise GateFail("PWR-SAFE-06: 上电浪涌导致轨压塌陷 >10%，MCU 复位风险")
  # 设计侧硬门槛（E2_calc）：浪涌峰值不得超过轨容量 2.5×，或按电荷守恒配储能
  c_bulk_uf = i_inrush_peak_a * t_inrush_s / v_drop_allow_v * 1e6
  if i_inrush_peak_a > 2.5 * i_rail_capacity_a and c_bulk_uf < c_bulk_required_uf:
      raise GateFail("PWR-SAFE-06: 缺储能电容/软启动，MCU 轨将失压")
  # MCU 轨推荐独立二极管 + 电容隔离（0.3V 压降可接受）或负载软启动
  ```
- **物理机理**：舵机启动电流可达运行电流 2~3 倍（堵转更大）、有刷水泵启动电流数倍于额定、大电解电容上电瞬间按 `I = C·dV/dt` 抽取电流，叠加在同一个 5V/3.3V 轨上会瞬间把电压拉低。MCU 欠压复位（BOD，典型 2.6~2.8 V<sup>★</sup>）触发后系统重启，重启后再次拉浪涌 → 复位循环。解法优先级：负载软启动（PWM 缓起/限流）＞储能电容隔离（`C = I_inrush × t_inrush / ΔV_allow`）＞MCU 独立轨（肖特基二极管 + 局部电容，保证 MCU 侧浪涌期间电压不掉）。
- **典型创客踩坑反例**：ESP32 + 5V 舵机共用一个 LDO，舵机一转 MCU 重启，被当成“程序 bug”查三天；或 1000 µF 电解直接并在板子输入端，每次 USB 上电都触发过流保护；或水泵与主控共用一条细排线，启动瞬间线阻压降 >1V，主控反复复位。
- **证据等级**：E2_calc（电荷守恒与轨阻抗模型）+ E1_datasheet（MCU BOD 阈值，按具体型号数据手册）。

---

## 2. 线径、铜箔与散热红线（`PWR-THERM-01` ~ `PWR-THERM-03`）

### `PWR-THERM-01`｜AWG 线径与 1 oz 铜箔载流/压降速查

- **规则 ID**：`PWR-THERM-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  RHO_CU = 0.0172                     # Ω·mm²/m（20°C 铜电阻率）
  AWG_AREA = {28: 0.081, 26: 0.129, 24: 0.205, 22: 0.326,
              20: 0.518, 18: 0.823, 16: 1.31}      # mm²，AWG 标准截面积
  def wire_drop_v(i_a, len_m, awg):                 # 往返压降
      return 2 * RHO_CU * len_m / AWG_AREA[awg] * i_a
  if wire_drop_v(i_max_a, len_m, awg) > 0.03 * v_rail_nominal:
      raise GateFail(f"PWR-THERM-01: {awg}AWG × {len_m}m @ {i_max_a}A 压降超 3%")
  # PCB：IPC-2221 载流公式（外层 k=0.048，内层 k=0.024，A 单位 mil²）
  #   I = k * dT^0.44 * A^0.725
  # 1 oz 铜箔外层、允许温升 10°C 时近似线宽：0.30 mm/A（1A≈0.3mm，2A≈0.8mm，3A≈1.3mm）
  if trace_width_mm < width_for_current(i_a, layer, oz=1.0, dt_c=10):
      raise GateFail("PWR-THERM-01: 铜箔线宽不足（按 10°C 温升/1oz 核算）")
  ```
- **物理机理**：铜导线压降 `ΔV = 2·ρ·L/A·I`（往返计两倍长度），细线在低压轨（5V/3.3V）上造成的百分比压降远高于高压轨，且压降全部变成线上热耗。PCB 铜箔载流按 IPC-2221 经验公式随温升、层别、覆铜厚度变化：内层散热差，载流约为外层一半；1 oz（35 µm）是创客打样最常见厚度，10°C 温升下外层约 0.3 mm/A 起跳。硅胶多股线短距离可承受远高于线缆敷设表的电流（散热好），但压降公式与线阻照常生效——**压降是低压系统第一约束，温升第二**。
- **典型创客踩坑反例**：30 cm 的 26AWG 杜邦线带 1.5A 舵机（压降 `2×0.0172×0.3/0.129×1.5 ≈ 0.12 V` 尚可），但同线带 3A 水泵（≈0.24 V）加连接器接触电阻后 5V 轨只剩 4.5V 以下；或 12V 系统按 12V 习惯用 28AWG，电流 0.8A 时线材明显发热；或 PCB 上 0.25 mm 走线带 1.5A，铜箔温升 30°C+，长时间工作板子变色。
- **证据等级**：E2_calc（IPC-2221 公式、铜电阻率与 AWG 截面积换算）。

### `PWR-THERM-02`｜LDO 功耗 `(Vin−Vout)×I` 与结温热阻估算红线

- **规则 ID**：`PWR-THERM-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  p_diss_w = (v_in - v_out) * i_load_a
  # θJA 按具体器件数据手册；无手册时保守参考：SOT-23≈200、SOT-223≈90、TO-252≈50 °C/W
  t_j_c = t_amb_c + p_diss_w * theta_ja
  if t_j_c > min(tj_max_datasheet_c, 125) - 40:
      raise GateFail(f"PWR-THERM-02: LDO 结温裕量不足（Tj≈{t_j_c:.0f}°C）")
  # 无散热设计的常用封装功耗天花板（Ta=25°C、目标 Tj≤85°C 时）：
  #   SOT-23 ≈ 0.30W；SOT-223 ≈ 0.65W；TO-252 ≈ 1.2W
  if p_diss_w > p_diss_ceiling_w:
      raise GateFail("PWR-THERM-02: 线性稳压功耗超封装天花板，换 DCDC")
  ```
- **物理机理**：线性稳压器把 `(Vin−Vout)×I` 全部以热的形式耗在芯片上，效率 = Vout/Vin。结温 `Tj = Ta + P×θJA`，θJA 是结到环境的热阻，小封装（SOT-23）无散热焊盘时高达 200°C/W 量级——0.3 W 就是 +60°C。压差越大、电流越大，越没有理由用 LDO：5V→3.3V @ 500 mA 功耗 0.85 W，SOT-223 上都远超安全裕量，必须换 DCDC（如本包 `dcdc-mp1584-buck`）。热关断是保护不是工作状态，长期骑在热关断阈值附近会导致输出纹波异常与寿命骤减。
- **典型创客踩坑反例**：AMS1117-3.3 从 12V 降压供 ESP32（压差 8.7V×0.1A=0.87W）烫到不敢摸，工作几分钟随机重启；或 SOT-23 LDO 带 300 mA 负载还“手册上写 500 mA 肯定行”——手册电流是封装极限不是热极限；或把 LDO 埋进密闭 PLA 壳，夏天 Ta=40°C 时结温破百。
- **证据等级**：E1_datasheet（θJA/热关断阈值按具体器件手册）+ E2_calc（结温公式与降额红线）。

### `PWR-THERM-03`｜充电板/DCDC 与 PLA 壳体的最小隔热间距

- **规则 ID**：`PWR-THERM-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 热源板（TP4056/充电板/DCDC）与 PLA 结构面最小空气间隙与开窗率
  if air_gap_mm < 2.0:
      raise GateFail("PWR-THERM-03: 热源与 PLA 壳体间隙 <2.0mm")
  if vent_area_ratio_near_hot_source < 0.10:
      raise GateFail("PWR-THERM-03: 热源附近散热开孔率 <10%")
  # 密闭腔体内 TP4056 充电电流降额（数据手册热调节 145°C 是保护值不是工作点）
  if enclosure_sealed and tp4056_i_prog_a > 0.5:
      raise GateFail("PWR-THERM-03: 密闭 PLA 腔内 TP4056 充电电流须 ≤0.5A")
  # 壳体接触面温度目标：≤ 55°C（PLA HDT 0.45MPa 典型 52~56°C、Tg≈60°C）
  if est_surface_temp_c > 55:
      raise GateFail("PWR-THERM-03: PLA 接触面温度超 HDT")
  ```
- **物理机理**：PLA 热变形温度（HDT, 0.45 MPa）典型 52~56°C、玻璃化转变约 60°C——壳壁贴近热源时无需熔化就会软化，弹簧/螺丝预紧处变形失效。TP4056 满 1 A 充电时靠内部热调节把结温压到 145°C 附近工作，模块与周边空气温度可达 60~90°C；DCDC 满载 3 A 时电感与芯片同样是 70°C+ 热源。热传导到壳体的三条路径都要断：保持空气间隙（≥2.0 mm 是可靠对流分层的下限）、开通风孔（热源区投影面积 ≥10%）、必要时把热源贴金属散热片或用 PETG/ABS 换 PLA。
- **典型创客踩坑反例**：把 TP4056 模块塞进贴壁的 PLA 电池仓，壳壁对应位置软塌变形；或 DCDC 满载 2A 装进全密封 PLA 盒，工作 20 分钟外壳凹陷、电位器被烫到阻值漂移；或为了好看把散热孔全取消，热量全闷在腔里，电池舱温度 60°C+（锂电最高充电温度只有 45°C）。
- **证据等级**：E1_datasheet（TP4056 145°C 热调节；PLA HDT/Tg 按具体耗材 TDS）+ E2_calc（间隙/开窗率红线推导）。

---

## 3. 结构集成红线（`PWR-MECH-01` ~ `PWR-MECH-04`）

### `PWR-MECH-01`｜电池仓与所有紧固螺钉/热熔螺母 ≥3.0 mm 隔离红线

- **规则 ID**：`PWR-MECH-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 导电紧固件实体（含螺钉尖端伸出、热熔螺母熔池与凸台）到电芯包络的最短距离
  for fastener in conductive_fasteners_in_battery_zone:
      d = min_distance_3d(fastener.solid, cell.envelope_mm)
      if d < 3.0:
          raise GateFail(f"PWR-MECH-01: 紧固件到电芯间距 {d:.2f}mm < 3.0mm")
  # 电池仓侧壁自攻螺钉必须带沉台导向；螺钉轴向禁止指向电芯中心
  ```
- **物理机理**：18650 钢壳壁厚约 0.25 mm，软包 LiPo 铝塑膜更薄——螺钉尖端、自攻螺钉的翻边毛刺、热熔螺母压入时的熔池凸起，任何一个侵入电芯包络都可能刺穿外壳造成内短路，瞬时大电流引发热失控。装配公差、热熔螺母压入深度公差、螺钉长度公差都要计入：核算距离取“最坏情况实体”（螺钉全长 + 螺母熔池），不能只量图纸上的标称位置。绝缘垫片（PC/PET 0.5 mm）可作第二道防线，但不能替代 3.0 mm 间距。
- **典型创客踩坑反例**：电池仓固定螺丝直接用 6 mm 长自攻钉从内侧打，装机时划破电芯热缩膜与钢壳；或热熔螺母刚好压在软包电池上方，电池受热膨胀后被螺母压出凹痕；或图纸上间距 2.9 mm 侥幸通过，量产装配公差一叠加螺钉直接顶到电池。
- **证据等级**：E2_calc（最坏情况公差链 + 穿刺失效模式推导）。

### `PWR-MECH-02`｜软包 LiPo 膨胀 +10% 腔体余量

- **规则 ID**：`PWR-MECH-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  if cavity_thickness_mm < 1.10 * cell_thickness_nominal_mm:
      raise GateFail("PWR-MECH-02: 软包电池腔体厚度余量 <+10%")
  # 膨胀包络（1.10× 名义厚度）内禁止任何硬特征侵入：
  for feature in cavity_features:
      if intersects(feature.solid, swell_envelope):
          raise GateFail("PWR-MECH-02: 硬特征侵入电池膨胀包络")
  # 腔体不能靠“压紧”固定软包电池：固定须用双面胶/魔术贴，压力面与膨胀面分离
  ```
- **物理机理**：软包 LiPo/Li-ion 在整个寿命内会因产气与极片膨胀缓慢增厚（循环、高温、过放都会加速），典型长期膨胀量在百分之几到 10%+。若腔体按新电池厚度严丝合缝，膨胀后铝塑膜受挤压鼓起、封边应力集中，最坏情况漏液或内短路。正确做法：厚度方向留 ≥10% 余量；固定方式用背胶/魔术贴而非上下夹紧；腔体内部凸台、筋位、螺钉柱一律放在膨胀包络之外。
- **典型创客踩坑反例**：给 3.7 mm 厚电芯开 3.8 mm 槽，一年后电池卡死在槽里拆不下来、外壳被顶开；或腔体里做了加强筋刚好压在电池表面，膨胀后筋位在铝塑膜上压出永久凹痕；或把电池当结构件用盖子压死，鼓包后盖子螺钉被顶脱。
- **证据等级**：E2_calc（软包电池膨胀机理与安全余量推导）。

### `PWR-MECH-03`｜18650 电池盒安装固定与防反装防呆

- **规则 ID**：`PWR-MECH-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  if holder.fixation not in {"screws", "snap_fit", "adhesive_plus_snap"}:
      raise GateFail("PWR-MECH-03: 电池盒未机械固定（禁止仅靠引线悬挂/热熔胶单点）")
  if not holder.polarity_keying:
      raise GateFail("PWR-MECH-03: 电池盒无防反装防呆（正负极标识/结构不对称/挡边）")
  # 平头电芯专用复核：正极触点凸台须能可靠接触平头正极帽（按钮头专用盒会悬空/短接）
  if cell_type == "flat_top" and not holder.flat_top_compatible:
      raise GateFail("PWR-MECH-03: 电池盒不适配平头电芯")
  # 弹簧端压缩行程复核：装电芯后弹簧剩余压缩量 ≥2.0mm（防震动瞬断）
  if holder.spring_residual_compression_mm < 2.0:
      raise GateFail("PWR-MECH-03: 弹簧端压力不足，震动瞬断风险")
  ```
- **物理机理**：电池盒要同时解决三件事：机械固定（震动下电芯+盒体惯性会造成触点瞬断）、极性防呆（反装瞬间大电流）、接触压力（弹簧触片在震动下的接触电阻尖峰）。18650 弹簧触片与电芯的接触电阻典型几十 mΩ，接触不良时在大电流下产生压降尖峰与触点烧蚀。平头电芯正极帽低于包边，按钮头专用的“凸台正极”设计接触不到平头帽，会造成接触不良甚至正极触片搭到电池壳（负极）上短路——这是平头电芯电池盒最大的坑。
- **典型创客踩坑反例**：电池盒用热熔胶粘一点就装车，颠簸时瞬间断电、系统反复重启；或按钮头电池盒装平头电芯，触点悬空接触不良，输出时有时无；或正负极标识丝印被磨损后凭手感盲装，反装烧保护板。
- **证据等级**：E1_datasheet（DFRobot/Blossom 电池盒规格页结构描述）+ E2_calc（接触压力与防呆推导）。

### `PWR-MECH-04`｜电源线应变消除与出线口 R≥1.5 mm 防割线

- **规则 ID**：`PWR-MECH-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  if min_edge_radius_at_wire_exit_mm < 1.5:
      raise GateFail("PWR-MECH-04: 出线口倒角 R<1.5mm（割线风险）")
  if strain_relief_distance_mm > 30:   # 应变消除锚点到焊点/接插件的线长
      raise GateFail("PWR-MECH-04: 无应变消除或距焊点过远")
  if bend_radius_mm < 5 * wire_outer_diameter_mm:
      raise GateFail("PWR-MECH-04: 线缆最小折弯半径不足")
  # 出线口应配护线套/过线胶圈，或在孔口做全周圆角 + 线缆扎带锚点
  ```
- **物理机理**：3D 打印件的出线孔边缘是尖锐直角，线缆在振动/拉扯下反复与棱边摩擦，硅胶/PVC 绝缘层被切开后直接短路；同时拉力会直接传到焊点/压线端子，疲劳断裂。解法三件套：孔口全周圆角 R≥1.5 mm（或装护线套）、线缆在出线口 30 mm 内做扎带/胶粘锚点（拉力被壳体吸收）、走线最小折弯半径 ≥5 倍线径（过小折弯会使铜丝疲劳断股、护套撕裂）。打样件棱边是打印收缩+毛刺最不可控处，验收时须实物抽检。
- **典型创客踩坑反例**：电池仓出线孔直角边直接把电源线割到露铜，与壳体（金属）接触打火；或线缆自由悬空甩在仓外，两个月后焊盘连铜皮一起被扯掉；或为省空间把线折 90° 紧贴壳壁，折弯处护套开裂。
- **证据等级**：E2_calc（线缆疲劳/磨损失效模式与圆角、折弯半径规范推导）。

---

## 4. BOM 降额红线（`PWR-BOM-01` ~ `PWR-BOM-02`）

### `PWR-BOM-01`｜电容耐压 ≥1.5× 工作电压、器件电流裕量 ≥1.25×

- **规则 ID**：`PWR-BOM-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for cap in bom.capacitors:
      if cap.voltage_rating_v < 1.5 * cap.working_voltage_v:
          raise GateFail(f"PWR-BOM-01: 电容 {cap.ref} 耐压裕量不足（需 ≥1.5×）")
  for part in bom.power_path_parts:      # 二极管/MOSFET/电感/接插件/保险丝
      if part.current_rating_a < 1.25 * part.i_load_max_a:
          raise GateFail(f"PWR-BOM-01: 器件 {part.ref} 电流裕量 <1.25×")
  for mos in bom.mosfets_in_switching_path:
      if mos.vds_rating_v < 1.5 * mos.v_rail_max_v:
          raise GateFail(f"PWR-BOM-01: MOSFET {mos.ref} VDS 耐压裕量不足（含振铃尖峰）")
  # MLCC 提醒：X5R/X7R 高压偏置下有效容量大幅下降，容量按偏置曲线取值（WARN→人工确认）
  ```
- **物理机理**：电容耐压 1.5× 裕量覆盖三件事：电源/适配器空载电压偏高、上电/感性负载的电压尖峰、温度系数与老化导致的容量-耐压偏移；5V 轨用 6.3V 电容是典型自杀行为，应选 10V/16V。电流裕量 1.25× 覆盖最坏工作条件（堵转电流、满载纹波、环境温度降额）——电感饱和电流、二极管正向电流、MOSFET 导通电流都按峰值核算。开关节点（DCDC SW 脚、电机驱动）的振铃尖峰可达母线 1.3~1.5 倍，MOSFET VDS 必须按此留量。
- **典型创客踩坑反例**：5V 轨贴 6.3V 钽电容，插上 9V 适配器（接错电源）瞬间放烟花；或 MP1584 模块输出接 2A 负载、电感却是 1.5A 饱和型，满载发热啸叫；或 12V 电机 H 桥用 20V MOSFET，关断振铃 24V 直接击穿。
- **证据等级**：E2_calc（降额标准推导 + MLCC 直流偏置特性）。

### `PWR-BOM-02`｜接插件极性显式标注（原理图 + 丝印 + BOM 线色映射）

- **规则 ID**：`PWR-BOM-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  # 每个电源接插件三处显式标注，缺一 FAIL：
  for conn in bom.power_connectors:
      if not (conn.schematic_pin1_polarity and conn.silkscreen_polarity_mark
              and conn.bom_wire_color_map):
          raise GateFail(f"PWR-BOM-02: 接插件 {conn.ref} 极性标注不完整")
      if conn.wire_color_note != "红黑线序仅对本厂线束有效，跨厂线束须实测":
          raise GateFail(f"PWR-BOM-02: 线色映射未附加跨厂警示")
  # 电池侧（XT30/JST-PH 2P）与板侧极性必须同一坐标系核对（公母头镜像陷阱）
  assert battery_side_plus == board_side_plus, "PWR-BOM-02: 公母头极性镜像未核对"
  ```
- **物理机理**：极性错误造成的损坏不可逆且隐蔽（有些板子反接后仍能“工作”数分钟才烧）。显式标注要覆盖从图纸到实物的全链路：原理图上 pin1 标 +、PCB 丝印画 +/− 与插装方向箭头、BOM 里写明“本厂线束红=+、黑=−”并附跨厂警示。公母头镜像陷阱：同一张图上看 XT30 母头是左+右−，翻到公头侧就是左−右+，只按一张图布线必错——验收时必须从“电流实际走向”方向复核一次。
- **典型创客踩坑反例**：原理图引脚编号是对的，PCB 丝印画反，量产板全部反接烧毁；或 XT30 公母头按同一视角标注极性，焊完线插上瞬间短路；或换了供应商的 JST 线束没核线序，红黑对调，烧掉一箱板子。
- **证据等级**：E1_datasheet（JST PH 引脚编号与键位定义）+ E2_calc（全链路核对流程推导）。

---

## 5. 权威参考来源

**本包规则引用的 E1 一手源（已在成稿前逐一打开核验）**：

- TP4056 数据手册（南京拓品微电子 / 南京拓微集成）：`http://toppwr.com/uploadfile/file/20230221/63f48fa6c190c.pdf`、`http://www.tp-asic.com/res/tp-asic/pdres/202206/TP4056_42.pdf`
- TP4056 USB-C 模块（HW-373 v1.2.1，DW01 保护 2.5V/3A、26×17 mm）：`https://botland.store/li-ion-battery-chargers/16979-li-ion-charger-hw-373-v121-tp4056-1s-37v-usb-type-c-with-protection-5904422326708.html`
- IP5306 数据手册 V1.32（英集芯）：`https://www.injoinic.com/api/static/uploads/20250528/20250528180813_6836e08d3eb50.pdf`（轻载自动待机：负载 <45 mA 持续 32 s；VIN 4.65~5.5 V；θJA 50°C/W；热关断 125°C）
- IP2721 数据手册（英集芯，PD 诱骗 SEL 配置）：`http://www.injoinic.com/wwwroot/uploads/files/20240903/1f27a1235ed105a79bf82770e6ffb5d3.pdf`
- MP1584 数据手册（MPS）：`https://www.monolithicpower.com/media/document/MP1584_r1.0.pdf`；产品页（NRND 状态）：`https://www.monolithicpower.cn/cn/products/mp1584.html`
- XT30U 规格书（Amass 艾迈斯）：`https://datasheet.lcsc.com/lcsc/1811011630_Changzhou-Amass-Elec-XT30U-F_C99102.pdf`；第三代产品手册（20A MAX 标注）：`https://www.china-amass.com/public/upload/20260207/7fa24f5a6f35ec66c7a115c07a34ab06.pdf`
- JST PH 系列数据手册：`https://www.jst.com/wp-content/uploads/2021/08/ePH-new.pdf`（2A/100V、PHR-2 A/B=2.0/5.8、B2B-PH-K A/B=2.0/5.9）
- Panasonic NCR18650B 规格（18650 包络基准）：`https://www.batteryspace.com/prod-specs/ncr18650b.pdf`、`https://www.megacellmonitor.com/pdf/vendor_specs/SPEC_PANASONIC_NCR18650B.pdf`
- 2S 18650 电池盒（DFRobot FIT0538）：`https://www.dfrobot.com.cn/goods-1618.html`
- USB-C PD 诱骗板（X-HX0476A 尺寸与协议回落声明）：`https://www.alibaba.com/product-detail/USB-C-PD-Trigger-Board-Module_1600630110350.html`

**E2_calc 依据**：IPC-2221 载流公式、铜电阻率 0.0172 Ω·mm²/m、AWG 标准截面积表、LDO 结温热阻模型、降额设计惯例（电容 1.5×/电流 1.25×）。
**E3_measured**：本包未包含任何实测数据；所有“待卡尺复核/待实测”字段在器件卡中以 `null` 或 conflicts 标注，实测回写后由总控统一升级证据等级。
