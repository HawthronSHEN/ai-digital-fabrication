# Stage A · COTS 标准件数字孪生参数索引

- 项目：ai-digital-fabrication / uav-harvest / stage-a-cots
- 核验日期：2026-12-12（verified_date）
- 证据等级：全部 `E1_wiki_only`（仅官方渠道页面/官方图片核验，未到货实测）
- 采信渠道（Tier 1）：betafpv.com、support.betafpv.com、happymodel.cn（本次实际使用 betafpv.com 与 happymodel.cn；flywoo.net / geprc.com 未用到）
- 单位约定：长度一律 mm，重量一律 g；官方以 inch 标注的桨距已换算并在 YAML 注释保留原值；按 set(4片) 标重的桨已折算单片克重并标注"计算值"
- 缺失字段约定：官方未标注 → `null` + notes「官方未标注，需到货卡尺实测」
- 冲突约定：官方页与官方页/同页不一致 → `conflicts` 块同时记录两个数值及各自 URL，不静默取舍

## 汇总表

| 文件名 | 型号 | 核验状态 | 缺失待测字段 | 发现的文档冲突 | 官方 URL |
|---|---|---|---|---|---|
| betafpv-f4-1s-5a-aio-elrs.yaml | BetaFPV F4 1S 5A AIO（Serial ELRS 2.4G，2022） | 已核验（商品页+TOP/BOTTOM 图+规格表） | 安装孔径、安装净空、BT2.0 拔插净空 | 新老版本差异：2022 版板框 30×30/孔距 26×26、3.64g(Classical)/2.96g(Light)；老 SPI 版 Size 29×29（未注孔距）、3.13g | https://betafpv.com/products/f4-1s-5a-aio-brushless-flight-controller-elrs-2-4g ；冲突对照 https://betafpv.com/products/f4-1s-5a-aio-brushless-flight-controller |
| betafpv-f4-2-3s-20a-aio-elrs.yaml | BetaFPV F4 2-3S 20A AIO FC V1 | 已核验（商品页+规格表+接口图） | 整板长/宽/厚、安装孔径、安装净空、XT30/USB 拔插净空 | MCU 混发：商品页 STM32F405RGT6@168MHz；Pavo Pico II 页注 2026-08 起 STM32F405 或 AT32F435 随机发货 | https://betafpv.com/products/f4-2-3s-20a-aio-fc-v1 ；冲突对照 https://betafpv.com/products/pavo-pico-ii-brushless-whoop-quadcopter |
| motor-0802se-19500kv.yaml | BetaFPV 0802SE 19500KV（2022 Version） | 已核验（商品页+尺寸图+负载表） | 最大安全旋入深度、重量含线口径、孔径底孔 | ① 重量：电机页 1.83g/pc vs Meteor75 整机页 1.88g/pc；② 总高：同页 13.6mm（旧版）vs 13.8mm（2022 版） | https://betafpv.com/products/0802se-22000kv-brushless-motors ；冲突对照 https://betafpv.com/products/meteor75-brushless-whoop-quadcopter-1s |
| motor-1103-11000kv.yaml | BetaFPV 1103 11000KV | 已核验（商品页+三档对比表） | 外径、轴长、持续/峰值电流、最大安全旋入深度 | 无 | https://betafpv.com/collections/on-sale/products/1103-brushless-motors |
| motor-1204-5000kv.yaml | Happymodel EX1204 KV5000（1204 5000KV 选型） | 已核验（官网产品页+测试表+称重图） | 安装孔距/孔数/孔径/螺钉规格/旋入深度、轴长、线长、插头类型、2-3S 工作电流 | 无（官方 KV5000 标 2-4S，覆盖任务 2-3S，属范围说明非冲突） | https://www.happymodel.cn/index.php/2020/03/06/happymodel-ex1204-kv5000-kv6500-2-4s-high-efficiency-brushless-motor-for-toothpick-or-twig-fpv-drone-building/ |
| battery-1s-450mah-bt2.yaml | BetaFPV BT2.0 450mAh 1S 30C | 已核验（商品页+尺寸图+放电曲线） | 尺寸冲突仲裁实测、BT2.0 拔插净空、重量含线口径 | 尺寸：450mAh 页 62×15.5×6.7mm vs 550mAh 页对比表 61×15×7.5mm（重量两页一致 12.7g） | https://betafpv.com/products/bt2-0-450mah-1s-30c-battery-4pcs ；冲突对照 https://betafpv.com/products/bt2-0-550mah-1s-battery-4pcs |
| battery-2s-450mah-xt30.yaml | BetaFPV LAVA 2S 450mAh 75C（450-550mAh 取 450） | 已核验（商品页+尺寸图+对比表） | 峰值 C 数/电流、XT30 拔插净空、重量含线口径 | 无 | https://betafpv.com/products/lava-2s-3s-4s-450mah-75c-battery-2pcs |
| prop-40mm-45mm-65mm-envelopes.yaml | GF1610 2B(1.0) / GF40mm 4B(1.5) / GF45mm 2B&3B(1.5) / GF1811 3B(1.5) / 65mm 2B(1.5) | 已核验（5 个商品页+尺寸图） | 40mm2B、GF45mm、65mm 毂高；40mm2B、65mm 桨距；桨尖净空 | 65mm 桨材质同页不一致：规格表 PC vs Bullet Point BC | https://betafpv.com/collections/1-2-inch-propellers/products/gemfan-40mm-2-blade-propellers-1-0mm-shaft-4pcs ；https://betafpv.com/collections/frames-props/products/gemfan-40mm-4-blade-propellers-1-5mm-shaft ；https://betafpv.com/products/gemfan-45mm-2-blade-3-blade-propellers-1-5mm-shaft-4pcs ；https://betafpv.com/collections/accessory/products/gemfan-1811-3-blade-propellers-1-5mm-shaft ；https://betafpv.com/collections/2-5-inch-props/products/65mm-2-blade-propellers-for-hx100-fpv-quad-1-5mm-shaft |

## 关键安装接口速查（均已官方核验）

| 部件 | 安装/接口要点 |
|---|---|
| F4 1S 5A AIO（2022） | 孔距 26×26mm，随附 M1.2×4；BT2.0 电源线 55mm；板厚 0.8mm |
| F4 2-3S 20A AIO V1 | 孔距 26×26mm，随附 M2×10（金属/尼龙）；XT30 电源线；USB 为 SH1.0 4Pin；电机 ESC 焊盘直焊/可焊 JST1.25-3Pin |
| 0802SE 19500KV | 3×M1.4 均布 φ6.6mm 圆，随附 M1.4×3；轴 φ1.0×5mm；JST1.25 3Pin，线 35mm/30AWG |
| 1103 11000KV | M1.6 on φ8.5mm 分布圆，随附 M1.6×4；轴 φ1.5mm；Micro JST-1.25 3Pin，线 32mm；严禁 3S |
| EX1204 5000KV | 安装孔官方未标（需实测）；外轴 φ1.5/内轴 φ2；定子 12×4mm；Φ15×16.2mm |
| 螺钉包（Meteor 系列） | M1.4×2 / M1.4×3 / M1.6×4 三种；M1.4×3 配 0802SE/1102，M1.6×4 配 1103（https://betafpv.com/products/meteor-series-motor-fixing-screws-pack-40pcs） |

## 到货实测优先级建议

1. **P0（影响装配/安全）**：EX1204 安装孔位全套；各电机最大安全旋入深度（防顶绕组）；BT2.0 450mAh 外形尺寸仲裁（两官方页冲突）。
2. **P1（影响包络/净空）**：F4 2-3S 20A 整板外形；各连接器拔插净空；0802SE 重量口径（1.83 vs 1.88g）。
3. **P2（完善孪生模型）**：桨毂高/桨距缺失项；1103 外径/轴长；电池含线重量口径。

## 防幻觉声明

- 所有 URL 均来自本次实际检索并打开核验的官方页面，无编造；第三方电商/论坛数据一律未采信。
- 计算值（C 数×容量折算电流、set 折算单片克重、inch→mm）均在 YAML 注释中显式标注。
- 官方负载/推力表为样品测试数据，已在对应字段注明，不代表量产保证值。
