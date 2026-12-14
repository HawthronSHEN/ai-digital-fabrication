#!/usr/bin/env python3
"""Parametric desktop-IoT enclosure recipes using only Python's standard library.

All dimensions are millimetres. The returned dictionaries are deterministic
geometry specifications for a downstream CAD kernel; this module does not need
or emulate a third-party CAD package. Screen coordinates are centred on the
active area, and assembly coordinates are right-handed with Z pointing up.
"""

from __future__ import annotations

import math
from typing import Any, List, Sequence


MIN_BEZEL_MARGIN_MM = 1.0
MIN_FPC_CLEARANCE_MM = 3.0
MIN_FPC_BEND_RADIUS_MM = 1.5
MIN_USB_C_OPENING_W_MM = 14.0
MIN_USB_C_OPENING_H_MM = 8.2
MAX_USB_C_RECESS_FLOOR_MM = 2.0
MIN_SNAP_LENGTH_THICKNESS_RATIO = 5.0
MIN_SNAP_UNDERCUT_MM = 0.6
MAX_SNAP_UNDERCUT_MM = 1.2

# Conservative design-guide limits for a rectangular snap-fit cantilever.
# They are estimates for printed prototypes, not material certification data.
SNAP_STRAIN_LIMITS = {
    "pla": 0.025,
    "petg": 0.040,
    "abs": 0.030,
    "pc": 0.040,
    "pa": 0.050,
    "nylon": 0.050,
}


def _positive(value: Any, label: str, allow_zero: bool = False) -> float:
    if isinstance(value, bool):
        raise ValueError("%s must be a finite number" % label)
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("%s must be a finite number" % label) from exc
    invalid = result < 0.0 if allow_zero else result <= 0.0
    if not math.isfinite(result) or invalid:
        comparator = ">= 0" if allow_zero else "> 0"
        raise ValueError("%s must be %s; got %r" % (label, comparator, value))
    return result


def _rounded(values: Sequence[float]) -> List[float]:
    return [round(float(value), 6) for value in values]


def _bounds(minimum: Sequence[float], maximum: Sequence[float]) -> dict:
    return {"min": _rounded(minimum), "max": _rounded(maximum)}


def screen_bezel_spec(
    aa_w_mm: float,
    aa_h_mm: float,
    glass_w_mm: float,
    glass_h_mm: float,
    bezel_margin_mm: float = 1.2,
    fpc_edge: str = "bottom",
    fpc_clearance_mm: float = 3.5,
) -> dict:
    """Return a centred screen window, glass locating step and FPC relief slot.

    The window equals the declared active area (AA), so no AA is hidden. The
    glass must extend beyond the AA by at least ``bezel_margin_mm`` per side.
    A separate 0.20 mm-per-side locating pocket avoids pressing the glass edge.
    The FPC slot is placed outside the selected glass edge and has at least
    3.0 mm of straight relief before any bend.
    """
    aa_w = _positive(aa_w_mm, "aa_w_mm")
    aa_h = _positive(aa_h_mm, "aa_h_mm")
    glass_w = _positive(glass_w_mm, "glass_w_mm")
    glass_h = _positive(glass_h_mm, "glass_h_mm")
    margin = _positive(bezel_margin_mm, "bezel_margin_mm")
    clearance = _positive(fpc_clearance_mm, "fpc_clearance_mm")
    if margin < MIN_BEZEL_MARGIN_MM - 1e-9:
        raise ValueError("bezel_margin_mm must be >= 1.0 mm")
    if clearance < MIN_FPC_CLEARANCE_MM - 1e-9:
        raise ValueError("fpc_clearance_mm must be >= 3.0 mm")
    if not isinstance(fpc_edge, str):
        raise ValueError("fpc_edge must be one of top/right/bottom/left")
    edge = fpc_edge.strip().lower()
    if edge not in {"top", "right", "bottom", "left"}:
        raise ValueError("fpc_edge must be one of top/right/bottom/left")

    overlap_x = (glass_w - aa_w) / 2.0
    overlap_y = (glass_h - aa_h) / 2.0
    if overlap_x < margin - 1e-9 or overlap_y < margin - 1e-9:
        raise ValueError(
            "glass must exceed AA by at least %.3f mm per side; got X %.3f, Y %.3f"
            % (margin, overlap_x, overlap_y)
        )

    pocket_fit_per_side = 0.20
    pocket = [glass_w + 2.0 * pocket_fit_per_side, glass_h + 2.0 * pocket_fit_per_side]
    window_bounds = _bounds((-aa_w / 2.0, -aa_h / 2.0, 0.0), (aa_w / 2.0, aa_h / 2.0, 0.0))
    glass_bounds = _bounds(
        (-glass_w / 2.0, -glass_h / 2.0, 0.0),
        (glass_w / 2.0, glass_h / 2.0, 0.0),
    )

    if edge in {"top", "bottom"}:
        slot_size = [glass_w, clearance]
        sign = 1.0 if edge == "top" else -1.0
        slot_center = [0.0, sign * (glass_h / 2.0 + clearance / 2.0)]
    else:
        slot_size = [clearance, glass_h]
        sign = 1.0 if edge == "right" else -1.0
        slot_center = [sign * (glass_w / 2.0 + clearance / 2.0), 0.0]
    slot_bounds = _bounds(
        (slot_center[0] - slot_size[0] / 2.0, slot_center[1] - slot_size[1] / 2.0, 0.0),
        (slot_center[0] + slot_size[0] / 2.0, slot_center[1] + slot_size[1] / 2.0, 0.0),
    )

    return {
        "type": "parametric_screen_bezel",
        "units": "mm",
        "aa_mm": _rounded((aa_w, aa_h)),
        "glass_mm": _rounded((glass_w, glass_h)),
        "window_mm": _rounded((aa_w, aa_h)),
        "window_size_mm": _rounded((aa_w, aa_h)),
        "opening_mm": _rounded((aa_w, aa_h)),
        "window_bounds_mm": window_bounds,
        "glass_bounds_mm": glass_bounds,
        "bezel_margin_mm": margin,
        "bezel_overlap_per_side_mm": _rounded((overlap_x, overlap_y)),
        "glass_fit_clearance_per_side_mm": pocket_fit_per_side,
        "locating_step_mm": _rounded(pocket),
        "locating_step_size_mm": _rounded(pocket),
        "glass_pocket_mm": _rounded(pocket),
        "glass_edge_pressure_forbidden": True,
        "fpc_edge": edge,
        "fpc_clearance_mm": clearance,
        "minimum_fpc_bend_radius_mm": MIN_FPC_BEND_RADIUS_MM,
        "fpc_slot_mm": _rounded(slot_size),
        "fpc_relief_slot": {
            "edge": edge,
            "center_xy": _rounded(slot_center),
            "size_mm": _rounded(slot_size),
            "bounds_mm": slot_bounds,
            "straight_relief_before_bend_mm": clearance,
        },
        "geometry": {
            "operation": "window_through_cut_plus_back_locating_pocket_plus_fpc_relief",
            "window": {"type": "box", "bounds_mm": window_bounds, "closed": True},
            "locating_pocket": {
                "type": "box",
                "size_xy_mm": _rounded(pocket),
                "blind_from_back": True,
                "closed": True,
            },
            "fpc_slot": {"type": "box", "bounds_mm": slot_bounds, "closed": True},
        },
    }


def usb_c_recess_spec(
    wall_mm: float = 2.0,
    plug_w_mm: float = 14.4,
    plug_h_mm: float = 8.6,
    outer_wall_mm: float = 3.5,
) -> dict:
    """Return a stepped USB-C opening with an external overmold recess.

    ``wall_mm`` is the remaining recess floor, not the total enclosure wall.
    The outer recess adds 0.20 mm fitting clearance per side to the declared
    cable-plug envelope. The smaller through opening is for the USB-C metal
    receptacle; the large outer opening is what must be checked by IOT-ENCL-01.
    """
    floor = _positive(wall_mm, "wall_mm")
    plug_w = _positive(plug_w_mm, "plug_w_mm")
    plug_h = _positive(plug_h_mm, "plug_h_mm")
    outer_wall = _positive(outer_wall_mm, "outer_wall_mm")
    if floor > MAX_USB_C_RECESS_FLOOR_MM:
        raise ValueError("wall_mm (recess floor) must be <= 2.0 mm")
    if outer_wall <= floor:
        raise ValueError("outer_wall_mm must be greater than wall_mm")
    if plug_w < MIN_USB_C_OPENING_W_MM or plug_h < MIN_USB_C_OPENING_H_MM:
        raise ValueError("plug design envelope must be at least 14.0 x 8.2 mm")

    fit_per_side = 0.20
    recess_w = plug_w + 2.0 * fit_per_side
    recess_h = plug_h + 2.0 * fit_per_side
    depth = outer_wall - floor
    through = [9.5, 4.0]
    overshoot = 0.5
    recess_bounds = _bounds(
        (-recess_w / 2.0, -recess_h / 2.0, floor),
        (recess_w / 2.0, recess_h / 2.0, outer_wall + overshoot),
    )
    through_bounds = _bounds(
        (-through[0] / 2.0, -through[1] / 2.0, -overshoot),
        (through[0] / 2.0, through[1] / 2.0, floor + overshoot),
    )

    return {
        "type": "parametric_usb_c_stepped_recess",
        "units": "mm",
        "wall_mm": floor,
        "wall_thickness_mm": floor,
        "outer_wall_mm": outer_wall,
        "plug_envelope_mm": _rounded((plug_w, plug_h)),
        "fit_clearance_per_side_mm": fit_per_side,
        "recess_mm": _rounded((recess_w, recess_h)),
        "recess_size_mm": _rounded((recess_w, recess_h)),
        "outer_recess_mm": _rounded((recess_w, recess_h)),
        "recess_depth_mm": round(depth, 6),
        "through_opening_mm": through,
        "recess_bounds_mm": recess_bounds,
        "through_bounds_mm": through_bounds,
        "gate_cutout": {
            "w_mm": round(recess_w, 6),
            "h_mm": round(recess_h, 6),
            "wall_thickness_mm": floor,
        },
        "geometry": {
            "operation": "difference",
            "through_cutter": {"type": "box", "bounds_mm": through_bounds, "closed": True},
            "outer_recess_cutter": {"type": "box", "bounds_mm": recess_bounds, "closed": True},
            "cut_overshoot_mm": overshoot,
        },
        "topology_contract": {
            "stepped_opening": True,
            "closed_cutters": True,
            "recess_floor_mm": floor,
        },
    }


def snap_fit_cantilever_spec(
    beam_len_mm: float = 10.0,
    root_t_mm: float = 1.6,
    undercut_mm: float = 0.9,
    material: str = "pla",
) -> dict:
    """Return and validate a rectangular snap-fit cantilever design.

    The maximum outer-fibre strain is estimated with the standard small-deflection
    rectangular-cantilever relation ``epsilon = 1.5 * root_t * undercut / L^2``.
    This is a design estimate; a printed coupon and material-specific testing are
    still required before production use.
    """
    length = _positive(beam_len_mm, "beam_len_mm")
    thickness = _positive(root_t_mm, "root_t_mm")
    undercut = _positive(undercut_mm, "undercut_mm")
    if not isinstance(material, str) or material.strip().lower() not in SNAP_STRAIN_LIMITS:
        raise ValueError("material must be one of %s" % sorted(SNAP_STRAIN_LIMITS))
    mat = material.strip().lower()
    ratio = length / thickness
    if ratio < MIN_SNAP_LENGTH_THICKNESS_RATIO:
        raise ValueError("beam_len_mm/root_t_mm must be >= 5.0")
    if undercut < MIN_SNAP_UNDERCUT_MM or undercut > MAX_SNAP_UNDERCUT_MM:
        raise ValueError("undercut_mm must be in the inclusive range 0.6-1.2 mm")

    strain = 1.5 * thickness * undercut / (length * length)
    allowable = SNAP_STRAIN_LIMITS[mat]
    if strain > allowable:
        raise ValueError(
            "estimated snap strain %.3f%% exceeds the %.3f%% design guide for %s"
            % (100.0 * strain, 100.0 * allowable, mat)
        )
    tip_t = 0.60 * thickness
    root_fillet = 0.50 * thickness
    return {
        "type": "parametric_snap_fit_cantilever",
        "units": "mm",
        "material": mat,
        "beam_len_mm": length,
        "root_t_mm": thickness,
        "tip_t_mm": round(tip_t, 6),
        "undercut_mm": undercut,
        "length_thickness_ratio": round(ratio, 6),
        "l_over_t": round(ratio, 6),
        "max_strain": round(strain, 8),
        "max_strain_pct": round(100.0 * strain, 6),
        "estimated_max_strain": round(strain, 8),
        "estimated_max_strain_pct": round(100.0 * strain, 6),
        "allowable_strain": allowable,
        "allowable_strain_pct": round(100.0 * allowable, 6),
        "strain_margin_pct": round(100.0 * (allowable - strain), 6),
        "valid": True,
        "strain_formula": "epsilon = 1.5 * root_t_mm * undercut_mm / beam_len_mm^2",
        "root_fillet_radius_mm": round(root_fillet, 6),
        "geometry": {
            "beam": {
                "type": "tapered_rectangular_beam",
                "length_mm": length,
                "root_thickness_mm": thickness,
                "tip_thickness_mm": round(tip_t, 6),
            },
            "hook": {"type": "cantilever_hook", "undercut_mm": undercut},
            "root_fillet_mm": round(root_fillet, 6),
        },
        "verification_required": "Print a root-fillet coupon and inspect the root after repeated assembly cycles.",
    }


def sensor_vent_louver_spec(
    chamber_w_mm: float = 20.0,
    chamber_h_mm: float = 16.0,
    slot_w_mm: float = 1.6,
    slot_pitch_mm: float = 3.2,
) -> dict:
    """Return matching bottom-intake and top-exhaust horizontal louver arrays.

    Slots are centred in a local XY panel. Their long axis is X, ``slot_w_mm``
    is the open width along Y, and ``slot_pitch_mm`` is centre-to-centre pitch.
    A 2.0 mm solid border is retained around each vent field. Coordinates are
    identical on the two chamber faces to make the convection path explicit.
    """
    chamber_w = _positive(chamber_w_mm, "chamber_w_mm")
    chamber_h = _positive(chamber_h_mm, "chamber_h_mm")
    slot_w = _positive(slot_w_mm, "slot_w_mm")
    pitch = _positive(slot_pitch_mm, "slot_pitch_mm")
    if pitch <= slot_w:
        raise ValueError("slot_pitch_mm must be greater than slot_w_mm")

    border = max(2.0, slot_w)
    slot_len = chamber_w - 2.0 * border
    usable_h = chamber_h - 2.0 * border
    if slot_len <= 0.0 or usable_h < slot_w:
        raise ValueError("chamber is too small for the requested slot and solid border")
    count = int(math.floor((usable_h - slot_w) / pitch + 1e-9)) + 1
    if count < 1:
        raise ValueError("chamber cannot hold even one complete louver slot")
    y0 = -0.5 * (count - 1) * pitch
    coordinates = [[0.0, round(y0 + index * pitch, 6)] for index in range(count)]
    slots = []
    for face in ("bottom", "top"):
        for index, center in enumerate(coordinates):
            slots.append(
                {
                    "face": face,
                    "index": index,
                    "center_xy": list(center),
                    "size_mm": _rounded((slot_len, slot_w)),
                }
            )
    open_area = count * slot_len * slot_w
    return {
        "type": "parametric_sensor_convection_louvers",
        "units": "mm",
        "chamber_mm": _rounded((chamber_w, chamber_h)),
        "solid_border_mm": border,
        "slot_w_mm": slot_w,
        "slot_pitch_mm": pitch,
        "slot_length_mm": round(slot_len, 6),
        "slot_count_per_face": count,
        "total_slot_count": 2 * count,
        "open_area_per_face_mm2": round(open_area, 6),
        "total_open_area_mm2": round(2.0 * open_area, 6),
        "coordinates_xy": coordinates,
        "top_coordinates_xy": [list(center) for center in coordinates],
        "bottom_coordinates_xy": [list(center) for center in coordinates],
        "top_slots": [dict(slot) for slot in slots if slot["face"] == "top"],
        "bottom_slots": [dict(slot) for slot in slots if slot["face"] == "bottom"],
        "slots": slots,
        "vent_holes": {"top": count, "bottom": count},
        "flow_direction": "bottom_intake_top_exhaust",
        "ligament_between_slots_mm": round(pitch - slot_w, 6),
        "geometry": {
            "operation": "through_cut_both_chamber_faces",
            "slot_shape": "rectangle_with_downstream_fillet",
            "closed_cutters": True,
        },
    }


__all__ = [
    "screen_bezel_spec",
    "usb_c_recess_spec",
    "snap_fit_cantilever_spec",
    "sensor_vent_louver_spec",
]
