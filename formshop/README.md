# FORMSHOP Fab · 从想法到首件

**直接在打开本仓库的 Codex 对话里说「我想做……」就能开始。** 你可以只描述一个动作、一个使用场景，或一个想解决的问题。无需选品类、打开工作台或先准备图纸。

## 在对话里做自己的作品

第一次沟通时，Codex 按 [仓库协作流程](../AGENTS.md) 向你确认影响设计的关键条件。已有信息不用重复。你可以随时改主意，要求重新比较方案或修改前一版。每次改变尺寸或功能，都要重新检查受影响的文件。

| 阶段 | 你会看到什么 | 需要你决定什么 |
| --- | --- | --- |
| 0 需求 | 最多五个问题，涵盖谁用、怎样用、第一版做什么、手边的设备和材料、尺寸与供电限制。回答后更新一页需求书 `prd.md` 和项目页 `guide/index.html` | 确认需求与验收动作后再出方案 |
| 1 方案 | 在同一个项目页比较 2–3 套外观、结构与装配思路，了解加工时间估算和取舍。涉及电子时补充电源与信号关系 | 选定方向后再核对三视图和比例 |
| 2 尺寸与接口 | 对照器件卡、规格书和实测记录，更新约束与参数文件。缺少依据的尺寸标为待核实 | 核对手中器件的具体版本、材料与关键尺寸 |
| 3 制作文件 | 按作品需要编写生成脚本，输出 CAD、STL 或切割图、物料清单。带电子功能时再准备接线、原理图、PCB 和固件等 | 先看最难验证的配合或动作，决定先做哪一件试样 |
| 4 数字检查 | 分项列出几何、装配、电路、固件等检查结果和未验证项。修正后重新运行相应检查 | 判断还缺哪些测试和证据 |
| 5 交付与试制 | 更新离线项目页、文件包和装配说明，检查解压后的链接 | 记录首件实测与整机验收结果，决定下一轮改动 |

你可以在新对话里说「继续 `projects/<项目目录>/`，读需求、项目清单和已有检查记录，从上次确认的位置接着做」。把尖括号部分换成实际目录名。设计文件、数字检查、首件实测和整机验收分别记录，只有对应版本可以引用它的试验结果。

### 复核项目页的生成过程

以下为 Codex 在仓库根目录可用的原始工具。想手动复现时，先检查环境，再用独立目录初始化一次。将 `fs-my-project` 和标题换成自己的项目。

```sh
python3 scripts/doctor.py
python3 scripts/init_project.py fs-my-project --title '我的作品'
```

根据实际需求填写 `projects/fs-my-project/prd.md` 和 `guide/cockpit-manifest.json` 中的 `prd_summary`，将 `stage` 设为 0。初始化脚本中的示例尺寸、硬件和电源参数应逐项清理。每次修改清单后重新编译，再打开该项目的 `guide/index.html`。

```sh
python3 tools/fab_cockpit/build_cockpit.py projects/fs-my-project/guide/cockpit-manifest.json
python3 fab.py sync fs-my-project
```

最后一行把当前项目页和目录快照同步到本机工作台，不发送对话或上传文件。若已在网页中进行设计，请等本轮结束后再从命令行同步。详见 [清单格式](../tools/fab_cockpit/manifest-schema.md) 和 [工程检查工具](../tools/fab_gates/)。需要检查自制电路板时使用 KiCad 9，固件目标板编译需要相应编译环境。没有运行的检查保持未验证。

## 可选的本机网页

需要在浏览器里对话或下载项目时，已配置环境的 Mac 可以双击 [formshop-fab.command](../formshop-fab.command)。也可以在仓库根目录手动启动。推荐 Python 3.13。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-formshop.txt
.venv/bin/python fab.py serve
```

网页只监听本机地址。保留终端窗口，结束时按 Ctrl+C。首页可直接输入想法，后续在「本机作品」里打开同一项目继续。要另起一件作品，点击「新建作品」。

- **发送前**请确认本机已安装并登录 Codex CLI，网络可用。点击「发送给 Codex」后，CLI 联网处理对话和当前项目。每轮使用独立的临时工作目录，包含当前项目和仓库公开工具、资料。工程命令在 Codex 的 `workspace-write` 沙箱内运行。请勿提交未获授权的资料。
- **保存位置**为 `projects/fs-<id>/`。网页对话和版本快照位于 `workshop/open/<id>/`。这两类目录默认由 Git 忽略，请另行备份重要版本。
- **下载项目快照 ZIP** 获取当前工作版本。在线预览仅供静态阅读，交互功能需解压后打开 `guide/index.html`。早期版本可能仅包含需求和待确认项。是否能加工要看对应的检查结果和现场条件。

## 可选的离线工具

网页底部的「离线工具」进入 `/samples`，仅这个页面使用本地规则提取参数，不调用在线模型。适合复现以下几项实验。核对标有「建议」的设计假设后再生成。其他描述只保存为离线需求单。想开发新结构时，回到首页或直接在 Codex 对话里说明想法。

| 可以说的话 | 实际交付 | 还需要做的试验 |
| --- | --- | --- |
| 做手机支架，含壳宽 76 mm、厚 11 mm、倾角 65 度 | 单体主件和试片 STL、侧视和正视图、用料与装配说明 | 测槽宽，试插，检查触屏时能否稳定 |
| 激光切割 2 块矩形板，宽 80 mm、高 50 mm、厚 3 mm、中心孔径 6 mm | 1:1 SVG、数量与尺寸表、预览。孔径填 0 可不打孔 | 核对材料、设备幅面、切缝与实际配合 |
| 做五瓣折纸莲灯，花瓣长 72 mm，退开 4 秒后恢复观察 | 花冠三种 STL、工位与用量、状态机源码与主机测试、原版 B 路线 PCB 和接线参考 | 先试花冠，底座及传动未放行。仍需整机工程设计与实测 |

### 离线示例的命令行与复现

在仓库根目录执行。折纸莲还需 C++17 编译器。`plan` 只分析输入，`build` 要求所有参数齐全，`--kind custom` 只保存需求。

```sh
.venv/bin/python fab.py plan '做一盏五瓣折纸莲灯'
.venv/bin/python fab.py build '做五瓣折纸莲灯，花瓣长72毫米，退开4秒恢复观察'
.venv/bin/python fab.py build '手机支架，含壳宽76毫米、厚11毫米，倾角65度'
.venv/bin/python fab.py rebuild formshop/panel.json
.venv/bin/python -m unittest -v formshop.test_pipeline formshop.test_projects
python3 scripts/validate_repo.py
```

- 离线示例保存于 `workshop/日期-时间-编号/`，包括可离线打开的 `project/index.html` 和 `project.zip`。目录随仓库保存在本机，由 .gitignore 排除。重要版本另存备份。
- 复制 [panel.json](panel.json) 可自定义多种简单多边形和圆孔。坐标以毫米为单位，X 向右、Y 向下。holes 每项为圆心 X、Y、直径。按外框排版，以 5 mm 为间隔。检查闭合、自交、孔边界、重合及件数。未做切缝补偿。
- 编辑下载包内 design.json 的 spec，运行 `python3 fab.py rebuild 文件路径`。脚本会重建项目并核对 ZIP 中每份文件的 SHA-256，旧文件保留。用 field-test.csv 记录测量和偏差，把决定采纳的改动写回下一版。
- 离线示例只处理各自已有的参数。要加入新的离线示例，需同时更新 `engine.py` 的参数、生成逻辑、预览和自动测试。普通新项目可以直接在自己的项目目录里开发。

### 折纸莲的检查范围

原始 [Project 01](../projects/01-fab-genome/experiment-plan.md) 的参数与机构思路来自柴火创客空间 × Seeed Studio 及贡献者。这里重新设计花冠、夹槽和支耳，沿用原有齿形函数和安装接口。五个工位采用 18°、90°、162°、226°、314°，避开原四颗螺栓。六个工位按 60° 均布。几何检查只覆盖花冠，按 2° 间隔抽查 0–74° 的 38 个姿态。未覆盖螺母扫掠、齿条啮合与底座装配。

原版底座参考件逐一运行 dfm_gate。多壳体、非流形边或退化三角面会列入 reference/base-mesh-audit.json。原版底座和传动 STL 均不进入本次打印目录。固件修订观察态阈值和等待逻辑，主机仿真与实际目标板测试分别记录。没有重做 PCB、重跑 KiCad DRC 或生成可下单的 Gerber。需要根据硬件重新核查限位、行程、供电和工作温升，完成实物调试后再评价整机。

代码遵循 [MIT](../LICENSE)。硬件及文档沿用 [CC BY-SA 4.0](../LICENSE-CONTENT.md)。原项目见 [AI Digital Fabrication](https://github.com/mouseart2025/ai-digital-fabrication)。
