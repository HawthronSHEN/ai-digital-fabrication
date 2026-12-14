"""A side-printed desk cradle. Units are millimetres and degrees."""
import csv
import math
import struct
from collections import Counter
from pathlib import Path


def _value(spec, key, lo, hi):
    x = spec.get(key)
    if type(x) not in (float, int) or not lo <= x <= hi:
        raise ValueError(f"{key} 应为 {lo} 至 {hi} 之间的数值")
    return float(x)


def _turn(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def _triangulate(poly):
    """Ear clipping with boundary points treated as inside the ear."""
    ids = list(range(len(poly)))
    while len(ids) > 2:
        for j, b in enumerate(ids):
            a, c = ids[j-1], ids[(j+1) % len(ids)]
            if _turn(poly[a], poly[b], poly[c]) < 1e-8:
                continue
            if any(min(_turn(poly[i], poly[k], poly[p])
                       for i, k in ((a,b), (b,c), (c,a))) >= -1e-8
                   for p in ids if p not in (a,b,c)):
                continue
            yield a, b, c
            ids.pop(j)
            break
        else:
            raise ValueError("支架剖面无法三角化")


def _write_stl(path, poly, width):
    # One simple polygon extruded in +Z. Validate the quantised mesh being written.
    n = len(poly)
    vertices = [struct.unpack('<3f', struct.pack('<3f', x, y, z))
                for z in (0, width) for x, y in poly]
    faces = []
    for i, j, k in _triangulate(poly):
        faces.extend([(k,j,i), (i+n,j+n,k+n)])
    for i in range(n):
        j = (i+1) % n
        faces.extend([(i,j,i+n), (j,j+n,i+n)])
    edges = Counter()
    mesh = bytearray(struct.pack('<80sI', b'FORMSHOP / Fold / millimetres', len(faces)))
    volume = 0
    for face in faces:
        a,b,c = [vertices[i] for i in face]
        edges.update(((a,b), (b,c), (c,a)))
        u, v = [tuple(x-y for x,y in zip(p,a)) for p in (b,c)]
        normal = [u[i]*v[j]-u[j]*v[i] for i,j in ((1,2),(2,0),(0,1))]
        size = math.hypot(*normal)
        if size < 1e-7:
            raise ValueError("STL 有退化三角面")
        volume += sum(x*y for x,y in zip(a,normal)) / 6
        mesh.extend(struct.pack('<12fH', *(x/size for x in normal), *a,*b,*c,0))
    area = sum(_turn((0,0), poly[i-1], poly[i]) for i in range(n))/2
    if (any(edges[a,b] != 1 or edges[b,a] != 1 for a,b in edges)
            or len(set(vertices))-len(edges)//2+len(faces) != 2
            or volume <= 0 or not math.isclose(volume, area*width, rel_tol=1e-5)):
        raise ValueError("未通过有向边配对、拓扑或体积检查")
    path.write_bytes(mesh)


def _preview(poly, phone, width, body, depth, height, gap, angle, thickness):
    def points(seq):
        return " ".join(f"{90+x*4:.2f},{535-y*4:.2f}" for x,y in seq)
    x = 90 + depth*4
    y = 535 - height*4
    left = 824 - body*2
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="270mm" height="170mm" viewBox="0 0 1080 680">
<title>折线手机架 · 尺寸预览，单位 mm</title>
<style>text{{font-family:"PingFang SC",sans-serif;fill:#193449;font-size:18px}}.head{{font-size:31px;font-weight:700}}.sm{{font-size:15px;fill:#526777}}.tag{{font-size:16px;fill:#bd4926;font-weight:bold}}.line{{stroke:#526777;stroke-width:1.3;fill:none}}</style>
<rect width="1080" height="680" fill="#fcfaf5"/>
<text x="48" y="55" class="head">折线手机架</text>
<text x="1030" y="52" text-anchor="end" class="tag">FORMSHOP　/　FOLD　01</text>
<path class="line" d="M48 80H1032 M586 107V608 M48 623H1032"/>
<text x="48" y="122" class="tag">01　侧视　·　屏幕朝左</text>
<text x="628" y="122" class="tag">02　正视　·　居中放置</text>
<polygon points="{points(phone)}" fill="#f3cbb5" stroke="#bd4926" stroke-width="2" stroke-dasharray="7 5"/>
<polygon points="{points(poly)}" fill="#294b61" stroke="#193449" stroke-width="2" stroke-linejoin="round"/>
<path class="line" d="M62 535H{x+23} M90 547V576 M{x} 547V576 M90 567H{x} M{x+12} {y}h30 M{x+12} 535h30 M{x+26} {y}V535"/>
<text x="{(x+90)/2}" y="597" text-anchor="middle">底深 {depth:g}</text>
<text transform="translate({x+51} {(y+535)/2}) rotate(-90)" text-anchor="middle">总高 {height:.2f}</text>
<text x="60" y="365">倾角 {angle:g}°</text>
<rect x="{824-width*2}" y="172" width="{width*4}" height="285" rx="26" fill="#f3cbb5" stroke="#bd4926" stroke-width="2" stroke-dasharray="7 5"/>
<text x="824" y="285" text-anchor="middle">手机宽 {width:g}</text>
<text x="824" y="318" text-anchor="middle">含壳厚 {thickness:g}</text>
<rect x="{left}" y="439" width="{4*body}" height="96" fill="#294b61"/>
<path d="M{left} 463h{4*body}" stroke="#7290a0" stroke-width="2"/>
<path class="line" d="M620 535H1020 M{left} 547V576 M{left+4*body} 547V576 M{left} 567h{4*body}"/>
<text x="824" y="597" text-anchor="middle">支架宽 {body:g}</text>
<text x="48" y="657" class="sm">单位 mm　 /　 槽净宽 {gap:g}　 /　 虚线表示手机局部。正视图仅标宽度，勿按图量取或加工。</text>
</svg>'''


def build(spec: dict, out: Path) -> list[str]:
    w = _value(spec, 'width_mm', 60, 90)
    t = _value(spec, 'thickness_mm', 7, 16)
    angle = _value(spec, 'angle_deg', 55, 75)
    # Two-sided allowance from catalog/tolerances.yaml (slip_fit_mm per side).
    gap, body = t+0.5, 0.8*w
    c, s = math.cos(math.radians(angle)), math.sin(math.radians(angle))

    # Local frame fixed to the rear lower edge of the device.
    def p(up, front):
        return (27+c*up-s*front, 11+s*up+c*front)

    def profile(h, depth):
        return [(2,0), (depth-2,0), (depth,2), (depth,4), (depth-2,6),
                (39,6), p(h-1,-6), p(h,-5), p(h,-1), p(h-1,0), p(0,0),
                p(0,gap), p(6,gap), p(7,gap+1), p(7,gap+4),
                p(6,gap+5), p(-3,gap+5), (0,4), (0,2)]

    depth = math.ceil(27 + 90*c + 24)
    side = profile(78, depth)
    coupon = profile(17, 48)
    height = max(y for _,y in side)
    phone = [p(0,0), p(95,0), p(95,t), p(0,t)]
    # Assume a centred rectangular dummy, including the case. Check phone-only
    # centre of gravity lies inside the flat footprint even at 180 mm tall.
    cg = p(90,t/2)[0]
    margin = min(cg-2, depth-2-cg, body/2)
    if margin < 10 or not math.isclose(math.dist(side[10],side[11]),gap):
        raise ValueError("槽宽或静态投影余量不足")
    dest = out / "mechanical"
    dest.mkdir(parents=True, exist_ok=True)
    _write_stl(dest/"fit-test.stl", coupon, 10)
    _write_stl(dest/"stand.stl", side, body)
    (out/"preview.svg").write_text(
        _preview(side,phone,w,body,depth,height,gap,angle,t), encoding="utf-8")
    with (out/"bom.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["编号","名称","数量","工艺","建议材料","文件","用途"])
        writer.writerow(["F01","槽宽试片",1,"FDM","PLA","mechanical/fit-test.stl","先试配，成品不用"])
        writer.writerow(["F02","一体式支架",1,"FDM","PLA","mechanical/stand.stl","主件"])
    (out/"assembly.md").write_text(f"""# 折线手机架 · 首件记录

设计输入为手机宽 {w:g} mm、含壳厚 {t:g} mm、屏幕与桌面夹角 {angle:g}°。仅适合底部平整、竖放居中的手机。底面无充电通道。镜头、背贴和特殊保护壳需另行核对。

## 先试槽，再打印主件

1. 复测手机底部含壳最厚处。确认切片单位 mm，保持 STL 原朝向，侧面贴平台，比例 100%。使用现场已校准的打印配置。两件均为等截面直线拉伸。
2. 先打印 fit-test.stl，层叠方向长 10 mm。清理毛刺，实测槽净宽。目标 {gap:g} mm，设计总余量 0.50 mm，参考仓库 catalog/tolerances.yaml 的滑配值每侧 0.25 mm。用同厚纸样试插，卡住或晃动明显时暂停，先校准材料和设备。试片仅核对槽口，请勿单独支撑手机。
3. 试片合适后打印 stand.stl。成品立起时横宽 {body:g} mm，底深 {depth} mm，高 {height:.2f} mm。长底面平贴桌面，短挡边朝前。先用等尺寸、等质量替身居中靠放，确认底边完全入槽、背面贴合、支架不翘、不滑，再扶住真机试放。
4. 在平桌垫软布防跌落，观察居中静置和轻触屏幕时的倾倒、滑移、底部遮挡。任一异常即停用，记录变形或干涉位置后改版。改宽度、角度和厚度时重新生成并复测。

## 数字检查边界

按 180 mm 高、均匀质量的矩形替身建模。其重心向桌面投影距平底边界最少 {margin:.1f} mm。此值仅适用于该假设，不包含偏心载荷、实际摩擦、变形或触屏推力。支架宽取手机宽的 80%，左右开放。结构强度和真实稳定性待试验。

| 项目 | 实测值或现象 | 通过依据与改进 |
| --- | --- | --- |
| 槽宽、插拔 | | |
| 首件尺寸、翘曲 | | |
| 静置、触屏、遮挡 | | |
""",encoding="utf-8")
    return ["主件与试片各为一个封闭实体，有向边、拓扑与体积检查通过",
            f"设计槽宽 {gap:g} mm，含壳总余量 0.50 mm",
            f"180 mm 高均匀替身的静态投影余量 {margin:.1f} mm，实物待测"]
