#!/usr/bin/env python3
"""Zero-dependency Micro-UAV Domain Physics, Geometry & Safety Gate (v0.9.0).

Implements executable engineering checks distilled from:
  - knowledge/domains/micro-uav.md (UAV-AERO / UAV-MASS / UAV-STRUCT / UAV-PROP / UAV-PWR / UAV-SAFE)
  - research/RES-0017-micro-uav-benchmarks-and-thrust-data.md
  - knowledge/lessons/LSN-0031-nonconvex-loft-disconnected-shells-and-uav-domain-pitfalls.md

Zero external dependencies (pure Python stdlib + tools/fab_gates/dfm_gate.py).

Usage:
    python3 tools/fab_gates/uav_gate.py --spec uav-spec.json [--stl frame-body.stl] [--bom bom.csv] [--bf-dump bf_dump.txt]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import struct
import sys
from pathlib import Path
from typing import Any

# Allow importing sibling dfm_gate when invoked directly
_THIS_DIR = Path(__file__).resolve().parent
if str(_THIS_DIR) not in sys.path:
    sys.path.insert(0, str(_THIS_DIR))

from dfm_gate import analyze_stl_dfm  # noqa: E402


def _read_stl_triangles(stl_path: Path) -> list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[float, float, float]]]:
    data = stl_path.read_bytes()
    if len(data) < 84:
        raise ValueError(f"{stl_path.name}: file too small")
    n_tris = struct.unpack_from("<I", data, 80)[0]
    if len(data) != 84 + n_tris * 50:
        raise ValueError(f"{stl_path.name}: invalid binary STL length")
    tris = []
    off = 84
    for _ in range(n_tris):
        vals = struct.unpack_from("<12fH", data, off)
        off += 50
        tris.append(((vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8]), (vals[9], vals[10], vals[11])))
    return tris


def _ray_vertical_hits_tri(rx: float, ry: float, v0: tuple[float, float, float], v1: tuple[float, float, float], v2: tuple[float, float, float]) -> float | None:
    """Return Z intersection of vertical ray (rx, ry, z) with triangle (v0, v1, v2), or None."""
    x0, y0, z0 = v0
    x1, y1, z1 = v1
    x2, y2, z2 = v2
    # Quick XY bounding box reject
    if rx < min(x0, x1, x2) - 1e-6 or rx > max(x0, x1, x2) + 1e-6:
        return None
    if ry < min(y0, y1, y2) - 1e-6 or ry > max(y0, y1, y2) + 1e-6:
        return None
    denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(denom) < 1e-9:
        return None
    inv_d = 1.0 / denom
    w0 = ((y1 - y2) * (rx - x2) + (x2 - x1) * (ry - y2)) * inv_d
    if w0 < -1e-6:
        return None
    w1 = ((y2 - y0) * (rx - x2) + (x0 - x2) * (ry - y2)) * inv_d
    if w1 < -1e-6:
        return None
    w2 = 1.0 - w0 - w1
    if w2 < -1e-6:
        return None
    return w0 * z0 + w1 * z1 + w2 * z2


def check_stl_uav_geometry(
    stl_path: Path,
    motors_xy: list[tuple[float, float]],
    prop_diameter_mm: float,
    prop_z_mm: float,
    clearance_above_mm: float = 2.0,
    clearance_below_mm: float = 3.0,
    guard_z_band: tuple[float, float] | None = None,
) -> dict[str, Any]:
    """Pure-Python STL check for connected shells, rotor airflow blockage (Pac-Man seal), and guard gap."""
    dfm = analyze_stl_dfm(stl_path)
    tris = _read_stl_triangles(stl_path)
    r_prop = prop_diameter_mm / 2.0
    z_lo = prop_z_mm - clearance_below_mm
    z_hi = prop_z_mm + clearance_above_mm

    failures: list[str] = []
    warnings: list[str] = []

    if dfm["connected_components"] > 1:
        failures.append(
            f"UAV-STRUCT-03 [FAIL]: {stl_path.name} has {dfm['connected_components']} disconnected shells "
            "(expected 1 physically connected frame body; floating guards/ducts detected)."
        )

    # Sample vertical rays inside each rotor swept disc (r = 0.25R, 0.55R, 0.80R at 8 angles)
    # Deliberately skips r=0 (motor shaft hub) so a central motor boss below prop_z is not penalized,
    # while any solid Pac-Man disk sealing the rotor aperture or intruding strut is caught immediately.
    rotor_reports: list[dict[str, Any]] = []
    for idx, (mx, my) in enumerate(motors_xy, start=1):
        blocked_rays = 0
        total_rays = 0
        min_hit_z = None
        max_hit_z = None
        for frac in (0.30, 0.55, 0.80):
            rr = r_prop * frac
            for k in range(8):
                ang = 2.0 * math.pi * k / 8.0
                rx = mx + rr * math.cos(ang)
                ry = my + rr * math.sin(ang)
                total_rays += 1
                hit = False
                for v0, v1, v2 in tris:
                    hz = _ray_vertical_hits_tri(rx, ry, v0, v1, v2)
                    if hz is not None and z_lo <= hz <= z_hi:
                        hit = True
                        min_hit_z = hz if min_hit_z is None else min(min_hit_z, hz)
                        max_hit_z = hz if max_hit_z is None else max(max_hit_z, hz)
                        break
                if hit:
                    blocked_rays += 1
        block_pct = round(100.0 * blocked_rays / max(1, total_rays), 1)
        rep = {
            "motor_index": idx,
            "center_xy": [round(mx, 2), round(my, 2)],
            "blocked_rays": blocked_rays,
            "total_rays": total_rays,
            "airflow_blockage_pct": block_pct,
        }
        if min_hit_z is not None:
            rep["hit_z_range_mm"] = [round(min_hit_z, 2), round(max_hit_z, 2)]
        rotor_reports.append(rep)

        if block_pct >= 50.0:
            failures.append(
                f"UAV-AERO-02 [FAIL]: Motor #{idx} ({mx:.1f}, {my:.1f}) rotor disc is {block_pct}% SEALED/BLOCKED "
                f"in Z=[{z_lo:.1f}, {z_hi:.1f}] mm (likely non-convex centroid-fan loft closing the guard into a solid disk; "
                "use primitives.make_arc_ring() or make_tube())."
            )
        elif block_pct > 15.0:
            failures.append(
                f"UAV-AERO-02/03 [FAIL]: Motor #{idx} ({mx:.1f}, {my:.1f}) airflow cylinder has {block_pct}% blockage "
                f"(limit <= 15%) in Z=[{z_lo:.1f}, {z_hi:.1f}] mm."
            )

    # Guard tip clearance check (UAV-AERO-01) if guard_z_band is provided
    gap_reports: list[dict[str, Any]] = []
    if guard_z_band is not None:
        gz0, gz1 = guard_z_band
        for idx, (mx, my) in enumerate(motors_xy, start=1):
            # Find closest vertices in [r_prop - 2.0, r_prop + 8.0] within guard Z band
            inner_rs = []
            for v0, v1, v2 in tris:
                for vx, vy, vz in (v0, v1, v2):
                    if gz0 <= vz <= gz1:
                        r = math.hypot(vx - mx, vy - my)
                        if r_prop * 0.85 <= r <= r_prop + 8.0:
                            inner_rs.append(r)
            if inner_rs:
                r_inner = min(inner_rs)
                gap = round(r_inner - r_prop, 2)
                gap_reports.append({"motor_index": idx, "guard_inner_r_mm": round(r_inner, 2), "tip_gap_mm": gap})
                if gap < 1.0:
                    failures.append(
                        f"UAV-AERO-01 [FAIL]: Motor #{idx} guard tip clearance {gap} mm < 1.0 mm minimum for FDM guards."
                    )
                elif gap > 3.5:
                    warnings.append(
                        f"UAV-AERO-01 [WARN]: Motor #{idx} guard tip clearance {gap} mm > 3.0 mm (excess guard diameter/mass)."
                    )

    return {
        "stl_file": stl_path.name,
        "connected_components": dfm["connected_components"],
        "open_edges": dfm["open_edges"],
        "volume_cm3": dfm["volume_cm3"],
        "rotors": rotor_reports,
        "guard_gaps": gap_reports,
        "failures": failures,
        "warnings": warnings,
    }


def check_uav_physics_spec(spec: dict[str, Any]) -> tuple[dict[str, Any], list[str], list[str]]:
    """Run UAV-MASS / UAV-PROP / UAV-PWR engineering redline checks on a UAV spec dict."""
    failures: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {}

    cells = int(spec.get("cells", 1))
    auw_g = float(spec.get("auw_g", 0.0))
    batt_g = float(spec.get("battery_mass_g", 0.0))
    frame_g = spec.get("frame_printed_mass_g")
    wheelbase_mm = float(spec.get("wheelbase_mm", 0.0))

    # 1. UAV-MASS-04: 3.6V/cell loaded T/W
    t_3v6 = spec.get("motor_thrust_3v6_g")
    if t_3v6 is None and spec.get("motor_thrust_test_g") and spec.get("motor_thrust_test_v_per_cell"):
        v0 = float(spec["motor_thrust_test_v_per_cell"])
        t0 = float(spec["motor_thrust_test_g"])
        t_3v6 = t0 * ((3.6 / v0) ** 2)
        metrics["motor_thrust_3v6_estimated"] = True
    if t_3v6 is not None and auw_g > 0:
        t_3v6 = float(t_3v6)
        total_t = 4.0 * t_3v6
        twr = total_t / auw_g
        max_auw_twr2 = total_t / 2.0
        max_auw_twr25 = total_t / 2.5
        metrics["motor_thrust_3v6_g"] = round(t_3v6, 2)
        metrics["total_thrust_3v6_g"] = round(total_t, 2)
        metrics["twr_3v6"] = round(twr, 2)
        metrics["max_auw_twr2_g"] = round(max_auw_twr2, 2)
        metrics["recommended_auw_twr25_g"] = round(max_auw_twr25, 2)
        if twr < 2.0:
            failures.append(
                f"UAV-MASS-04 [FAIL]: 3.6V/cell loaded T/W = {twr:.2f} < 2.0 hard limit "
                f"(AUW {auw_g:.1f} g exceeds max {max_auw_twr2:.1f} g for 4x{t_3v6:.1f} g thrust; "
                "reduce printed frame mass or upgrade to 2S + 1103 propulsion per RES-0017)."
            )
        elif twr < 2.5:
            warnings.append(
                f"UAV-MASS-04 [WARN]: 3.6V/cell loaded T/W = {twr:.2f} is below indoor recommended 2.5 "
                f"(recommended AUW <= {max_auw_twr25:.1f} g)."
            )

    # Frame printed mass sanity vs RES-0017
    if frame_g is not None:
        frame_g = float(frame_g)
        metrics["frame_printed_mass_g"] = round(frame_g, 2)
        limit_g = 6.5 if cells == 1 else 14.0
        if frame_g > limit_g:
            warnings.append(
                f"RES-0017 [WARN]: Printed frame mass {frame_g:.2f} g exceeds typical {cells}S whoop budget "
                f"(<= {limit_g:.1f} g; 1S FDM target <= 3 g, 2S FDM target <= 10 g)."
            )

    # 2. UAV-MASS-03: Battery mass ratio (tiered by cell count)
    if auw_g > 0 and batt_g > 0:
        ratio = batt_g / auw_g
        limit = 0.35 if cells == 1 else 0.45
        metrics["battery_mass_ratio"] = round(ratio, 3)
        if ratio > limit:
            failures.append(
                f"UAV-MASS-03 [FAIL]: Battery mass ratio {ratio*100:.1f}% > {limit*100:.0f}% limit for {cells}S."
            )

    # 3. UAV-MASS-02: Battery retention mechanism
    retention = str(spec.get("battery_retention", "")).strip().lower()
    if retention:
        metrics["battery_retention"] = retention
        banned = {"drawer_latch", "snap_hook", "sliding_tray", "plastic_drawer"}
        allowed = {"elastic_band", "velcro_strap", "friction_slot"}
        if retention in banned:
            failures.append(
                f"UAV-MASS-02 [FAIL]: Battery retention '{retention}' is banned (high crash-eject risk & dead weight); "
                "use elastic_band, velcro_strap, or friction_slot."
            )
        elif retention not in allowed:
            warnings.append(
                f"UAV-MASS-02 [WARN]: Unrecognized battery_retention '{retention}' (expected one of {sorted(allowed)})."
            )

    # 4. UAV-MASS-01: CG offset
    cg = spec.get("cg_offset_mm")
    if cg and wheelbase_mm > 0:
        cg_xy = math.hypot(float(cg[0]), float(cg[1]))
        cg_z = float(cg[2]) if len(cg) >= 3 else 0.0
        max_xy = 0.05 * wheelbase_mm
        metrics["cg_xy_offset_mm"] = round(cg_xy, 2)
        metrics["cg_z_offset_mm"] = round(cg_z, 2)
        if cg_xy > max_xy:
            failures.append(
                f"UAV-MASS-01 [FAIL]: Horizontal CG offset {cg_xy:.2f} mm > 5% wheelbase ({max_xy:.2f} mm)."
            )
        if cg_z > 0.0:
            failures.append(
                f"UAV-MASS-01 [FAIL]: Vertical CG ({cg_z:+.2f} mm) is above the propeller plane (must be <= 0 mm)."
            )

    # 5. UAV-PROP-03: Motor screw penetration
    if all(k in spec for k in ("motor_screw_length_mm", "arm_thickness_mm")):
        l_scr = float(spec["motor_screw_length_mm"])
        t_arm = float(spec["arm_thickness_mm"])
        base_d = float(spec.get("motor_base_depth_mm", 1.8))
        pen = l_scr - t_arm
        max_pen = min(1.5, base_d - 0.3)
        metrics["motor_screw_penetration_mm"] = round(pen, 2)
        if pen > max_pen + 1e-6:
            failures.append(
                f"UAV-PROP-03 [FAIL]: Motor screw penetration {pen:.2f} mm > {max_pen:.2f} mm max "
                "(risk of puncturing stator windings)."
            )
        elif pen < 0.8 - 1e-6:
            warnings.append(
                f"UAV-PROP-03 [WARN]: Motor screw penetration {pen:.2f} mm < 0.8 mm minimum thread engagement."
            )

    # 6. UAV-PWR-01: Connector rating
    conn = str(spec.get("battery_connector", "")).strip().upper()
    burst_a = float(spec.get("peak_current_a", 0.0))
    if conn:
        metrics["battery_connector"] = conn
        if conn == "PH2.0" and burst_a > 4.0:
            failures.append(
                f"UAV-PWR-01 [FAIL]: PH2.0 connector cannot handle {burst_a:.1f} A peak (> 4 A); switch to BT2.0/A30."
            )
        elif cells == 1 and conn == "XT30":
            warnings.append("UAV-PWR-01 [WARN]: XT30 on 1S adds ~1 g penalty vs BT2.0/A30.")
        elif cells >= 2 and conn in {"PH2.0", "BT2.0", "A30"}:
            failures.append(f"UAV-PWR-01 [FAIL]: {cells}S build must use XT30 (got {conn}).")

    # 7. UAV-PWR-02: Filter capacitor
    cap_uf = spec.get("filter_cap_uf")
    cap_v = spec.get("filter_cap_v")
    if cap_uf is not None:
        cap_uf = float(cap_uf)
        if cells >= 2 and cap_uf < 220.0:
            failures.append(f"UAV-PWR-02 [FAIL]: {cells}S requires >= 220 uF low-ESR cap (got {cap_uf} uF).")
        elif cells == 1 and cap_uf < 100.0:
            warnings.append(f"UAV-PWR-02 [WARN]: 1S recommends 100-220 uF low-ESR cap (got {cap_uf} uF).")
    if cap_v is not None:
        v_max = cells * 4.35
        if float(cap_v) < 2.0 * v_max - 0.5:
            failures.append(
                f"UAV-PWR-02 [FAIL]: Capacitor voltage rating {cap_v} V < 2x max battery voltage ({2*v_max:.1f} V)."
            )

    # 8. UAV-PWR-03: Wire gauge
    if "power_wire_awg" in spec and int(spec["power_wire_awg"]) > 20:
        failures.append(f"UAV-PWR-03 [FAIL]: Main power wire {spec['power_wire_awg']} AWG is thinner than 20 AWG.")
    if "motor_wire_awg" in spec and int(spec["motor_wire_awg"]) > 30:
        failures.append(f"UAV-PWR-03 [FAIL]: Motor phase wire {spec['motor_wire_awg']} AWG is too thin (> 30 AWG).")

    return metrics, failures, warnings


def check_bom_csv(bom_path: Path) -> tuple[list[str], list[str]]:
    """Audit BOM CSV for UAV-PROP-01 (bogus CW/CCW brushless motors) & UAV-PWR-02 (underweighted caps)."""
    failures: list[str] = []
    warnings: list[str] = []
    with bom_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        for row_idx, row in enumerate(reader, start=1):
            joined = " ".join(row)
            low = joined.lower()
            # Detect brushless motor labeled CW/CCW
            if ("电机" in joined or "motor" in low) and ("桨" not in joined and "prop" not in low):
                if re.search(r"\b(cw|ccw)\b", low) or "正反" in joined:
                    failures.append(
                        f"UAV-PROP-01 [FAIL]: {bom_path.name} line {row_idx} labels brushless motors as CW/CCW "
                        f"('{joined[:80]}...'). Brushless motors are direction-agnostic; only propellers have CW/CCW."
                    )
            # Detect unrealistically light 470uF electrolytic cap (<= 0.3 g)
            if ("电容" in joined or "cap" in low) and "470" in low:
                m_g = re.search(r"(\d+(?:\.\d+)?)\s*g\b", low)
                if m_g and float(m_g.group(1)) < 0.5:
                    warnings.append(
                        f"UAV-PWR-02 [WARN]: {bom_path.name} line {row_idx} lists 470uF cap mass as {m_g.group(1)} g "
                        "(real 470uF/16-25V electrolytic is typically 1.0-2.0 g)."
                    )
    return failures, warnings


def check_betaflight_dump(dump_path: Path) -> tuple[dict[str, Any], list[str], list[str]]:
    """Parse Betaflight CLI dump for UAV-SAFE-02/03/04 safety invariants."""
    text = dump_path.read_text(encoding="utf-8", errors="ignore")
    kv: dict[str, str] = {}
    for line in text.splitlines():
        m = re.match(r"^\s*set\s+([a-zA-Z0-9_]+)\s*=\s*(\S+)", line)
        if m:
            kv[m.group(1).lower()] = m.group(2).upper()

    failures: list[str] = []
    warnings: list[str] = []

    def _int(k: str) -> int | None:
        return int(kv[k]) if k in kv and kv[k].lstrip("-").isdigit() else None

    vwarn = _int("vbat_warning_cell_voltage")
    vmin = _int("vbat_min_cell_voltage")
    if vwarn is not None and vwarn < 340:
        failures.append(f"UAV-SAFE-02 [FAIL]: vbat_warning_cell_voltage={vwarn} < 340 (3.40 V).")
    if vmin is not None and vmin < 320:
        failures.append(f"UAV-SAFE-02 [FAIL]: vbat_min_cell_voltage={vmin} < 320 (3.20 V).")
    if vwarn is not None and vmin is not None and vmin >= vwarn:
        failures.append(f"UAV-SAFE-02 [FAIL]: vbat_min_cell_voltage ({vmin}) >= warning ({vwarn}).")

    fs_proc = kv.get("failsafe_procedure")
    if fs_proc and fs_proc != "DROP":
        failures.append(f"UAV-SAFE-03 [FAIL]: failsafe_procedure={fs_proc} (micro-UAV without GPS must use DROP).")
    fs_delay = _int("failsafe_off_delay")
    if fs_delay is not None and fs_delay > 15:
        failures.append(f"UAV-SAFE-03 [FAIL]: failsafe_off_delay={fs_delay} > 15 (1.5 s max).")

    runaway = kv.get("runaway_takeoff_prevention")
    if runaway and runaway != "ON":
        failures.append(f"UAV-SAFE-04 [FAIL]: runaway_takeoff_prevention={runaway} (must be ON).")
    r_thr = _int("runaway_takeoff_deactivate_throttle_percent")
    if r_thr is not None and r_thr > 25:
        failures.append(f"UAV-SAFE-04 [FAIL]: runaway_takeoff_deactivate_throttle_percent={r_thr} > 25.")
    crash_rec = kv.get("crash_recovery")
    if crash_rec and crash_rec != "OFF":
        warnings.append(f"UAV-SAFE-04 [WARN]: crash_recovery={crash_rec} (recommended OFF for micro-UAVs).")

    return {"parsed_keys": len(kv)}, failures, warnings


def main() -> int:
    ap = argparse.ArgumentParser(description="Zero-dependency Micro-UAV Physics, Geometry & Safety Gate (v0.9.0)")
    ap.add_argument("--spec", type=Path, default=None, help="JSON spec file with UAV physics/motor/battery parameters")
    ap.add_argument("--stl", type=Path, default=None, help="Frame STL file for airflow blockage & connected-shell audit")
    ap.add_argument("--bom", type=Path, default=None, help="Optional bom.csv path to audit motor CW/CCW & cap mass")
    ap.add_argument("--bf-dump", type=Path, default=None, help="Optional Betaflight CLI dump text file")
    args = ap.parse_args()

    all_failures: list[str] = []
    all_warnings: list[str] = []
    result: dict[str, Any] = {"status": "PASS"}

    spec: dict[str, Any] = {}
    if args.spec:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
        phys_metrics, p_fail, p_warn = check_uav_physics_spec(spec)
        result["physics"] = phys_metrics
        all_failures.extend(p_fail)
        all_warnings.extend(p_warn)

    if args.stl:
        motors_xy = [tuple(m) for m in spec.get("motors_xy_mm", [])]
        prop_d = float(spec.get("prop_diameter_mm", 40.0))
        prop_z = float(spec.get("prop_z_mm", 28.0))
        guard_band = tuple(spec["guard_z_band_mm"]) if "guard_z_band_mm" in spec else None
        geom = check_stl_uav_geometry(
            args.stl,
            motors_xy=motors_xy,
            prop_diameter_mm=prop_d,
            prop_z_mm=prop_z,
            guard_z_band=guard_band,
        )
        result["geometry"] = {k: v for k, v in geom.items() if k not in ("failures", "warnings")}
        all_failures.extend(geom["failures"])
        all_warnings.extend(geom["warnings"])

    if args.bom and args.bom.exists():
        b_fail, b_warn = check_bom_csv(args.bom)
        all_failures.extend(b_fail)
        all_warnings.extend(b_warn)

    if args.bf_dump and args.bf_dump.exists():
        bf_meta, bf_fail, bf_warn = check_betaflight_dump(args.bf_dump)
        result["betaflight"] = bf_meta
        all_failures.extend(bf_fail)
        all_warnings.extend(bf_warn)

    result["status"] = "FAIL" if all_failures else ("WARN" if all_warnings else "PASS")
    result["failure_count"] = len(all_failures)
    result["warning_count"] = len(all_warnings)
    result["failures"] = all_failures
    result["warnings"] = all_warnings
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if all_failures else 0


if __name__ == "__main__":
    sys.exit(main())
