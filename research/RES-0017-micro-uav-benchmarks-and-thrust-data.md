---
id: RES-0017
title: 微型多旋翼重量、推重比与 FDM 工艺红线基准调研
type: doc
url: https://betafpv.com/products/meteor75-pro-brushless-whoop-quadcopter
owner: ai-digital-fabrication
skills:
  - FA-02
  - FA-03
  - FA-07
  - AI-04
projects:
  - 02-guarded-micro-drone
lifecycle: validated
maturity: M2
evidence: E1
created: 2026-12-12
last_verified: 2026-12-12
---

# RES-0017｜微型多旋翼重量、推重比与 FDM 工艺红线

## 1. 表 1｜8 款标杆机型全景对照表

**口径。**“整机空重”不含电池，含对应版本的机架、动力、飞控与图传；“AUW”含表内电池。标记“算”的 AUW 是本卡按“空重＋参考电池实称/标称重量”加总，不是厂家实称 AUW。Mobula8、Meteor85、Pavo Pico 统一用 LAVA 2S 450mAh、25.85g 作参考电池，以减少不同电池造成的比较失真。FDM 行不把切片耗材量当作实称机架重。

| 机型 | 机架工艺 | 轴距(mm) | 桨径(mm) | 电池(S/mAh/g) | 电机(尺寸/KV) | 机架单重(g) | 整机空重(g) | 起飞重 AUW(g) | 悬停续航(min) | 来源 URL |
|---|---|---:|---:|---|---|---:|---:|---:|---|---|
| Meteor65 Pro（2022 模拟版） | 注塑 PP | 66.0 | 35 | 1S/300/8.4（评测实称） | 0802SE/19500 | 3.20 | 17.1 | 25.5（算） | —（未公开；厂商综合飞行 5:00） | <https://betafpv.com/products/meteor65-pro-brushless-whoop-quadcopter-1s><br><https://betafpv.com/products/meteor65-pro-brushless-whoop-frame><br><https://blog.chrisrosser.net/posts/2021/12/20/betafpv-meteor65-pro-review.html> |
| Meteor75 Pro（2026 现行模拟页） | 注塑 PP | 80.8 | 45 | 1S/580/16.5（LAVA II） | 1102/21000 | 7.73 | 30.5 | 47.0（算） | —（未公开；厂商综合飞行 6:30） | <https://betafpv.com/products/meteor75-pro-brushless-whoop-quadcopter><br><https://betafpv.com/products/meteor75-pro-brushless-whoop-frame><br><https://betafpv.com/products/lava-ii-1s-battery> |
| Meteor85（2022，2S 模拟版） | 注塑 PP | 87.7 | 50.8（2015-2） | 2S/450/25.85（LAVA 参考包） | 1103/11000 | 11.32 | 43.33 | 69.18（算） | —（未公开；厂商综合飞行 4:00–5:00） | <https://betafpv.com/products/meteor85-brushless-whoop-quadcopter-2022><br><https://betafpv.com/products/meteor85-brushless-whoop-frame><br><https://betafpv.com/products/lava-2s-3s-4s-450mah-75c-battery-2pcs> |
| Mobula7 1S（2022 V4 模拟版） | 注塑塑料；树脂未公开 | 75 | 40 | 1S/450/—（电池克重未公开） | RS0802/20000 | 5.4 | 24.0 | —（未公开；缺电池实称） | —（未公开；厂商综合飞行约 5:00） | <https://www.happymodel.cn/index.php/2022/01/20/happymodel-mobula7-1s-micro-fpv-whoop-drone/><br><https://www.happymodel.cn/index.php/2022/01/18/75mm-v4-whoop-frame-for-moblite7-and-mobula7/> |
| Mobula8（2023，2S 模拟版） | 注塑塑料；树脂未公开 | 85 | 50.8（2 寸级；机架上限 51） | 2S/450/25.85（LAVA 参考包） | EX1103/11000 | 6.7 / 11.5（官网不同抓取版本冲突，待实称） | 42.5 | 68.35（算） | —（未公开） | <https://www.happymodel.cn/index.php/2023/04/29/happymodel-mobula8-1-2s-85mm-micro-fpv-whoop-drone/><br><https://www.happymodel.cn/index.php/2023/04/28/mobula8-frame-85mm-brushless-whoop-frame/><br><https://betafpv.com/products/lava-2s-3s-4s-450mah-75c-battery-2pcs> |
| Pavo Pico（初代 2S 模拟版） | 注塑 PA12 护圈机架；PP 仅用于图传支架 | 80.8 | 45 | 2S/450/25.85（LAVA 参考包） | 1102/14000 | 11.62–13.80（官方列两种配置/颜色） | 31.75 | 57.60（算） | —（未公开；厂商不同测试为 4:30–5:40） | <https://betafpv.com/products/pavo-pico-brushless-whoop-quadcopter><br><https://betafpv.com/products/pavo-pico-brushless-whoop-frame><br><https://betafpv.com/products/lava-2s-3s-4s-450mah-75c-battery-2pcs> |
| Whifflepick 2.5 V2（开源 FDM，V2.2 仅改 USB 开孔） | FDM；Siraya Tech PET-CF 实件；3 壁/顶底、0% 填充 | 113.1（工程图；邻距 80.0） | 65 | 1S/450/—（Tattu；电池克重未公开） | 1103/15000 | —（未公开） | —（未公开） | 37.6（作者 AUW；前版记录 36.5） | —（未公开；作者激烈飞行 4:30，非悬停） | <https://makerworld.com/en/models/1150179-whifflepick-2-5-3-toothpick-frame> |
| Whifflepick 3 V2（同项目开源 FDM 3 寸变体） | FDM；项目推荐 PET-CF/PETG-CF，3 寸实件树脂未单列 | —（未公开） | 76.2（3 寸） | 1S/—/—（O4 Lite 项目，容量与克重未公开） | 1202.5 示例；KV 未公开 | —（未公开；仅称 V2 比 V1 增重不足 1g） | —（未公开） | —（未公开） | —（未公开；仅有飞行撞击耐久记录） | <https://makerworld.com/en/models/1150179-whifflepick-2-5-3-toothpick-frame> |

**必须同时读的限制：**

- Meteor75 Pro 是现行 1102 21000KV 模拟版，不与旧 0802SE/19500KV 或 Meteor75 Pro II 混用；Pavo Pico 是初代模拟版，不与 Pavo Pico II 的数字图传重量混用。
- Mobula7 1S 的官方现行配置是 **RS0802 20000KV**，不是 EX1002；Mobula8 才是 EX1103 11000KV。
- Whifflepick 是目前检索到“尺寸、材料、AUW、实飞结果”较完整的 2.5 寸替代样本，但页面没有机架净重，且评分数为 0，故**不宣称它已满足‘高口碑＋净重公开＋实飞’的全部条件**。3 寸行同样只作设计线索，不作重量达标证明。
- “悬停续航”不能由综合飞行、竞速飞行或静推力表反推；本列因此大量保留“未公开”。

## 2. 表 2｜4 组典型微型动力带载推力对照表

**先读。**下表严格区分满电开路电压、台架实测端电压和本卡估算。厂商表中的“100% 油门”不等于电池仍为 4.2V/节；凡未见 4.2V/节实测，满电格均明确写“未公开”。1002＋45mm、1103＋45mm、1204＋65mm 没有找到完全一致的公开表，只列**不同桨径代理值**，不得把代理值当成指定组合实测。

| 动力组合 | 测试电压 | 满电单机推力(g) | 3.6V/节有效推力(g) | 单机峰值电流(A) | 推荐最大 AUW(g, 按有效 T/W≥2.0) | FDM 打印可行性判定 | 来源 URL |
|---|---|---|---|---|---|---|---|
| 1S＋BETAFPV 0802SE 19500KV＋Gemfan 1610-2 40mm | 4.0V 台架；3.6V 估算 | —（4.2V 未公开；4.0V 满油门实测 33.5） | 27.1（3.6V，本卡估算） | 3.7（4.0V 满油门） | 54.3（估算；四电机） | **红色边界**：默认厚壁 PLA/PETG 不建议；仅轻量拓扑、机架≤3g 且 AUW≤43.4g 时进入样机验证 | <https://betafpv.com/products/0802se-22000kv-brushless-motors> |
| 1S＋Happymodel EX1002 20000KV＋45mm（公开代理为 Gemfan 2015-2，50.8mm） | 代理实测 3.7V | —（45mm 未公开；50.8mm 代理在 3.7V 为 57.6） | —（45mm 未公开；50.8mm 代理在 3.7V 实测 57.6） | —（45mm 未公开；代理 5.50） | —（45mm 未公开；代理数学值 115.2，**禁止直接作 45mm 红线**） | **证据不足**：50.8mm 桨会放大护圈与机架，不能把大桨高效率直接套到 45mm | <https://www.happymodel.cn/index.php/2022/09/14/happymodel-ex1002-kv20000-new-series-brushless-motor-for-mobula7-1s/> |
| 2S＋Happymodel EX1103 11000KV＋45mm（公开代理为 Gemfan 2023R，2 寸级） | 代理实测 7.4V（3.7V/节） | —（8.4V 未公开；代理在 7.4V 满油门为 169.0） | —（45mm 未公开；代理在 7.4V 实测 169.0） | —（45mm 未公开；代理 6.16） | —（45mm 未公开；代理数学值 338，须实测修正） | **有条件首选**：2S、85–100mm、机架组件≤10g、AUW≤85–100g 可进入样机；45mm 与护圈内数据必须补测 | <https://www.happymodel.cn/index.php/2022/09/05/bassline-spare-part-ex1103-kv11000-brushless-motor/> |
| 2S/3S＋T-Motor F1204 5000KV＋65mm（公开代理为 GF2540，63.5mm） | 3S 满油门实测 12.09V；10.8V/7.2V 为本卡估算 | —（12.6V 未公开；代理在 12.09V 为 156.57） | —（65mm 未公开；3S 代理 124.9@10.8V、2S 代理 55.5@7.2V，均估算） | —（65mm 未公开；代理 5.63@12.09V） | —（65mm 未公开；3S 代理 249.9、2S 代理 111.1，均估算） | **2S 谨慎、3S 余量较大**：更适合 2.5–3 寸开放机或较大护圈机；须补 65mm、热与振动验证 | <https://www.t-hobby.com/products/brushless-micro-motor-f1204><br><https://tdo.net.ua/ua/p3002326508-hobby-motor-dlya.html> |

**计算口径与可用范围：**

1. 四旋翼按四个相同动力单元计算，表内“最大 AUW”为

$$
\mathrm{AUW}_{\max}=\frac{4T_{\mathrm{eff}}}{2.0}=2T_{\mathrm{eff}}。
$$

例如 0802＋40mm：$4\times27.135/2.0=54.27\mathrm{g}$。这只是最大静推力意义下的理论边界，不是续航、操控或安全保证。

2. 对没有中段电压实测的组合，本卡采用明确标注的工程估算

$$
T(V)\approx T(V_0)\left(\frac{V}{V_0}\right)^2。
$$

0802 为 $33.5(3.6/4.0)^2=27.135\mathrm{g}$；F1204 为 $156.57(10.8/12.09)^2=124.941\mathrm{g}$ 和 $156.57(7.2/12.09)^2=55.529\mathrm{g}$。

3. 折算依据是螺旋桨关系 $T=C_T\rho n^2D^4$，并额外假设转速近似随端电压变化、$C_T$ 在该区间近似不变。独立学术台架采用同一推力系数定义，但其电机与桨不同，只用于验证关系式，不用于替代上述机型数据：<https://aerosyslab.com/papers/conferences/cox-dantsker-2026-performance-testing-of-small-multi-rotor-uav-propellers.pdf>。真实电机还受 KV、ESC 换相、桨叶失速、内阻压降和护圈影响，故所有“估算”都不是 E1 实测值。

4. 峰值电流是**单电机**在指定电压、指定桨和 100% 油门下的值；不能直接把四倍峰值当持续飞行电流，也不能忽略电池、XT30/BT2.0 与每路 ESC 的短时余量。

5. 开放桨台架不能代替护圈内台架。护圈可能改变进气、桨尖损失和电机温升；本卡不把开放桨推力再乘一个无来源的“护圈效率系数”。

## 3. FDM 3D 打印微型机的物理门槛分析（核心结论）

**结论先行：普通桌面 FDM 若照抄注塑护圈外形，并用默认厚壁、高填充和钢制紧固件硬做 85mm、1S、0802，确实极易越过重量红线；但“PLA/PETG 做微型机几乎必然失败”作为全称命题并不成立。**公开案例已经给出轻量 PLA 护圈机架和 PET-CF 实飞反例。真正红线是“指定动力在中段电压、真实护圈内能否以实际 AUW 达到目标推重比”，而不是材料名称本身。

### 3.1 为什么 85mm／1S／0802 的重量预算如此苛刻

- 0802SE 19500KV＋40mm 的开放桨数据在 4.0V 为 33.5g/电机；折算到 3.6V 后仅 27.135g/电机。四电机在 $T/W=2.0$ 时 AUW 上限是 **54.27g**；若给室内控制预留到 $T/W=2.5$，上限降为 **43.42g**。
- 用 Meteor75 Pro 作重量参照：注塑 PP 机架 7.73g、空机 30.5g、580mAh 参考 AUW 47.0g。47.0g 距理论 54.27g 红线只剩 **7.27g**，且已超过 43.42g 的 2.5 推重比设计点。注意该机实际用 1102 而非 0802，因此这里只说明重量余量，不断言原机失败。
- 注塑件的一体护圈同时承担保护、电机座与飞控安装。FDM 为获得相同刚度，常增加壁厚、翻边、筋和局部填充；再加热熔铜螺母、M2/M3 钢螺钉和打印误差返修，增重发生在整个机架，而非只有一个底板的差值。
- 小尺寸下没有足够空间用“加粗机臂”换刚度；加粗会同时挤占桨盘、护圈间隙和 AUW 余量。护圈还会改变气动与热条件，所以即便空机称重勉强合格，也不能免除带护圈台架复测。

### 3.2 公开反例与必须排除的伪证据

- **轻量 FDM 可行反例 A：**75mm、40mm 桨全打印护圈项目公开了约 2.4g 的 PLA 机架实称照片及作者装机/飞行记录，说明薄壁、低填充的 PLA 不应被一概否决：<https://makerworld.com/en/models/702602-tiny-whoop-frame-75mm-for-40mm-propellers>。它没有给出与本文相同的 0802＋40mm 电压—推力表，仍不能直接证明 43.4g 设计点。
- **轻量 FDM 可行反例 B：**65mm／40mm 项目给出 4g NylonX 机架和 21.5g 的作者“AWG”记录，但电池是否计入并不清晰，因此只用作机架克重证据，不与本文 AUW 横比：<https://3dgo.app/models/printables/16376>。
- **2.5 寸实飞反例：**Whifflepick 的 113.1mm 轴距、PET-CF 机架、1103／65mm／1S 450mAh 组合达到 37.6g AUW，并有 4:30 激烈飞行及后续撞击改进记录：<https://makerworld.com/en/models/1150179-whifflepick-2-5-3-toothpick-frame>。它是开放桨牙签机，不是室内护圈机的直接气动证明。
- **排除碳纤重量：**Pickle 的 5.4–6g 来自推荐 2mm 碳纤 CNC 板，不能作为 FDM 机架重量：<https://www.thingiverse.com/thing:3359505/groups>。
- **排除未实飞案例：**NooneFPV 2.5 最终版公开 8g，但作者仍写“实飞视频待补”，故不进入实飞证据链：<https://makerworld.com/en/models/2833994-noonefpv-2-5-drone-frame-fully-3d-printable>。
- **排除切片重量冒充实称：**某 3 寸 PETG 页面的 10g＋16g 是切片配置耗材量，且未见明确实飞结果，不用来证明 26g 实称机架可飞：<https://makerworld.com/en/models/2054747-3-inch-drone-frame>。

### 3.3 桌面 FDM 室内护圈机的最小可行构型与黄金参数区间

以下是**样机入口，不是免实测放行值**。首选 2S 1103，是因为其 7.4V 公开代理台架比 1S 0802 给机架、护圈和电池留下更大的重量余量；45mm 精确组合仍须补测。

| 项目 | 保守首选：2S 室内护圈机 | 轻量挑战：1S 0802 护圈机 | 已有开放桨参照：Whifflepick 2.5 |
|---|---|---|---|
| 轴距／桨径 | 85–100mm／45–50.8mm 三叶 | 65–75mm／31–40mm；本文红线只针对 40mm | 113.1mm／65mm |
| 动力 | 2S＋1103 11000KV | 1S＋0802 19500KV；更高 KV 不得直接套用本表 | 1S＋1103 15000KV |
| 材料与结构 | 优先 PET-CF/PA-CF；薄壁 PETG 可打样，但须撞击验证；护圈、机臂根部圆角与竖向筋一体化 | 只允许高度减重的薄壁护圈；PLA 可做低速样机，PETG 须验证层间与撞击 | Siraya Tech PET-CF；3 壁/顶底、0% 填充 |
| 打印起点 | 0.4mm 喷嘴、0.16–0.20mm 层高、2–3 壁、0–15% 填充；只在螺钉根局部增强 | 同左，但以实称克重而非填充百分比放行 | 采用作者公开设置；不另推定其净重 |
| 机架组件目标 | **机架＋护圈＋紧固件≤10g** | **机架＋护圈＋紧固件≤3g** | —（未公开） |
| 电池 | 2S 450mAh，参考 25.85g，XT30 | 1S 300–450mAh；以实际电池称重 | 1S 450mAh，克重未公开 |
| AUW 入口 | **目标≤85g；样机上限 100g** | **目标≤40g**；40mm 动力的 2.5/2.0 推重比理论上限分别 43.4/54.3g | 37.6g（作者 AUW） |
| 放飞前硬门槛 | 在实际护圈内、7.2–7.4V 测得总有效推力≥2.5×AUW，并通过电流、温升、振动和撞击验证 | 在 3.6V 测得总有效推力≥2.5×AUW；任一超过 43.4g 的设计必须靠实测而非公式重新证明 | 开放桨案例不能替代护圈门槛 |

**推荐的设计红线：**

1. **先称后飞。**机架净重必须含护圈和紧固件；AUW 必须用实际电池、图传、天线、桨和全部扎带实称。切片克重只能用于设计迭代。
2. **先做动力，再做外形。**先锁定电机—桨—电池，在开放状态完成 4.2/4.0/3.7/3.6V/节测试，再装真实打印护圈复测；不允许用满电峰值掩盖中段电压衰减。
3. **室内机以 $T/W\ge2.5$ 为设计入口，$T/W=2.0$ 只作理论红线。**任何依赖电压平方估算跨过红线的设计，都必须台架补测。
4. **ESC、电流与热同时过门。**单电机峰值不能代表四电机持续工况；需记录 10 秒满油门和 60 秒悬停的电压、电流、ESC/电机温度，并检查图传画面是否出现护圈共振或 jello。
5. **护圈安全与推力是两套指标。**达到推重比不等于适合靠近人员；还需验证桨叶完全包容、撞击后无断臂穿桨、失控保护和室内限速策略。

## 4. 来源与数据缺口清单

**全部引用 URL（按用途分组）：**

- 官方机型与机架：
  - <https://betafpv.com/products/meteor65-pro-brushless-whoop-quadcopter-1s>
  - <https://betafpv.com/products/meteor65-pro-brushless-whoop-frame>
  - <https://betafpv.com/products/meteor75-pro-brushless-whoop-quadcopter>
  - <https://betafpv.com/products/meteor75-pro-brushless-whoop-frame>
  - <https://betafpv.com/products/meteor85-brushless-whoop-quadcopter-2022>
  - <https://betafpv.com/products/meteor85-brushless-whoop-frame>
  - <https://www.happymodel.cn/index.php/2022/01/20/happymodel-mobula7-1s-micro-fpv-whoop-drone/>
  - <https://www.happymodel.cn/index.php/2022/01/18/75mm-v4-whoop-frame-for-moblite7-and-mobula7/>
  - <https://www.happymodel.cn/index.php/2023/04/29/happymodel-mobula8-1-2s-85mm-micro-fpv-whoop-drone/>
  - <https://www.happymodel.cn/index.php/2023/04/28/mobula8-frame-85mm-brushless-whoop-frame/>
  - <https://betafpv.com/products/pavo-pico-brushless-whoop-quadcopter>
  - <https://betafpv.com/products/pavo-pico-brushless-whoop-frame>
- 电池与评测：
  - <https://betafpv.com/products/lava-ii-1s-battery>
  - <https://betafpv.com/products/lava-2s-3s-4s-450mah-75c-battery-2pcs>
  - <https://blog.chrisrosser.net/posts/2021/12/20/betafpv-meteor65-pro-review.html>
- 动力台架与折算依据：
  - <https://betafpv.com/products/0802se-22000kv-brushless-motors>
  - <https://www.happymodel.cn/index.php/2022/09/14/happymodel-ex1002-kv20000-new-series-brushless-motor-for-mobula7-1s/>
  - <https://www.happymodel.cn/index.php/2022/09/05/bassline-spare-part-ex1103-kv11000-brushless-motor/>
  - <https://www.t-hobby.com/products/brushless-micro-motor-f1204>
  - <https://tdo.net.ua/ua/p3002326508-hobby-motor-dlya.html>
  - <https://aerosyslab.com/papers/conferences/cox-dantsker-2026-performance-testing-of-small-multi-rotor-uav-propellers.pdf>
- FDM 实件、反例与排除项：
  - <https://makerworld.com/en/models/1150179-whifflepick-2-5-3-toothpick-frame>
  - <https://makerworld.com/en/models/702602-tiny-whoop-frame-75mm-for-40mm-propellers>
  - <https://3dgo.app/models/printables/16376>
  - <https://www.thingiverse.com/thing:3359505/groups>
  - <https://makerworld.com/en/models/2833994-noonefpv-2-5-drone-frame-fully-3d-printable>
  - <https://makerworld.com/en/models/2054747-3-inch-drone-frame>

**目前只有厂商标称、版本冲突或仍缺失的数据：**

1. **Mobula8 机架重冲突。**同一官方 URL 的不同抓取正文出现 6.7g 与 11.5g；应购同批次备件实称，并同时记录护圈、电机座和全部紧固件。Mobula7/Mobula8 的注塑树脂牌号也未公开，不应擅写成 PP。
2. **Mobula7 的 AUW 缺口。**官方空机 24g、推荐 1S 450mAh，但未在该机页给出电池克重与实称 AUW；不可用其他品牌电池重量冒充原厂 AUW。
3. **精确动力组合缺口。**1002＋45mm、1103 11000KV＋45mm、F1204 5000KV＋65mm 均未检到完整公开表。本文分别使用 50.8mm、2 寸级、63.5mm 代理，代理值必须从最终设计计算中隔离。
4. **电压条件缺口。**0802＋40mm 只有 4.0V 台架而非 4.2V 与 3.6V 双点；F1204 只有 12.09V 满油门点。平方折算只是待验证假设。
5. **护圈内缺口。**上述公开电机表主要是开放桨条件，没有与实际 FDM 护圈、相同桨距和相同进气温度的对照。不得用无来源的固定百分比补偿。
6. **悬停续航缺口。**厂商“flight time”与社区“aggressive flight time”均不等于标准化悬停续航；需统一截止电压、环境温度、电池循环次数和图传功率后重测。
7. **FDM 案例链缺口。**Whifflepick 缺机架净重与 3 寸完整 BOM/AUW；NooneFPV 2.5 缺实飞；部分 3 寸案例只有切片耗材量。尚未找到同时满足“高口碑量化评价、110–120mm、机架实称、材料、实飞结果”的完整公开 2.5 寸案例。
8. **AUW 标称与计算的区别。**表 1 标“算”的数值只用于统一参考电池下的初步比较，后续应以同一份整机、同一块电池的直接称重替换。

**建议在柴火创客空间补测的最小矩阵：**

| 动力 | 电压点（V/节） | 必须记录的工况 |
|---|---|---|
| 0802SE 19500KV＋40mm | 4.2、4.0、3.7、3.6 | 开放桨／实际护圈；100% 推力、电流、10 秒温升；60 秒悬停 |
| EX1002 20000KV＋45mm | 4.2、3.7、3.6 | 同上；不得再用 50.8mm 代理填写结果 |
| EX1103 11000KV＋45mm | 4.2、3.7、3.6 | 同上；另记录 2S 450mAh 实际带载电压与每路 ESC 余量 |
| F1204 5000KV＋65mm | 2S 与 3S 各 4.2、3.7、3.6 | 同上；同时测 63.5/65mm 桨差异、热、护圈共振与图传 jello |

每个工况至少保存：电池型号与循环数、开路电压、带载电压、桨型号/批次、护圈打印材料与实称、环境温湿度、推力—电流—功率原始曲线、电机/ESC 温度、AUW 和原始视频。完成这些数据后，再把表 2 的“估算/代理”逐项替换为本空间 E1 实测值。
