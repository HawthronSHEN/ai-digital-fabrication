# Domain Pack 工程能力收割与入库标准 SOP（`domain-pack-harvest` · v1.0）

> 本模板提炼自 `02-guarded-micro-drone`（v0.8.8 → v0.9.0）无人机领域包的实战迭代方法论：
> **不靠提示词堆砌经验，而是把创客空间高频工程能力沉淀为「物理红线 + COTS 器件卡 + 参数化 CAD/工艺原语 + 确定性 Python 门禁 + 标杆项目盲测」的可复刻流水线。**

---

## 一、五步标准生产流水线

| 步骤 | 名称 | 核心输入 | 核心产出 | 完成判据（Exit Gate） |
| :--- | :--- | :--- | :--- | :--- |
| **Step 1** | **A/B/C 三路并发收割** | 领域边界 + 典型失效场景 | A 路（知识卡 + COTS YAML）、B 路（CAD 原语 + `*_gate.py`）、C 路（标杆 PRD + 种子 `pitfalls.yaml`） | 三路交付物字段对齐、无未标注证据等级的臆测数值 |
| **Step 2** | **交叉裁决与主仓入库** | A/B/C 三路草案 | 合并进 `knowledge/`、`hardware-catalog/`、`tools/fab_cad/`、`tools/fab_gates/` | `python3 scripts/validate_repo.py` **0 errors / 0 warnings**，单测全绿 |
| **Step 3** | **低成本模型端到端盲测** | 标杆项目 1 页需求 | 独立测试目录（如 `/Users/leonfeng/testN`）用轻量模型跑完 Stage 0 → Stage 5 | 所有新门禁真实运行 PASS，视觉 QA 与驾驶舱零断链 |
| **Step 4** | **摩擦点回流主仓工具链** | 盲测暴露的 patch / 手动绕过 | 升级 `build_cockpit.py`、`profiles.py`、门禁脚本与 Schema | 消除所有项目级临时补丁，主仓 100% 原生支持 |
| **Step 5** | **封版与陈列馆上线** | 验证通过的离线驾驶舱 | 更新 `docs/skill-tree-roadmap.md` 状态 + 上线 `showcase/` 精选卡片 | 主仓本地提交，`showcase/index.html` 与子页零断链 |

---

## 二、A/B/C 三路并发收割职责切分

### Track A：物理红线、失效模式与 COTS 器件目录
- **产出位置**：
  - `knowledge/domains/<domain-id>/rules.md`（按 `<DOMAIN>-<CAT>-<NN>` 编号的硬红线，每条必须写清：物理机理、定量阈值、适用边界、反例后果）
  - `hardware-catalog/<category>/<part-id>.yaml`（6–8 个高频 COTS 器件标准卡，严格遵循 `scripts/validate_catalog.py` Schema，显式标注 `evidence_level: E1_datasheet` / `E3_caliper_measured`）
- **硬约束**：禁止编造实测值；没有原厂 datasheet 或实测卡尺来源的尺寸，必须标 `E1` 并注明待复核项。

### Track B：参数化 CAD/工艺原语与确定性 Python 门禁
- **产出位置**：
  - `tools/fab_gates/<domain>_gate.py`（纯 Python 标准库零外部依赖，接收项目 spec/STL/BOM/BOM JSON，输出标准 `{status, failure_count, warning_count, failures, warnings, metrics}` JSON）
  - `tools/fab_cad/<domain>_primitives.py`（或合入现有 `tools/fab_cad/` 的可复用参数化构件函数，保证严格 2-流形水密输出）
- **硬约束**：
  - 每条自动化检查必须一一对应 Track A 的 `<DOMAIN>-<CAT>-<NN>` 红线编号；
  - 必须附带至少 2 个合成测试夹具（1 个 `PASS` 正例 + 1 个刻意违例的 `FAIL` 反例），证明门禁真能抓出错误而不是永远绿灯。

### Track C：最小闭环标杆项目与种子避坑账本
- **产出位置**：
  - `docs/benchmarks/<domain>-benchmark-prd.md`（1 页纸标杆需求卡，面向真实创客空间设备：如 Bambu A1 / CO2 激光切割机 / 嘉立创 2L PCB / 焊台）
  - `knowledge/domains/<domain-id>/seed-pitfalls.yaml`（5–8 条该领域最高频真实踩坑项，含触发条件与可执行回归检查思路）
- **硬约束**：标杆项目必须在 1–2 天工作坊周期内可真实复刻，且强制触发 Track B 至少 80% 的门禁项。

---

## 三、通用派发提示词骨架（复制后替换 `<...>` 即可并发派给 A/B/C）

```markdown
你正在为 `ai-digital-fabrication` 仓库构建领域能力包（Domain Pack）：`<DOMAIN_ID>（<中文名>）`。
本次你的角色是 **Track <A / B / C>**。

### 硬边界
1. 纯 Python 标准库（工具链零外部依赖），100% 离线可用。
2. 证据诚实原则：所有尺寸、电流、公差、温度阈值必须注明来源等级（E1 datasheet / E2 仿真或公式推导 / E3 实测），严禁伪造 E3 实测。
3. 编号契约：所有规则统一采用 `<PREFIX>-<CAT>-<NN>`（如 `PWR-SAFE-01`），与另外两路保持完全一致。

### 本路交付清单
- <列出本路确切文件路径与必填字段>

### 验收自检
- <列出运行脚本、正反例断言与 validate_repo.py 检查命令>
```

---

## 四、交叉裁决清单（Step 2 必查 5 项）

1. **编号对齐**：Track B `*_gate.py` 报错的每一条规则 ID，在 Track A `rules.md` 中都能查到唯一定义。
2. **单位与坐标系一致**：统一使用毫米（`mm`）、克（`g`）、毫安（`mA`）、摄氏度（`°C`）、右手 Z 轴朝上坐标系。
3. **无静默降级**：门禁遇到缺失字段时必须报 `FAIL` 或明确 `WARN`，不得静默返回 `PASS`。
4. **反例能红灯**：刻意把关键参数改超标（如间隙缩到 0.2 mm、电流超额定 150%），门禁必须稳定报 `FAIL`。
5. **全仓校验零告警**：执行 `python3 scripts/validate_repo.py` 返回 `0 errors and 0 warning(s)`。
