---
id: LSN-0030
title: "特征级概念保真门禁、旋转体外包络约束、半透明视口与 test7 人机对标经验"
type: lesson
source_experiments: []
source_projects: ["rfid-lock-lamp-box (test7 external run)"]
skills: []
applies_to_process: [3d-printing, industrial-design, hybrid-fabrication, cad-qa]
applies_to_hardware: [xiao-esp32c3, grove-nfc-pn532, ws2812b, n20-motor]
applies_to_tools: [ortho_measure, dfm_gate, fab_cockpit, manifold3d]
lifecycle: draft
evidence: E1
created: 2026-12-12
last_reused: 2026-12-12
supersedes: []
---

# 特征级概念保真门禁、旋转体外包络约束、半透明视口与 test7 人机对标经验

## 一句话经验

**Silhouette IoU 只裁判外轮廓包络，对内凹灯缝、状态灯槽 Z 高度、顶盖比例、侧壁细微穿出与半透明光学结构完全失明**；必须将 Stage 1B 升级为「工艺可制造性护栏 + 外部开孔穷举 + `visual_features` Z-band 契约」，在 `dfm_gate.py` 中启用 `--max-radius` 外包络防穿出硬门禁与 `< 1.0 cm³` 微零件预警，在 `build_cockpit.py` 中支持 `parts[].opacity` 半透明渲染，并用「正视并排对标 + 剖面光源共位核验」补齐概念到 CAD 的最后一公里。

## 来源与上下文

- **外部实测项目**：`test7/projects/rfid-lock-lamp-box`（Ø95 × 160 mm 桌面 RFID 锁控发光盒，Stage 0–5 全闭环至 v1.3，16 件水密 STL + KiCad 9 双板 PCB + PlatformIO ESP32-C3 固件 + 71 文件制造包 0 断链）。
- **人类标杆对标**：Fab Academy 2025 Bhutan Lab 学员 Bir Maya Rai 的同类终期项目（XIAO ESP32-C3 + RFID + 12V 电磁铁 + 15 颗 NeoPixel + DFPlayer Mini 语音反馈 + 3D 打印半透明灯罩 + 激光切割木/亚克力抽屉盒，总 BOM `$69.51`）。
- **证据级别**：`E1`（数字仿真、视觉逐帧审计、KiCad/DFM/固件全门禁验证，尚待物理 Gate 2 打样）。

## 预期与实际

1. **外轮廓高分掩盖特征级严重错位（Silhouette IoU 盲区）**：
   - `test7` 中选概念图（`concept-c.jpg` + `concept-ortho-3view.jpg`）清晰呈现：底部抽屉（`z ≈ 0..22`）、抽屉正上方短青绿状态光槽（`z ≈ 26`）、上下分界处 360° 发光腰环（`z ≈ 64`）、烟熏半透明外筒 + 内部竖纹乳白发光柱（`z ≈ 65..156`）与 4 mm 薄金属顶盖（`z ≈ 156..160`）。
   - 但 `rev9b` 实测 `ortho_measure.py compare` 拿到 `silhouette_iou = 0.9483`、`hd_error = 0.007` PASS，实际结构却把状态光槽移到 `z 70..74`、把 360° 环移到 `z 124..130`、把 4 mm 薄顶盖拉长成 30 mm 实心柱（`z 130..160`），且灯罩被渲染成不透明深灰实心筒。
2. **光表达与光源 Z 轴错位（PIT-009 返工两轮）**：
   - 首版 `rev9` 把青绿导光 slit 放在 `z 64..68`，而剖面里真正的 WS2812 灯珠环在 `z 70.2`，光带悬在光源下方 6 mm；直至人工对比剖面图打回，才在 `rev9b` 改为共 Z 共轴。
3. **内部直隔墙穿出圆柱外壁（PIT-009）**：
   - 88 mm 宽的后隔墙直盒未与 Ø95 外圆柱求交，直角棱角以 `r_max = 53.25 mm > 47.5 mm` 穿出外圆壳形成尖锐鳍凸，而水密门禁与 2D 轮廓裁判均未报错。
4. **AI 三视图俯视图比例虚胖与 CDN 假 PNG（PIT-001 / PIT-002 / PIT-003）**：
   - AI 生成的正交三视图中，FRONT 与 SIDE 宽/高误差仅 `0.0% / 0.8%`，但 TOP 俯视图面板独立膨胀 `+18.6%`（`159px` vs `132px`）；
   - CDN 返回 HTTP 515 纯文本 `'Bad Gateway'` 却被存为 `.png`，导致解析器异常崩溃；
   - 三视图提示词漏写背面 USB-C 接口（`12×7 mm`），造成外部开孔脱节。
5. **与人类作者对标的工艺与零件碎片化差距**：
   - `test7` 采用纯 FDM 拆出 **16 件 STL**，其中 5 个小件体积不足 `1.0 cm³`（`bolt-slider 0.2 cm³`、`pcb-carrier 0.2 cm³`、`motor-clamp 0.4 cm³`、`switch-bracket-bolt 0.4 cm³`、`cam 0.8 cm³`），实物打印极易翘边、层间折断；
   - 反观人类作者采用**混合工艺**（激光切割箱体 + 3D 打印半透明薄壁灯罩 + 现成电磁铁 + 语音反馈模块），结构更稳健、透光效果自然且互动体验更完整。
6. **Grove NFC PN532 尺寸文档冲突（PIT-004）**：
   - Grove NFC PN532 v1.1（SKU `113020006`）官方 Wiki 标 `25.43×20.35 mm`，而官方 EAGLE `.brd` 为 `40.2×20.5 mm`（Grove 1×2 标准），已按 `E1_wiki_only` + `source_conflict` 沉淀入 `catalog/seeed-cots/grove-nfc-pn532.yaml`，装配结构须预留开放滑槽待到货卡尺实测晋升 E3。

## 根因与替代解释

- **单一外轮廓指标缺位**：2D 二值掩膜 IoU 天生抹平表面材质、透明度、内凹缝隙与内部光源耦合关系；
- **渲染器能力局限**：WebGL 驾驶舱所有 STL 零件写死 `alpha = 1.0`，让灯具类项目的半透明罩与实体壳无法区分，视觉自检因此失去透视内胆的能力；
- **工艺与概念脱钩**：Stage 1 允许文生图画出纯 FDM 无法实现的「双层烟熏光学玻璃」效果图，迫使 Stage 3 CAD 在不可制造的外观上强行妥协。

## 修复与复测

主仓 `v0.8.8` 已从工具、模板、契约与标准件库四层同步加固：

1. **`tools/fab_cad/ortho_measure.py`**：
   - `load_rgb_image()` 增加 PNG/JPG/WEBP 文件头魔数校验，遇 HTTP 502/515 错误页直接给出可执行重试提示（治本 PIT-002）；
   - `cmd_analyze()` 新增 `scale_source_rule: "FRONT_OR_SIDE_ONLY"` 与 `top_view_scale_warning`（TOP 与 FRONT 宽度偏差 `> 10%` 即显式告警，禁止拿 AI 俯视图标定外径，治本 PIT-001）；
   - `cmd_compare()` 输出 `feature_fidelity_reminder`，明确提示 Silhouette IoU 不替代特征级 Z-band 对标。
2. **`tools/fab_gates/dfm_gate.py`**：
   - 每件 STL 新增 `max_radius_xy_mm` 与 `volume_cm3` 遥测；
   - 新增 `--max-radius <mm>` 旋转体外包络硬门禁（任意顶点超 `limit + 0.05 mm` 直接 `FAIL` 并定位穿出件与超限毫米数，治本 PIT-009）；
   - 新增 `fdm_micro_parts_lt_1cm3` 自动预警（`< 1.0 cm³` 微零件建议与主底座/隔墙一体化合并）。
3. **`tools/fab_cockpit/build_cockpit.py` + `manifest-schema.md`**：
   - 新增 `parts[].opacity`（`0.05`–`1.0`），WebGL 透明通道按先渲染内部 `CTX_VOLS`（PCB/LED 环）、再叠加半透明外罩的顺序绘制，并保留清晰轮廓棱线，使灯罩、导光带与亚克力罩在 3D 视口中真实透出内部光源。
4. **模板与契约升级**：
   - `templates/ortho-3view-prompt-template.md` 新增第 0 节（工艺可制造性护栏 + 外部开孔穷举 PIT-003）与第 4 节（`constraints.yaml` 必填 `visual_features` Z-band 契约与并排复核流程）；
   - `catalog/seeed-cots/grove-nfc-pn532.yaml` 纳入标准件库；
   - `AGENTS.md` Stage 1 / Rule 2 / Rule 12 同步固化以上门禁。

## 可复用规则

1. **先锁工艺再画效果图**：纯 FDM 项目禁止在概念图中画双层光学玻璃效果；若要透明外筒或木/亚克力盒体，必须在 BOM 中显式引入标准亚克力管或激光切割混合工艺。
2. **绝不拿 AI 俯视图算尺寸**：`ortho_measure.py analyze` 触发 `top_view_scale_warning` 时，所有外径与高度比例只采信 FRONT/SIDE 视图。
3. **`visual_features` Z-band 账本 + 光源共位**：所有关键外观特征（抽屉、状态光槽、发光环、透光罩、顶盖）在写 CAD 前写入 `constraints.yaml`（误差 `±3 mm`），且每个导光窗/发光缝必须在剖面图里与真实 LED 光源共 Z 共轴。
4. **旋转体强制 `--max-radius` 外包络校验**：内部隔墙、支架必须与外圆柱求交，`dfm_gate.py --max-radius <R>` 0 超限顶点才算通过。
5. **抑制微零件碎片化**：`dfm_gate.py` 报出 `< 1.0 cm³` 的 FDM 微零件时，优先合并进主壳体或隔墙，减少拆件数与装配脆弱点。

## 复用记录

| 日期 | 实验／项目 | 条件是否相同 | 结果 | 对规则的修改 |
|---|---|---|---|---|
| 2026-12-12 | `rfid-lock-lamp-box (test7)` | 首次外挂端到端验证 + Fab Academy 2025 人类作者对标 | 检出 5 类系统性盲区并完成 `v0.8.8` 工具链与契约加固 | 首次沉淀为 `LSN-0030` |
