#!/usr/bin/env python3
"""Parametric motion-mechanism primitives (motion-mechanism Wave 2-1, Track B).

Pure Python standard library, compatible with Python 3.9. Every function
returns a plain dict "spec" that can drive 2D/3D generation and be fed back
into mech_gate.py for deterministic re-checking.

Provided primitives:
  involute_spur_gear_spec          closed 2D involute spur-gear outline
  gear_pair_center_distance_spec   nominal/FDM-compensated center distance
  four_bar_kinematics_spec         analytic four-bar sweep + transmission angle
  servo_mount_pocket_spec          MG90S / MG996R / ES08A mount pocket
  bearing_housing_spec             608ZZ / MR105ZZ press-fit housing

Units: mm, deg, kg*cm. Servo/bearing envelopes are nominal datasheet values
(E1_wiki_only); caliper-verify a physical sample before final printing.
"""

from __future__ import annotations

import math
from typing import Any

EPS = 1e-9

# ---------------------------------------------------------------------------
# Shared four-bar analytic geometry (kept identical to mech_gate.py sampling)
# ---------------------------------------------------------------------------


def _four_bar_sample(
    ground_mm: float,
    crank_mm: float,
    coupler_mm: float,
    rocker_mm: float,
    theta_deg: float,
) -> dict[str, Any] | None:
    """Solve one crank pose. Returns None when the loop cannot close.

    Frame: crank pivot O2 at (0, 0), rocker pivot O4 at (ground, 0).
    Assembly branch: elbow-up (rocker joint on the +gamma side of O4->A).
    """
    th = math.radians(theta_deg)
    ax = crank_mm * math.cos(th)
    ay = crank_mm * math.sin(th)
    vx = ax - ground_mm
    vy = ay
    s = math.hypot(vx, vy)
    if s <= EPS:
        return None
    if s > coupler_mm + rocker_mm + 1e-7 or s < abs(coupler_mm - rocker_mm) - 1e-7:
        return None
    cos_mu = (coupler_mm * coupler_mm + rocker_mm * rocker_mm - s * s) / (
        2.0 * coupler_mm * rocker_mm
    )
    cos_mu = max(-1.0, min(1.0, cos_mu))
    mu = math.degrees(math.acos(cos_mu))
    mu_eff = min(mu, 180.0 - mu)
    beta = math.atan2(vy, vx)
    cos_gamma = (rocker_mm * rocker_mm + s * s - coupler_mm * coupler_mm) / (
        2.0 * rocker_mm * s
    )
    cos_gamma = max(-1.0, min(1.0, cos_gamma))
    gamma = math.acos(cos_gamma)
    phi = beta + gamma
    bx = ground_mm + rocker_mm * math.cos(phi)
    by = rocker_mm * math.sin(phi)
    return {
        "crank_deg": round(theta_deg, 4),
        "crank_joint_mm": [round(ax, 4), round(ay, 4)],
        "rocker_joint_mm": [round(bx, 4), round(by, 4)],
        "rocker_angle_deg": round(math.degrees(phi), 4),
        "diagonal_mm": round(s, 4),
        "transmission_angle_deg": round(mu_eff, 4),
        "closure_ok": True,
    }


def _require_positive(name: str, value: Any) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(name + " must be a finite number")
    if not math.isfinite(number) or number <= 0.0:
        raise ValueError(name + " must be > 0")
    return number


# ---------------------------------------------------------------------------
# 1. Involute spur gear
# ---------------------------------------------------------------------------


def involute_spur_gear_spec(
    module_mm: float,
    teeth: int,
    pressure_angle_deg: float = 20.0,
    face_width_mm: float = 6.0,
    backlash_mm: float = 0.15,
    bore_d_mm: float = 5.0,
    points_per_flank: int = 6,
) -> dict[str, Any]:
    """Closed CCW 2D outline of a standard (non-profile-shifted) spur gear.

    Backlash is applied as circumferential tooth thinning at the pitch
    circle (split evenly over both flanks). Root below the base circle is a
    radial approximation (no trochoid fillet). Raises ValueError on
    impossible geometry (pointed tips, bore into the root circle, ...).
    """
    m = _require_positive("module_mm", module_mm)
    z = int(teeth)
    if z != teeth or z < 4:
        raise ValueError("teeth must be an integer >= 4")
    alpha = _require_positive("pressure_angle_deg", pressure_angle_deg)
    if not 10.0 <= alpha <= 45.0:
        raise ValueError("pressure_angle_deg must be within [10, 45]")
    fw = _require_positive("face_width_mm", face_width_mm)
    bore = _require_positive("bore_d_mm", bore_d_mm)
    try:
        backlash = float(backlash_mm)
    except (TypeError, ValueError):
        raise ValueError("backlash_mm must be a finite number")
    if not math.isfinite(backlash) or backlash < 0.0:
        raise ValueError("backlash_mm must be >= 0")
    ppf = int(points_per_flank)
    if ppf != points_per_flank or ppf < 2:
        raise ValueError("points_per_flank must be an integer >= 2")

    alpha_rad = math.radians(alpha)
    r_pitch = m * z / 2.0
    r_base = r_pitch * math.cos(alpha_rad)
    r_add = r_pitch + m
    r_ded = r_pitch - 1.25 * m
    if r_ded <= bore / 2.0:
        raise ValueError("bore_d_mm intrudes into the dedendum circle; reduce bore or increase teeth")
    r_start = max(r_base, r_ded)

    def inv(a: float) -> float:
        return math.tan(a) - a

    # Half tooth angle at pitch circle after backlash thinning.
    psi_pitch = math.pi / (2.0 * z) - backlash / (2.0 * r_pitch)
    if psi_pitch <= EPS:
        raise ValueError("backlash_mm removes the whole tooth at the pitch circle")
    inv_alpha = inv(alpha_rad)

    def psi(r: float) -> float:
        a_r = math.acos(max(-1.0, min(1.0, r_base / r)))
        return psi_pitch + inv_alpha - inv(a_r)

    psi_top = psi(r_add)
    if psi_top <= 1e-4:
        raise ValueError("tooth tip becomes pointed (backlash too large or too few teeth)")
    psi_start = psi(r_start)

    outline: list[list[float]] = []

    def push(r: float, ang: float) -> None:
        pt = [round(r * math.cos(ang), 5), round(r * math.sin(ang), 5)]
        if not outline or outline[-1] != pt:
            outline.append(pt)

    for k in range(z):
        phi = 2.0 * math.pi * k / z
        # Left flank, root -> tip (angle increasing, CCW).
        if r_base > r_ded + EPS:
            push(r_ded, phi - psi_start)
        for i in range(ppf):
            r = r_start + (r_add - r_start) * i / (ppf - 1)
            push(r, phi - psi(r))
        # Tip land arc.
        push(r_add, phi)
        # Right flank, tip -> root.
        for i in range(ppf):
            r = r_add - (r_add - r_start) * i / (ppf - 1)
            push(r, phi + psi(r))
        if r_base > r_ded + EPS:
            push(r_ded, phi + psi_start)
        # Root arc to the next tooth's left corner.
        next_left = 2.0 * math.pi * (k + 1) / z - psi_start
        a0 = phi + psi_start
        for i in (1, 2):
            push(r_ded, a0 + (next_left - a0) * i / 3.0)
    outline.append(list(outline[0]))  # explicit closure

    warnings: list[str] = []
    if m < 1.0:
        warnings.append("MECH-GEAR-01: module < 1.0 mm is below the 0.4 mm-nozzle FDM red line")
    if z < 12:
        warnings.append("MECH-GEAR-01: z < 12 at 20 deg pressure angle severely undercuts")
    elif z < 17:
        warnings.append("MECH-GEAR-01: 12 <= z < 17 has mild undercut; prefer z >= 17")
    if fw < max(4.0, 3.0 * m):
        warnings.append("MECH-GEAR-03: face width below max(4.0, 3.0 * module)")

    return {
        "kind": "involute_spur_gear",
        "evidence_level": "E2_calc",
        "module_mm": m,
        "teeth": z,
        "pressure_angle_deg": alpha,
        "face_width_mm": fw,
        "backlash_mm": backlash,
        "bore_d_mm": bore,
        "pitch_d_mm": round(2.0 * r_pitch, 5),
        "base_d_mm": round(2.0 * r_base, 5),
        "addendum_d_mm": round(2.0 * r_add, 5),
        "dedendum_d_mm": round(2.0 * r_ded, 5),
        "circular_tooth_thickness_mm": round(math.pi * m / 2.0 - backlash, 5),
        "points_per_flank": ppf,
        "outline_closed": True,
        "outline_ccw": True,
        "outline": outline,
        "outline_point_count": len(outline),
        "root_model": "radial approximation below base circle (no trochoid fillet)",
        "undercut_risk": z < 17,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# 2. Gear pair center distance
# ---------------------------------------------------------------------------


def gear_pair_center_distance_spec(
    module_mm: float,
    z1: int,
    z2: int,
    backlash_clearance_mm: float = 0.25,
    mesh_type: str = "external",
) -> dict[str, Any]:
    """Nominal center distance plus FDM backlash compensation and checks.

    delta_a band per MECH-GEAR-02: [0.10, 0.40] mm recommended,
    < 0.08 mm jam FAIL, > 0.50 mm tooth-skip FAIL.
    """
    m = _require_positive("module_mm", module_mm)
    za, zb = int(z1), int(z2)
    if za != z1 or zb != z2 or za < 4 or zb < 4:
        raise ValueError("z1/z2 must be integers >= 4")
    mesh = str(mesh_type).lower()
    if mesh not in ("external", "internal"):
        raise ValueError("mesh_type must be 'external' or 'internal'")
    if mesh == "internal" and zb <= za:
        raise ValueError("internal mesh requires ring gear z2 > pinion z1")
    try:
        clearance = float(backlash_clearance_mm)
    except (TypeError, ValueError):
        raise ValueError("backlash_clearance_mm must be a finite number")
    if not math.isfinite(clearance):
        raise ValueError("backlash_clearance_mm must be a finite number")

    if mesh == "external":
        a_nom = m * (za + zb) / 2.0
    else:
        a_nom = m * abs(zb - za) / 2.0
    a_actual = a_nom + clearance
    ratio = zb / za
    ratio_mag = max(za, zb) / min(za, zb)

    warnings: list[str] = []
    if m < 1.0:
        warnings.append("MECH-GEAR-01: module < 1.0 mm below FDM red line")
    for label, z in (("z1", za), ("z2", zb)):
        if z < 12:
            warnings.append("MECH-GEAR-01: " + label + " < 12 teeth (severe undercut)")
        elif z < 17:
            warnings.append("MECH-GEAR-01: " + label + " in 12..16 (mild undercut; prefer >= 17)")
    if ratio_mag > 6.0:
        warnings.append("MECH-GEAR-05: single-stage ratio > 6.0; use two stages or a worm")
    if clearance < 0.08:
        warnings.append("MECH-GEAR-02: delta_a < 0.08 mm will jam FDM gears")
    elif clearance < 0.10:
        warnings.append("MECH-GEAR-02: delta_a below the recommended [0.10, 0.40] band")
    elif clearance > 0.50:
        warnings.append("MECH-GEAR-02: delta_a > 0.50 mm risks tooth skipping")
    elif clearance > 0.40:
        warnings.append("MECH-GEAR-02: delta_a above the recommended [0.10, 0.40] band")

    return {
        "kind": "gear_pair_center_distance",
        "evidence_level": "E2_calc",
        "mesh_type": mesh,
        "module_mm": m,
        "z1": za,
        "z2": zb,
        "a_nom_mm": round(a_nom, 5),
        "backlash_clearance_mm": round(clearance, 5),
        "a_actual_mm": round(a_actual, 5),
        "ratio": round(ratio, 5),
        "ratio_magnitude": round(ratio_mag, 5),
        "delta_a_band_mm": [0.10, 0.40],
        "in_recommended_band": 0.10 - EPS <= clearance <= 0.40 + EPS,
        "interference_free": clearance >= 0.08 - EPS,
        "tooth_skip_risk": clearance > 0.50 + EPS,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# 3. Four-bar kinematics
# ---------------------------------------------------------------------------


def four_bar_kinematics_spec(
    ground_mm: float,
    crank_mm: float,
    coupler_mm: float,
    rocker_mm: float,
    angle_min_deg: float,
    angle_max_deg: float,
    steps: int = 36,
) -> dict[str, Any]:
    """Analytic four-bar sweep: closure, rocker range, transmission angles.

    Raises ValueError on malformed input; unreachable poses are reported in
    the returned spec (closure_ok False) instead of raising, so the gate can
    turn them into explicit FAIL findings.
    """
    d = _require_positive("ground_mm", ground_mm)
    a = _require_positive("crank_mm", crank_mm)
    b = _require_positive("coupler_mm", coupler_mm)
    c = _require_positive("rocker_mm", rocker_mm)
    try:
        lo = float(angle_min_deg)
        hi = float(angle_max_deg)
    except (TypeError, ValueError):
        raise ValueError("angle_min_deg/angle_max_deg must be finite numbers")
    if not (math.isfinite(lo) and math.isfinite(hi)) or hi <= lo:
        raise ValueError("angle_max_deg must be > angle_min_deg")
    n = int(steps)
    if n != steps or n < 2:
        raise ValueError("steps must be an integer >= 2")

    samples: list[dict[str, Any]] = []
    unreachable: list[float] = []
    mu_values: list[float] = []
    rocker_angles: list[float] = []
    for i in range(n + 1):
        theta = lo + (hi - lo) * i / n
        sample = _four_bar_sample(d, a, b, c, theta)
        if sample is None:
            unreachable.append(round(theta, 4))
            samples.append({"crank_deg": round(theta, 4), "closure_ok": False})
        else:
            samples.append(sample)
            mu_values.append(sample["transmission_angle_deg"])
            rocker_angles.append(sample["rocker_angle_deg"])

    links = sorted([d, a, b, c])
    grashof = links[0] + links[3] <= links[1] + links[2] + EPS
    full_rotation = grashof and abs(a - links[0]) <= EPS

    min_mu = min(mu_values) if mu_values else None
    max_mu = max(mu_values) if mu_values else None
    warnings: list[str] = []
    if unreachable:
        warnings.append("MECH-SWEEP-03: loop cannot close at " + str(len(unreachable)) + " sampled crank angles")
    if min_mu is not None and min_mu < 25.0:
        warnings.append("MECH-SWEEP-03: min transmission angle < 25 deg (dead-point lock)")
    elif min_mu is not None and min_mu < 30.0:
        warnings.append("MECH-SWEEP-03: min transmission angle below the 30 deg red line")

    return {
        "kind": "four_bar_kinematics",
        "evidence_level": "E2_calc",
        "ground_mm": d,
        "crank_mm": a,
        "coupler_mm": b,
        "rocker_mm": c,
        "crank_range_deg": [lo, hi],
        "steps": n,
        "samples": samples,
        "closure_ok": not unreachable,
        "unreachable_crank_deg": unreachable,
        "rocker_angle_min_deg": min(rocker_angles) if rocker_angles else None,
        "rocker_angle_max_deg": max(rocker_angles) if rocker_angles else None,
        "min_transmission_angle_deg": min_mu,
        "max_transmission_angle_deg": max_mu,
        "transmission_angle_ok": min_mu is not None and min_mu >= 30.0 - EPS,
        "dead_point_risk": min_mu is not None and min_mu < 25.0,
        "grashof_condition": grashof,
        "crank_full_rotation_possible": full_rotation,
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# 4. Servo mount pocket
# ---------------------------------------------------------------------------

# Nominal datasheet envelopes (E1_wiki_only). Verify with calipers before
# committing a final print; hobby servos vary by batch.
SERVO_TABLE: dict[str, dict[str, Any]] = {
    "mg90s": {
        "body_l_mm": 22.8, "body_w_mm": 12.2, "body_h_mm": 28.5,
        "tab_span_mm": 32.4, "hole_spacing_mm": 27.6, "mount_hole_d_mm": 2.2,
        "screw": "M2", "spline_teeth": 21, "shaft_offset_from_end_mm": 6.0,
    },
    "mg996r": {
        "body_l_mm": 40.7, "body_w_mm": 19.7, "body_h_mm": 42.9,
        "tab_span_mm": 54.5, "hole_spacing_mm": 49.5, "mount_hole_d_mm": 3.4,
        "screw": "M3", "spline_teeth": 25, "shaft_offset_from_end_mm": 10.0,
    },
    "es08a": {
        "body_l_mm": 23.0, "body_w_mm": 11.5, "body_h_mm": 24.0,
        "tab_span_mm": 32.0, "hole_spacing_mm": 27.0, "mount_hole_d_mm": 2.2,
        "screw": "M2", "spline_teeth": 21, "shaft_offset_from_end_mm": 6.0,
    },
}


def servo_mount_pocket_spec(
    servo_type: str = "mg90s",
    clearance_mm: float = 0.3,
    wall_mm: float = 2.5,
    wire_slot_w_mm: float = 4.5,
) -> dict[str, Any]:
    """Drop-in servo pocket: window, screw-ear holes and wire exit slot.

    Coordinates are relative to the servo body center; +x points toward the
    output-shaft end. Tabs rest on the pocket rim; screws drive into the
    printed bosses (or nuts), minimum 2 screws per MECH-TORQ-05.
    """
    key = str(servo_type).lower()
    if key not in SERVO_TABLE:
        raise ValueError("servo_type must be one of: " + ", ".join(sorted(SERVO_TABLE)))
    try:
        clearance = float(clearance_mm)
    except (TypeError, ValueError):
        raise ValueError("clearance_mm must be a finite number")
    if not math.isfinite(clearance) or clearance < 0.0 or clearance > 2.0:
        raise ValueError("clearance_mm must be within [0, 2]")
    wall = _require_positive("wall_mm", wall_mm)
    slot_w = _require_positive("wire_slot_w_mm", wire_slot_w_mm)

    t = SERVO_TABLE[key]
    pocket_l = t["body_l_mm"] + 2.0 * clearance
    pocket_w = t["body_w_mm"] + 2.0 * clearance
    pocket_depth = t["body_h_mm"] + clearance
    base = 2.0
    hs = t["hole_spacing_mm"]
    shaft_x = t["body_l_mm"] / 2.0 - t["shaft_offset_from_end_mm"]

    warnings: list[str] = []
    if wall < 2.0:
        warnings.append("MECH-TORQ-05: mount wall < 2.0 mm fails the FDM mount-ear red line")
    if slot_w < 4.0:
        warnings.append("wire slot narrower than 4.0 mm may chafe a 3-wire servo lead")

    return {
        "kind": "servo_mount_pocket",
        "evidence_level": "E1_wiki_only",
        "servo_type": key,
        "body_mm": [t["body_l_mm"], t["body_w_mm"], t["body_h_mm"]],
        "clearance_mm": clearance,
        "wall_mm": wall,
        "pocket": {
            "length_mm": round(pocket_l, 4),
            "width_mm": round(pocket_w, 4),
            "depth_mm": round(pocket_depth, 4),
            "corner_radius_mm": 0.6,
        },
        "outer_block_mm": [
            round(pocket_l + 2.0 * wall, 4),
            round(pocket_w + 2.0 * wall, 4),
            round(pocket_depth + base, 4),
        ],
        "base_thickness_mm": base,
        "tab_span_mm": t["tab_span_mm"],
        "screw_holes": [
            {"x_mm": round(-hs / 2.0, 4), "y_mm": 0.0, "d_mm": t["mount_hole_d_mm"]},
            {"x_mm": round(hs / 2.0, 4), "y_mm": 0.0, "d_mm": t["mount_hole_d_mm"]},
        ],
        "screw_size": t["screw"],
        "min_screw_count": 2,
        "shaft_center_mm": [round(shaft_x, 4), 0.0],
        "spline_teeth": t["spline_teeth"],
        "wire_slot": {
            "width_mm": slot_w,
            "depth_mm": round(wall + 1.5, 4),
            "side": "-x end wall (opposite the output shaft)",
            "edge_fillet_mm": 1.0,
        },
        "gate_hints": {"rule": "MECH-TORQ-05", "wall_ok": wall >= 2.0 - EPS},
        "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# 5. Bearing housing
# ---------------------------------------------------------------------------

BEARING_TABLE: dict[str, dict[str, float]] = {
    "608zz": {"id_mm": 8.0, "od_mm": 22.0, "width_mm": 7.0},
    "mr105zz": {"id_mm": 5.0, "od_mm": 10.0, "width_mm": 4.0},
}


def bearing_housing_spec(
    bearing_type: str = "608zz",
    press_clearance_mm: float = 0.15,
    wall_mm: float = 3.0,
    retention_lip_mm: float = 1.2,
) -> dict[str, Any]:
    """FDM press-fit bearing seat with retention lip (MECH-GEAR-04).

    press_clearance_mm is the diametral interference: bore = OD - press.
    Recommended band [0.05, 0.25] mm; outer-ring wall >= 2.4 mm.
    """
    key = str(bearing_type).lower()
    if key not in BEARING_TABLE:
        raise ValueError("bearing_type must be one of: " + ", ".join(sorted(BEARING_TABLE)))
    try:
        press = float(press_clearance_mm)
    except (TypeError, ValueError):
        raise ValueError("press_clearance_mm must be a finite number")
    if not math.isfinite(press):
        raise ValueError("press_clearance_mm must be a finite number")
    wall = _require_positive("wall_mm", wall_mm)
    lip = _require_positive("retention_lip_mm", retention_lip_mm)

    t = BEARING_TABLE[key]
    bore = t["od_mm"] - press
    lip_bore = t["od_mm"] - 2.0 * lip
    if lip_bore <= t["id_mm"] + 0.4:
        raise ValueError("retention lip would rub the inner ring; reduce retention_lip_mm")
    if bore <= lip_bore:
        raise ValueError("press bore must be larger than the lip bore")

    warnings: list[str] = []
    if press < 0.05 - EPS or press > 0.25 + EPS:
        warnings.append("MECH-GEAR-04: press allowance outside the [0.05, 0.25] mm band")
    if wall < 2.4:
        warnings.append("MECH-GEAR-04: outer-ring wall < 2.4 mm risks splitting the FDM seat")

    return {
        "kind": "bearing_housing",
        "evidence_level": "E2_calc",
        "bearing_type": key,
        "bearing_id_mm": t["id_mm"],
        "bearing_od_mm": t["od_mm"],
        "bearing_width_mm": t["width_mm"],
        "press_clearance_mm": round(press, 4),
        "bore_d_mm": round(bore, 4),
        "seat_depth_mm": t["width_mm"],
        "outer_d_mm": round(t["od_mm"] + 2.0 * wall, 4),
        "wall_mm": wall,
        "retention_lip": {
            "radial_overhang_mm": lip,
            "lip_bore_d_mm": round(lip_bore, 4),
            "lip_thickness_mm": 1.5,
        },
        "insertion": "press from the lip-opposite face; chamfer 0.4 mm at the open bore mouth",
        "gate_hints": {
            "rule": "MECH-GEAR-04",
            "wall_ok": wall >= 2.4 - EPS,
            "press_in_band": 0.05 - EPS <= press <= 0.25 + EPS,
        },
        "warnings": warnings,
    }