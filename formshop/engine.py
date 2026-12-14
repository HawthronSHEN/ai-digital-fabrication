"""Local-only pipeline. A request can select a registered generator, never code."""
import hashlib
import html
import json
import math
import re
import shutil
import tempfile
import uuid
import zipfile
from datetime import datetime
from pathlib import Path
from xml.etree import ElementTree

from tools.fab_gates.dfm_gate import analyze_stl_dfm

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "workshop"
# label, unit, lower, upper, fallback design value, expression before the number
FIELDS = {
    "stand": {
        "width_mm": ("含壳宽度", "mm", 60, 90, 76, r"宽(?:度)?(?:为|是|约)?"),
        "thickness_mm": ("含壳厚度", "mm", 7, 16, 11, r"厚(?:度)?(?:为|是|约)?"),
        "angle_deg": ("屏幕与桌面夹角", "°", 55, 75, 65, r"(?:倾角|夹角|角度|倾斜)(?:为|是|约)?"),
    },
    "plate": {
        "width_mm": ("板宽", "mm", 10, 600, 80, r"宽(?:度)?(?:为|是|约)?"),
        "height_mm": ("板高", "mm", 10, 600, 50, r"(?:高|长)(?:度)?(?:为|是|约)?"),
        "thickness_mm": ("板厚", "mm", 0.1, 30, 3, r"厚(?:度)?(?:为|是|约)?"),
        "bore_mm": ("中心孔径", "mm", 0, 590, 0, r"(?:孔径|孔直径|中孔|中心孔|直径|[Øø])(?:为|是|约)?"),
        "qty": ("件数", "件", 1, 100, 1, ""),
    },
    "lotus": {
        "count": ("花瓣数量", "瓣", 5, 6, 6, ""),
        "length_mm": ("花瓣长度", "mm", 70, 78, 78, r"(?:花瓣|瓣|叶片|莲瓣)?长(?:度)?(?:为|是|约)?"),
        "recovery_s": ("退开至恢复观察", "秒", 4, 12, 6, ""),
    },
}
NAMES = {"plate": "矩形板件", "cut": "自定义板件", "stand": "桌面手机支架", "lotus": "折纸莲灯", "custom": "新造物课题"}
QUESTIONS = [
    "谁会在什么环境使用它？现在遇到什么困难？",
    "请描述一次完整使用过程。最想保留的体验是什么？",
    "手边有哪些材料、设备和现成零件？能量到哪些接口尺寸？",
    "最大尺寸、成本、时间、供电或安装有什么限制？",
    "做完第一个样品，怎样用一个动作或一次测量判断成功？",
]
FIRST = {"plate": "先核对导入尺寸、设备幅面和板厚。切割图未做切缝补偿，先切试片。",
         "cut": "请核对排版和材料。切割图为标称尺寸，先切试片。","stand": "先打印配合试片，用带壳手机检查插入和取出，再做整件与防倾倒测试。",
         "lotus": "先检查一个瓣根和支架的配合。底座、传动与实物全行程仍待复核，勿直接投板或整机加工。",
         "custom": "先回答影响设计的关键问题，再比较结构方案。暂未生成加工件。"}


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def plan(idea, kind=None):
    if not isinstance(idea, str) or not 0 < len(idea.strip()) <= 1200 or '\x00' in idea:
        raise ValueError("请用 1–1200 字描述想做的东西。")
    idea = idea.strip()
    stand = bool(re.search(r"手机.{0,8}(支架|托架|底座|架子)|phone stand", idea, re.I))
    lotus = bool(re.search(r"折纸莲|莲花灯|含羞草|害羞.{0,5}灯|莲灯|lotus", idea, re.I))
    plate = bool(re.search(r"矩形板|长方形板|激光切割.{0,8}板", idea))
    if kind is None:
        matches = [name for name, found in (("stand", stand), ("lotus", lotus), ("plate", plate)) if found]
        kind = matches[0] if len(matches) == 1 else "custom"
    if kind not in NAMES:
        raise ValueError("未知项目类型。")
    spec, defaults = {}, []
    number = r"(-?\d+(?:\.\d+)?)"
    for key, (label, unit, low, high, default, prefix) in FIELDS.get(kind, {}).items():
        factor = 1
        if key == "qty":
            match = re.search(r"(-?\d+(?:\.\d+)?|[一二三四五六七八九十])\s*(?:件|块|片)", idea)
        elif key == "count":
            match = re.search(r"(-?\d+(?:\.\d+)?|[一二三四五六七八九十])\s*(?:片(?:花瓣|莲瓣|叶片)|瓣)", idea)
        elif key == "recovery_s":
            match = re.search(number + r"\s*(?:秒|s\b)", idea)
        elif key == "angle_deg":
            match = re.search(number + r"\s*[度°]", idea) or re.search(prefix + r"\s*" + number, idea)
        else:
            match = re.search(prefix + r"\s*" + number + r"\s*(厘米|cm|毫米|mm|米|英寸)?", idea, re.I)
            if match:
                factor = {"cm": 10, "厘米": 10, "米": 1000, "英寸": 25.4}.get((match[2] or "").lower(), 1)
        if match:
            val = match[1]
            digits = "〇一二三四五六七八九十"
            spec[key] = digits.index(val) if val in digits else round(float(val) * factor, 6)
        else:
            spec[key] = default
            defaults.append(key)
    return {"idea": idea, "kind": kind, "spec": spec, "defaults": defaults}


def validate(d):
    kind = d["kind"]
    if kind is None:
        raise ValueError("缺少项目类型。")
    plan(d["idea"], kind)
    if kind == "cut":
        if not isinstance(d["spec"], dict) or set(d["spec"]) != {"thickness_mm", "parts"}:
            raise ValueError("自定义板件需要 thickness_mm 和 parts。")
        return
    fields = FIELDS.get(kind, {})
    if not isinstance(d["spec"], dict) or set(d["spec"]) != set(fields):
        raise ValueError("项目参数不完整，请重新解析。")
    for key, (label, unit, lo, hi, *_) in fields.items():
        val = d["spec"][key]
        if (type(val) not in (int, float) or not lo <= val <= hi or
                (key in ("count","qty") and val != int(val))):
            raise ValueError(f"{label}需在 {lo}–{hi} {unit} 内" + ("，只接受整数" if key in ("count","qty") else ""))
        if key in ("count","qty"):
            d["spec"][key] = int(val)


def inspect_meshes(out):
    meshes = []
    for f in sorted((out / "mechanical").rglob("*.stl")):
        mesh = analyze_stl_dfm(f)
        if (mesh["connected_components"] != 1 or not mesh["outward_normals"]
                or mesh["degenerate_tris"] or mesh["open_edges"] or mesh["non_manifold_edges"]
                or not math.isfinite(mesh["signed_volume_mm3"])):
            raise ValueError(f"{f.name} 未通过单壳体、闭合边、法向或退化面检查，停止打包。")
        meshes.append(mesh)
    if not meshes:
        raise ValueError("缺少结构件。")
    return meshes


def design_record(d, out):
    kind = d["kind"]
    lines = [f"# {NAMES[kind]}", "", d["idea"], ""]
    if kind == "custom":
        lines += ["## 第一轮讨论", ""] + [f"{i}. {q}" for i, q in enumerate(QUESTIONS, 1)]
        lines += ["", "## 给 Codex 的接续任务", "",
                  "在 FORMSHOP-Fab 工作区读取这份需求。按 AGENTS.md 推进，先约定可观察的成功标准，再比较两种方案和工艺，等待选定方向。"
                  "把选中的结构、接口和测试写入独立项目，按需新增参数生成器。请保留未决问题和实测记录。"]
    else:
        lines += ["## 本轮生成使用的设计值（尚未实测）", ""]
        if kind == "cut":
            lines.append("板厚和各轮廓坐标见 design.json，单位为毫米。")
        for key, val in (d["spec"].items() if kind != "cut" else []):
            label, unit = FIELDS[kind][key][:2]
            lines.append(f"- {label} {val:g} {unit}")
        lines += ["", "以 design.json 为重建输入，工程输出以列出的参数为准。描述中的其他要求仍需人工对照。"]
    lines += ["", "## 下一步", "", FIRST[kind], ""]
    (out / "brief.md").write_text("\n".join(lines), encoding="utf-8")
    (out / "field-test.csv").write_text("版本,试件,目标与单位,测量方法,实测1,实测2,实测3,异常,下次只改一项\n", encoding="utf-8-sig")


def report(d, out, checks, meshes):
    esc = html.escape
    kind = d["kind"]
    rows = "".join(f'<tr><td>{esc(m["file"])}</td><td>{" × ".join(map(str,m["size_mm"]))}</td>'
                   f'<td>{m["triangles"]}</td></tr>' for m in meshes)
    files = [p.relative_to(out).as_posix() for p in sorted(out.rglob("*")) if p.is_file()]
    links = "".join(f'<li><a href="{esc(p)}" download>{esc(p)}</a></li>' for p in files)
    points = "".join(f"<li>{esc(line)}</li>" for line in checks)
    manual = (out / "assembly.md").read_text(encoding="utf-8") if (out / "assembly.md").exists() else ""
    instructions = "<details><summary>查看首件与试装步骤</summary><p>"+esc(manual)+"</p></details>" if manual else ""
    visual = '<a href="preview.svg"><img alt="工程预览" src="preview.svg"></a>' if kind != "custom" else ""
    table = (f'<h2>结构件 · mm</h2><div><table><tr><th>文件</th><th>外包尺寸</th><th>三角面</th></tr>{rows}</table></div>' if meshes else "")
    params = "　 /　 ".join(f"{FIELDS[kind][k][0]} {v:g} {FIELDS[kind][k][1]}" for k, v in d["spec"].items() if kind != "cut")
    page = f"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FORMSHOP · {NAMES[kind]}</title><style>
body{{font:16px/1.7 system-ui;color:#212522;background:#f7f6f1;max-width:940px;margin:5vh auto;padding:0 5%}}
header{{font:700 15px monospace;letter-spacing:2px;border-bottom:2px solid;padding-bottom:16px}}
h1{{font-size:clamp(30px,6vw,54px);margin:24px 0 0}} h2{{font-size:20px;margin-top:36px}}aside{{background:#feeacb;padding:16px;border-left:4px solid #e75826}}
img,table{{width:100%;background:white;margin-top:20px}}div{{overflow:auto}}th,td{{padding:8px;text-align:left;border-bottom:1px solid #eee}}
summary{{cursor:pointer;color:#145a53;font-weight:650}}a{{color:#145a53}}.files{{font:14px/1.8 monospace;overflow-wrap:anywhere}}p{{white-space:pre-wrap;overflow-wrap:anywhere}}
</style><header>FORMSHOP &nbsp; / &nbsp; FAB &nbsp; · &nbsp; {d['id']}</header>
<h1>{NAMES[kind]}</h1><p>{esc(d["idea"])}</p><b>{params}</b><p></p>
<aside>{'数字样件 · 未实测' if kind != 'custom' else '需求草案'}　{FIRST[kind]}</aside>{visual}
<h2>{'数字检查与边界' if kind != 'custom' else '先讨论这些问题'}</h2><ul>{points}</ul>{instructions}{table}
<h2>项目文件</h2><ul class="files">{links}</ul>
<footer>FORMSHOP · 基于 Chaihuo Makerspace × Seeed Studio AI Digital Fabrication。许可及变更见 NOTICE.txt。</footer></html>"""
    (out / "index.html").write_text(page, encoding="utf-8")


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def board_spec(spec):
    width, height = spec["width_mm"], spec["height_mm"]
    bore = spec["bore_mm"]
    return {"thickness_mm": spec["thickness_mm"], "parts": [
        {"name": "矩形板", "qty": spec["qty"],
         "outline": [[0,0],[width,0],[width,height],[0,height]],
         "holes": [[width/2, height/2, bore]] if bore else []}]}


def audit_base(out, stems):
    source = ROOT / "projects/01-fab-genome/design/exports"
    details = [analyze_stl_dfm(source / f"mimosa-{stem}.stl") for stem in stems]
    save(out / "reference/base-mesh-audit.json", details)
    count = sum(any([m["connected_components"] != 1, not m["outward_normals"],
                     m["open_edges"], m["non_manifold_edges"], m["degenerate_tris"]]) for m in details)
    return f"原版底座及传动参考件中有 {count}/{len(details)} 件未通过严格网格检查。本包不含这些打印件，整机暂不可投产。"


def build(data, work=None):
    d = {k: data[k] for k in ("idea", "kind", "spec")}
    validate(d)
    kind, spec = d["kind"], d["spec"]
    work = WORK if work is None else Path(work)
    work.mkdir(parents=True, exist_ok=True)
    uid = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    d["id"] = uid
    d["status"] = "draft" if kind == "custom" else "prototype-unverified"
    d["source"] = "FORMSHOP Fab 0.1"
    with tempfile.TemporaryDirectory(dir=work) as tmp:
        staging = Path(tmp)
        out = staging / "project"
        out.mkdir()
        save(out / "design.json", d)
        design_record(d, out)
        if kind == "stand":
            from . import stand
            checks = stand.build(spec, out)
        elif kind == "lotus":
            try:
                from . import lotus, electronics
            except ImportError as exc:
                raise ValueError("折纸莲需要含 manifold3d 与 NumPy 的项目环境，请按 README 安装。") from exc
            checks = lotus.build(spec, out) + electronics.build(spec, out)
            checks.append(audit_base(out, lotus.REFERENCE))
        elif kind in ("plate", "cut"):
            from . import cut
            checks = cut.make(board_spec(spec) if kind == "plate" else spec, out)
        else:
            checks = QUESTIONS
        meshes = []
        if kind != "custom":
            for p in ["bom.csv", "assembly.md", "preview.svg"]:
                if not (out / p).stat().st_size:
                    raise ValueError(f"{p} 为空。")
            ElementTree.parse(out / "preview.svg")
            if kind in ("plate", "cut"):
                tree = ElementTree.parse(out / "mechanical/cut.svg")
                expected = spec["qty"] if kind == "plate" else sum(p["qty"] for p in spec["parts"])
                if len(tree.findall(".//{*}path")) != expected:
                    raise ValueError("切割件数量与设计不符。")
            else:
                meshes = inspect_meshes(out)
                checks = [f"{len(meshes)} 个结构文件通过单壳体、边界、法向和退化面检查。"] + checks
        save(out / "checks.json", {"status": d["status"], "checks": checks, "meshes": meshes})
        shutil.copyfile(ROOT / "LICENSE", out / "LICENSE")
        shutil.copyfile(ROOT / "LICENSE-CONTENT.md", out / "LICENSE-CONTENT.md")
        (out / "NOTICE.txt").write_text(
            "FORMSHOP Fab 0.1 · 数字试样与需求记录，未经现场验证。\n"
            "基于 Chaihuo Makerspace × Seeed Studio AI Digital Fabrication 及原贡献者。\n"
            "https://github.com/mouseart2025/ai-digital-fabrication\n"
            "修改包括参数生成、接口检查、结构或固件变体和试制文档。代码 MIT，硬件与文档 CC BY-SA 4.0。\n"
            "https://creativecommons.org/licenses/by-sa/4.0/\n"
            "https://github.com/HawthronSHEN/ai-digital-fabrication/tree/formshop/fab-studio\n"
            "在上述分支根目录用 python3 fab.py rebuild /path/to/design.json 重新生成。\n", encoding="utf-8")
        report(d, out, checks, meshes)
        hashes = {p.relative_to(out).as_posix(): digest(p) for p in sorted(out.rglob("*")) if p.is_file()}
        save(out / "sha256.json", hashes)
        with zipfile.ZipFile(staging / "project.zip", "w", zipfile.ZIP_DEFLATED) as z:
            for name in [*hashes, "sha256.json"]:
                z.write(out / name, name)
        with zipfile.ZipFile(staging / "project.zip") as z:
            if z.testzip() or any(hashlib.sha256(z.read(n)).hexdigest() != h for n,h in hashes.items()):
                raise ValueError("压缩包复核失败。")
        staging.rename(work / uid)
    return d
