"""Millimetre contour layout. Inputs use SVG axes (+x right, +y down)."""
import csv
import math
import re
from pathlib import Path


def _check(value, message):
    if not value:
        raise ValueError(message)


def _row(values, count):
    _check(isinstance(values, list) and len(values) == count, "坐标项数有误")
    _check(all(type(n) in (int, float) and -2000 <= n <= 2000 for n in values),
           "坐标须在 ±2000 mm 内")
    return tuple(round(float(n), 6) for n in values)


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def _distance(p, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = ((p[0]-a[0])*dx+(p[1]-a[1])*dy)/(dx*dx+dy*dy)
    f = max(0, min(t, 1))
    return math.hypot(p[0]-a[0]-f*dx, p[1]-a[1]-f*dy)


def _part(data):
    _check(isinstance(data, dict) and set(data) <= {"name","qty","outline","holes"},
           "轮廓件字段有误")
    name, qty, poly = [data.get(k) for k in ("name","qty","outline")]
    _check(isinstance(name, str) and re.fullmatch(r"[一-鿿a-zA-Z0-9_][一-鿿a-zA-Z0-9_ -]{0,31}", name)
           and name.strip() == name, "零件名限 1–32 字中文、英文、数字、下划线，内部可用空格和短横线")
    _check(type(qty) is int and 1 <= qty <= 100, f"{name} 数量须为 1–100 的整数")
    _check(isinstance(poly,list) and 3 <= len(poly) <= 129, f"{name} 轮廓点数有误")
    pts = [_row(p, 2) for p in poly]
    if pts[-1] == pts[0]:
        pts.pop()
    _check(3 <= len(pts) <= 128 and len(set(pts)) == len(pts), f"{name} 应有 3–128 个不同顶点")
    edges = list(zip(pts, pts[1:]+pts[:1]))
    _check(abs(sum(_cross((0,0),a,b) for a,b in edges)) > 0.02, f"{name} 轮廓面积过小")
    for i, (a,b) in enumerate(edges):
        _check(math.dist(a,b) > 0.01, f"{name} 有太短的边")
        for j,(c,d) in enumerate(edges[:i]):
            if j == i-1 or (j == 0 and i == len(edges)-1):
                continue
            crossing = (_cross(a,b,c)*_cross(a,b,d) < 0 and _cross(c,d,a)*_cross(c,d,b) < 0)
            _check(not crossing and min(_distance(a,c,d),_distance(b,c,d),
                                         _distance(c,a,b),_distance(d,a,b)) > 1e-6,
                   f"{name} 轮廓自交、重叠或相切")
    raw = data.get("holes", [])
    _check(isinstance(raw, list) and len(raw) <= 64, f"{name} 圆孔最多 64 个")
    holes = []
    for item in raw:
        x,y,diam = _row(item, 3)
        r = diam/2
        _check(diam >= .1, "孔径须至少 0.1 mm")
        inside = sum((a[1]>y) != (b[1]>y) and
                     x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1]) for a,b in edges) % 2
        _check(inside and all(_distance((x,y),a,b)>r+.01 for a,b in edges), f"{name} 圆孔出界或贴边")
        _check(all(math.hypot(x-u,y-v)>r+s+.01 for u,v,s in holes), f"{name} 孔位冲突")
        holes.append((x,y,r))
    xx,yy = zip(*pts)
    w,h = max(xx)-min(xx),max(yy)-min(yy)
    _check(1 <= w <= 1000 and 1 <= h <= 1000, f"{name} 外框宽高须在 1–1000 mm 内")
    def coord(x,y):
        return f"{x-min(xx):.6f},{y-min(yy):.6f}"
    shape = ''.join(f'<circle cx="{x-min(xx):.6f}" cy="{y-min(yy):.6f}" r="{r:.7f}"/>'
                    for x,y,r in holes)
    shape += '<path d="M'+' L'.join(coord(*p) for p in pts)+' Z"/>'
    return name,qty,w,h,len(holes),shape


def make(spec: dict, out: Path) -> list[str]:
    _check(isinstance(spec,dict) and set(spec) == {"thickness_mm","parts"}, "需要板厚和零件列表")
    stock, parts = spec["thickness_mm"],spec["parts"]
    _check(type(stock) in (int,float) and .1 <= stock <= 30, "板厚范围 0.1–30 mm")
    _check(isinstance(parts,list) and 1 <= len(parts) <= 30, "需要 1–30 款零件")
    rows = [_part(p) for p in parts]
    _check(len({r[0] for r in rows}) == len(rows), "零件名不能重复")
    count = sum(r[1] for r in rows)
    _check(count <= 100, "总数不能超过 100 件")
    width = max(max(r[2] for r in rows)+10, math.sqrt(sum((w+5)*(h+5)*q for _,q,w,h,_,_ in rows))+10)
    x = y = 5
    line = 0
    paths = []
    cards = []
    bom = []
    for i,(name,qty,w,h,n,shape) in enumerate(rows):
        for _ in range(qty):
            if x+w+5 > width+1e-8:
                x,y,line = 5,y+line+5,0
            paths.append(f'<g transform="translate({x:.6f} {y:.6f})">{shape}</g>')
            line = max(line,h)
            x += w+5
        scale = min(290/w,120/h)
        cards.append(f'<g transform="translate(0 {i*182})"><rect width="960" height="176" fill="#f7f5ef"/>'
                     f'<text x="24" y="52">{i+1:02d}　{name}</text>'
                     f'<text x="24" y="99" fill="#a64020">{w:g} × {h:g} mm　·　{qty} 件</text>'
                     f'<text x="24" y="142">板厚 {stock:g} mm　·　每件 {n} 孔</text>'
                     f'<g transform="translate({785-scale*w/2} {88-scale*h/2}) scale({scale})" '
                     f'fill="none" stroke="#193449" stroke-width="{2/scale}">{shape}</g></g>')
        bom.append([name,qty,w,h,stock,n])
    height = y+line+5
    dest = out/"mechanical"
    dest.mkdir(exist_ok=True,parents=True)
    svg = '<svg xmlns="http://www.w3.org/2000/svg" '
    (dest/"cut.svg").write_text(svg+
        f'width="{width:.6f}mm" height="{height:.6f}mm" viewBox="0 0 {width:.6f} {height:.6f}" '
        'fill="none" stroke="#000000" stroke-width="0.01">'+''.join(paths)+'</svg>',encoding="utf-8")
    (out/"preview.svg").write_text(svg+
        f'viewBox="0 0 960 {182*len(rows)}" font-family="sans-serif" font-size="17" fill="#193449">'+
        ''.join(cards)+'</svg>', encoding="utf-8")
    with (out/"bom.csv").open("w",encoding="utf-8-sig",newline="") as f:
        table = csv.writer(f)
        table.writerow(["名称","数量","外框宽 mm","外框高 mm","板厚 mm","每件孔数"])
        table.writerows(bom)
    (out/"assembly.md").write_text(f"""# 板件首件验收

设计板厚 {stock:g} mm，共 {count} 件。切割图 mechanical/cut.svg 幅面 {width:.3f} × {height:.3f} mm，单位 mm，向右为 X 正向，向下为 Y 正向。每个轮廓按外框平移排版，间隔至少 5 mm。预览按件缩放，仅供核对。

1. 本图为 1:1 标称尺寸，路径线宽 0.01 mm，未作切缝补偿。确认材料适合现场设备，复测板厚。核对导入尺寸和有效幅面，超幅请拆板重排，勿整体缩放。
2. 必须先用相同材料切割试片，检查代表性孔径、外形及配合间隙，实测切缝后在加工软件统一补偿。先孔后外框。记录设备、材料、切缝及试片尺寸，再决定是否制作整批。
3. 按物料表逐件复测，按源设计试装。这里只核对了平面轮廓、圆孔与数量，未校验刚度、配合、工艺可行性及装配关系。
""",encoding="utf-8")
    return [f"{len(rows)} 款共 {count} 件，轮廓闭合无自交，孔位与件间净距检查通过",
            f"排版幅面 {width:.2f} × {height:.2f} mm，未补偿切缝，须先切试片"]
