# Wave 2-2 `acoustic-audio`（扬声器音腔与麦克风阵列）A/B/C 三路并发收割提示词

> **适用阶段**：[技能树路线图](../skill-tree-roadmap.md) Wave 2 第二个领域包。  
> **使用方式**：将下方 **Track A / Track B / Track C** 分别在 `tmp/audio-a-rules-cots/`、`tmp/audio-b-gate-cad/`、`tmp/audio-c-benchmark/` 中并发执行；三路交卷后统一做交叉裁决与主仓入库。

---

## 公共契约（三路共享，严禁擅自更改编号前缀）

- **领域 ID**：`acoustic-audio`
- **器件目录目标路径**：`catalog/acoustic-audio/*.yaml`（严格遵循 `scripts/validate_catalog.py` Schema，证据等级用 `E1_wiki_only` / `E2_cad_verified` / `E3_physical_verified`；**注意复用** `catalog/seeed-cots/` 中已有的 `speaker-40mm-8ohm-2w`、`max98357a-i2s-amp`、`respeaker-xvf3800-44mm`、`xiao-esp32s3`、`xiao-esp32c3`，严禁重复建卡或 ID 撞车）
- **规则编号体系（共 15 条）**：
  - `AUDIO-CAV-01` ~ `AUDIO-CAV-05`（扬声器音腔、声学短路隔离与箱体刚度）：
    - `AUDIO-CAV-01`：声学短路隔离红线（裸振膜扬声器前/后声波必须严格隔离：`acoustic_short_circuit_sealed == true` 且带密封垫圈/密封筋 `gasket_present == true`，防低频抵消发闷）
    - `AUDIO-CAV-02`：有效后腔容积红线（裸振膜扬声器等效后腔容积 `cavity_volume_cm3 >= 0.025 * speaker_dia_mm^2`，即 Ø28 mm ≥ 19.6 cm³、Ø40 mm ≥ 40.0 cm³、Ø50 mm ≥ 62.5 cm³；自带出厂密闭后腔 `has_integrated_enclosure == true` 时豁免）
    - `AUDIO-CAV-03`：出音网孔开孔率与孔径红线（正面栅格开孔率 `grille_open_area_ratio >= 0.45`，`< 0.35` 憋音硬 FAIL，`0.35–0.45` WARN；单孔宽/直径 `>= 1.8 mm` 且栅格厚度 `<= 2.5 mm`）
    - `AUDIO-CAV-04`：腔体壁厚与防箱体共振红线（FDM 声学腔壁厚 `wall_thickness_mm >= 2.4 mm`，`< 2.0 mm` 易共振硬 FAIL，`2.0–2.4 mm` WARN；最大无支撑跨度 `> 60.0 mm` 时必须声明内部加强筋 `internal_ribs == true`）
    - `AUDIO-CAV-05`：振膜前净空与防打底红线（振膜/悬边正面距出音网罩内侧净空 `cone_clearance_mm >= max(2.5, 2.0 * xmax_mm)`，`< 2.0 mm` 大音量打底破音硬 FAIL）
  - `AUDIO-MIC-01` ~ `AUDIO-MIC-05`（麦克风声学通道、防串扰与防风噪）：
    - `AUDIO-MIC-01`：拾音孔同轴对齐与密封通道红线（MEMS 进音孔与壳体拾音孔同轴偏差 `port_offset_mm <= 0.5 mm`，且必须有密封垫圈或声学导管 `port_gasket_sealed == true` 隔绝机内喇叭漏声）
    - `AUDIO-MIC-02`：拾音通道长径比（亥姆霍兹共振避让）（`duct_length_mm / port_dia_mm <= 3.0` 且 `port_dia_mm >= 1.5 mm`；`ratio > 4.0` 或 `port_dia_mm < 1.0 mm` 产生窄带共振/闷音硬 FAIL）
    - `AUDIO-MIC-03`：麦克风-扬声器声学隔离与减振红线（麦与喇叭中心距 `mic_to_speaker_dist_mm >= 40.0 mm`，`< 40.0 mm` 须同时声明独立减振 + 硬件/AEC 回声消除 `aec_enabled == true`；严禁共用未隔离刚性薄板 `shared_rigid_baffle_without_isolation == true`）
    - `AUDIO-MIC-04`：多麦阵列间距与拾音锥角无遮挡红线（`mic_count >= 2` 时相邻麦距 `mic_spacing_mm >= 20.0 mm`；拾音孔正前方 `±60°` 锥角无凸起遮挡 `acoustic_fov_clear == true`）
    - `AUDIO-MIC-05`：防尘防风噪层与底进音 PCB 开孔核验（须声明防尘/防喷透声网布或海绵 `mesh_or_foam_declared == true`；底进音 MEMS 如 INMP441/ICS-43434 须显式声明 PCB 背面通孔对齐 `bottom_port_pcb_hole_verified == true`）
  - `AUDIO-PWR-01` ~ `AUDIO-PWR-05`（功放供电、阻抗匹配、I2S 总线与抗干扰）：
    - `AUDIO-PWR-01`：功放-扬声器阻抗与功率匹配红线（`speaker_ohm >= amp_min_ohm` 禁低阻过载；`speaker_rated_w >= 0.8 * effective_amp_w`，否则须声明软件限幅 `software_gain_limit_db < 0` 将输出压回额定功率内）
    - `AUDIO-PWR-02`：功放供电裕量与退耦电容红线（总峰值电流 `<= 0.80 * supply_max_a`；功放总输出 `> 1.0 W` 时严禁挂在 MCU 3.3V LDO 上 `amp_on_mcu_3v3_ldo == true` 硬 FAIL，须独立 5V 轨 + 就近 `>= 220 uF` 电解电容 + `>= 0.1 uF` 陶瓷退耦）
    - `AUDIO-PWR-03`：BTL 桥接输出禁接地与短接红线（MAX98357A / PAM8403 等 BTL 功放输出 `OUT+`/`OUT-` 严禁任一端接地或左右负端共地短接：`btl_output_grounded_or_shared == true` 硬 FAIL）
    - `AUDIO-PWR-04`：I2S 时钟与数据引脚零冲突红线（`BCLK`/`LRCLK`/`DOUT`/`DIN` 引脚唯一不冲突，不误拉 ESP32 Strapping 脚、不强占 UART0/USB 下载口；同时挂 I2S 麦与功放须声明共享时钟或独立 I2S0/I2S1）
    - `AUDIO-PWR-05`：星形接地回流与防开机爆音（Pop/Click）策略（须声明麦参考地与功放大电流地分离 `star_ground_or_separated_return == true`，并显式声明防爆音策略 `pop_suppression != "none"` 如 `sd_mode_soft_start` / `software_ramp`）
- **单位与坐标系**：`mm`、`cm3`、`deg`、`Ohm`、`W`、`A`、`uF`、`dB`；100% 纯 Python 3.9 标准库（**严禁使用 Python 3.12 同引号嵌套 f-string**）；严禁编造 `E3_physical_verified` 实测数据。

---

## Track A 提示词：声学工程红线与 COTS 音频器件目录

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 2-2 领域包 `acoustic-audio`（扬声器音腔与麦克风阵列），负责 **Track A（工程知识红线 + COTS 器件卡）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/audio-a-rules-cots/`）下，严禁修改主仓文件。

### 交付物 1：`rules.md`（目标入库 `knowledge/domains/acoustic-audio/rules.md`）
严格按公共契约编写 15 条可机检硬规则（`AUDIO-CAV-01..05`、`AUDIO-MIC-01..05`、`AUDIO-PWR-01..05`）。
每条必须包含：`规则 ID`、`硬阈值（可写进 Python if 语句）`、`物理机理`、`典型创客踩坑反例`、`证据等级`。
请在 `AUDIO-CAV-02/03` 中给出常见创客喇叭口径（Ø28 / Ø40 / Ø50 mm）的最小密闭腔容积与栅格开孔率速查表；在 `AUDIO-PWR-04` 中给出 Seeed XIAO ESP32S3 挂载双 I2S（MAX98357A + 2×INMP441）的推荐引脚映射与注意事项。

### 交付物 2：8 张新增 COTS 音频与声学器件卡（`catalog/*.yaml`，目标入库 `catalog/acoustic-audio/*.yaml`）
先读取 `../../scripts/validate_catalog.py` 确保 100% 符合必填字段 Schema（`evidence_level` 填 `E1_wiki_only`，严禁编造 E3；且严禁重复已有 `catalog/seeed-cots/` 中的 `speaker-40mm-8ohm-2w`、`max98357a-i2s-amp`、`respeaker-xvf3800-44mm`）：
1. `speaker-28mm-8ohm-1w.yaml`（Ø28×5 mm 8Ω 1W 微型内磁圆喇叭：最小后腔 ≥ 20 cm³）
2. `speaker-40mm-4ohm-3w.yaml`（Ø40×20 mm 4Ω 3W 全频内磁喇叭：MAX98357A 3W 满功率搭档，最小后腔 ≥ 40 cm³）
3. `speaker-oval-3020-cavity-8ohm-2w.yaml`（30×20×7 mm 自带塑料密闭音腔椭圆喇叭：豁免外部大后腔设计）
4. `mic-inmp441-i2s-mems.yaml`（INMP441 全向 I2S MEMS 麦克风模块：Ø14 mm 圆板或 14×14 mm、底进音孔 Ø1.0 mm、L/R 引脚支持同总线双麦立体声）
5. `mic-ics43434-i2s-mems.yaml`（ICS-43434 高信噪比 I2S MEMS 麦克风模块：65 dB SNR、底进音孔、INMP441 现代替代款）
6. `amp-pam8403-stereo-3w.yaml`（PAM8403 5V 3W×2 立体声 D 类功放板：BTL 输出严禁负端接地/短接）
7. `acoustic-foam-gasket-eva-2mm.yaml`（2 mm 闭孔 EVA 声学密封垫圈工艺卡：压缩率 20–35%、防声学短路与麦克风串扰）
8. `hardware-speaker-grille-mesh-cloth.yaml`（透声防尘网布与网罩工艺参考卡：开孔率 ≥ 45%、网布贴合避让振膜）
```

---

## Track B 提示词：确定性 Python 门禁 `audio_gate.py` 与声学腔体原语

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 2-2 领域包 `acoustic-audio`（扬声器音腔与麦克风阵列），负责 **Track B（确定性 Python 门禁 + 参数化声学腔体/网罩/拾音孔原语 + 单元测试）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/audio-b-gate-cad/`）下，严禁修改主仓文件。

### 硬约束
- 100% 纯 Python 标准库（零第三方依赖），且必须兼容 macOS **Python 3.9**（严禁使用 Python 3.12 同引号嵌套 f-string）。
- 规则 ID 严格对齐公共契约全部 15 条：`AUDIO-CAV-01..05`、`AUDIO-MIC-01..05`、`AUDIO-PWR-01..05`。
- 禁止静默 PASS：缺失关键输入字段必须报 `FAIL` 或 `WARN`。

### 交付物 1：`audio_gate.py`（目标入库 `tools/fab_gates/audio_gate.py`）
CLI：`python3 audio_gate.py <audio-spec.json> [--out report.json]`
输入 `audio-spec.json` 包含：
- `speakers` 列表（每项含 `name`, `diameter_mm`, `rated_ohm`, `rated_w`, `xmax_mm`, `has_integrated_enclosure`, `acoustic_short_circuit_sealed`, `gasket_present`, `cavity_volume_cm3`, `wall_thickness_mm`, `max_unsupported_span_mm`, `internal_ribs`, `cone_clearance_mm`, `grille_open_area_ratio`, `grille_hole_min_mm`, `grille_thickness_mm`）
- `microphones` 列表（每项含 `name`, `port_type` 如 `bottom_port`/`top_port`, `port_offset_mm`, `port_gasket_sealed`, `port_dia_mm`, `duct_length_mm`, `mic_to_speaker_dist_mm`, `aec_enabled`, `shared_rigid_baffle_without_isolation`, `acoustic_fov_clear`, `mesh_or_foam_declared`, `bottom_port_pcb_hole_verified`, `pos_xy_mm`）
- `power_and_amp`（`amp_model`, `topology` 如 `btl`/`se`, `amp_min_ohm`, `amp_output_w`, `software_gain_limit_db`, `supply_v`, `supply_max_a`, `mcu_peak_a`, `amp_peak_current_a`, `amp_on_mcu_3v3_ldo`, `bulk_cap_uf`, `decoupling_cap_uf`, `btl_output_grounded_or_shared`, `star_ground_or_separated_return`, `pop_suppression`）
- `i2s_bus`（`board`, `buses`: `[{bus_id, role, bclk_gpio, lrclk_gpio, data_gpio}]`, `shared_clock_declared`, `strapping_conflict`, `debug_port_conflict`）

确定性检查逻辑必须涵盖全部 15 条规则，输出标准 JSON：`{status, failure_count, warning_count, failures, warnings, metrics}`，FAIL 退出码 1，PASS 退出码 0。

### 交付物 2：`audio_primitives.py`（目标入库 `tools/fab_cad/audio_primitives.py`）
提供纯标准库参数化声学几何辅助函数（返回标准字典规格，可直接驱动 CAD 与 `audio_gate.py` 复核）：
- `sealed_speaker_cavity_spec(speaker_dia_mm=40.0, target_volume_cm3=None, inner_w_mm=52.0, inner_h_mm=52.0, wall_mm=2.8, gasket_t_mm=2.0)`：计算满足 `AUDIO-CAV-02/04` 的密闭后腔内深、外形包络、加强筋建议与垫圈压紧槽规格；
- `speaker_grille_pattern_spec(aperture_dia_mm=38.0, pattern="hex_circles", hole_dia_mm=2.4, pitch_mm=3.2, thickness_mm=2.0)`：生成六角蜂窝圆孔或平行条槽出音网罩坐标阵列，精确计算实际开孔率 `open_area_ratio` 并校验 `AUDIO-CAV-03`；
- `mic_acoustic_duct_spec(port_dia_mm=2.0, wall_mm=2.4, gasket_compressed_t_mm=1.4, mic_port_dia_mm=1.0)`：计算拾音通道总长、长径比 `L/D`、估算亥姆霍兹/管腔一阶共振频率 `f_res_hz` 并校验 `AUDIO-MIC-01/02`；
- `dual_mic_array_spec(spacing_mm=36.0, center_xy=(0.0, 0.0), speaker_xy=(0.0, -50.0))`：计算双麦坐标、麦间距、各麦距扬声器中心距及空间混叠频率上限，直接供 `AUDIO-MIC-03/04` 核验。

### 交付物 3：`test_audio_gate.py`（目标入库 `tools/fab_gates/test_audio_gate.py`）
兼容同目录与合入后的 `../fab_cad/audio_primitives.py` 布局，至少 1 个全绿 `PASS` 夹具（触发 15/15 规则）+ ≥12 个定点 `FAIL` 反例（未密封声学短路、后腔容积不足、开孔率 < 35%、薄壁共振、振膜打底、拾音孔偏心/无密封、长径比 > 4、麦距喇叭过近无 AEC、多麦间距 < 20 mm、底进音无 PCB 通孔、低阻过载、>1W 挂 MCU 3.3V LDO、BTL 负端接地、I2S 引脚冲突、无防爆音策略）+ 原语函数单测，运行 `python3 test_audio_gate.py` 全绿。
```

---

## Track C 提示词：最小闭环标杆项目 PRD 与种子避坑账本

```markdown
你正在为 `ai-digital-fabrication` 仓库构建 Wave 2-2 领域包 `acoustic-audio`（扬声器音腔与麦克风阵列），负责 **Track C（最小闭环标杆项目 + 种子避坑账本）**。

> 工作区边界：所有文件直接产出在当前目录（`tmp/audio-c-benchmark/`）下，严禁修改主仓文件。

### 目标
设计一个柴火创客空间 1 天工作坊内即可完成、且能一次性触发 `audio_gate.py` ≥80%（目标 15/15）门禁的最小闭环标杆项目：**`08-offline-voice-assistant-box`（离线桌面语音助手音箱：XIAO ESP32S3 + MAX98357A + Ø40 mm 4Ω 3W 密封音腔喇叭 + 双 INMP441 I2S 阵列麦克风）**。

### 交付物 1：`acoustic-audio-benchmark-prd.md`（目标入库 `docs/benchmarks/acoustic-audio-benchmark-prd.md`，参照 `../../templates/project-prd-template.md`）
必须明确：
1. **产品定位与 MVP 边界**：
   - 主控：Seeed XIAO ESP32S3（复用 `catalog/seeed-cots/xiao-esp32s3.yaml`），双 I2S（I2S0 接双 INMP441 立体声麦克风阵列，I2S1 接 MAX98357A 3W 功放，严禁冲突 Strapping 与 USB/UART 下载口）；
   - 放音子系统：MAX98357A（复用 `catalog/seeed-cots/max98357a-i2s-amp.yaml`）+ Ø40 mm 4Ω 3W 全频喇叭 + 独立密闭后腔（≥ 50 cm³，2.8 mm 壁厚 + 2 mm EVA 密封垫圈 + 开孔率 ≥ 50% 蜂窝网罩 + 3.5 mm 振膜前净空）；
   - 拾音子系统：顶面 2× INMP441 I2S MEMS 麦克风（间距 36 mm，距正面喇叭中心 ≥ 48 mm，独立硅胶/EVA 密封垫圈 + Ø2.0 mm 短通道 L/D ≤ 2.0 + 透声防尘网布 + 底进音 PCB 通孔）；
   - 供电：5V/2A USB-C 供电，MAX98357A 独立走 5V 轨（+ 470 µF + 0.1 µF 退耦 + `SD_MODE` 软启防爆音），严禁挂 XIAO 3.3V LDO；
   - 明确不做内置锂电池、不做低音倒相管/无源辐射器、不做外接屏幕。
2. **使用状态与交互（4 态）**：`IDLE 静音待机` / `LISTEN 唤醒拾音` / `SPEAK 语音播报` / `MUTE 硬件静音与开壳维护`。
3. **关键声学与电学校核（E2_calc，严禁编造 E3）**：后腔等效容积、网罩开孔率、拾音导管长径比、麦-喇叭距离、功放峰值电流 vs. 5V/2A 80% 裕量、I2S 引脚映射表。
4. **Stage 4 完整门禁命令链**：`audio_gate.py`（核心）+ `dfm_gate.py` + `budget_gate.py --density 1.24 --catalog-dir catalog` + `package_gate.py`，并附 15 条 `AUDIO-*` 规则覆盖矩阵（目标 15/15）。

### 交付物 2：`seed-pitfalls.yaml`（目标入库 `knowledge/domains/acoustic-audio/seed-pitfalls.yaml`，参照 `../../templates/pitfalls.yaml`）
编写 6 条创客空间音频/语音项目最高频真实踩坑项（每条含 `id`, `title`, `symptom`, `root_cause`, `prevention`, `check_rule_id` 对应公共契约 ID）：
1. `AUDIO-PIT-001`：裸喇叭直接贴在壳体面板上不做密封后腔，前后声波短路导致声音尖锐无低音
2. `AUDIO-PIT-002`：3D 打印出音网孔过密过小（开孔率 < 30%），高频闷在腔内且喷嘴糊死网孔
3. `AUDIO-PIT-003`：底进音 INMP441 麦克风未加密封垫圈且紧邻喇叭，播报时壳内声波直灌引发剧烈回声啸叫
4. `AUDIO-PIT-004`：把 MAX98357A 3W 功放接到开发板 3.3V LDO 上，一播报大音量就拉塌电压导致 ESP32 重启
5. `AUDIO-PIT-005`：把 BTL 功放（MAX98357A/PAM8403）的 OUT- 当作 GND 接到公共地或耳机座，上电即烧芯片
6. `AUDIO-PIT-006`：麦克风拾音孔做成细长深孔（L/D > 5），语音在中高频产生严重管腔共振失真
```
