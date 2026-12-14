# acoustic-audio 领域工程红线（Speaker Acoustic Cavity & Microphone Array Domain Pack · Wave 2-2 · Track A）

> 目标入库路径：`knowledge/domains/acoustic-audio/rules.md`。编号前缀为三路公共契约，**严禁擅自更改**。
> 本包为 Wave 2-2 领域包 `acoustic-audio`（扬声器音腔与麦克风阵列）的工程知识红线部分，与 `catalog/acoustic-audio/*.yaml` 下 8 张新增 COTS 器件卡配套（Track A 交付物 2）。

- **适用范围**：以 XIAO ESP32S3 / ESP32C3 类主控为核心，带 I2S / 模拟功放 + 裸振膜或自带腔体扬声器、I2S MEMS 麦克风（单麦 / 双麦阵列），装在 3D 打印声学外壳里、由 USB 5V 供电的桌面语音 / 音频设备（离线语音助手、对讲终端、提示音音箱等）。
- **关联资产**：
  - COTS 器件卡（同包，8 张，目标入库 `catalog/acoustic-audio/`）：`speaker-28mm-8ohm-1w`、`speaker-40mm-4ohm-3w`、`speaker-oval-3020-cavity-8ohm-2w`、`mic-inmp441-i2s-mems`、`mic-ics43434-i2s-mems`、`amp-pam8403-stereo-3w`、`acoustic-foam-gasket-eva-2mm`、`hardware-speaker-grille-mesh-cloth`
  - 已有主仓器件卡（`catalog/seeed-cots/`，本包不重复建卡）：`speaker-40mm-8ohm-2w.yaml`、`max98357a-i2s-amp.yaml`、`respeaker-xvf3800-44mm.yaml`、`xiao-esp32s3.yaml`、`xiao-esp32c3.yaml`
  - 主仓器件卡规范：`scripts/validate_catalog.py`、`catalog/seeed-cots/RESEARCH-PROTOCOL.md`
- **单位与坐标系**：`mm`、`cm3`、`deg`、`Ohm`、`W`、`A`、`uF`、`dB`；右手 Z 轴朝上，外壳底面为 Z=0，扬声器 / 麦克风正面朝向 +Z 或面板法线方向。
- **证据等级（诚实声明）**：**本包 15 条规则与 8 张器件卡一律为 `E1_wiki_only`**——阈值来自原厂 Wiki / 数据手册文字与行业通行声学设计惯例，**未做任何实物声压计 / 卡尺复测或装机验证，严禁标注或推断为 `E3_physical_verified`**。凡涉及具体模块的外形、孔位、引脚间距，入库字段均写明「待卡尺复核」；按 RESEARCH-PROTOCOL，`E1_wiki_only` 的器件只能做开放式 / 可调公差支架与压环，不得直接出紧配腔体。
- **阈值来源标记**：`◆` 行业通行设计惯例（工程经验值，非数据手册直证）｜`★` 原厂文档 / 规范直证。
- **机器校验约定**：每条规则给出可直接写入 Python `if` 语句的硬阈值表达式（100% 纯 Python 3.9 标准库，严禁 Python 3.12 同引号嵌套 f-string）；门禁脚本为 Track B 的 `audio_gate.py`，输入 `audio-spec.json` 字段名与下方代码块一致：`speakers[]`、`microphones[]`、`power_and_amp`、`i2s_bus`。缺失关键输入字段必须报 `FAIL` 或 `WARN`，禁止静默 PASS。

---

## 0. 硬规则速查总表（15 条）

| 规则 ID | 类别 | 硬阈值（摘要） | 证据等级 |
|---|---|---|---|
| `AUDIO-CAV-01` | 声学 / 音腔 | 裸振膜前/后声波严格隔离：`acoustic_short_circuit_sealed == true` 且 `gasket_present == true` | E1_wiki_only |
| `AUDIO-CAV-02` | 声学 / 音腔 | 有效后腔 `cavity_volume_cm3 >= 0.025 * speaker_dia_mm^2`；自带密闭腔豁免 | E1_wiki_only |
| `AUDIO-CAV-03` | 声学 / 网罩 | 开孔率 `>= 0.45`（`< 0.35` 硬 FAIL，`0.35–0.45` WARN）；单孔 `>= 1.8 mm`；栅格厚 `<= 2.5 mm` | E1_wiki_only |
| `AUDIO-CAV-04` | 结构 / 箱体 | FDM 壁厚 `>= 2.4 mm`（`< 2.0 mm` 硬 FAIL，`2.0–2.4` WARN）；无支撑跨度 `> 60 mm` 必加筋 | E1_wiki_only |
| `AUDIO-CAV-05` | 结构 / 净空 | 振膜前净空 `>= max(2.5, 2.0 * xmax_mm)`；`< 2.0 mm` 打底破音硬 FAIL | E1_wiki_only |
| `AUDIO-MIC-01` | 声学 / 拾音 | 拾音孔同轴偏差 `<= 0.5 mm`；`port_gasket_sealed == true` 隔绝机内漏声 | E1_wiki_only |
| `AUDIO-MIC-02` | 声学 / 通道 | `L/D <= 3.0` 且 `D >= 1.5 mm`；`L/D > 4.0` 或 `D < 1.0 mm` 硬 FAIL | E1_wiki_only |
| `AUDIO-MIC-03` | 声学 / 隔离 | 麦-喇叭中心距 `>= 40 mm`，否则须独立减振 + `aec_enabled == true`；禁共用未隔离刚性薄板 | E1_wiki_only |
| `AUDIO-MIC-04` | 声学 / 阵列 | `mic_count >= 2` 时相邻麦距 `>= 20 mm`；拾音孔正前方 `±60°` 锥角无遮挡 | E1_wiki_only |
| `AUDIO-MIC-05` | 声学 / 防护 | 防尘防风噪透声层已声明；底进音 MEMS 须 `bottom_port_pcb_hole_verified == true` | E1_wiki_only |
| `AUDIO-PWR-01` | 电气 / 匹配 | `speaker_ohm >= amp_min_ohm`；`speaker_rated_w >= 0.8 * effective_amp_w`，否则软件限幅 `< 0 dB` | E1_wiki_only |
| `AUDIO-PWR-02` | 电气 / 供电 | 总峰值 `<= 0.80 * supply_max_a`；`> 1 W` 禁挂 MCU 3.3V LDO；`>= 220 uF` + `>= 0.1 uF` 退耦 | E1_wiki_only |
| `AUDIO-PWR-03` | 电气 / BTL | BTL 输出 `OUT+`/`OUT-` 任一端接地或左右负端短接：硬 FAIL | E1_wiki_only |
| `AUDIO-PWR-04` | 电气 / I2S | 时钟/数据引脚零冲突；Strapping / UART0 / USB 下载口保护；双 I2S 须声明共享时钟或独立总线 | E1_wiki_only |
| `AUDIO-PWR-05` | 电气 / 接地 | 星形接地或回流分离已声明；`pop_suppression != "none"` 防爆音策略 | E1_wiki_only |

---

## 1. 扬声器音腔红线（`AUDIO-CAV-01` ~ `AUDIO-CAV-05`）

### `AUDIO-CAV-01`｜声学短路隔离：裸振膜前/后声波必须严格密封隔离

- **规则 ID**：`AUDIO-CAV-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for s in spec["speakers"]:
      if s["has_integrated_enclosure"]:
          continue  # 出厂自带密闭后腔，前后波已由厂家隔离
      if not s["acoustic_short_circuit_sealed"]:
          raise GateFail(f'AUDIO-CAV-01: {s["name"]} 裸振膜前/后声波未隔离，存在声学短路')
      if not s["gasket_present"]:
          raise GateFail(f'AUDIO-CAV-01: {s["name"]} 缺少密封垫圈/密封筋，装配缝隙即漏声缝')
  ```
- **物理机理**：振膜向前推空气时，背面同时在「抽」空气，前后声波相位相差 180°。若前后空间连通，声波会绕着振膜边缘从高压侧流向低压侧直接抵消——这就是声学短路（acoustic short circuit）。抵消程度与波长有关：波长远大于绕射路径的低频几乎完全抵消，等效于一个偶极子声源，低频以约 6 dB/oct 滚降，听感「尖锐、发闷、没有低音」<sup>◆</sup>。把振膜前后空间用壳体 + 密封垫圈彻底隔开（无限障板 / 密闭箱原理），低频才能建立起来。FDM 打印件的层纹与装配面天然有 0.1–0.3 mm 级缝隙，必须靠闭孔 EVA / 硅胶垫圈压缩 20–35% 填平（见 `acoustic-foam-gasket-eva-2mm` 工艺卡），只靠螺丝压紧塑料对塑料是密封不住的<sup>◆</sup>。
- **典型创客踩坑反例**：把裸喇叭用热熔胶随便粘在面板开孔上，四周留着一圈缝，放音乐只有「呲呲」的中高音；或做了后腔但面板与喇叭盆架之间没垫垫圈，低频从装配缝漏掉，音量一大还伴随「嘶嘶」漏气声。
- **证据等级**：`E1_wiki_only`（声学短路机理为电声学教科书结论；密封结构与垫圈要求为行业通行惯例 ◆）

### `AUDIO-CAV-02`｜有效后腔容积：`>= 0.025 × 口径²`，自带密闭腔豁免

- **规则 ID**：`AUDIO-CAV-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for s in spec["speakers"]:
      if s["has_integrated_enclosure"]:
          continue  # 自带出厂密闭后腔（如 3020 BOX 腔体喇叭）豁免外部大后腔
      v_min = 0.025 * s["diameter_mm"] ** 2   # cm3，口径以 mm 计
      if s["cavity_volume_cm3"] < v_min:
          raise GateFail(f'AUDIO-CAV-02: {s["name"]} 后腔 {s["cavity_volume_cm3"]:.1f} cm3 < 最小 {v_min:.1f} cm3')
  ```
- **物理机理**：密闭后腔里的空气是一个「空气弹簧」，与振膜悬挂系统串联。后腔越小，空气弹簧越硬，系统谐振频率相对裸喇叭谐振频率上移越多（密闭箱经典关系 \(f_{sys} = f_s \sqrt{1 + V_{as}/V_b}\)），低频下限被抬高、灵敏度下降，声音发干发尖<sup>◆</sup>。`V_min = 0.025 × d²`（d 为口径 mm，V 为 cm³）是创客级小喇叭「低频可听」的经验下限，不是 Hi-Fi 设计值——它保证空气弹簧刚度不至于把小喇叭本就不多的低频再吃掉一大截<sup>◆</sup>。注意「有效容积」要扣除磁钢、加强筋、PCB、线材占掉的体积；填充吸音棉可让等效容积再增大约 10–15%（等温化效应），但不得拿它当容积不足的主要补救手段<sup>◆</sup>。自带出厂密闭塑料音腔的 BOX 喇叭（如 3020 腔体喇叭）已由厂家完成声学负载设计，豁免本条，但代价是低频下限出厂即定死（此类喇叭 F0 常在 700–900 Hz），不要指望外加大腔体还能改善它<sup>★</sup>。
- **典型创客踩坑反例**：把 Ø40 mm 喇叭塞进工牌大小的 10 cm³ 打印壳里，人声播报像电话听筒；或容积按外壳外形算，忘了磁钢和隔壁电池占掉一半，实际有效容积只有标称的 40%。
- **证据等级**：`E1_wiki_only`（密闭箱空气弹簧机理为电声学教科书结论；0.025×d² 系数为创客工程经验值 ◆）

#### 附表 A｜常见创客喇叭口径最小密闭后腔容积速查（E1_wiki_only，◆ 经验值）

| 喇叭口径 | 最小有效后腔 `0.025×d²` | 参考内腔尺寸（内宽×内高×内深） | 对应本包器件卡 |
|---|---:|---|---|
| Ø28 mm | **≥ 19.6 cm³**（取整 20 cm³） | 40 × 40 × 12.5 mm ≈ 20.0 cm³ | `speaker-28mm-8ohm-1w` |
| Ø40 mm | **≥ 40.0 cm³** | 52 × 52 × 15.0 mm ≈ 40.6 cm³ | `speaker-40mm-4ohm-3w`、`speaker-40mm-8ohm-2w`（复用主仓） |
| Ø50 mm | **≥ 62.5 cm³** | 62 × 62 × 16.5 mm ≈ 63.4 cm³ | 同类 Ø50 全频喇叭 |

> 备注：内腔尺寸仅为满足容积的示例，壁厚另按 `AUDIO-CAV-04` ≥ 2.4 mm 计；有效容积须扣除磁钢 / 筋位 / 线材侵占。Track C 标杆项目对 Ø40 mm 取 ≥ 50 cm³（在 40 cm³ 红线上再留 ~25% 裕量）。

### `AUDIO-CAV-03`｜出音网孔开孔率 `>= 0.45`、单孔 `>= 1.8 mm`、栅格厚 `<= 2.5 mm`

- **规则 ID**：`AUDIO-CAV-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for s in spec["speakers"]:
      r = s["grille_open_area_ratio"]
      if r < 0.35:
          raise GateFail(f'AUDIO-CAV-03: {s["name"]} 网罩开孔率 {r:.2f} < 0.35，憋音硬 FAIL')
      if r < 0.45:
          gate.warn(f'AUDIO-CAV-03: {s["name"]} 网罩开孔率 {r:.2f} 落在 0.35–0.45 WARN 区')
      if s["grille_hole_min_mm"] < 1.8:
          raise GateFail(f'AUDIO-CAV-03: {s["name"]} 单孔 {s["grille_hole_min_mm"]:.1f} mm < 1.8 mm')
      if s["grille_thickness_mm"] > 2.5:
          raise GateFail(f'AUDIO-CAV-03: {s["name"]} 栅格厚 {s["grille_thickness_mm"]:.1f} mm > 2.5 mm')
  ```
- **物理机理**：网罩对声波是一个声阻 + 声质量元件。开孔率越低，空气质点被迫以更高速度挤过孔洞，粘滞损耗按流速平方增长，中高频被明显衰减（憋音、发闷）<sup>◆</sup>。单孔越小、栅格越厚，每个孔就是一根短管：孔内空气柱的声质量 ∝ 厚度/孔面积，厚壁小孔等效于给喇叭串了一个低通滤波器，还会在孔腔内形成驻波<sup>◆</sup>。FDM 工艺侧：0.4 mm 喷嘴打印 < 1.8 mm 的孔极易被首层膨胀和拉丝糊死，标称开孔率与实物严重不符；壁厚 > 2.5 mm 时孔的长径比恶化，声学损耗与打印堵孔风险同时上升<sup>◆</sup>。六角蜂窝圆孔阵列的实际开孔率可精确计算：`ratio = π/(2√3) × (hole_dia/pitch)² ≈ 0.9069 × (d/p)²`，设计时直接用该式反推孔径与孔距，不要凭感觉<sup>◆</sup>。
- **典型创客踩坑反例**：为了「好看」打了一面板 Ø1.0 mm @ 2.0 mm 间距的密孔（开孔率仅 22.7%），装上人声像蒙了层被子；或面板厚 4 mm 还打 1.5 mm 孔，打印完一半孔被糊死，实测开孔率不到标称的一半。
- **证据等级**：`E1_wiki_only`（0.45/0.35/1.8/2.5 均为创客工程经验阈值 ◆；蜂窝开孔率公式为几何直证）

#### 附表 B-1｜六角蜂窝圆孔阵列开孔率速查（`0.9069 × (d/p)²`，E1_wiki_only）

| 孔径 d | 孔距 p | 实际开孔率 | 判定（AUDIO-CAV-03） |
|---:|---:|---:|---|
| 2.4 mm | 3.2 mm | **51.0%** | PASS（推荐默认，Track C 标杆同款） |
| 2.0 mm | 2.6 mm | **53.7%** | PASS |
| 2.0 mm | 2.8 mm | **46.3%** | PASS（贴近下限） |
| 1.8 mm | 2.6 mm | **43.5%** | WARN（0.35–0.45） |
| 1.5 mm | 2.4 mm | 35.4% | **FAIL**（孔径 < 1.8 mm，开孔率也贴地） |
| 1.2 mm | 2.2 mm | 27.0% | **FAIL**（憋音 + FDM 糊孔） |

#### 附表 B-2｜Ø28 / Ø40 / Ø50 mm 喇叭网罩最小尺寸速查（E1_wiki_only，◆ 经验值）

| 喇叭口径 | 有效振膜直径 ≈ 0.8×d | 有效辐射面积 | 最小通声面积（≥ 辐射面积） | 45% 开孔率下网罩外径 |
|---|---:|---:|---:|---|
| Ø28 mm | ≈ 22.4 mm | ≈ 3.9 cm² | ≥ 3.9 cm² | **≥ Ø34 mm** |
| Ø40 mm | ≈ 32.0 mm | ≈ 8.0 cm² | ≥ 8.0 cm² | **≥ Ø48 mm** |
| Ø50 mm | ≈ 40.0 mm | ≈ 12.6 cm² | ≥ 12.6 cm² | **≥ Ø60 mm** |

> 备注：有效振膜直径按口径 0.8 倍估算（悬边不参与有效辐射）◆；网罩通声面积 = 网罩面积 × 开孔率，须不小于振膜有效辐射面积，否则等效于缩小了振膜。网罩内侧贴透声网布（`hardware-speaker-grille-mesh-cloth`）防尘时，网布自身透声损失另计，开孔率建议直接取 ≥ 50%。

### `AUDIO-CAV-04`｜腔体壁厚 `>= 2.4 mm` 防箱体共振，跨度 `> 60 mm` 必加筋

- **规则 ID**：`AUDIO-CAV-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for s in spec["speakers"]:
      w = s["wall_thickness_mm"]
      if w < 2.0:
          raise GateFail(f'AUDIO-CAV-04: {s["name"]} 腔壁 {w:.1f} mm < 2.0 mm，箱体共振硬 FAIL')
      if w < 2.4:
          gate.warn(f'AUDIO-CAV-04: {s["name"]} 腔壁 {w:.1f} mm 落在 2.0–2.4 mm WARN 区')
      if s["max_unsupported_span_mm"] > 60.0 and not s["internal_ribs"]:
          raise GateFail(f'AUDIO-CAV-04: {s["name"]} 无支撑跨度 {s["max_unsupported_span_mm"]:.0f} mm > 60 mm 未加加强筋')
  ```
- **物理机理**：密闭腔内声压随音乐起伏，腔壁是一块被周期性激励的板。板越薄、无支撑跨度越大，弯曲刚度越低，一阶弯曲模态频率越低、振幅越大——落入语音 / 音乐频带（200 Hz–4 kHz）时腔壁跟着「唱歌」，向外辐射二次声染色，还通过结构传声把振动送到同壳的麦克风上<sup>◆</sup>。提高壁厚（刚度 ∝ t³）与加加强筋（把大板分割成小板，一阶模态频率近似与跨度平方成反比）是最直接的两种手段。FDM 件 2.4 mm ≈ 6 圈 0.4 mm 周长，兼顾刚度、气密性与打印时间；< 2.0 mm（≤ 4 圈）时层间微孔漏气与板共振同时恶化<sup>◆</sup>。跨度 > 60 mm 的面板即使壁厚达标，一阶模态也大概率落进语音频带，必须加筋<sup>◆</sup>。
- **典型创客踩坑反例**：1.6 mm 壁厚的打印音箱放到某个低音鼓点就「嗡嗡」跟着响，手按住壳壁声音立刻干净；或 80 mm 宽的大平板侧壁不加筋，整机成了一面「鼓皮」，旁边的麦克风把壳体振动全拾了进去。
- **证据等级**：`E1_wiki_only`（板模态与刚度机理为结构声学教科书结论；2.4/2.0/60 为 FDM 创客工程经验阈值 ◆）

### `AUDIO-CAV-05`｜振膜前净空 `>= max(2.5, 2.0 × xmax)`，防大音量打底

- **规则 ID**：`AUDIO-CAV-05`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for s in spec["speakers"]:
      need = max(2.5, 2.0 * s["xmax_mm"])   # xmax 为线性峰值冲程
      c = s["cone_clearance_mm"]
      if c < 2.0:
          raise GateFail(f'AUDIO-CAV-05: {s["name"]} 振膜前净空 {c:.1f} mm < 2.0 mm，大音量打底硬 FAIL')
      if c < need:
          gate.warn(f'AUDIO-CAV-05: {s["name"]} 净空 {c:.1f} mm < 需求 {need:.1f} mm，裕量不足')
  ```
- **物理机理**：喇叭振膜与悬边（折环）在低频大信号下做活塞运动，峰值位移即线性冲程 xmax；小口径全频喇叭 xmax 常达 0.5–1.5 mm，且悬边隆起高度会随冲程进一步抬升<sup>◆</sup>。网罩内侧（含贴网布后的内表面）与振膜 / 悬边最高点的静态净空若小于约 2 倍 xmax，大音量低频时振膜就会周期性拍打网罩——「打底」产生啪啪破音，长期还会打裂振膜或磨穿网布<sup>◆</sup>。取 `max(2.5, 2×xmax)` 同时覆盖「小冲程喇叭也要留装配公差」与「大冲程喇叭按冲程放大」两种情况。网布必须绷平贴紧网罩内侧，松弛下垂的网布等于凭空吃掉净空<sup>◆</sup>。
- **典型创客踩坑反例**：网罩贴着悬边设计只留 1 mm，小音量试听正常，音量拉到 80% 就「啪啪」响，拆开发现振膜边缘一圈亮亮的摩擦痕；或网布用双面胶松松贴了一圈，中间下垂 1.5 mm 直接搭在振膜上。
- **证据等级**：`E1_wiki_only`（冲程与打底机理为电声通行结论；2.5/2.0/2×xmax 为创客工程经验阈值 ◆）

---

## 2. 麦克风声学通道红线（`AUDIO-MIC-01` ~ `AUDIO-MIC-05`）

### `AUDIO-MIC-01`｜拾音孔同轴对齐 `<= 0.5 mm` + 密封通道防机内漏声

- **规则 ID**：`AUDIO-MIC-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for m in spec["microphones"]:
      if m["port_offset_mm"] > 0.5:
          raise GateFail(f'AUDIO-MIC-01: {m["name"]} 拾音孔同轴偏差 {m["port_offset_mm"]:.2f} mm > 0.5 mm')
      if not m["port_gasket_sealed"]:
          raise GateFail(f'AUDIO-MIC-01: {m["name"]} 拾音通道未密封，机内喇叭漏声直灌麦克风')
  ```
- **物理机理**：MEMS 麦克风的进音孔很小（INMP441 模块 PCB 通孔约 Ø1.0 mm，芯片声孔更小），壳体拾音孔与它错位超过孔径的一半量级就会部分遮挡声路，灵敏度下降且频响出现不可控的峰谷<sup>◆</sup>。更致命的是未密封的通道：麦克风实际拾取的是「壳外声音 + 壳内声音」的叠加，而壳内充满自家喇叭的直达声与混响——这条寄生路径比外部回声路径短得多、能量大得多，AEC 的参考信号无法覆盖它，表现为播报时剧烈回声甚至啸叫<sup>◆</sup>。用压缩后的闭孔垫圈把「壳体拾音孔 → 麦克风声孔」围成一条独占密封通道，是消费电子声学的标准做法（Gore 声学设计指南对 foam gasket 的要求同理）<sup>★</sup>。0.5 mm 同轴上限对应 FDM 孔位公差 + 装配公差的可达精度<sup>◆</sup>。
- **典型创客踩坑反例**：INMP441 模块随手热熔胶固定在壳内，声孔离面板孔偏了 1.5 mm 且四周敞开，平时拾音还行，一播报就啸叫；或面板孔与模块孔之间隔着 3 mm 空腔没垫垫圈，整机成了「麦克风装在音箱里」。
- **证据等级**：`E1_wiki_only`（密封通道要求有原厂声学设计指南直证 ★；0.5 mm 为 FDM 装配经验阈值 ◆）

### `AUDIO-MIC-02`｜拾音通道长径比 `L/D <= 3.0`、孔径 `>= 1.5 mm`（亥姆霍兹共振避让）

- **规则 ID**：`AUDIO-MIC-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for m in spec["microphones"]:
      d = m["port_dia_mm"]
      ratio = m["duct_length_mm"] / d
      if ratio > 4.0 or d < 1.0:
          raise GateFail(f'AUDIO-MIC-02: {m["name"]} L/D={ratio:.1f} 或孔径 {d:.1f} mm 超限，窄带共振硬 FAIL')
      if ratio > 3.0 or d < 1.5:
          gate.warn(f'AUDIO-MIC-02: {m["name"]} L/D={ratio:.1f} 或孔径 {d:.1f} mm 落入 WARN 区')
  ```
- **物理机理**：拾音通道（孔 + 导管）内的空气柱有质量，麦克风前腔与垫圈围出的小空腔有顺性，二者构成亥姆霍兹共振器 \(f_H = \frac{c}{2\pi}\sqrt{\frac{A}{V \cdot L_{eff}}}\)；细长孔还可按四分之一波长管估算一阶管腔共振 \(f \approx c/(4L)\)<sup>◆</sup>。L = 6 mm、D = 1 mm 的细长深孔，一阶共振约 14 kHz；L = 10 mm 时降到约 8.6 kHz——正好扎进语音辅音频带，共振峰让录音带上尖锐的「金属哨色」，语音识别率骤降<sup>◆</sup>。把 L/D 压到 ≤ 3（如 Ø2.0 mm 孔配 ≤ 6 mm 总通道长）可把共振推到语音频带之外并压低 Q 值；孔径 ≥ 1.5 mm 同时降低粘滞声阻与灰尘堵塞概率<sup>◆</sup>。通道总长 = 面板壁厚 + 垫圈压缩后厚度 + 空气间隙，三段都要计入，不能只算面板厚<sup>◆</sup>。
- **典型创客踩坑反例**：6 mm 厚的装饰面板上直接打 Ø1 mm 拾音孔（L/D = 6），录音里 s/sh 辅音全带哨声；或面板 2.4 mm 本来达标，又叠了 2 mm 未压缩垫圈 + 2 mm 空气隙，总长 6.4 mm 配 Ø1.2 mm 孔，L/D 悄悄超 5。
- **证据等级**：`E1_wiki_only`（亥姆霍兹/管腔共振公式为声学教科书直证；3.0/4.0/1.5/1.0 为创客工程经验阈值 ◆）

### `AUDIO-MIC-03`｜麦-喇叭声学隔离：距离 `>= 40 mm` 或减振 + AEC，禁共用未隔离刚性薄板

- **规则 ID**：`AUDIO-MIC-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for m in spec["microphones"]:
      if m["shared_rigid_baffle_without_isolation"]:
          raise GateFail(f'AUDIO-MIC-03: {m["name"]} 与喇叭共用未隔离刚性薄板，结构传声直灌')
      if m["mic_to_speaker_dist_mm"] < 40.0:
          # 减振声明：独立 vibration_isolated 字段优先；缺省以密封垫圈（兼减振）计
          isolated = m.get("vibration_isolated", m["port_gasket_sealed"])
          if not (isolated and m["aec_enabled"]):
              raise GateFail(f'AUDIO-MIC-03: {m["name"]} 距喇叭 {m["mic_to_speaker_dist_mm"]:.0f} mm < 40 mm 且未同时声明减振+AEC')
  ```
- **物理机理**：桌面音箱喇叭在 0.1 m 处可产生 85–95 dB SPL，而 MEMS 麦克风灵敏度约 -26 dBFS @ 94 dB SPL——喇叭直达声比目标语音（0.5–1 m 外约 60–70 dB SPL）高 20–30 dB，AEC 需要在线性区把它减掉<sup>◆</sup>。距离每翻倍直达声衰减约 6 dB，40 mm 是把「壳内直达 + 结构传声」压到 AEC 可收敛范围的经验下限<sup>◆</sup>。比空气传声更隐蔽的是结构传声：喇叭盆架的振动经共用刚性薄板几乎无衰减地传到麦克风焊盘，MEMS 对基板振动同样敏感，这条路径非线性、时变，AEC 基本无效——所以共用未隔离薄板一律硬 FAIL，必须开隔振缝 / 独立支架 / 弹性垫圈断开刚性路径<sup>◆</sup>。距离不足 40 mm 时，「独立减振 + 硬件/软件 AEC」两件套缺一不可<sup>◆</sup>。
- **典型创客踩坑反例**：麦克风和喇叭都拧在同一块 2 mm 打印面板上、中心距 25 mm，开了 AEC 仍然播报时自激；把麦克风模块用硬螺丝柱直接锁在喇叭沉台旁边，录音里全是与音乐同步的「咯咯」结构声。
- **证据等级**：`E1_wiki_only`（MEMS 灵敏度为数据手册直证 ★；40 mm 与减振+AEC 组合为创客工程经验 ◆）

### `AUDIO-MIC-04`｜多麦阵列间距 `>= 20 mm`，拾音孔正前方 `±60°` 锥角无遮挡

- **规则 ID**：`AUDIO-MIC-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  import itertools
  import math
  mics = spec["microphones"]
  if len(mics) >= 2:
      for a, b in itertools.combinations(mics, 2):
          d = math.dist(a["pos_xy_mm"], b["pos_xy_mm"])
          if d < 20.0:
              raise GateFail(f'AUDIO-MIC-04: {a["name"]}-{b["name"]} 间距 {d:.1f} mm < 20 mm')
  for m in mics:
      if not m["acoustic_fov_clear"]:
          raise GateFail(f'AUDIO-MIC-04: {m["name"]} 拾音孔 ±60° 锥角内存在凸起遮挡')
  ```
- **物理机理**：双麦 / 多麦做波束成形与声源定位（DOA）靠的是声波到达各麦的时间差（TDOA）。间距过小时相位差淹没在采样与噪声误差里，DOA 方程病态，且两麦拾取的环境噪声高度相关，降噪增益消失——20 mm 是语音频带内可用的经验下限<sup>◆</sup>。间距上限受空间混叠约束：\(f_{alias} = c/(2d)\)，d = 20 mm 时约 8.6 kHz、d = 36 mm 时约 4.8 kHz，语音带宽（≤ 8 kHz）内 20–40 mm 是合理窗口<sup>◆</sup>。拾音孔正前方 ±60° 锥角内的凸起（螺柱、装饰环、过高的网罩边框）会对入射声产生衍射与反射，改变各频段的指向性，使阵列算法假设的自由场模型失效，故要求锥角内无遮挡<sup>◆</sup>。
- **典型创客踩坑反例**：两颗 INMP441 并排挤在 12 mm 内，DOA 输出全程乱跳；拾音孔周围做了一圈高 3 mm 的装饰凸台，正前方说话反而比斜 45° 说话录得小声。
- **证据等级**：`E1_wiki_only`（TDOA/空间混叠公式为阵列信号处理教科书直证；20 mm 与 ±60° 为创客工程经验 ◆）

### `AUDIO-MIC-05`｜防尘防风噪透声层声明 + 底进音 MEMS PCB 通孔核验

- **规则 ID**：`AUDIO-MIC-05`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  for m in spec["microphones"]:
      if not m["mesh_or_foam_declared"]:
          raise GateFail(f'AUDIO-MIC-05: {m["name"]} 未声明防尘/防喷透声网布或海绵')
      if m["port_type"] == "bottom_port" and not m["bottom_port_pcb_hole_verified"]:
          raise GateFail(f'AUDIO-MIC-05: {m["name"]} 底进音 MEMS 未核验 PCB 背面通孔对齐')
  ```
- **物理机理**：MEMS 声孔直通振膜背腔，灰尘 / 焊渣 / 纤维落入即永久损伤灵敏度；说话喷麦与风噪是气流直接冲击振膜产生的低频过载，一层透声网布或薄海绵把气流打散成湍流小涡，可显著抑制噗噗声，代价是轻微高频插入损耗（选声学专用网布，见 `hardware-speaker-grille-mesh-cloth`）<sup>◆</sup>。INMP441 / ICS-43434 均为**底进音**封装：声孔在芯片底面，声波必须穿过模块 PCB 上的通孔才能到达振膜<sup>★</sup>。模块焊到载板 / 载板贴壳安装时，若载板没有对齐的开孔、或开孔被丝印油墨 / 胶水 / 双面胶堵住，麦克风等于被捂死——这是底进音 MEMS 最高频的装配事故，必须在结构核验清单里显式打勾<sup>◆</sup>。
- **典型创客踩坑反例**：INMP441 模块平贴在一块没有开孔的载板上，录音响度只有正常的十分之一，排查半天以为是增益配置；或户外装置没加防风棉，一阵风录音全是「轰轰」低频过载。
- **证据等级**：`E1_wiki_only`（底进音封装与 L/R 立体声接法为 TDK 数据手册直证 ★；透声层要求为行业通行惯例 ◆）

---

## 3. 功放供电与总线红线（`AUDIO-PWR-01` ~ `AUDIO-PWR-05`）

### `AUDIO-PWR-01`｜功放-喇叭阻抗与功率匹配：禁低阻过载，超功率须软件限幅

- **规则 ID**：`AUDIO-PWR-01`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  p = spec["power_and_amp"]
  gain_db = min(0.0, p["software_gain_limit_db"])      # 仅负增益计为限幅
  eff_w = p["amp_output_w"] * (10.0 ** (gain_db / 10.0))  # 功率 ∝ 电压²，电压增益 x dB → 功率 ×10^(x/10)
  for s in spec["speakers"]:
      if s["rated_ohm"] < p["amp_min_ohm"]:
          raise GateFail(f'AUDIO-PWR-01: {s["name"]} {s["rated_ohm"]}Ω < 功放最小负载 {p["amp_min_ohm"]}Ω')
      if s["rated_w"] < 0.8 * eff_w:
          raise GateFail(f'AUDIO-PWR-01: {s["name"]} 额定 {s["rated_w"]}W < 0.8×有效输出 {eff_w:.1f}W，须 software_gain_limit_db<0 压回')
  ```
- **物理机理**：功放输出级按最小负载阻抗设计电流上限。负载阻抗低于下限（如 4Ω 功放挂 2Ω 喇叭）时输出电流翻倍，D 类功放触发过流 / 过温保护频繁静音，AB 类则可能直接烧输出管<sup>★</sup>。功率侧：喇叭额定功率是音圈长期散热能力，功放满功率正弦输出超过它即音圈过热脱胶、或机械冲程超限打底<sup>◆</sup>。数字音量 / 增益每降 1 dB，输出电压 ×10^(-1/20)，功率 ×10^(-1/10)——例如 -3 dB 即功率减半，这是「功放能力富余但喇叭吃不下」时最干净的解法：声明 `software_gain_limit_db < 0` 把有效输出压回喇叭额定功率的 80% 以内，而不是指望用户永远不把音量开满<sup>◆</sup>。
- **典型创客踩坑反例**：MAX98357A（最小 4Ω）挂两只 8Ω 喇叭并联成 4Ω 没问题，但挂 2Ω 汽车喇叭一播就静音重启；3W 功放直推 1W 小喇叭不设限幅，演示时音量拉满 30 秒音圈冒烟。
- **证据等级**：`E1_wiki_only`（功放最小负载与保护行为为数据手册直证 ★；0.8 系数与限幅策略为工程惯例 ◆）

### `AUDIO-PWR-02`｜供电裕量 `<= 0.80 × supply_max_a`，`> 1W` 禁挂 MCU 3.3V LDO，220 uF + 0.1 uF 退耦

- **规则 ID**：`AUDIO-PWR-02`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  p = spec["power_and_amp"]
  i_peak = p["mcu_peak_a"] + p["amp_peak_current_a"]
  if i_peak > 0.80 * p["supply_max_a"]:
      raise GateFail(f'AUDIO-PWR-02: 峰值 {i_peak:.2f} A > 0.80×供电上限 {p["supply_max_a"]:.2f} A')
  if p["amp_output_w"] > 1.0:
      if p["amp_on_mcu_3v3_ldo"]:
          raise GateFail('AUDIO-PWR-02: >1W 功放挂在 MCU 3.3V LDO 上，大音量必拉塌电压')
      if p["bulk_cap_uf"] < 220.0:
          raise GateFail(f'AUDIO-PWR-02: 功放就近大电容 {p["bulk_cap_uf"]:.0f} uF < 220 uF')
      if p["decoupling_cap_uf"] < 0.1:
          raise GateFail(f'AUDIO-PWR-02: 功放就近陶瓷退耦 {p["decoupling_cap_uf"]:.2f} uF < 0.1 uF')
  ```
- **物理机理**：D 类功放从电源抽取的电流随音频波形脉动，低音鼓点的瞬时电流可达平均值的数倍。开发板 3.3V LDO 额定通常仅 300–500 mA 且要优先保 MCU：1W 输出到 4Ω 负载、效率 90% 时功放输入电流已约 0.22 A，3W 时约 0.67 A——挂 LDO 必然在峰值把 3.3V 拉塌，ESP32 欠压复位，表现为「一播报大音量就重启」<sup>◆</sup>。正确做法：功放独立走 5V 轨，并在功放供电脚 15 mm 内放 ≥ 220 uF 电解（供给低频大电流瞬态）+ ≥ 0.1 uF 陶瓷（吸收 D 类数百 kHz 开关沿）<sup>★</sup>。系统总峰值（MCU 射频峰值 + 功放峰值）压在供电上限的 80% 以内，覆盖 USB 线阻、接口接触电阻与电源标称虚高<sup>◆</sup>。参考量级：XIAO ESP32S3 峰值 350 mA（主仓卡 ★）+ MAX98357A 峰值 800 mA（主仓卡 ★）= 1.15 A ≤ 0.8 × 2 A = 1.6 A，5V/2A USB-C 供电成立。
- **典型创客踩坑反例**：MAX98357A 的 VIN 接 XIAO 的 3V3 引脚，小声没事、音量大就重启，串口日志全是 brownout；或功放供电只放了一颗 10 uF 陶瓷，低音一响电源纹波把 I2S 都干扰出杂音。
- **证据等级**：`E1_wiki_only`（MAX98357A 退耦要求为原厂数据手册/主仓卡直证 ★；0.80 裕量与 220 uF 下限为工程惯例 ◆）

### `AUDIO-PWR-03`｜BTL 桥接输出严禁接地或左右负端短接

- **规则 ID**：`AUDIO-PWR-03`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  p = spec["power_and_amp"]
  if p["topology"] == "btl" and p["btl_output_grounded_or_shared"]:
      raise GateFail('AUDIO-PWR-03: BTL 输出 OUT+/OUT- 接地或左右负端共地短接，上电即烧')
  ```
- **物理机理**：BTL（Bridge-Tied Load）功放的两个输出端都是主动驱动的半桥：OUT+ 与 OUT- 各输出反相的 PWM，负载两端差分电压摆幅是单端的 2 倍，同电压下功率 ×4<sup>★</sup>。**OUT- 不是地**——它静态时坐在 VDD/2，动态时全力摆动。把 OUT- 接 GND 等于把一个半桥的输出直接短路到地，上电即过流；把立体声功放左右声道的 OUT- 并在一起「共地」，等于两个独立半桥互相短接，同样烧芯片<sup>★</sup>。MAX98357A / PAM8403 均为 BTL 输出（主仓 MAX98357A 卡已明示「严禁将 SPK- 接 GND」）。推论：BTL 输出不能接共地耳机座、不能接任何单端输入的设备（示波器地夹、有源音箱 AUX），测量必须用差分方式<sup>◆</sup>。
- **典型创客踩坑反例**：把 PAM8403 的 L-、R- 拧在一起接公共地「省一根线」，上电芯片冒烟；或用示波器地夹夹住 MAX98357A 的 SPK- 想看波形，地夹一夹功放就保护关断。
- **证据等级**：`E1_wiki_only`（BTL 拓扑与禁接地为原厂数据手册直证 ★）

### `AUDIO-PWR-04`｜I2S 时钟/数据引脚零冲突 + Strapping / UART0 / USB 保护

- **规则 ID**：`AUDIO-PWR-04`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  bus = spec["i2s_bus"]
  owners = {}
  for b in bus["buses"]:
      for key in ("bclk_gpio", "lrclk_gpio", "data_gpio"):
          g = b[key]
          if g in owners:
              # 时钟线允许共享，但必须显式声明 shared_clock_declared 且两总线同采样率
              clock_share_ok = key in ("bclk_gpio", "lrclk_gpio") and bus["shared_clock_declared"]
              if not clock_share_ok:
                  raise GateFail(f'AUDIO-PWR-04: GPIO{g} 被 {owners[g]} 与 {b["bus_id"]} 重复占用')
          owners[g] = b["bus_id"]
  if bus["strapping_conflict"]:
      raise GateFail('AUDIO-PWR-04: I2S 占用/误拉 Strapping 脚（S3: GPIO0/3/45/46）')
  if bus["debug_port_conflict"]:
      raise GateFail('AUDIO-PWR-04: I2S 强占 UART0/USB 下载口（S3: GPIO43/44、GPIO19/20）')
  ```
- **物理机理**：I2S 是源同步总线，BCLK/LRCLK 由主设备驱动，一条总线上不允许第二个驱动源；数据线虽可挂多个三态从设备（INMP441 的 L/R 引脚让两颗麦分别只在左/右半帧驱动 SD 线，官方支持双麦共线立体声 ★），但不同总线的时钟若被随手并在不同 GPIO 上又配置成不同采样率，两个外设会互相拉扯时钟沿，录音与放音同时出杂音<sup>◆</sup>。ESP32-S3 有两个独立 I2S 控制器（I2S0/I2S1），可各自独立时钟——「双 I2S 独立总线」与「单总线共享时钟（全双工、同采样率）」两种方案都合法，但必须显式声明，禁止含糊<sup>★</sup>。Strapping 脚（S3: GPIO0/3/45/46）复位瞬间被外设拉错电平会进错启动模式；UART0（XIAO S3 的 D6/D7 = GPIO43/44）与原生 USB（GPIO19/20）是烧录与排错的生命线，一律保留<sup>★</sup>。
- **典型创客踩坑反例**：把功放 BCLK 与麦克风 SCK 各接一个 GPIO 却都配 48 kHz 独立时钟，播放录音时两边都出「沙沙」声；或把 I2S 数据线接到 D6（UART0 TX），烧录后串口日志全花，想排错都没了通道。
- **证据等级**：`E1_wiki_only`（INMP441 双麦共线与 S3 双 I2S 为原厂文档直证 ★；布线策略为工程惯例 ◆）

#### 附表 C｜Seeed XIAO ESP32S3 双 I2S 推荐引脚映射（MAX98357A + 2×INMP441，E1_wiki_only）

| 子系统 | 信号 | XIAO 引脚 | 芯片 GPIO | 说明 |
|---|---|---|---|---|
| I2S0（RX，双麦阵列） | BCLK | D8 | GPIO7 | 两颗 INMP441 的 SCK 并接 |
| I2S0（RX，双麦阵列） | LRCLK/WS | D9 | GPIO8 | 两颗 INMP441 的 WS 并接 |
| I2S0（RX，双麦阵列） | SD（数据入） | D10 | GPIO9 | 两颗 INMP441 的 SD **并接同一线**；L/R 脚一颗接 GND（左）、一颗接 VDD（右）★ |
| I2S1（TX，功放） | BCLK | D0 | GPIO1 | MAX98357A BCLK |
| I2S1（TX，功放） | LRC | D1 | GPIO2 | MAX98357A LRC |
| I2S1（TX，功放） | DIN（数据出） | D3 | GPIO4 | MAX98357A DIN |
| 功放控制 | SD_MODE | D4 | GPIO5 | 软启防爆音（AUDIO-PWR-05）；与默认 SDA 复用，见注意事项 3 |
| 保留 | UART0 TX/RX | D6/D7 | GPIO43/44 | 串口日志 / 下载，禁占 ★ |
| 保留 | Strapping | D2 | GPIO3 | 不外加上下拉 ★ |
| 保留 | 默认 SCL | D5 | GPIO6 | 留给 I²C 扩展 |

> **注意事项**：
> 1. ESP32-S3 的 I2S0/I2S1 相互独立，上表为「独立双总线」方案，`shared_clock_declared = false`；若改用单总线全双工共享 BCLK/WS，则麦与功放必须同采样率，且帧格式取 64×fs（INMP441 硬性要求每 WS 帧 64 个 SCK ★；MAX98357A 自动适配常见 BCLK/LRCLK 比 ★）。
> 2. INMP441 一条 I2S 总线最多挂 2 颗（L/R 各一）★；要 4 麦以上请改用 I2S1 再挂一对或换 TDM 器件（如主仓 `respeaker-xvf3800-44mm` 方案）。
> 3. D4/D5 是默认 I²C 脚：本方案占用 D4 做 SD_MODE 后，硬件 I²C 只剩 D5 一根，不可用。若项目还要挂 I²C 传感器，可把 SD_MODE 改为 RC 软启（电阻上拉 + 电容对地延时，阻容值按 MAX98357A 数据手册 SD_MODE 阈值表核算），腾出 D4/D5——RC 软启同样满足 `pop_suppression != "none"`。
> 4. GPIO0（BOOT）、GPIO45/46 未引到 XIAO 排针；GPIO19/20 为原生 USB D-/D+，不在排针上，勿在自定义载板上挪用 ★。

### `AUDIO-PWR-05`｜星形接地回流隔离 + 开机防爆音（Pop/Click）策略声明

- **规则 ID**：`AUDIO-PWR-05`
- **硬阈值（可写进 Python if 语句）**：
  ```python
  p = spec["power_and_amp"]
  if not p["star_ground_or_separated_return"]:
      raise GateFail('AUDIO-PWR-05: 未声明麦参考地与功放大电流地分离/星形接地')
  if p["pop_suppression"] in ("none", "", None):
      raise GateFail('AUDIO-PWR-05: 未声明防爆音策略（如 sd_mode_soft_start / software_ramp）')
  ```
- **物理机理**：功放的回流是随音乐起伏的大电流（安培级脉动），流经 PCB 走线 / 杜邦线的毫欧级电阻时产生毫伏级压降。若麦克风模块的 GND 串在这条回流路径上（菊花链地），这个压降直接调制麦克风的参考地——MEMS 的 PSRR 再高也架不住地本身在动，表现为录音里与播放同步的「嗡嗡 / 滋滋」声<sup>◆</sup>。星形接地：麦地与小信号地单独回电源入口，功放大电流地单独回电源入口，两条回流只在电源端一点汇合<sup>◆</sup>。开机爆音（Pop/Click）来自功放使能瞬间输出端从 0 跳到 VDD/2 的阶跃给喇叭一个直流冲击：MAX98357A 用 SD_MODE 引脚软启（先静音、时钟稳定后再使能）、或固件对输出做数字斜坡（software ramp），都是有效声明值；「上电直接全速输出」不算策略<sup>★</sup>。
- **典型创客踩坑反例**：麦克风 GND 从功放的 GND 焊盘上引出来「顺路」，一播放录音底噪就同步起伏；MAX98357A 的 SD 直接拉高，每次上电喇叭「啪」一声，安静的教室里吓一跳。
- **证据等级**：`E1_wiki_only`（SD_MODE 软启为原厂数据手册直证 ★；星形接地为音频工程通行惯例 ◆）

---

## 4. 与 Track B / Track C 的对接说明

- **Track B（`audio_gate.py`）**：本文件 15 段 `if` 代码块的字段名与 `audio-spec.json` 契约一一对应，可直接移植；`GateFail` / `gate.warn` 为门禁脚本的异常与告警接口。缺失关键字段时按公共契约报 FAIL/WARN，禁止静默 PASS。
- **Track C（标杆项目）**：Ø40 mm 4Ω 3W 喇叭 + ≥ 50 cm³ 密闭后腔 + 2.8 mm 壁厚 + 51% 蜂窝网罩 + 3.5 mm 净空 + 双 INMP441 @ 36 mm 间距 / 距喇叭 ≥ 48 mm + Ø2.0 mm 短通道 + 5V/2A 独立供电（1.15 A ≤ 1.6 A）+ SD_MODE 软启，即为 15/15 全绿的参考参数组。
- **器件卡证据晋级**：8 张新卡当前均为 `E1_wiki_only`，结构一律开放式 / 可调公差 + 压环 / 垫圈；实物卡尺复测后按 RESEARCH-PROTOCOL Step 5 回写晋级，严禁提前标注 E2/E3。