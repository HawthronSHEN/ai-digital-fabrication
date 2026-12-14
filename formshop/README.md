# FORMSHOP Fab · 从想法到首件

在 Codex 里讲清你想造什么，或者运行本机工作台。先把想法变成可核对的设计值，再决定用哪项工艺验证。工作台离线运行，不会发送描述或控制设备。

## 快速试用

已安装环境的 Mac 可以双击根目录的 [formshop-fab.command](../formshop-fab.command)。保留终端窗口，结束时按 Ctrl+C。手动启动方式如下。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-formshop.txt
.venv/bin/python fab.py serve
```

推荐 Python 3.13。折纸莲还要有 C++17 编译器。手机支架、板件及自由课题用 Python 3.9 以上标准库即可启动。网页只监听本机的临时端口。

在网页中选一个示例或另写一句需求。点“提取设计参数”后核对数值，标有“建议”的值来自设计假设。点击生成后可以查看预览、下载压缩包，或者从本机历史选择改版。解压后双击 index.html。每次生成都另存一份，变更参数后以新版本的 design.json 为准，描述保留初始意图。

| 可以说的话 | 实际交付 | 还需要做的试验 |
| --- | --- | --- |
| 做手机支架，含壳宽 76 mm、厚 11 mm、倾角 65 度 | 单体主件和试片 STL、侧视和正视图、用料与装配说明 | 测槽宽，试插，检查触屏时能否稳定 |
| 激光切割 2 块矩形板，宽 80 mm、高 50 mm、厚 3 mm、中心孔径 6 mm | 1:1 SVG、数量与尺寸表、预览。孔径填 0 可不打孔 | 核对材料、设备幅面、切缝与实际配合 |
| 做五瓣折纸莲灯，花瓣长 72 mm，退开 4 秒后恢复观察 | 花冠三种 STL、工位与用量、状态机源码与主机测试、原版 B 路线 PCB 和接线参考 | 先试花冠，底座及传动未放行。仍需整机工程设计与实测 |
| 我想做一个在纸上重复画轨迹的小机器人 | 需求单、问题与现场记录表 | 在这个仓库的 Codex 对话中说“继续最新课题”，从体验和机构选择开始 |

## 新作品如何继续

网页使用本地规则提取少量字段，不会自动调用在线模型。新物件可直接在此仓库的 Codex 对话发起。先用一个可演示动作定义成功，再比较形态、工作原理、材料与工艺不同的方案。优先验证最不确定的接口。把已知尺寸、试测值和假设分开记录，按需增加生成器。只有验收过的**具体版本**可以沿用其试验记录。

例如提出“把支架改为横竖双用，充电线要能从下面走”。这超出已有三项支架参数的能力。请选“自由课题”，实测插头尺寸和转弯空间，确定走线方向。先切或打印带孔局部，试插成功后再改主件轮廓和稳定性检查。不得把原版支架当作改版成品交付。

## 命令行与复现

在仓库根目录执行。第一个命令只分析输入。build 要求所有参数齐全。自由题目只保存需求，使用 --kind custom 可强制进入方案设计。

```sh
.venv/bin/python fab.py plan '做一盏五瓣折纸莲灯'
.venv/bin/python fab.py build '做五瓣折纸莲灯，花瓣长72毫米，退开4秒恢复观察'
.venv/bin/python fab.py build '手机支架，含壳宽76毫米、厚11毫米，倾角65度'
.venv/bin/python fab.py rebuild formshop/panel.json
.venv/bin/python -m unittest -v formshop.test_pipeline
python3 scripts/validate_repo.py
```

- 新作品保存于 workshop/日期-时间-编号/，包括可离线打开的 project/ 和 project.zip。目录随仓库保存在本机，由 .gitignore 排除。重要版本另存备份。
- 复制 [panel.json](panel.json) 可自定义多种简单多边形和圆孔。坐标以毫米为单位，X 向右、Y 向下。holes 每项为圆心 X、Y、直径。按外框排版，以 5 mm 为间隔。检查闭合、自交、孔边界、重合及件数。未做切缝补偿。
- 编辑下载包内 design.json 的 spec，运行 `python3 fab.py rebuild 文件路径`。脚本会重建项目并核对 ZIP 中每份文件的 SHA-256，旧文件保留。用 field-test.csv 记录测量和偏差，把决定采纳的改动写回下一版。
- FORMSHOP 生成器仅使用当前仓库的受控模块。新增类别应同时更新 engine.py 的参数、build 分发、预览和自动测试。依赖额外来源的硬件必须记录版本和尺寸证据。

## 折纸莲的检查范围

原始 [Project 01](../projects/01-fab-genome/experiment-plan.md) 的参数与机构思路来自柴火创客空间 × Seeed Studio 及贡献者。这里重新设计花冠、夹槽和支耳，沿用原有齿形函数和安装接口。五个工位采用 18°、90°、162°、226°、314°，避开原四颗螺栓。六个工位按 60° 均布。几何检查只覆盖花冠，按 2° 间隔抽查 0–74° 的 38 个姿态。未覆盖螺母扫掠、齿条啮合与底座装配。

原版底座参考件逐一运行 dfm_gate。多壳体、非流形边或退化三角面会列入 reference/base-mesh-audit.json。原版底座和传动 STL 均不进入本次打印目录。固件修订观察态阈值和等待逻辑，主机仿真与实际目标板测试分别记录。没有重做 PCB、重跑 KiCad DRC 或生成可下单的 Gerber。需要根据硬件重新核查限位、行程、供电和工作温升，完成实物调试后再评价整机。

代码遵循 [MIT](../LICENSE)。硬件及文档沿用 [CC BY-SA 4.0](../LICENSE-CONTENT.md)。原项目见 [AI Digital Fabrication](https://github.com/mouseart2025/ai-digital-fabrication)。
