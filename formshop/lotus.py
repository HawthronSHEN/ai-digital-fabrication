"""FORMSHOP flower assemblies, adapted from Project 01 (Chaihuo × Seeed).

Coordinates in mm. The print bed is XY. During assembly the gear's local
X points inward, Y points up and Z is the hinge axis. Designed for the
Route B interface, subject to prototype testing. Original designs CC BY-SA 4.0.
"""
from __future__ import annotations

import csv
import importlib.util
import math
from pathlib import Path

from manifold3d import CrossSection, Manifold as Solid

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'projects/01-fab-genome'
BOLTS = (67.5, 112.5, 247.5, 292.5)
# Five equally spaced forks would crowd the M3 heads. Preserve mirror
# symmetry across Y and shift the southern pair away from the hole circle.
SEATS = {5: (18, 90, 162, 226, 314), 6: (30, 90, 150, 210, 270, 330)}
REFERENCE = {
    'base-shell': '底碗', 'base-upper': '上壳', 'mid-deck': '电机中盘',
    'motor-clamp': '电机压板', 'drive-pinion': '小齿轮', 'pushrod-hub': '环形齿条',
}
PIVOT = (30, 0, 13.5)


def _module(path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _polar(radius, angle):
    a = math.radians(angle)
    return radius * math.cos(a), radius * math.sin(a)


def _rod(r, h):
    return Solid.cylinder(h, r, -1, 48, True)


def _box(x, y, z):
    return Solid.cube((x, y, z), center=True)


def _collar(angles):
    # Keep original mounting face at Z=4 and pivot centre at Z=13.5.
    rim = Solid.cylinder(9, 35, -1, 144) - Solid.cylinder(11, 22.5, -1, 144)
    rim -= Solid.cylinder(5, 32.5, -1, 144).translate((0, 0, -1))
    slot = _box(14, 7.8, 12).translate((25.8, 0, 5))
    cheek = _box(8, 2.4, 8.25).translate((30, 0, 9.375))
    cheek += _rod(4, 2.4).rotate((90, 0, 0)).translate(PIVOT)
    cheek -= _rod(1.15, 4).rotate((90, 0, 0)).translate(PIVOT)
    pair = cheek.translate((0, -5.1, 0)) + cheek.translate((0, 5.1, 0))
    for a in angles:
        rim -= slot.rotate((0, 0, a))
        rim += pair.rotate((0, 0, a))
    for a in BOLTS:
        rim -= _rod(1.7, 12).translate((*_polar(27, a), 5))
    return rim


def _profile(length):
    return [(-5, 0), (5, 0), (5, 7.5), (11, 24), (13, length * .55),
            (0, length + 6), (-13, length * .55), (-11, 24), (-5, 7.5)]


def _petal(length):
    # The 3 mm root and 1.6 mm blade share one flat print face.
    body = Solid.extrude(CrossSection([_profile(length)]), 1.6)
    body += _box(10, 7.5, 3).translate((0, 3.75, 1.5))
    return body - _rod(1.1, 5).translate((0, 4.2, 1.5))


def _hub(cad):
    # Use the existing gear pitch. Reorient the clamp so the wide face
    # of each petal faces the lamp, with radial M2 access for assembly.
    tooth_curve = cad.make_gear_sector_poly()
    profile = [(-4.5, -2), (-2, -4.5)] + tooth_curve[1:]
    body = Solid.extrude(CrossSection([profile]), 6.8).translate((0, 0, -3.4))
    body += _box(5, 3.2, 6.8).translate((0, 5, 0))
    body += _box(7.4, 8, 6.8).translate((0, 10, 0))
    body -= _box(3.4, 9, 13).translate((0, 11, 0))
    body -= _rod(1.1, 10).rotate((0, 90, 0)).translate((0, 11, 0))
    body -= _rod(1.15, 10)
    return body


def _verify(collar, hub, blade, angles):
    def gap(a, b, name, required=.07):
        value = a.min_gap(b, 2)
        if value < required:
            raise ValueError(f'{name} 间隙 {value:.3f} mm，小于 {required:g} mm')
        return value

    # Verify the generated topology, not the requested number of lobes.
    ears = collar.slice(10).decompose()
    if len(ears) != 2 * len(angles):
        raise ValueError('实际支耳数量与瓣数不符')
    for angle in BOLTS:
        xy = _polar(27, angle)
        gap(collar, _rod(1.5, 13).translate((*xy, 6)), 'M3 螺杆')
        gap(collar, _rod(3, 18).translate((*xy, 18.1)), 'M3 工具通道')
    pin = _rod(1, 14).rotate((90, 0, 0)).translate(PIVOT)
    for a in angles:
        gap(collar, pin.rotate((0, 0, a)), '铰链轴')
    gap(hub, _rod(1, 14), '齿座轴孔')
    root = blade.translate((0, 6.8, -1.5)).rotate((0, -90, 0))
    gap(hub, root, '瓣根与夹槽')
    fastener = _rod(1, 10).rotate((0, 90, 0)).translate((0, 11, 0))
    gap(root + hub, fastener, 'M2 螺杆')
    assembly = (root + hub).rotate((90, 0, 180))
    # Test actual moving solids against the complete collar. The nearest
    # neighbours at each distinct angular spacing cover all adjacent pairs.
    spacings = {(b - a) % 360 for a, b in zip(angles, angles[1:] + angles[:1])}
    least = 2
    for opening in range(0, 75, 2):
        moving = assembly.rotate((0, opening, 0)).translate(PIVOT)
        for a in angles:
            least = min(least, gap(collar, moving.rotate((0, 0, a)), f'{opening}° 支架'))
        for d in spacings:
            least = min(least, gap(moving, moving.rotate((0, 0, d)), f'{opening}° 邻瓣'))
    return least


def _write(cad, part, path):
    if len(part.decompose()) != 1 or part.volume() <= 0:
        raise ValueError(f'{path.name} 不是单一实体')
    mesh = part.to_mesh()
    tris = mesh.vert_properties[mesh.tri_verts].tolist()
    cad.write_binary_stl(path, tris, 'FORMSHOP / Lotus / mm / prototype')
    report = _module(ROOT / 'tools/fab_gates/dfm_gate.py').analyze_stl_dfm(path)
    if (report['connected_components'] != 1 or not report['outward_normals']
            or any(report[key] for key in ('open_edges', 'non_manifold_edges', 'degenerate_tris'))):
        raise ValueError(f'{path.name} 网格检查未通过，{report}')


def _preview(angles, length):
    points = ' '.join(f'{y},{x}' for x, y in _profile(length))
    geometry = []
    for a in angles:
        geometry.append(f'<g transform="rotate({-a})">'
                        f'<polygon transform="translate(36.8 0)" points="{points}" '
                        'stroke="#236158" stroke-width=".6" fill="#d6e6d7"/>'
                        '<circle cx="30" cy="0" r="3.2" fill="#236158"/></g>')
    for a in BOLTS:
        x, y = _polar(27, -a)
        geometry.append(f'<circle cx="{x}" cy="{y}" r="1.7" fill="#e56033"/>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="840" height="440" viewBox="0 0 840 440">
<rect width="840" height="440" rx="12" fill="#f8f8f4"/>
<g transform="translate(220,220) scale(1.65)">
<circle r="35" fill="#d5d7d3" stroke="#687977" stroke-width=".6"/>
<circle r="22.5" fill="#f8f8f4"/>{''.join(geometry)}
</g>
<g fill="#193c38" font-family="sans-serif">
<text x="451" y="68" font-size="16" letter-spacing="2">FORMSHOP  /  LOTUS</text>
<text x="451" y="132" font-size="36" font-weight="bold">{len(angles)} 瓣折纸莲</text>
<text x="451" y="171" font-size="17">展开排布示意 · 非实际开合角度</text>
<path d="M451 199 H786" stroke="#b2bdb3"/>
<g font-size="18">
<text x="451" y="245">花瓣总长　{length+6:g} mm　含连接段</text>
<text x="451" y="284">支架外径　70 mm</text>
<text x="451" y="323">支点半径　30 mm　× {len(angles)}</text>
<text x="451" y="362" fill="#b04c29">安装孔　　4 × Ø3.4 mm　R27</text>
</g></g></svg>'''


def build(spec: dict, out: Path) -> list[str]:
    n = spec['count']
    length = spec['length_mm']
    if type(n) is not int or n not in SEATS or not isinstance(length, (int, float)) or not 70 <= length <= 78:
        raise ValueError('折纸莲目前支持 5、6 瓣，长度参数为 70 至 78 mm')
    angles = SEATS[n]
    cad = _module(BASE / 'generators/generate_3d_stl.py')
    collar, hub, blade = _collar(angles), _hub(cad), _petal(length)
    least = _verify(collar, hub, blade, angles)
    parts = [
        (f'lotus-collar-{n}.stl', '花冠支架', 1, collar),
        ('lotus-hub.stl', '扇形齿座', n, hub.translate((0, 0, 3.4))),
        ('lotus-petal.stl', '莲瓣', n, blade),
    ]
    target = out / 'mechanical'
    if target.exists() and any(target.glob('*.stl')):
        raise ValueError('机械输出目录已有零件，请使用空目录，避免不同版本混装')
    for filename, _, _, solid in parts:
        _write(cad, solid, target / filename)
    refs = out / 'reference'
    refs.mkdir(exist_ok=True)
    with (refs / 'README.txt').open('w', encoding='utf-8') as f:
        print('Route B 底座参考件，仅供查阅。路径相对原仓库根目录。', file=f)
        print('未在本次花冠检查中核验这些零件，不可据此直接打印。', file=f)
        for stem, name in REFERENCE.items():
            print(f'projects/01-fab-genome/design/exports/mimosa-{stem}.stl  {name}', file=f)
    with (out / 'bom.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['组件', '名称', '数量', '规格或文件'])
        for filename, name, qty, _ in parts:
            writer.writerow(['花冠试件', name, qty, f'mechanical/{filename}'])
        writer.writerows([
            ['花冠试件', '铰链销', n, 'Ø2 × 14 mm，轴向止退待试配'],
            ['花冠试件', '瓣根螺钉及螺母', n, 'M2 × 10 mm'],
            ['花冠试件', '支架固定螺钉', 4, 'M3 × 10 mm'],
            ['底座参考', '中盘嵌件', 8, 'M3 × 4 mm'],
            ['底座参考', '底碗固定螺钉', 4, 'M3 × 20 mm'],
            ['底座参考', '电机压板螺钉及螺母', 2, 'M2 × 10 mm'],
            ['底座参考', '测距视窗', 1, '20 × 11 × 2 mm 透红外亚克力'],
        ])
        for name in REFERENCE.values():
            writer.writerow(['底座参考', name, 1, '见 reference/README.txt'])
    layout = '五位采用左右镜像的非等分布，避开原四颗 M3。' if n == 5 else '六位均布，起始角 30°。'
    (out / 'preview.svg').write_text(_preview(angles, length), encoding='utf-8')
    (out / 'assembly.md').write_text(f'''# 折纸莲花冠试装 · {n} 瓣

本批包含花冠三种打印件，每种先做一件。莲瓣等长，长度参数 {length:g} mm，含连接段总长 {length+6:g} mm。
{layout} 从上方看，以 +X 为零度，逆时针工位为 {"、".join(map(str, angles))} 度。
请配套使用本批齿座与花瓣。夹槽方向和花瓣宽度已调整，勿混用原版齿座、莲瓣与支架。

## 先做一组，再决定是否印齐

1. 在切片器复核单位为 mm，确认支架外径 70、莲瓣最大宽 26。支架检查底部悬空面和横向销孔的支撑与清理空间。记录材料与设备。
2. 断电试配。使齿座齿面朝向中心与下方，在一对支耳之间插入齿座，穿入 Ø2 mm 销。检查有无卡涩或轴向滑出。止退方案未经验证，未落实前不可运行。
3. 将莲瓣 3 mm 厚根部插入 3.4 mm 槽，孔位对齐后用 M2 × 10 mm 螺钉与螺母连接。手动转动，检查层纹、支耳、螺母和邻件干涉。
4. 首件验证后才补印到共 {n} 片莲瓣、{n} 个齿座。四孔 R27，核对中盘安装面、嵌件与螺纹咬合，再试装四颗 M3。记录卡点角度、实测间隙与照片。

## 检查范围

以 2° 步长抽查 0° 至 74° 共 38 个同步姿态。花瓣与齿座相对邻组及支架的采样最小间隙为 {least:.3f} mm。
此结果不覆盖采样间隔内的运动、螺钉头与螺母扫掠、装配工具空间、齿条啮合、底座干涉、实际整机包络、受力与打印误差。禁止以本次计算代替整机试装。

几何依据为柴火 × Seeed 的 Project 01，原版来自 https://github.com/mouseart2025/ai-digital-fabrication 。
FORMSHOP 改编花冠设计沿用 CC BY-SA 4.0，见 https://creativecommons.org/licenses/by-sa/4.0/ 。
''', encoding='utf-8')
    return [f'{n} 个工位与 {n} 套莲瓣、齿座、销轴及瓣根紧固件配套',
            '花冠三种 STL 均为单一封闭实体，复核了四个 M3 通道、销孔及瓣根连接',
            f'花冠运动件与支架、邻组共采样 38 姿态，最小间隙 {least:.3f} mm']
