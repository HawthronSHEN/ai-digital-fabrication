#!/usr/bin/env python3
"""Parametric power-enclosure geometry specifications (pure Python stdlib).

The functions return deterministic CSG/mesh recipes rather than faceted mockups.
Each recipe describes closed box/sweep operands and the expected strict
2-manifold result after the host CAD kernel performs the stated difference and
fillet operations. Coordinates are right-handed, Z-up, and all dimensions are
millimetres. No third-party CAD or numeric package is required.
"""

from __future__ import annotations

import math
from typing import Any, Sequence


POUCH_CHEMISTRIES = {"lipo", "lihv"}
SUPPORTED_CHEMISTRIES = POUCH_CHEMISTRIES | {"18650"}
POUCH_EXPANSION_FRACTION = 0.10
DEFAULT_XY_FIT_CLEARANCE_MM = 0.5  # per side
MIN_FASTENER_KEEPOUT_MM = 3.0
MIN_EXIT_FILLET_MM = 1.5


def _positive(value: Any, label: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number > 0")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a finite number > 0") from exc
    if not math.isfinite(result) or result <= 0.0:
        raise ValueError(f"{label} must be a finite number > 0; got {value!r}")
    return result


def _bbox3(cell_bbox: Sequence[Any]) -> tuple[float, float, float]:
    if isinstance(cell_bbox, (str, bytes)) or not isinstance(cell_bbox, Sequence) or len(cell_bbox) != 3:
        raise ValueError("cell_bbox must be a three-element [X, Y, Z] sequence")
    return tuple(_positive(value, f"cell_bbox[{index}]") for index, value in enumerate(cell_bbox))  # type: ignore[return-value]


def _rounded(values: Sequence[float]) -> list[float]:
    return [round(float(value), 6) for value in values]


def _bounds(min_point: Sequence[float], max_point: Sequence[float]) -> dict[str, list[float]]:
    return {"min": _rounded(min_point), "max": _rounded(max_point)}


def battery_chamber_spec(
    cell_bbox: Sequence[float],
    chemistry: str,
    wall_mm: float = 2.0,
) -> dict[str, Any]:
    """Return an open-top battery tray CSG recipe and 3D screw keep-out.

    ``cell_bbox`` is the bare cell/pack ``[X, Y, Z]`` envelope, not the chamber.
    Pouch LiPo/LiHV receives +10% clear height. X/Y receives 0.5 mm fitting
    clearance per side. The tray has ``wall_mm`` side walls and bottom, with an
    open top for cell insertion; its inner clear height excludes the bottom.

    The fastener keep-out is centred on the *expanded battery envelope*, then
    inflated by 3.0 mm on every axis. ``keepout_bounds_mm`` uses the same local
    coordinates as the tray: XY centred at zero and outer bottom at Z=0.
    """
    cell_x, cell_y, cell_z = _bbox3(cell_bbox)
    wall = _positive(wall_mm, "wall_mm")
    if not isinstance(chemistry, str) or chemistry.strip().lower() not in SUPPORTED_CHEMISTRIES:
        raise ValueError(f"chemistry must be one of {sorted(SUPPORTED_CHEMISTRIES)}")
    chem = chemistry.strip().lower()

    expansion = POUCH_EXPANSION_FRACTION if chem in POUCH_CHEMISTRIES else 0.0
    inner = (
        cell_x + 2.0 * DEFAULT_XY_FIT_CLEARANCE_MM,
        cell_y + 2.0 * DEFAULT_XY_FIT_CLEARANCE_MM,
        cell_z * (1.0 + expansion),
    )
    # Open-top tray: two side walls in X/Y and one bottom wall in Z.
    outer = (inner[0] + 2.0 * wall, inner[1] + 2.0 * wall, inner[2] + wall)

    outer_bounds = _bounds(
        (-outer[0] / 2.0, -outer[1] / 2.0, 0.0),
        (outer[0] / 2.0, outer[1] / 2.0, outer[2]),
    )
    cavity_bounds = _bounds(
        (-inner[0] / 2.0, -inner[1] / 2.0, wall),
        (inner[0] / 2.0, inner[1] / 2.0, wall + inner[2]),
    )
    expanded_cell_bounds = _bounds(
        (-cell_x / 2.0, -cell_y / 2.0, wall),
        (cell_x / 2.0, cell_y / 2.0, wall + cell_z * (1.0 + expansion)),
    )
    keepout_min = [expanded_cell_bounds["min"][i] - MIN_FASTENER_KEEPOUT_MM for i in range(3)]
    keepout_max = [expanded_cell_bounds["max"][i] + MIN_FASTENER_KEEPOUT_MM for i in range(3)]
    keepout_bounds = _bounds(keepout_min, keepout_max)
    keepout_size = [keepout_max[i] - keepout_min[i] for i in range(3)]

    cut_overshoot = 1.0
    return {
        "type": "parametric_battery_chamber",
        "units": "mm",
        "chemistry": chem,
        "wall_mm": wall,
        "cell_bbox_mm": _rounded((cell_x, cell_y, cell_z)),
        "xy_fit_clearance_per_side_mm": DEFAULT_XY_FIT_CLEARANCE_MM,
        "thickness_expansion_pct": round(100.0 * expansion, 6),
        "inner_mm": _rounded(inner),
        "outer_mm": _rounded(outer),
        # Explicit aliases make the parameter names convenient for CAD runners.
        "inner_size_mm": _rounded(inner),
        "outer_size_mm": _rounded(outer),
        "outer_bounds_mm": outer_bounds,
        "cavity_bounds_mm": cavity_bounds,
        "expanded_cell_bounds_mm": expanded_cell_bounds,
        "fastener_keepout_mm": MIN_FASTENER_KEEPOUT_MM,
        "keepout_bounds_mm": keepout_bounds,
        "keepout_bbox_mm": _rounded(keepout_size),
        "fastener_exclusion": {
            "minimum_surface_distance_mm": MIN_FASTENER_KEEPOUT_MM,
            "reference": "expanded_cell_bounds_mm",
            "bounds_mm": keepout_bounds,
        },
        "geometry": {
            "operation": "difference",
            "solid_type": "open_top_rectangular_tray",
            "outer_box": {
                "type": "box",
                "bounds_mm": outer_bounds,
                "closed": True,
            },
            "cavity_cutter": {
                "type": "box",
                "bounds_mm": _bounds(
                    (-inner[0] / 2.0, -inner[1] / 2.0, wall),
                    (inner[0] / 2.0, inner[1] / 2.0, outer[2] + cut_overshoot),
                ),
                "closed": True,
                "top_overshoot_mm": cut_overshoot,
            },
        },
        "topology_contract": {
            "connected_components": 1,
            "two_manifold": True,
            "open_edges": 0,
            "non_manifold_edges": 0,
            "winding": "outward",
        },
    }


def strain_relief_channel_spec(
    cable_od_mm: float,
    wall_mm: float = 2.0,
) -> dict[str, Any]:
    """Return an exact two-arc S-labyrinth cable-channel CSG recipe.

    The two semicircular centreline arcs have opposite winding and matching
    tangent at their junction. A capped rounded-rectangle sweep cuts the groove
    from a closed body block; the resulting tray/channel solid is 2-manifold
    after the host CAD boolean. Both cable exits specify R >= 1.5 mm fillets.
    """
    cable_od = _positive(cable_od_mm, "cable_od_mm")
    wall = _positive(wall_mm, "wall_mm")

    channel_width = cable_od + 0.4
    channel_depth = max(0.65 * cable_od, 1.0)
    bend_radius = max(2.0 * cable_od, 3.0)
    exit_fillet = max(MIN_EXIT_FILLET_MM, 0.25 * cable_od)

    # Start (-2R,0) -> junction (0,0) -> end (2R,0). The first
    # arc is the lower half (CCW), the second is the upper half (CW).
    arcs = [
        {
            "type": "circular_arc",
            "center_xy": [-bend_radius, 0.0],
            "radius_mm": bend_radius,
            "start_angle_deg": 180.0,
            "end_angle_deg": 360.0,
            "direction": "ccw",
            "start_xy": [-2.0 * bend_radius, 0.0],
            "end_xy": [0.0, 0.0],
        },
        {
            "type": "circular_arc",
            "center_xy": [bend_radius, 0.0],
            "radius_mm": bend_radius,
            "start_angle_deg": 180.0,
            "end_angle_deg": 0.0,
            "direction": "cw",
            "start_xy": [0.0, 0.0],
            "end_xy": [2.0 * bend_radius, 0.0],
        },
    ]

    body_size = (
        4.0 * bend_radius + channel_width + 2.0 * wall,
        2.0 * bend_radius + channel_width + 2.0 * wall,
        wall + channel_depth,
    )
    body_bounds = _bounds(
        (-body_size[0] / 2.0, -body_size[1] / 2.0, 0.0),
        (body_size[0] / 2.0, body_size[1] / 2.0, body_size[2]),
    )

    return {
        "type": "parametric_s_labyrinth_strain_relief",
        "units": "mm",
        "cable_od_mm": cable_od,
        "wall_mm": wall,
        "channel_width_mm": round(channel_width, 6),
        "channel_depth_mm": round(channel_depth, 6),
        "minimum_bend_radius_mm": round(bend_radius, 6),
        "centerline_length_mm": round(2.0 * math.pi * bend_radius, 6),
        "centerline": {
            "plane": "XY",
            "continuity": "C1 at arc junction",
            "start_xy": [-2.0 * bend_radius, 0.0],
            "junction_xy": [0.0, 0.0],
            "end_xy": [2.0 * bend_radius, 0.0],
            "arcs": arcs,
        },
        "body_size_mm": _rounded(body_size),
        "body_bounds_mm": body_bounds,
        "channel_bottom_z_mm": wall,
        "channel_top_z_mm": round(wall + channel_depth, 6),
        "exit_fillet_r_mm": round(exit_fillet, 6),
        "exit_fillets": [
            {
                "exit": "input",
                "center_xy": [-2.0 * bend_radius, 0.0],
                "radius_mm": round(exit_fillet, 6),
                "minimum_radius_mm": MIN_EXIT_FILLET_MM,
                "edge_selection": "all cable-contact rim edges",
            },
            {
                "exit": "output",
                "center_xy": [2.0 * bend_radius, 0.0],
                "radius_mm": round(exit_fillet, 6),
                "minimum_radius_mm": MIN_EXIT_FILLET_MM,
                "edge_selection": "all cable-contact rim edges",
            },
        ],
        "geometry": {
            "operation": "difference_then_fillet",
            "body": {
                "type": "box",
                "bounds_mm": body_bounds,
                "closed": True,
            },
            "channel_cutter": {
                "type": "capped_sweep",
                "path": "centerline",
                "profile": "rounded_rectangle",
                "profile_width_mm": round(channel_width, 6),
                "profile_depth_mm": round(channel_depth + 1.0, 6),
                "top_overshoot_mm": 1.0,
                "closed": True,
            },
        },
        "topology_contract": {
            "connected_components": 1,
            "two_manifold": True,
            "open_edges": 0,
            "non_manifold_edges": 0,
            "winding": "outward",
        },
    }
