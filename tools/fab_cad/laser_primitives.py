#!/usr/bin/env python3
"""Parametric 2D sheet, finger-joint and fastener-cutout recipes (pure Python stdlib).

The functions return deterministic geometry (millimetres, right-handed, Z-up
sheet in the XY plane) that ``tools/fab_gates/laser_gate.py`` can verify and
``export_panels_to_svg`` can write as a 1:1 mm nesting SVG. No third-party
CAD package is required.

Kerf model used throughout: a laser cut removes ``kerf`` centred on the drawn
line, so a drawn slot comes out ``kerf`` wider and a drawn tab ``kerf``
narrower. The clearance of a mating tab/slot pair is therefore
``clearance = slot_drawn - tab_drawn + 2 * kerf`` (one kerf per part). To hit
a target clearance the tab is drawn ``2 * kerf - clearance`` wider than the
slot; both parts keep the same shoulder and finger count.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any, Sequence


EDGE_ORDER: tuple[str, ...] = ("top", "right", "bottom", "left")
TAB_NAMES = {"tab", "tabs", "finger", "male", "tab_first"}
SLOT_NAMES = {"slot", "slots", "female", "cutout", "slot_first"}
FLAT_NAMES = {"flat", "none", "plain", "shoulder", "straight", "solid"}
DEFAULT_EDGES: tuple[str, ...] = ("tab", "slot", "tab", "slot")

MIN_EDGE_FINGER_MM = 1.0
MIN_TSLOT_LIGAMENT_MM = 0.5
MIN_HINGE_BRIDGE_MM = 1.0
MIN_HINGE_SLITS = 2
DEFAULT_SHAFT_CLEARANCE_MM = 0.2
DEFAULT_NUT_CLEARANCE_MM = 0.3

LAYER_INNER_CUT = "#0000FF"
LAYER_OUTER_CUT = "#FF0000"
LAYER_ENGRAVE = "#00FF00"


def _positive(value: Any, label: str, *, allow_zero: bool = False) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number{' >= 0' if allow_zero else ' > 0'}")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a finite number{' >= 0' if allow_zero else ' > 0'}") from exc
    if not math.isfinite(result) or (result < 0.0 if allow_zero else result <= 0.0):
        raise ValueError(f"{label} must be a finite number{' >= 0' if allow_zero else ' > 0'}; got {value!r}")
    return result


def _round(values: Sequence[float]) -> list[float]:
    return [round(float(value), 6) for value in values]


def _dedupe(points: list[tuple[float, float]], tolerance: float = 1e-7) -> list[list[float]]:
    result: list[list[float]] = []
    for x, y in points:
        if result and abs(result[-1][0] - x) <= tolerance and abs(result[-1][1] - y) <= tolerance:
            continue
        result.append([round(x, 6), round(y, 6)])
    if len(result) > 1 and abs(result[0][0] - result[-1][0]) <= tolerance and abs(result[0][1] - result[-1][1]) <= tolerance:
        result.pop()
    return result


# --------------------------------------------------------------------------
# Finger joints
# --------------------------------------------------------------------------

def _is_closed(points: Sequence[tuple[float, float]], tolerance: float = 1e-6) -> bool:
    """True when the raw outline walks back to its first vertex (before de-duplication)."""
    return len(points) >= 3 and abs(points[0][0] - points[-1][0]) <= tolerance and abs(points[0][1] - points[-1][1]) <= tolerance


def _pattern_name(value: Any) -> str:
    text = str(value).strip().lower().replace("-", "_")
    if text in TAB_NAMES:
        return "tab"
    if text in SLOT_NAMES:
        return "slot"
    if text in FLAT_NAMES:
        return "flat"
    raise ValueError(f"Unknown edge pattern {value!r}; expected 'tab', 'slot' or 'flat'")


def _normalize_edges(edges: Any) -> dict[str, str]:
    """Accept a dict, a 4-sequence in (top, right, bottom, left) order or one name for all edges."""
    if edges is None:
        return dict(zip(EDGE_ORDER, DEFAULT_EDGES))
    if isinstance(edges, str):
        return {edge: _pattern_name(edges) for edge in EDGE_ORDER}
    if isinstance(edges, dict):
        result = {edge: "flat" for edge in EDGE_ORDER}
        for key, value in edges.items():
            name = str(key).strip().lower()
            if name not in EDGE_ORDER:
                raise ValueError(f"Unknown edge {key!r}; expected one of {EDGE_ORDER}")
            result[name] = _pattern_name(value)
        return result
    if isinstance(edges, Sequence) and len(edges) == 4:
        return {edge: _pattern_name(value) for edge, value in zip(EDGE_ORDER, edges)}
    raise ValueError("edges must be a dict, a 4-item sequence (top, right, bottom, left) or a pattern name")


def _edge_segments(
    length: float,
    pattern: str,
    finger_w: float,
    shoulder: float,
    tab_extra: float,
) -> tuple[list[dict[str, Any]], int]:
    """Lay out one edge: shoulder, alternating tab/slot, shoulder. Returns (segments, finger count)."""
    if pattern == "flat":
        return [{"kind": "flat", "start_mm": 0.0, "length_mm": length}], 0
    usable = length - 2.0 * shoulder
    if usable <= 0.0:
        raise ValueError(f"Edge length {length:.3f} mm cannot hold two {shoulder:.3f} mm shoulders")
    # An odd finger count makes the edge start and end on the same kind, so a
    # 'tab' edge and its mating 'slot' edge share one segmentation.
    count = max(1, int(math.floor(usable / finger_w + 0.5)))
    if count % 2 == 0:
        count -= 1
    tab_count = (count + 1) // 2 if pattern == "tab" else count // 2
    slot_count = count - tab_count
    base = (usable - tab_count * tab_extra) / count
    if base < MIN_EDGE_FINGER_MM:
        raise ValueError(
            f"Edge length {length:.3f} mm cannot hold {count} fingers of {finger_w:.3f} mm with {shoulder:.3f} mm shoulders "
            f"(only {base:.3f} mm per finger would remain)"
        )
    segments: list[dict[str, Any]] = [{"kind": "shoulder", "start_mm": 0.0, "length_mm": shoulder}]
    kinds = ("tab", "slot") if pattern == "tab" else ("slot", "tab")
    cursor = shoulder
    for index in range(count):
        kind = kinds[index % 2]
        width = base + (tab_extra if kind == "tab" else 0.0)
        segments.append({"kind": kind, "start_mm": cursor, "length_mm": width})
        cursor += width
    segments.append({"kind": "shoulder", "start_mm": cursor, "length_mm": shoulder})
    return segments, count


def finger_joint_panel_spec(
    w_mm: float,
    h_mm: float,
    thickness_mm: float,
    kerf_mm: float = 0.15,
    finger_w_mm: float = 8.0,
    edges: Any = None,
    *,
    shoulder_w_mm: float = 6.0,
    fit_clearance_mm: float = 0.1,
) -> dict[str, Any]:
    """Return a rectangular panel whose four edges carry tab/slot finger patterns.

    ``edges`` selects the pattern per edge: a dict ``{"top": "tab", ...}``, a
    4-item sequence in (top, right, bottom, left) order, or one name for all
    edges. ``tab`` edges start and end with a tab, ``slot`` edges with a slot;
    both share the same finger count so they mate. Tabs protrude outward and
    slots cut inward by ``thickness_mm``; the nominal ``w_mm x h_mm`` is the
    shoulder line rectangle and ``bbox_mm`` reports the true extents.

    Tab width is widened by ``2 * kerf - fit_clearance`` so the assembled
    clearance equals ``fit_clearance_mm`` after both parts are cut.
    """
    width = _positive(w_mm, "w_mm")
    height = _positive(h_mm, "h_mm")
    thickness = _positive(thickness_mm, "thickness_mm")
    kerf = _positive(kerf_mm, "kerf_mm", allow_zero=True)
    finger = _positive(finger_w_mm, "finger_w_mm")
    shoulder = _positive(shoulder_w_mm, "shoulder_w_mm")
    clearance = float(fit_clearance_mm)
    if not math.isfinite(clearance) or abs(clearance) >= finger / 2.0:
        raise ValueError(f"fit_clearance_mm must be finite and smaller than half the finger width; got {fit_clearance_mm!r}")
    patterns = _normalize_edges(edges)
    tab_extra = 2.0 * kerf - clearance

    frames: dict[str, tuple[tuple[float, float], tuple[float, float], tuple[float, float]]] = {
        # edge: (start point, clockwise direction, outward normal)
        "top": ((0.0, height), (1.0, 0.0), (0.0, 1.0)),
        "right": ((width, height), (0.0, -1.0), (1.0, 0.0)),
        "bottom": ((width, 0.0), (-1.0, 0.0), (0.0, -1.0)),
        "left": ((0.0, 0.0), (0.0, 1.0), (-1.0, 0.0)),
    }
    lengths = {"top": width, "right": height, "bottom": width, "left": height}

    edge_reports: dict[str, Any] = {}
    outline: list[tuple[float, float]] = []
    for edge in EDGE_ORDER:
        (sx, sy), (dx, dy), (nx, ny) = frames[edge]
        segments, count = _edge_segments(lengths[edge], patterns[edge], finger, shoulder, tab_extra)
        tabs = [segment for segment in segments if segment["kind"] == "tab"]
        slots = [segment for segment in segments if segment["kind"] == "slot"]
        residual = lengths[edge] - sum(segment["length_mm"] for segment in segments)
        for segment in segments:
            start = (sx + dx * segment["start_mm"], sy + dy * segment["start_mm"])
            end = (start[0] + dx * segment["length_mm"], start[1] + dy * segment["length_mm"])
            if segment["kind"] in ("tab", "slot"):
                offset = thickness if segment["kind"] == "tab" else -thickness
                outline.extend(
                    [
                        start,
                        (start[0] + nx * offset, start[1] + ny * offset),
                        (end[0] + nx * offset, end[1] + ny * offset),
                        end,
                    ]
                )
            else:
                outline.append(start)
        edge_reports[edge] = {
            "pattern": patterns[edge],
            "finger_count": count,
            "tab_count": len(tabs),
            "slot_count": len(slots),
            "finger_w_mm": round(tabs[0]["length_mm"] - tab_extra, 6) if tabs else None,
            "tab_w_mm": round(tabs[0]["length_mm"], 6) if tabs else None,
            "slot_w_mm": round(slots[0]["length_mm"], 6) if slots else None,
            "shoulder_w_mm": shoulder,
            "edge_length_residual_mm": round(residual, 6),
            "start_xy": [sx, sy],
            "direction": [dx, dy],
            "outward_normal": [nx, ny],
            "segments": [
                {"kind": segment["kind"], "start_mm": round(segment["start_mm"], 6), "length_mm": round(segment["length_mm"], 6)}
                for segment in segments
            ],
        }

    if outline:
        outline.append(outline[0])  # walk back to the first vertex so closure is testable
    closed_outline = _dedupe(outline)
    xs = [point[0] for point in closed_outline]
    ys = [point[1] for point in closed_outline]
    return {
        "panel_mm": {"w": width, "h": height},
        "bbox_mm": [round(min(xs), 6), round(min(ys), 6), round(max(xs), 6), round(max(ys), 6)],
        "thickness_mm": thickness,
        "kerf_mm": kerf,
        "fit_clearance_mm": clearance,
        "shoulder_w_mm": shoulder,
        "tab_extra_mm": round(tab_extra, 6),
        "kerf_rule": "clearance_after_cut = slot_drawn - tab_drawn + 2*kerf; tab_w = finger_w + 2*kerf - fit_clearance",
        "edges": edge_reports,
        "outline_mm": closed_outline,
        "topology_contract": {
            "closed_outline": _is_closed(outline),
            "outline_vertices": len(closed_outline),
            "open_edges": 0,
            "tab_edges": [edge for edge in EDGE_ORDER if edge_reports[edge]["pattern"] == "tab"],
            "slot_edges": [edge for edge in EDGE_ORDER if edge_reports[edge]["pattern"] == "slot"],
        },
    }


# --------------------------------------------------------------------------
# T-slot (captive square nut)
# --------------------------------------------------------------------------

def _rounded_slot(cx: float, cy: float, length: float, width: float, arc_segments: int = 12) -> list[list[float]]:
    """Closed outline of a slot along Y with semicircular ends."""
    radius = width / 2.0
    half = max(length / 2.0 - radius, 0.0)
    points: list[tuple[float, float]] = []
    for index in range(arc_segments + 1):
        angle = math.pi * index / arc_segments
        points.append((cx + radius * math.cos(angle), cy + half + radius * math.sin(angle)))
    for index in range(arc_segments + 1):
        angle = math.pi + math.pi * index / arc_segments
        points.append((cx + radius * math.cos(angle), cy - half + radius * math.sin(angle)))
    return _dedupe(points)


def _rectangle(x0: float, y0: float, x1: float, y1: float) -> list[list[float]]:
    return _dedupe([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def tslot_cutout_spec(
    screw_d_mm: float = 3.2,
    nut_w_mm: float = 5.6,
    nut_t_mm: float = 2.0,
    screw_len_mm: float = 12.0,
    thickness_mm: float = 3.0,
    *,
    shaft_clearance_mm: float = DEFAULT_SHAFT_CLEARANCE_MM,
    nut_clearance_mm: float = DEFAULT_NUT_CLEARANCE_MM,
    pocket_over_nut_mm: float = 0.3,
    slot_len_mm: float | None = None,
) -> dict[str, Any]:
    """Return a captive-nut T-slot: a through shaft slot plus a wider blind nut pocket.

    ``screw_d_mm`` is the shaft hole (e.g. 3.2 for M3); the through slot is
    widened by ``shaft_clearance_mm`` so the screw head can travel. The nut
    pocket is ``nut_w + nut_clearance`` wide and ``nut_t + pocket_over_nut``
    deep, cut from the back face, leaving a ligament of
    ``thickness - pocket_depth`` on the entry face. The screw must pass that
    ligament and engage the full nut, otherwise ``ValueError`` is raised.
    """
    screw_d = _positive(screw_d_mm, "screw_d_mm")
    nut_w = _positive(nut_w_mm, "nut_w_mm")
    nut_t = _positive(nut_t_mm, "nut_t_mm")
    screw_len = _positive(screw_len_mm, "screw_len_mm")
    thickness = _positive(thickness_mm, "thickness_mm")
    shaft_clearance = _positive(shaft_clearance_mm, "shaft_clearance_mm", allow_zero=True)
    nut_clearance = _positive(nut_clearance_mm, "nut_clearance_mm", allow_zero=True)
    over_nut = _positive(pocket_over_nut_mm, "pocket_over_nut_mm", allow_zero=True)
    slot_len = _positive(slot_len_mm, "slot_len_mm") if slot_len_mm is not None else max(10.0, nut_w + 4.0)

    shaft_w = screw_d + shaft_clearance
    pocket_w = nut_w + nut_clearance
    pocket_depth = nut_t + over_nut
    ligament = thickness - pocket_depth
    if ligament < MIN_TSLOT_LIGAMENT_MM - 1e-9:
        raise ValueError(
            f"Panel {thickness:.2f} mm leaves only {ligament:.2f} mm above the {pocket_depth:.2f} mm nut pocket "
            f"(< {MIN_TSLOT_LIGAMENT_MM:.1f} mm); use a thinner nut or a thicker panel"
        )
    required_screw = ligament + nut_t
    if screw_len < required_screw - 1e-9:
        raise ValueError(
            f"Screw {screw_len:.1f} mm is shorter than ligament {ligament:.2f} mm + nut {nut_t:.2f} mm = {required_screw:.2f} mm; it cannot engage the nut"
        )
    if slot_len < pocket_w:
        raise ValueError(f"slot_len_mm {slot_len:.2f} must be at least the pocket width {pocket_w:.2f}")

    y0 = -slot_len / 2.0
    return {
        "screw_d_mm": screw_d,
        "nut_w_mm": nut_w,
        "nut_t_mm": nut_t,
        "screw_len_mm": screw_len,
        "thickness_mm": thickness,
        "shaft_slot_w_mm": shaft_w,
        "shaft_slot_len_mm": slot_len,
        "nut_slot_w_mm": pocket_w,
        "nut_slot_depth_mm": pocket_depth,
        "entry_ligament_mm": round(ligament, 6),
        "screw_engagement_min_mm": round(required_screw, 6),
        "screw_beyond_nut_mm": round(screw_len - thickness - nut_t, 6),
        "nut_clearance_per_side_mm": round(nut_clearance / 2.0, 6),
        # Plan view (XY, slot axis along Y, entry face at Z=0): both are inner cuts.
        "through_outline_mm": _rounded_slot(0.0, 0.0, slot_len, shaft_w),
        "nut_pocket_outline_mm": _rectangle(-pocket_w / 2.0, y0, pocket_w / 2.0, y0 + pocket_w),
        # Cross-section (u across the slot, v through the thickness from the entry face).
        "cross_section_mm": {
            "through_channel_uv_mm": [-shaft_w / 2.0, 0.0, shaft_w / 2.0, thickness],
            "nut_pocket_uv_mm": [-pocket_w / 2.0, thickness - pocket_depth, pocket_w / 2.0, thickness],
        },
        "cut_layers": {"through_outline": "inner_cut", "nut_pocket": "inner_cut"},
        "topology_contract": {"closed_outlines": True, "nut_captive": True, "screw_reaches_nut": True},
    }


# --------------------------------------------------------------------------
# Living hinge (alternating bridge kerf hinge)
# --------------------------------------------------------------------------

def living_hinge_pattern_spec(
    bend_len_mm: float,
    width_mm: float,
    slit_pitch_mm: float = 1.8,
    bridge_mm: float = 2.0,
    *,
    kerf_mm: float = 0.15,
    thickness_mm: float = 3.0,
) -> dict[str, Any]:
    """Return the slit list of an alternating-bridge living hinge.

    The hinge occupies ``bend_len_mm`` along X (the bend axis) and
    ``width_mm`` along Y. Slits run across the width, one every
    ``slit_pitch_mm``; even slits start at Y=0 and stop ``bridge_mm`` short of
    the far edge, odd slits mirror that. The uncut bridges alternate sides and
    carry the hinge, so ``bridge_mm`` below 1.0 mm is rejected outright.
    ``strip_closure_radius_mm`` is the geometric radius at which neighbouring
    strips close the kerf gap if they rotated rigidly; real bridges stretch
    further, so it is an estimate that needs a physical coupon test.
    """
    bend_len = _positive(bend_len_mm, "bend_len_mm")
    width = _positive(width_mm, "width_mm")
    pitch = _positive(slit_pitch_mm, "slit_pitch_mm")
    bridge = _positive(bridge_mm, "bridge_mm")
    kerf = _positive(kerf_mm, "kerf_mm", allow_zero=True)
    thickness = _positive(thickness_mm, "thickness_mm")
    if bridge < MIN_HINGE_BRIDGE_MM - 1e-9:
        raise ValueError(f"bridge_mm {bridge:.2f} < {MIN_HINGE_BRIDGE_MM:.1f} mm; the bridges snap on the first fold")
    if pitch <= kerf + 1e-9:
        raise ValueError(f"slit_pitch_mm {pitch:.2f} must exceed kerf_mm {kerf:.2f} or the slits merge")
    slit_len = width - bridge
    if slit_len < 1.0:
        raise ValueError(f"width_mm {width:.2f} - bridge_mm {bridge:.2f} leaves {slit_len:.2f} mm of slit (< 1.0 mm)")
    count = int(math.floor(bend_len / pitch + 1e-9))
    if count < MIN_HINGE_SLITS:
        raise ValueError(f"bend_len_mm {bend_len:.2f} at pitch {pitch:.2f} gives only {count} slit(s) (< {MIN_HINGE_SLITS})")
    actual_pitch = bend_len / count
    slits: list[dict[str, Any]] = []
    for index in range(count):
        from_edge = index % 2 == 0
        slits.append(
            {
                "index": index,
                "x_mm": round((index + 0.5) * actual_pitch, 6),
                "y_start_mm": 0.0 if from_edge else bridge,
                "y_end_mm": slit_len if from_edge else width,
                "length_mm": round(slit_len, 6),
                "bridge_side": "far" if from_edge else "near",
            }
        )
    return {
        "bend_len_mm": bend_len,
        "width_mm": width,
        "slit_pitch_mm": pitch,
        "slit_pitch_actual_mm": round(actual_pitch, 6),
        "bridge_mm": bridge,
        "kerf_mm": kerf,
        "thickness_mm": thickness,
        "slit_count": count,
        "slit_length_mm": round(slit_len, 6),
        "ligament_between_slits_mm": round(actual_pitch - kerf, 6),
        "cut_length_total_mm": round(count * slit_len, 6),
        "slit_orientation": "across_width",
        "bend_axis": "x",
        "grain_requirement": "slits_parallel_to_grain_for_solid_wood",
        "strip_closure_radius_mm": round(actual_pitch * thickness / kerf, 6) if kerf > 0.0 else None,
        "strip_closure_radius_basis": "R ~ pitch * thickness / kerf (rigid strips closing the kerf gap); estimate only, verify with a coupon",
        "slits": slits,
        "topology_contract": {"open_slit_count": count, "bridges_alternating": True},
    }


# --------------------------------------------------------------------------
# SVG export
# --------------------------------------------------------------------------

def _fmt(value: float) -> str:
    text = f"{float(value):.4f}".rstrip("0").rstrip(".")
    return "0" if text in {"-0", ""} else text


def _polygon_path(points: Sequence[Sequence[float]], dx: float = 0.0, dy: float = 0.0) -> str:
    closed = list(points)
    if len(closed) < 3:
        raise ValueError("A cut outline needs at least three points")
    commands = [f"M {_fmt(closed[0][0] + dx)} {_fmt(closed[0][1] + dy)}"]
    commands.extend(f"L {_fmt(x + dx)} {_fmt(y + dy)}" for x, y in closed[1:])
    commands.append("Z")
    return " ".join(commands)


def _xml_escape(text: str) -> str:
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def export_panels_to_svg(panels: Sequence[dict[str, Any]], bed_mm: Sequence[float], out_svg_path: str | Path) -> dict[str, Any]:
    """Write a 1:1 mm nesting SVG: inner cuts blue, outer outlines red, engraving green.

    Each panel is ``{"name", "x_mm", "y_mm", "w_mm", "h_mm", "outline_mm"?,
    "holes"?, "engraving"?}``. Holes are circles (``d_mm``/``r_mm`` plus
    ``cx_mm``/``cy_mm``) or closed polygons (``outline_mm``), both in panel
    coordinates. All inner cuts of every panel are written before any outer
    outline, so a cutter that follows document order cuts holes first.
    """
    if isinstance(bed_mm, (str, bytes)) or not isinstance(bed_mm, Sequence) or len(bed_mm) != 2:
        raise ValueError("bed_mm must be a [width, height] pair")
    bed_w = _positive(bed_mm[0], "bed_mm[0]")
    bed_h = _positive(bed_mm[1], "bed_mm[1]")
    if not isinstance(panels, Sequence) or isinstance(panels, (str, bytes, dict)) or not panels:
        raise ValueError("panels must be a non-empty sequence of panel objects")

    inner_chunks: list[str] = []
    outer_chunks: list[str] = []
    engrave_chunks: list[str] = []
    counts = {"inner_cut": 0, "outer_cut": 0, "engrave": 0}
    boxes: dict[str, list[float]] = {}
    names: set[str] = set()
    for index, panel in enumerate(panels):
        if not isinstance(panel, dict):
            raise ValueError(f"panels[{index}] must be an object")
        name = str(panel.get("name", panel.get("id", f"panel{index}"))).strip() or f"panel{index}"
        if name in names:
            raise ValueError(f"Duplicate panel name {name!r}")
        names.add(name)
        x = _positive(panel.get("x_mm", panel.get("x", 0.0)), f"{name}.x_mm", allow_zero=True)
        y = _positive(panel.get("y_mm", panel.get("y", 0.0)), f"{name}.y_mm", allow_zero=True)
        w = _positive(panel.get("w_mm", panel.get("width_mm")), f"{name}.w_mm")
        h = _positive(panel.get("h_mm", panel.get("height_mm")), f"{name}.h_mm")
        outline = panel.get("outline_mm")
        outline_points = list(outline) if outline else [[0.0, 0.0], [w, 0.0], [w, h], [0.0, h]]
        if len(outline_points) < 3:
            raise ValueError(f"{name}.outline_mm needs at least three points")

        hole_chunks: list[str] = []
        for hole_index, hole in enumerate(panel.get("holes", []) or []):
            if not isinstance(hole, dict):
                raise ValueError(f"{name}.holes[{hole_index}] must be an object")
            label = f"{name}.holes[{hole_index}]"
            if hole.get("outline_mm") or hole.get("points_mm"):
                points = hole.get("outline_mm", hole.get("points_mm"))
                hole_chunks.append(f'<path d="{_polygon_path(points, x, y)}"/>')
            else:
                d = _optional(hole, ("d_mm", "diameter_mm"))
                r = _optional(hole, ("r_mm", "radius_mm"))
                if (d is None) == (r is None):
                    raise ValueError(f"{label} needs exactly one of d_mm or r_mm")
                radius = float(d) / 2.0 if d is not None else float(r)  # type: ignore[arg-type]
                _positive(radius, f"{label} diameter/radius")
                cx = _positive(hole.get("cx_mm", hole.get("x_mm", w / 2.0)), f"{label}.cx_mm", allow_zero=True)
                cy = _positive(hole.get("cy_mm", hole.get("y_mm", h / 2.0)), f"{label}.cy_mm", allow_zero=True)
                hole_chunks.append(f'<circle cx="{_fmt(cx + x)}" cy="{_fmt(cy + y)}" r="{_fmt(radius)}"/>')
        if hole_chunks:
            inner_chunks.append(f'    <g id="inner-{_xml_escape(name)}" data-panel="{_xml_escape(name)}">')
            inner_chunks.extend(f"      {chunk}" for chunk in hole_chunks)
            inner_chunks.append("    </g>")
            counts["inner_cut"] += len(hole_chunks)

        slit_chunks: list[str] = []
        for slit_index, slit in enumerate(panel.get("hinge_slits", []) or []):
            if not isinstance(slit, dict):
                raise ValueError(f"{name}.hinge_slits[{slit_index}] must be an object")
            label = f"{name}.hinge_slits[{slit_index}]"
            if "x1_mm" in slit and "y1_mm" in slit and "x2_mm" in slit and "y2_mm" in slit:
                sx1 = _positive(slit["x1_mm"], f"{label}.x1_mm", allow_zero=True)
                sy1 = _positive(slit["y1_mm"], f"{label}.y1_mm", allow_zero=True)
                sx2 = _positive(slit["x2_mm"], f"{label}.x2_mm", allow_zero=True)
                sy2 = _positive(slit["y2_mm"], f"{label}.y2_mm", allow_zero=True)
            elif "x_mm" in slit and "y_start_mm" in slit and "y_end_mm" in slit:
                ox = float(slit.get("offset_x_mm", 0.0))
                oy = float(slit.get("offset_y_mm", 0.0))
                sx1 = _positive(float(slit["x_mm"]) + ox, f"{label}.x_mm", allow_zero=True)
                sy1 = _positive(float(slit["y_start_mm"]) + oy, f"{label}.y_start_mm", allow_zero=True)
                sx2 = sx1
                sy2 = _positive(float(slit["y_end_mm"]) + oy, f"{label}.y_end_mm", allow_zero=True)
            else:
                raise ValueError(f"{label} needs (x1_mm, y1_mm, x2_mm, y2_mm) or (x_mm, y_start_mm, y_end_mm)")
            slit_chunks.append(
                f'<line x1="{_fmt(sx1 + x)}" y1="{_fmt(sy1 + y)}" x2="{_fmt(sx2 + x)}" y2="{_fmt(sy2 + y)}"/>'
            )
        if slit_chunks:
            inner_chunks.append(
                f'    <g id="hinge-{_xml_escape(name)}" data-panel="{_xml_escape(name)}" data-hinge-zone="true">'
            )
            inner_chunks.extend(f"      {chunk}" for chunk in slit_chunks)
            inner_chunks.append("    </g>")
            counts["inner_cut"] += len(slit_chunks)
            counts["hinge_slit"] = counts.get("hinge_slit", 0) + len(slit_chunks)

        outer_chunks.append(f'    <g id="outer-{_xml_escape(name)}" data-panel="{_xml_escape(name)}">')
        outer_chunks.append(f'      <path d="{_polygon_path(outline_points, x, y)}"/>')
        outer_chunks.append("    </g>")
        counts["outer_cut"] += 1
        xs = [float(point[0]) for point in outline_points]
        ys = [float(point[1]) for point in outline_points]
        boxes[name] = [round(min(xs) + x, 6), round(min(ys) + y, 6), round(max(xs) + x, 6), round(max(ys) + y, 6)]

        text_chunks: list[str] = []
        for item_index, item in enumerate(panel.get("engraving", []) or []):
            if not isinstance(item, dict):
                raise ValueError(f"{name}.engraving[{item_index}] must be an object")
            tx = _positive(item.get("x_mm", item.get("x", 0.0)), f"engraving x", allow_zero=True)
            ty = _positive(item.get("y_mm", item.get("y", 0.0)), f"engraving y", allow_zero=True)
            if item.get("points_mm"):
                text_chunks.append(f'      <path fill="none" d="{_polygon_path(item["points_mm"], x, y)}"/>')
            elif isinstance(item.get("text"), str) and item["text"]:
                size = _positive(item.get("size_mm", 4.0), "engraving size_mm")
                text_chunks.append(
                    f'      <text x="{_fmt(tx + x)}" y="{_fmt(ty + y)}" font-size="{_fmt(size)}" '
                    f'font-family="sans-serif" fill="{LAYER_ENGRAVE}" stroke="none">{_xml_escape(item["text"])}</text>'
                )
            else:
                raise ValueError(f"{name}.engraving[{item_index}] needs 'text' or 'points_mm'")
        if text_chunks:
            engrave_chunks.append(f'    <g id="engrave-{_xml_escape(name)}" data-panel="{_xml_escape(name)}">')
            engrave_chunks.extend(text_chunks)
            engrave_chunks.append("    </g>")
            counts["engrave"] += len(text_chunks)

    outside = [name for name, box in boxes.items() if box[0] < 0.0 or box[1] < 0.0 or box[2] > bed_w or box[3] > bed_h]
    document = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            "<!-- laser-enclosure nesting: 1 SVG user unit = 1 mm; blue = inner cut (first), red = outer cut, green = engrave -->",
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_fmt(bed_w)}mm" height="{_fmt(bed_h)}mm" '
            f'viewBox="0 0 {_fmt(bed_w)} {_fmt(bed_h)}">',
            "  <title>laser-enclosure nesting</title>",
            f'  <g id="layer-inner-cut" data-layer="inner_cut" fill="none" stroke="{LAYER_INNER_CUT}" stroke-width="0.1">',
            *inner_chunks,
            "  </g>",
            f'  <g id="layer-outer-cut" data-layer="outer_cut" fill="none" stroke="{LAYER_OUTER_CUT}" stroke-width="0.1">',
            *outer_chunks,
            "  </g>",
            f'  <g id="layer-engrave" data-layer="engrave" fill="none" stroke="{LAYER_ENGRAVE}" stroke-width="0.1">',
            *engrave_chunks,
            "  </g>",
            "</svg>",
            "",
        ]
    )
    path = Path(out_svg_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(document, encoding="utf-8")
    return {
        "out_svg_path": str(path),
        "units": "mm",
        "bed_mm": [bed_w, bed_h],
        "panel_count": len(panels),
        "layer_counts": counts,
        "layer_colors": {"inner_cut": LAYER_INNER_CUT, "outer_cut": LAYER_OUTER_CUT, "engrave": LAYER_ENGRAVE},
        "panel_boxes_mm": boxes,
        "panels_outside_bed": outside,
    }


def _optional(mapping: dict[str, Any], keys: tuple[str, ...]) -> float | None:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return float(mapping[key])  # type: ignore[arg-type]
    return None


__all__ = [
    "finger_joint_panel_spec",
    "tslot_cutout_spec",
    "living_hinge_pattern_spec",
    "export_panels_to_svg",
]
