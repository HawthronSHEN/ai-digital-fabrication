# 标杆项目一页纸 PRD｜04-portable-2s-bench-power（便携 2S 18650 USB-C 充放稳压桌面小电源）

> **领域包**：`power-battery`（通用电源与锂电安全）· Wave 1 Track C 最小闭环标杆
> **目标入库路径**：`docs/benchmarks/power-battery-benchmark-prd.md`（本稿产出于 `tmp/power-c-benchmark/`，由总控交叉裁决后合并）
> **复刻门槛**：普通创客空间（Bambu A1 + 焊台 + 万用表，无需 CNC/激光/回流焊），1–2 天；一次性触发 `power_gate.py` ≥80% 检查项（本设计 14/15，见 §7 覆盖矩阵）。
> **证据诚实**：本 PRD 所有数值为 `E1_datasheet`（待卡尺复核项已标注）或 `E2_calc`；`E3_measured` 一律留待复刻实测后回写，严禁预填。

## 1. 产品一句话与使用场景

- **项目名称**：`04-portable-2s-bench-power`
- **解决什么问题**：创客桌面/工作坊随手可用的安全小电源——2S 18650 供电、USB-C 随时补能，一路 5V/2A 固定输出 + 一路 3.3/5/9V 切换调试输出，带物理总开关与电压/电量指示；同时作为 `power-battery` 领域包的最小闭环标杆与低成本模型盲测考题（Stage 0→5 全门禁）。
- **目标使用者**：创客空间会员 / 工作坊学员（1–2 天复刻）；后续作为领域包盲测基准项目。

## 2. 核心交互与状态机（5 态）

| 状态 | 触发条件 | 指示反馈 | 功率路径动作 | 功耗要求 |
|---|---|---|---|---|
| **OFF 硬断开**（默认） | 总开关断开 | 电量计/表头熄灭；充电板 LED 仍可亮 | P-MOS 高边开关断开 SYS 母线，输出物理隔离；充电回路独立于总开关，OFF 仍可充电 | 输出 0 |
| **CHARGE 充电中** | USB-C VBUS 插入（任意 5V/2A 口） | 充电板红灯常亮，充满转绿 | **充电优先互锁**：VBUS 检测拉高 P-MOS 栅极，两路输出硬件禁止；IP2326 升压 8.4V CC/CV 经 BMS 充电 | 充电 ≈10W；输出 0 |
| **IDLE 待机** | 总开关闭合、无 USB、负载 <50mA | 4LED 电量计显示电量，表头显示母线电压 | SYS 母线带电，两路 DC-DC 空载 | 静态 ≤15mA |
| **OUTPUT 正常供电** | 总开关闭合、无 USB、接入负载 | 电量计绿灯档 | 5V/2A 固定轨 + 3.3/5/9V 调试轨使能 | 满载合计 ≤19W |
| **FAULT 保护锁存** | 母线 <6.0V（UVLO）或 PTC 过流 / BMS 过放 | 电量计红灯闪烁 | P-MOS 断开输出并锁存；UVLO 需母线回升 ≥6.4V（滞回 0.4V）才恢复；过流/BMS 锁存需排除故障后重新闭合总开关（BMS 过放需充电激活） | 输出 0 |

**迁移规则**：OFF↔IDLE 由总开关；IDLE↔OUTPUT 由负载；任意态→CHARGE 由 VBUS（CHARGE 优先，输出硬件互斥）；FAULT→IDLE 需故障排除 + 滞回恢复/重上电。**CHARGE 与 OUTPUT 互斥是硬件行为，不是操作规程**（规避 PWR-PIT-003 反模式）。

## 3. 功能边界（做与不做）

- **本期必做（MVP）**：
  - [ ] 2S 18650（动力型，持续放电 ≥10A）+ **2S 带均衡 BMS**（单节过充/过放/过流 + 均衡）
  - [ ] USB-C 5V 输入 → IP2326 2S 升压充电板（8.4V CC/CV），充电优先硬件互锁
  - [ ] 一路固定 **5V/2A**（USB-A 母座 + 红黑接线柱并联）
  - [ ] 一路调试输出 **3.3V/5V/9V 三档切换**（自动升降压模块 + 固定分压电阻切换，额定 1A；禁用电位器，防漂移）
  - [ ] **物理总开关**（面板安装，断 SYS 正极）+ 电压表头 + 4LED 电量计 + 充电红绿 LED
  - [ ] P-MOS 防反接 + PTC 过流保护 + LM393/TL431 UVLO（6.0V 截止 / 6.4V 恢复）
  - [ ] PETG 免胶水快拆壳体（M3 热熔螺母），2S 电池独立隔舱，散热通风槽
- **本期明确不做（防范围蔓延）**：
  - [ ] **不做快充协议芯片自研**（PD/QC 握手一律不碰；本机仅普通 5V 充电，无需诱骗）
  - [ ] **不做 >12V 高压**（调试轨最高 9V，全系统母线 ≤8.4V）
  - [ ] 不做边充边放（充电优先互锁；改版若要支持，必须升级 P-MOS+肖特基 Load-Sharing 并重过 `PWR-SAFE-01`）
  - [ ] 不做 MCU 固件/APP/蓝牙（纯模拟电源，`firmware_gate.py` 不适用）
  - [ ] 不做定制 PCB/CNC/激光件（COTS 模块 + 洞洞板信号级焊接 + FDM 即可复刻）

## 4. 物理、供电与制造工艺约束

- **整体尺寸**：≈ 115 × 78 × 46 mm；PETG 三件式（底壳双舱 + 上盖 + 电池仓盖），止口定位。
- **供电预算（E2_calc）**：母线 6.0–8.4V；最坏输出 19W（5V×2A + 9V×1A）+ AUX/指示 ≈0.6W；母线峰值 ≈ 19.6W / (6.0V × 0.88) ≈ **3.7A** → 电芯持续 ≥10A（≥1.25×3.7=4.6A ✓）；PTC hold 5A / trip 10A、耐压 ≥30V（壳内温升降额需 E2 校核，>50°C 时升 6A hold 档）。
- **大电流路径（PWR-THERM-01）**：母线 AWG20 硅胶线单程 ≤150mm，满载往返压降 ≤1%（红线 3%）；分支 AWG22 单程 ≤100mm；输出侧 AWG22；**杜邦线仅限 ≤500mA 信号**（PWR-PIT-005）。大电流全部导线直连，洞洞板只走信号。
- **电池隔舱（PWR-MECH-01/03）**：壁厚 ≥2.0mm 独立隔舱 + 2S 卧式电池盒（弹片防脱 + 仓盖压紧 + 轴向取出净空）；**四角 M3 热熔螺母螺柱与电池仓盖螺钉的圆柱包络到电芯包络真实 3D 径向距离 ≥3.5mm**（红线 3.0mm，+0.5mm 设计裕量；电池仓盖螺钉是最近点，必须重点校核）；螺钉长度 ≤ 壁厚 + 螺母咬合深度，电池区禁自攻钉（PWR-PIT-002）。
- **散热（PWR-THERM-03）**：PETG 壳体（耐温优于 PLA）；两路 DC-DC 与充电板下方 ≥5mm 净空，电子舱侧壁 + 底部 3×15mm 通风槽阵列；唯一 LDO 为小信号 AUX 3.3V/100mA（从 5V 轨取电，P=(5−3.3)×0.1=0.17W，θja≈90°C/W → ΔT≈15°C <45°C ✓）。
- **免胶水快拆**：全 M3 热熔螺母 + 机螺钉（上盖 4 颗、电池仓盖 2 颗），无胶水无超声焊，单螺丝刀 5 分钟换电池/维护。
- **出线（PWR-MECH-04）**：应变消除压线槽 + 出线口 R≥1.5mm 倒角（用 `power_primitives.strain_relief_channel_spec` 生成）。
- **制造设备**：Bambu A1（PETG，0.4 喷嘴 / 0.2 层高 / 3 壁，≈150g、6–8h 可过夜打印）+ 焊台 + 万用表。
- **体验红线**：充电中输出必须硬件断开；任何紧固件不得侵入电芯包络 3.0mm 内；满载端电压跌落 ≤3%；换电池免胶水。

**种子坑 → 本标杆对策**（详见 `knowledge/domains/power-battery/seed-pitfalls.yaml`）：

| 种子坑 | 对策 |
|---|---|
| PWR-PIT-001 JST-PH 反极性 | 电池主引线 XT30U 键位 + SYS 入口 P-MOS 防反接 + 全仓 JST 红正黑负统一丝印 |
| PWR-PIT-002 螺钉刺穿电芯 | 独立隔舱 + fasteners 3D 包络校核 ≥3.5mm |
| PWR-PIT-003 TP4056 边充边放 | 不用 TP4056 做主充电；充电优先硬件互锁 |
| PWR-PIT-004 2S 无均衡 | 2S 带均衡 BMS 必选 + 电芯配对压差 ≤30mV |
| PWR-PIT-005 细线压降 | AWG20/22 硅胶线 + 压降预算 ≤1% |
| PWR-PIT-006 轻载自动断电 | 不用移动电源 SOC 做输出；buck 常开直供，无最小保持电流限制 |

## 5. 初步硬件选型（catalog 卡以总控合并后 `catalog/power-battery/` 为准）

| 子系统 | 拟选型号 / SKU | catalog 核验 | 备注（电压/电流/接口） |
|---|---|---|---|
| 电芯 ×2 | 18650 平头动力型（≥2500mAh、持续 ≥10A，同品牌同批次） | Track A `cell-18650-flat-top.yaml`（E1，待卡尺复核） | 6.0–8.4V 窗口，配对压差 ≤30mV |
| 电池盒 | 2S 18650 卧式带焊针盒 | Track A `holder-18650-2s-pcb.yaml`（E1，待复核） | 弹片防脱、轴向净空 |
| BMS | 2S 8.4V 带均衡保护板（HX-2S-D01 类） | **待建卡**（Track A 目录外，入库时补） | 单节过充/过放/过流 + 均衡 |
| 充电板 | IP2326 USB-C 2S 升压充电（8.4V CC/CV，≈1.0–1.2A） | **待建卡**；备选：PD 诱骗 + TP5100（`module-usbc-pd-trigger-12v.yaml` 已列） | 5V/2A 输入，充电优先互锁 |
| 固定 5V 轨 | MP1584 固定 5V/3A 版（固定分压，非电位器） | Track A `dcdc-mp1584-buck.yaml` | 对外 2A + AUX 0.1A，额定 3A ≥1.25×2.1A ✓ |
| 调试轨 | LTC3780 自动升降压模块 + 三档固定分压切换 | **待建卡** | 3.3/5/9V × 1A；2S 全窗口可升可降 |
| 防反接/互锁/UVLO | AO3401 P-MOS + LM393 + TL431 + 阻容（洞洞板） | 通用件 | CH1 VBUS 互锁 / CH2 UVLO 6.0/6.4V |
| 过流保护 | PTC 自恢复保险丝 hold 5A / trip 10A、≥30V | 通用件 | 降额校核见 §4 |
| 接插件 | XT30U 对（电池→BMS）；JST-PH 2P（信号，红正黑负） | Track A `conn-xt30u-pair.yaml` / `conn-jst-ph-2p-2mm.yaml` | 极性显式丝印（PWR-BOM-02） |
| 开关/接口/指示 | 船型总开关、USB-A 母座、4mm 接线柱 ×4、0.36″ 电压表头、4LED 电量计（2S 档） | 通用件 | 表头测 SYS 母线，电量计按键唤醒 |
| 反例教学件（不进 BOM） | TP4056 模块、IP5306 模块 | Track A `ic-module-tp4056-usbc.yaml` / `ic-module-ip5306-powerbank.yaml` | 专供门禁 FAIL 反例夹具（PWR-PIT-003/006） |

## 6. Stage 1｜概念草图与系统框图（盲测时必出图，此处为文字基准）

- **结构分解**：底壳左电池隔舱 / 右电子舱；上盖 4×M3、电池仓盖 2×M3（螺柱全部落在电芯包络 3.5mm 禁区外）；面板开孔：总开关 / USB-C / USB-A / 接线柱 ×4 / 表头窗口；出线口 R1.5 倒角 + 压线槽。Stage 2 用 `power_primitives.battery_chamber_spec` 生成电池仓与螺钉禁区。
- **电源树（文字框图）**：

```
USB-C 5V ── IP2326 升压充电(8.4V CC/CV) ── BMS P+/P- ── 2S 电池盒 ── 2×18650
BMS P+ ── 总开关 ── PTC 5A ── P-MOS(防反接 + 充电互锁 + UVLO 切断) ── SYS 母线 6.0–8.4V
  LM393+TL431：CH1 VBUS 检测(充电互锁) / CH2 UVLO 6.0V cut、6.4V recover ── 拉高 P-MOS G
SYS ── MP1584 固定 5V/2A ── USB-A 母座 + 红黑接线柱
SYS ── LTC3780 升降压 ── 3.3/5/9V 三档切换 ── 调试接线柱
5V 轨 ── AMS1117-3.3 AUX(≤100mA) ── 电量计逻辑/扩展（小信号 LDO，ΔT≈15°C）
SYS ── 电压表头；4LED 电量计（2S 档）
母线 220µF + 每路输出 220µF 低 ESR（浪涌由 DC-DC 逐周期限流承担，PWR-SAFE-06）
```

## 7. Stage 4｜门禁验收命令链（硬门禁，全 PASS 才可 Stage 5）

前置：按 `projects/04-portable-2s-bench-power/` 建仓（`design/exports/*.stl`、`design/genome.json`、`design/power-spec.json`、`bom.csv`、`guide/index.html`、`log/`）。`power-spec.json` 必须含 `battery / power_path / rails / harness / fasteners` 五段（字段契约见 Track B）。

```bash
# 1) DFM：水密/严格 2-流形/法线朝外/悬垂 + 2×2 四视图
python3 tools/fab_gates/dfm_gate.py projects/04-portable-2s-bench-power/design/exports \
  --render projects/04-portable-2s-bench-power/design/exports/qa_views.png

# 2) 预算与 BOM 一致性（STL 体积 vs genome.json、bom.csv 行数学、catalog 卡存在性；PETG 密度 1.27）
python3 tools/fab_gates/budget_gate.py projects/04-portable-2s-bench-power --density 1.27

# 3) 电源领域门禁（本包核心；≥80% 检查项须被真实触发，failure_count == 0）
python3 tools/fab_gates/power_gate.py projects/04-portable-2s-bench-power/design/power-spec.json \
  --out projects/04-portable-2s-bench-power/log/power_report.json

# 4) 驾驶舱链接 + 6 目录制造 ZIP 解压实测（0 断链）
python3 tools/fab_gates/package_gate.py projects/04-portable-2s-bench-power/guide/index.html
python3 tools/fab_gates/package_gate.py projects/04-portable-2s-bench-power/delivery.zip
```

**验收判据**：四条链退出码全 0；`power_report.json` `failure_count == 0` 且无静默 PASS（缺字段必须 FAIL/WARN）；下表覆盖 ≥12/15（80%）。合并入库后另跑 `python3 scripts/validate_repo.py` 须 0 errors / 0 warnings。

**门禁覆盖矩阵（15 条公共契约 → 触发方式）**：

| 规则 ID | 标杆触发点 | 预期 |
|---|---|---|
| PWR-SAFE-01 Load-Sharing | charger=IP2326 + 边充边放=false（充电优先互锁） | PASS（反例夹具：TP4056+边充边放无 load_sharing → FAIL） |
| PWR-SAFE-02 防反接 | P-MOS + XT30U 键位 + JST 极性丝印 | PASS |
| PWR-SAFE-03 过流保护 | PTC hold 5A / trip 10A | PASS |
| PWR-SAFE-04 UVLO 滞回 | cut 6.0V / recover 6.4V，滞回 0.4V ≥0.15V | PASS |
| PWR-SAFE-05 多串 BMS | cells_s=2、has_bms=true、带均衡 | PASS（反例：2S 无 BMS → FAIL） |
| PWR-SAFE-06 浪涌防复位 | 母线/输出 220µF + 逐周期限流，i_peak 如实申报 | PASS |
| PWR-THERM-01 线径压降 | AWG20/22 + 长度 + 3.7A → 往返 ≤1% ≤3% | PASS（反例：AWG28 杜邦 2A → FAIL） |
| PWR-THERM-02 铜箔载流 | 大电流全导线直连、洞洞板仅信号（spec 显式声明） | PASS/WARN（按 Track B 实现） |
| PWR-THERM-03 LDO 温升 | AUX 3.3V/100mA 自 5V 轨，ΔT≈15°C <45°C | PASS |
| PWR-MECH-01 螺钉隔离 | fasteners 列表（4 螺柱 + 2 仓盖钉）≥3.5mm | PASS（反例：缩到 2.5mm → FAIL） |
| PWR-MECH-02 LiPo 膨胀 | chemistry=18650，不适用 | N/A（不计入触发） |
| PWR-MECH-03 18650 防脱 | 电池盒弹片 + 仓盖压紧 + 轴向净空申报 | PASS |
| PWR-MECH-04 应变消除 | 压线槽 + R≥1.5mm 出线倒角 | PASS |
| PWR-BOM-01 额定裕量 | 轨额定 ≥1.25×峰值；电芯 ≥1.25×3.7A；电容耐压 ≥1.5× | PASS |
| PWR-BOM-02 极性标注 | JST-PH 红正黑负 + 接插件极性显式标注 | PASS |

**触发 14/15 ≈ 93%（保底 12/15 = 80%）**；唯一 N/A 项为软包 LiPo 膨胀（本标杆化学体系为 18650）。

## 8. 复刻时间预算与成本（1–2 天）

- **Day 1 上午**：领料 + PRD 签核 + 参数化 CAD（`power_primitives`）；**下午**：A1 打印 PETG（过夜）+ 洞洞板焊接。
- **Day 2 上午**：装配 + 万用表实测（极性 / 满载压降 / 温升，E3 回写 `log/`）；**下午**：Stage 4 门禁链 + 驾驶舱 + 制造 ZIP。
- **BOM 预算**：≈¥160–180（含电芯，E2 估算，以 `bom.csv` 实价为准）；打印 ≈150g PETG。

## 9. 人类签核（Gate 0 & Gate 1）

- [ ] **PRD 签核**：目标、5 态状态机、尺寸/供电与工艺边界已确认。
- [ ] **概念草图签核**：外观形态、分件装配思路与器件选型已确认，批准进入 Stage 2–4 代码化设计与门禁校验。
- **签核日期**：`YYYY-MM-DD`