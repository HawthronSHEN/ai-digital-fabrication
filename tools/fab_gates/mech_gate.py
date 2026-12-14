#!/usr/bin/env python3
"""Zero-dependency motion-mechanism gate (motion-mechanism Wave 2-1, Track B).

Public rule mapping (15 rules, shared A/B/C contract):
  MECH-TORQ-01   Torque safety factor >= 2.0
  MECH-TORQ-02   Concurrent stall current <= 0.80 * supply_max_a
  MECH-TORQ-03   Actuator rail isolation from MCU (common ground + bulk cap)
  MECH-TORQ-04   Stall / hard-limit protection strategy declared
  MECH-TORQ-05   Mount wall >= 2.0 mm, >= 2 screws, positive shaft coupling
  MECH-GEAR-01   FDM min module >= 1.0, min teeth >= 12 (WARN 12..16)
  MECH-GEAR-02   Center-distance backlash band [0.10, 0.40] mm
  MECH-GEAR-03   Face width + axial retention + play in [0.20, 0.60] mm
  MECH-GEAR-04   Shaft slide / bearing press fits + seat wall >= 2.4 mm
  MECH-GEAR-05   Single-stage ratio <= 6.0, metal-on-thin-PLA impact mesh
  MECH-SWEEP-01  Working range inside physical range with >= 5 deg margins
  MECH-SWEEP-02  Sweep envelope clearance >= 1.5 mm (< 1.0 hard FAIL)
  MECH-SWEEP-03  Four-bar closure + min transmission angle >= 30 deg
  MECH-SWEEP-04  Cantilever > 35 mm or radial > 1.5 N needs dual support
  MECH-SWEEP-05  Cable passage rotation <= 270 deg, slack >= 15, bend >= 8

Usage:
    python3 mech_gate.py <mech-spec.json> [--out report.json]

Units: mm, deg, kg*cm, A, N, uF. Missing or malformed safety-critical
inputs produce explicit FAIL/WARN findings; nothing silently passes.
Pure standard library, Python 3.9 compatible.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

EPS = 1e-9

TORQUE_SF_MIN = 2.0
STALL_SUPPLY_DERATE = 0.80
MCU_RAIL_STALL_LIMIT_A = 0.300
BULK_CAP_MIN_UF = 220.0
MOUNT_WALL_MIN_MM = 2.0
MOUNT_SCREW_MIN = 2
FDM_MODULE_MIN_MM = 1.0
TEETH_HARD_MIN = 12
TEETH_WARN_MIN = 17
DELTA_A_BAND = (0.10, 0.40)
DELTA_A_JAM_MM = 0.08
DELTA_A_SKIP_MM = 0.50
FACE_WIDTH_ABS_MIN_MM = 4.0
AXIAL_PLAY_BAND = (0.20, 0.60)
SLIDE_CLEARANCE_BAND = (0.20, 0.40)  # diametral, i.e. 0.10..0.20 per side
PRESS_ALLOWANCE_BAND = (0.05, 0.25)
SEAT_WALL_MIN_MM = 2.4
RATIO_MAX = 6.0
PLA_IMPACT_RIM_MIN_MM = 4.0
WORK_MARGIN_MIN_DEG = 5.0
SWEEP_CLEARANCE_MIN_MM = 1.5
SWEEP_CLEARANCE_FAIL_MM = 1.0
MU_MIN_DEG = 30.0
MU_FAIL_DEG = 25.0
CANTILEVER_SPAN_MAX_MM = 35.0
RADIAL_LOAD_MAX_N = 1.5
CABLE_ROTATION_MAX_DEG = 270.0
CABLE_SLACK_MIN_MM = 15.0
CABLE_BEND_MIN_MM = 8.0

VALID_COUPLINGS = {"spline", "d_shaft_setscrew", "keyed"}
VALID_PROTECTIONS = {"soft_limit", "limit_switch", "current_sense", "self_locking"}
METAL_TOKENS = ("metal", "steel", "stainless", "brass", "bronze", "aluminum", "aluminium", "iron", "copper", "zinc")
ALL_RULES = [
    "MECH-TORQ-01", "MECH-TORQ-02", "MECH-TORQ-03", "MECH-TORQ-04", "MECH-TORQ-05",
    "MECH-GEAR-01", "MECH-GEAR-02", "MECH-GEAR-03", "MECH-GEAR-04", "MECH-GEAR-05",
    "MECH-SWEEP-01", "MECH-SWEEP-02", "MECH-SWEEP-03", "MECH-SWEEP-04", "MECH-SWEEP-05",
]


def _fail(failures: list[str], rule: str, message: str, evidence: str = "E2_calc") -> None:
    failures.append(rule + " [FAIL] [" + evidence + "]: " + message)


def _warn(warnings: list[str], rule: str, message: str, evidence: str = "E2_calc") -> None:
    warnings.append(rule + " [WARN] [" + evidence + "]: " + message)


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _num(
    item: dict[str, Any],
    key: str,
    label: str,
    rule: str,
    failures: list[str],
    minimum: float | None = None,
    strictly_positive: bool = False,
) -> float | None:
    number = _as_float(item.get(key))
    if number is None:
        _fail(failures, rule, label + "." + key + " is missing or not a finite number.", "E1_datasheet")
        return None
    if strictly_positive and number <= 0.0:
        _fail(failures, rule, label + "." + key + " must be > 0; got " + str(number) + ".", "E1_datasheet")
        return None
    if minimum is not None and number < minimum - EPS:
        _fail(failures, rule, label + "." + key + " must be >= " + str(minimum) + "; got " + str(number) + ".", "E1_datasheet")
        return None
    return number


def _bool(
    item: dict[str, Any],
    key: str,
    label: str,
    rule: str,
    failures: list[str],
) -> bool | None:
    value = item.get(key)
    if isinstance(value, bool):
        return value
    _fail(failures, rule, label + "." + key + " is missing or not a boolean.", "E1_datasheet")
    return None


def _name(item: dict[str, Any], fallback: str) -> str:
    value = item.get("name")
    return value if isinstance(value, str) and value.strip() else fallback


def _fmt(value: float, digits: int = 3) -> str:
    return format(round(value, digits), "." + str(digits) + "f")


# ---------------------------------------------------------------------------
# Four-bar analytic sampling (identical math to mech_primitives.py)
# ---------------------------------------------------------------------------


def _four_bar_sample(d: float, a: float, b: float, c: float, theta_deg: float) -> dict[str, Any] | None:
    th = math.radians(theta_deg)
    ax = a * math.cos(th)
    ay = a * math.sin(th)
    vx = ax - d
    vy = ay
    s = math.hypot(vx, vy)
    if s <= EPS:
        return None
    if s > b + c + 1e-7 or s < abs(b - c) - 1e-7:
        return None
    cos_mu = (b * b + c * c - s * s) / (2.0 * b * c)
    cos_mu = max(-1.0, min(1.0, cos_mu))
    mu = math.degrees(math.acos(cos_mu))
    mu_eff = min(mu, 180.0 - mu)
    return {"theta_deg": theta_deg, "diagonal_mm": s, "mu_deg": mu_eff}


def _four_bar_sweep(d: float, a: float, b: float, c: float, lo: float, hi: float) -> dict[str, Any]:
    """Dense 0.5-degree sampling plus exact toggle angles (0/180 mod 360)."""
    span = hi - lo
    n = max(73, int(math.ceil(span / 0.5)) + 1)
    angles = [lo + span * i / (n - 1) for i in range(n)]
    k_lo = math.ceil(lo / 180.0)
    k_hi = math.floor(hi / 180.0)
    for k in range(k_lo, k_hi + 1):
        angles.append(180.0 * k)
    angles = sorted(set(angles))
    mus: list[float] = []
    unreachable: list[float] = []
    for theta in angles:
        sample = _four_bar_sample(d, a, b, c, theta)
        if sample is None:
            unreachable.append(round(theta, 4))
        else:
            mus.append(sample["mu_deg"])
    return {
        "sample_count": len(angles),
        "closure_ok": not unreachable,
        "unreachable_crank_deg": unreachable[:8],
        "unreachable_count": len(unreachable),
        "min_transmission_angle_deg": round(min(mus), 4) if mus else None,
        "max_transmission_angle_deg": round(max(mus), 4) if mus else None,
    }


# ---------------------------------------------------------------------------
# Rule groups
# ---------------------------------------------------------------------------


def _check_actuators(
    actuators: list[Any],
    power_rail: dict[str, Any],
    failures: list[str],
    warnings: list[str],
    evaluated: set[str],
) -> dict[str, Any]:
    reports: list[dict[str, Any]] = []
    stall_currents: list[float] = []
    high_current_count = 0

    for idx, raw in enumerate(actuators):
        rule = "MECH-TORQ-01"
        evaluated.add(rule)
        if not isinstance(raw, dict):
            _fail(failures, rule, "actuators[" + str(idx) + "] is not an object.", "E1_datasheet")
            continue
        act = raw
        label = _name(act, "actuators[" + str(idx) + "]")
        rep: dict[str, Any] = {"name": label}
        reports.append(rep)

        atype = act.get("type")
        if not isinstance(atype, str) or atype.lower() not in ("servo", "stepper", "dc_gear"):
            _fail(failures, rule, label + ".type must be servo/stepper/dc_gear.", "E1_datasheet")
        else:
            rep["type"] = atype.lower()

        # MECH-TORQ-01: torque safety factor (stepper pull-out boundary too).
        rated = _num(act, "rated_torque_kgcm", label, rule, failures, strictly_positive=True)
        load = _num(act, "load_torque_kgcm", label, rule, failures, strictly_positive=True)
        if rated is not None and load is not None:
            sf = rated / load
            rep["torque_safety_factor"] = round(sf, 4)
            if sf < TORQUE_SF_MIN - EPS:
                _fail(
                    failures, rule,
                    label + ": torque safety factor " + _fmt(sf, 2) + " < 2.0 (rated "
                    + _fmt(rated, 2) + " / worst-case load " + _fmt(load, 2)
                    + " kg*cm; gravity load must use the worst horizontal lever arm L_max*m*g).",
                )

        # MECH-TORQ-03: rail isolation.
        rule3 = "MECH-TORQ-03"
        evaluated.add(rule3)
        stall = _num(act, "stall_current_a", label, rule3, failures, minimum=0.0)
        mcu_rail = _bool(act, "powered_from_mcu_rail", label, rule3, failures)
        if stall is not None:
            stall_currents.append(stall)
            if stall > MCU_RAIL_STALL_LIMIT_A + EPS:
                high_current_count += 1
                if mcu_rail is True:
                    _fail(
                        failures, rule3,
                        label + ": stall current " + _fmt(stall) + " A > 0.300 A but powered from the MCU "
                        "onboard 5V/3.3V rail; use an independent supply with common ground.",
                    )
        rep["stall_current_a"] = stall

        # MECH-TORQ-04: stall / hard-limit protection.
        rule4 = "MECH-TORQ-04"
        evaluated.add(rule4)
        protection = act.get("stall_protection")
        tokens: list[str]
        if isinstance(protection, str):
            tokens = [protection.strip().lower()]
        elif isinstance(protection, list):
            tokens = [str(p).strip().lower() for p in protection]
        else:
            tokens = []
        sustained_load = load is not None and load > 0.0
        hard_limits = _as_float(act.get("phys_min_deg")) is not None or _as_float(act.get("phys_max_deg")) is not None
        needs_protection = sustained_load or hard_limits
        valid_tokens = [t for t in tokens if t in VALID_PROTECTIONS]
        unknown_tokens = [t for t in tokens if t not in VALID_PROTECTIONS and t != "none"]
        rep["stall_protection"] = tokens
        if unknown_tokens:
            _fail(
                failures, rule4,
                label + ": unknown stall_protection " + ", ".join(unknown_tokens)
                + "; allowed: soft_limit/limit_switch/current_sense/self_locking/none.",
                "E1_datasheet",
            )
        if needs_protection and not valid_tokens:
            _fail(
                failures, rule4,
                label + ": sustained load or mechanical hard limits present but no explicit protection "
                "(soft_limit/limit_switch/current_sense/self_locking) declared.",
            )

        # MECH-TORQ-05: mount + coupling.
        rule5 = "MECH-TORQ-05"
        evaluated.add(rule5)
        wall = _num(act, "mount_wall_mm", label, rule5, failures, strictly_positive=True)
        if wall is not None and wall < MOUNT_WALL_MIN_MM - EPS:
            _fail(failures, rule5, label + ": mount wall " + _fmt(wall, 2) + " mm < 2.0 mm FDM red line.")
        screws = _num(act, "mount_screw_count", label, rule5, failures, minimum=0.0)
        if screws is not None:
            if abs(screws - round(screws)) > 1e-6:
                _fail(failures, rule5, label + ".mount_screw_count must be an integer.", "E1_datasheet")
            elif screws < MOUNT_SCREW_MIN:
                _fail(failures, rule5, label + ": " + str(int(screws)) + " mount screw(s) < 2; single screw cannot stop rotation.")
        coupling = act.get("shaft_coupling")
        coupling_norm = coupling.strip().lower() if isinstance(coupling, str) else ""
        rep["shaft_coupling"] = coupling_norm or None
        if coupling_norm not in VALID_COUPLINGS:
            detail = "glue-only torque transfer on a plain round shaft is forbidden" if coupling_norm == "glue_only" else "missing or invalid (allowed: spline/d_shaft_setscrew/keyed)"
            _fail(failures, rule5, label + ": shaft_coupling " + detail + ".", "E1_datasheet")

        # MECH-SWEEP-01: working-range margins.
        rule_s1 = "MECH-SWEEP-01"
        evaluated.add(rule_s1)
        pmin = _num(act, "phys_min_deg", label, rule_s1, failures)
        pmax = _num(act, "phys_max_deg", label, rule_s1, failures)
        wmin = _num(act, "work_min_deg", label, rule_s1, failures)
        wmax = _num(act, "work_max_deg", label, rule_s1, failures)
        if pmin is not None and pmax is not None and pmax <= pmin:
            _fail(failures, rule_s1, label + ": phys_max_deg must be > phys_min_deg.", "E1_datasheet")
        if wmin is not None and wmax is not None and wmax <= wmin:
            _fail(failures, rule_s1, label + ": work_max_deg must be > work_min_deg.", "E1_datasheet")
        if None not in (pmin, pmax, wmin, wmax) and pmax > pmin and wmax > wmin:
            margin_lo = wmin - pmin
            margin_hi = pmax - wmax
            rep["work_margin_min_deg"] = round(margin_lo, 4)
            rep["work_margin_max_deg"] = round(margin_hi, 4)
            if margin_lo < WORK_MARGIN_MIN_DEG - EPS or margin_hi < WORK_MARGIN_MIN_DEG - EPS:
                _fail(
                    failures, rule_s1,
                    label + ": working range [" + _fmt(wmin, 1) + ", " + _fmt(wmax, 1)
                    + "] leaves margins (" + _fmt(margin_lo, 1) + ", " + _fmt(margin_hi, 1)
                    + ") deg < 5.0 deg against physical limits [" + _fmt(pmin, 1) + ", " + _fmt(pmax, 1)
                    + "]; zero-point drift can slam the internal end stop.",
                )

        # MECH-SWEEP-04: cantilever dual support.
        rule_s4 = "MECH-SWEEP-04"
        evaluated.add(rule_s4)
        span = _num(act, "cantilever_span_mm", label, rule_s4, failures, minimum=0.0)
        radial = _num(act, "radial_load_n", label, rule_s4, failures, minimum=0.0)
        dual = act.get("dual_support")
        triggered = (span is not None and span > CANTILEVER_SPAN_MAX_MM + EPS) or (
            radial is not None and radial > RADIAL_LOAD_MAX_N + EPS
        )
        rep["cantilever_needs_dual_support"] = triggered
        if triggered:
            if dual is not True:
                _fail(
                    failures, rule_s4,
                    label + ": cantilever span " + (_fmt(span, 1) if span is not None else "?")
                    + " mm / radial load " + (_fmt(radial, 2) if radial is not None else "?")
                    + " N exceeds 35.0 mm / 1.5 N but dual_support is not true; the servo output shaft "
                    "must not carry the whole bending moment.",
                )
        elif not isinstance(dual, bool):
            _warn(warnings, rule_s4, label + ".dual_support not declared (not triggered by span/load).", "E1_datasheet")
        rep["dual_support"] = dual if isinstance(dual, bool) else None

    # MECH-TORQ-02: concurrent stall budget.
    rule2 = "MECH-TORQ-02"
    evaluated.add(rule2)
    supply = _num(power_rail, "supply_max_a", "power_rail", rule2, failures, strictly_positive=True)
    count_raw = _num(power_rail, "concurrent_stall_count", "power_rail", rule2, failures, minimum=1.0)
    stall_budget = None
    concurrent_stall = None
    if count_raw is not None and abs(count_raw - round(count_raw)) > 1e-6:
        _fail(failures, rule2, "power_rail.concurrent_stall_count must be an integer.", "E1_datasheet")
        count_raw = None
    if count_raw is not None and stall_currents:
        count = int(round(count_raw))
        if count > len(stall_currents):
            _warn(
                warnings, rule2,
                "concurrent_stall_count " + str(count) + " exceeds actuator count "
                + str(len(stall_currents)) + "; clamped to actuator count.",
            )
            count = len(stall_currents)
        worst = sorted(stall_currents, reverse=True)[:count]
        concurrent_stall = sum(worst)
        if supply is not None:
            stall_budget = STALL_SUPPLY_DERATE * supply
            if concurrent_stall > stall_budget + EPS:
                _fail(
                    failures, rule2,
                    "worst " + str(count) + " concurrent stall current " + _fmt(concurrent_stall)
                    + " A exceeds 0.80 * supply_max_a = " + _fmt(stall_budget)
                    + " A; servo stall will brown out the rail and reboot the MCU.",
                )
    elif count_raw is not None and not stall_currents:
        _fail(failures, rule2, "no valid actuator stall_current_a values to evaluate the stall budget.", "E1_datasheet")

    # MECH-TORQ-03 rail-level prerequisites.
    rule3 = "MECH-TORQ-03"
    _num(power_rail, "voltage_v", "power_rail", rule3, failures, strictly_positive=True)
    if high_current_count > 0:
        ground = _bool(power_rail, "common_ground", "power_rail", rule3, failures)
        if ground is False:
            _fail(failures, rule3, "power_rail.common_ground is false; independent actuator rail must share ground with the MCU.")
        cap = _num(power_rail, "bulk_cap_uf", "power_rail", rule3, failures, minimum=0.0)
        if cap is not None and cap < BULK_CAP_MIN_UF - EPS:
            _fail(
                failures, rule3,
                "power_rail.bulk_cap_uf " + _fmt(cap, 0) + " uF < 220 uF near the actuator rail "
                "(stall transients will dip the rail).",
            )
    else:
        if not isinstance(power_rail.get("common_ground"), bool):
            _warn(warnings, rule3, "power_rail.common_ground not declared.", "E1_datasheet")
        if _as_float(power_rail.get("bulk_cap_uf")) is None:
            _warn(warnings, rule3, "power_rail.bulk_cap_uf not declared.", "E1_datasheet")

    return {
        "actuators": reports,
        "concurrent_stall_a": round(concurrent_stall, 6) if concurrent_stall is not None else None,
        "stall_budget_a": round(stall_budget, 6) if stall_budget is not None else None,
        "stall_utilization_pct": round(100.0 * concurrent_stall / stall_budget, 2)
        if concurrent_stall is not None and stall_budget else None,
        "high_current_actuator_count": high_current_count,
    }


def _check_gears(
    gear_pairs: list[Any],
    failures: list[str],
    warnings: list[str],
    evaluated: set[str],
) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    for idx, raw in enumerate(gear_pairs):
        base_rule = "MECH-GEAR-01"
        for rid in ("MECH-GEAR-01", "MECH-GEAR-02", "MECH-GEAR-03", "MECH-GEAR-05"):
            evaluated.add(rid)
        if not isinstance(raw, dict):
            _fail(failures, base_rule, "gear_pairs[" + str(idx) + "] is not an object.", "E1_datasheet")
            continue
        pair = raw
        label = _name(pair, "gear_pairs[" + str(idx) + "]")
        rep: dict[str, Any] = {"name": label}
        reports.append(rep)

        mesh = str(pair.get("mesh_type", "")).lower()
        if mesh not in ("external", "internal"):
            _fail(failures, "MECH-GEAR-02", label + ".mesh_type must be external/internal.", "E1_datasheet")
            mesh = "external"
        rep["mesh_type"] = mesh

        # MECH-GEAR-01: module + teeth.
        m = _num(pair, "module_mm", label, base_rule, failures, strictly_positive=True)
        if m is not None and m < FDM_MODULE_MIN_MM - EPS:
            _fail(failures, base_rule, label + ": module " + _fmt(m, 2) + " mm < 1.0 mm (0.4 mm nozzle FDM red line).")
        z1 = _num(pair, "z1", label, base_rule, failures, strictly_positive=True)
        z2 = _num(pair, "z2", label, base_rule, failures, strictly_positive=True)
        for zkey, zval in (("z1", z1), ("z2", z2)):
            if zval is None:
                continue
            if abs(zval - round(zval)) > 1e-6:
                _fail(failures, base_rule, label + "." + zkey + " must be an integer tooth count.", "E1_datasheet")
                continue
            zint = int(round(zval))
            if zint < TEETH_HARD_MIN:
                _fail(failures, base_rule, label + ": " + zkey + " = " + str(zint) + " < 12 teeth (severe undercut at 20 deg).")
            elif zint < TEETH_WARN_MIN:
                _warn(warnings, base_rule, label + ": " + zkey + " = " + str(zint) + " in 12..16 has mild undercut; prefer z >= 17.")
        if mesh == "internal" and z1 is not None and z2 is not None and z2 <= z1:
            _fail(failures, "MECH-GEAR-02", label + ": internal mesh requires ring gear z2 > pinion z1.", "E1_datasheet")

        # MECH-GEAR-02: center distance + backlash.
        rule2 = "MECH-GEAR-02"
        actual = _num(pair, "actual_center_dist_mm", label, rule2, failures, strictly_positive=True)
        if None not in (m, z1, z2) and actual is not None:
            if mesh == "external":
                a_nom = m * (z1 + z2) / 2.0
            else:
                a_nom = m * abs(z2 - z1) / 2.0
            delta = actual - a_nom
            rep["a_nom_mm"] = round(a_nom, 5)
            rep["delta_a_mm"] = round(delta, 5)
            if delta < DELTA_A_JAM_MM - EPS:
                _fail(
                    failures, rule2,
                    label + ": delta_a " + _fmt(delta) + " mm < 0.08 mm; zero-backlash FDM gears will jam.",
                )
            elif delta > DELTA_A_SKIP_MM + EPS:
                _fail(
                    failures, rule2,
                    label + ": delta_a " + _fmt(delta) + " mm > 0.50 mm; teeth will skip under load.",
                )
            elif delta < DELTA_A_BAND[0] - EPS:
                _warn(warnings, rule2, label + ": delta_a " + _fmt(delta) + " mm below the recommended [0.10, 0.40] band.")
            elif delta > DELTA_A_BAND[1] + EPS:
                _warn(warnings, rule2, label + ": delta_a " + _fmt(delta) + " mm above the recommended [0.10, 0.40] band.")

        # MECH-GEAR-03: face width + axial retention + play.
        rule3 = "MECH-GEAR-03"
        fw = _num(pair, "face_width_mm", label, rule3, failures, strictly_positive=True)
        if fw is not None and m is not None:
            fw_min = max(FACE_WIDTH_ABS_MIN_MM, 3.0 * m)
            rep["face_width_min_mm"] = round(fw_min, 4)
            if fw < fw_min - EPS:
                _fail(failures, rule3, label + ": face width " + _fmt(fw, 2) + " mm < max(4.0, 3.0*m) = " + _fmt(fw_min, 2) + " mm.")
        retention = pair.get("axial_retention")
        retention_ok = retention is True or (
            isinstance(retention, str) and retention.strip().lower() not in ("", "none", "false", "no")
        )
        rep["axial_retention"] = retention if isinstance(retention, (bool, str)) else None
        if not retention_ok:
            _fail(failures, rule3, label + ": axial_retention not declared; gears will walk off the mesh.", "E1_datasheet")
        play = _num(pair, "axial_play_mm", label, rule3, failures, minimum=0.0)
        if play is not None:
            if play < AXIAL_PLAY_BAND[0] - EPS or play > AXIAL_PLAY_BAND[1] + EPS:
                _fail(
                    failures, rule3,
                    label + ": axial play " + _fmt(play, 2) + " mm outside [0.20, 0.60] mm.",
                )

        # MECH-GEAR-05: ratio + material pairing.
        rule5 = "MECH-GEAR-05"
        if z1 is not None and z2 is not None and min(z1, z2) > 0:
            ratio = max(z1, z2) / min(z1, z2)
            rep["ratio_magnitude"] = round(ratio, 4)
            if ratio > RATIO_MAX + EPS:
                _fail(
                    failures, rule5,
                    label + ": single-stage ratio " + _fmt(ratio, 2) + " > 6.0; use two stages or a worm drive.",
                )
        pinion_mat = pair.get("pinion_material")
        gear_mat = pair.get("gear_material")
        pinion_norm = pinion_mat.strip().lower() if isinstance(pinion_mat, str) else ""
        gear_norm = gear_mat.strip().lower() if isinstance(gear_mat, str) else ""
        rep["pinion_material"] = pinion_norm or None
        rep["gear_material"] = gear_norm or None
        if not pinion_norm or not gear_norm:
            _fail(failures, rule5, label + ": pinion_material/gear_material missing; impact pairing cannot be verified.", "E1_datasheet")
        else:
            metal_pinion = any(tok in pinion_norm for tok in METAL_TOKENS)
            pla_gear = "pla" in gear_norm
            if metal_pinion and pla_gear:
                rim = _as_float(pair.get("gear_rim_wall_mm"))
                if rim is None:
                    _warn(
                        warnings, rule5,
                        label + ": metal pinion meshing a PLA gear without gear_rim_wall_mm declared; "
                        "cannot verify the >= 4.0 mm rim requirement for high-impact mesh.",
                    )
                elif rim < PLA_IMPACT_RIM_MIN_MM - EPS:
                    _fail(
                        failures, rule5,
                        label + ": metal pinion drives a thin-wall PLA gear (rim " + _fmt(rim, 2)
                        + " mm < 4.0 mm); high-impact mesh will strip printed teeth.",
                    )
    return reports


def _check_bearings(
    bearings: list[Any],
    failures: list[str],
    warnings: list[str],
    evaluated: set[str],
) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    rule = "MECH-GEAR-04"
    for idx, raw in enumerate(bearings):
        evaluated.add(rule)
        if not isinstance(raw, dict):
            _fail(failures, rule, "bearings_and_shafts[" + str(idx) + "] is not an object.", "E1_datasheet")
            continue
        item = raw
        label = _name(item, "bearings_and_shafts[" + str(idx) + "]")
        rep: dict[str, Any] = {"name": label}
        reports.append(rep)
        fit = str(item.get("fit_type", "")).lower()
        rep["fit_type"] = fit or None
        nominal = _num(item, "nominal_d_mm", label, rule, failures, strictly_positive=True)
        hole = _num(item, "hole_d_mm", label, rule, failures, strictly_positive=True)
        if fit == "fdm_shaft_slide":
            if nominal is not None and hole is not None:
                clearance = hole - nominal
                rep["diametral_clearance_mm"] = round(clearance, 5)
                if clearance < SLIDE_CLEARANCE_BAND[0] - EPS:
                    _fail(
                        failures, rule,
                        label + ": slide-fit diametral clearance " + _fmt(clearance)
                        + " mm < 0.20 mm (0.10 mm per side); FDM hole will seize on the shaft.",
                    )
                elif clearance > SLIDE_CLEARANCE_BAND[1] + EPS:
                    _fail(
                        failures, rule,
                        label + ": slide-fit diametral clearance " + _fmt(clearance)
                        + " mm > 0.40 mm (0.20 mm per side); shaft will wobble.",
                    )
        elif fit == "bearing_press":
            wall = _num(item, "housing_wall_mm", label, rule, failures, strictly_positive=True)
            if wall is not None and wall < SEAT_WALL_MIN_MM - EPS:
                _fail(failures, rule, label + ": bearing seat wall " + _fmt(wall, 2) + " mm < 2.4 mm; press fit can split the seat.")
            if nominal is not None and hole is not None:
                allowance = nominal - hole
                rep["press_allowance_mm"] = round(allowance, 5)
                if allowance < PRESS_ALLOWANCE_BAND[0] - EPS:
                    _fail(
                        failures, rule,
                        label + ": press allowance " + _fmt(allowance)
                        + " mm < 0.05 mm; bearing outer ring will spin or fall out.",
                    )
                elif allowance > PRESS_ALLOWANCE_BAND[1] + EPS:
                    _fail(
                        failures, rule,
                        label + ": press allowance " + _fmt(allowance)
                        + " mm > 0.25 mm; insertion will crack the FDM housing.",
                    )
        else:
            _fail(failures, rule, label + ".fit_type must be fdm_shaft_slide/bearing_press.", "E1_datasheet")
    return reports


def _check_linkages(
    linkages: list[Any],
    failures: list[str],
    warnings: list[str],
    evaluated: set[str],
) -> list[dict[str, Any]]:
    reports: list[dict[str, Any]] = []
    rule = "MECH-SWEEP-03"
    for idx, raw in enumerate(linkages):
        evaluated.add(rule)
        if not isinstance(raw, dict):
            _fail(failures, rule, "linkages[" + str(idx) + "] is not an object.", "E1_datasheet")
            continue
        link = raw
        label = _name(link, "linkages[" + str(idx) + "]")
        rep: dict[str, Any] = {"name": label}
        reports.append(rep)
        ltype = str(link.get("type", "")).lower()
        if ltype != "four_bar":
            _fail(failures, rule, label + ".type must be four_bar (only analytic type supported).", "E1_datasheet")
            continue
        d = _num(link, "ground_mm", label, rule, failures, strictly_positive=True)
        a = _num(link, "crank_mm", label, rule, failures, strictly_positive=True)
        b = _num(link, "coupler_mm", label, rule, failures, strictly_positive=True)
        c = _num(link, "rocker_mm", label, rule, failures, strictly_positive=True)
        lo = _num(link, "crank_min_deg", label, rule, failures)
        hi = _num(link, "crank_max_deg", label, rule, failures)
        if lo is not None and hi is not None and hi <= lo:
            _fail(failures, rule, label + ": crank_max_deg must be > crank_min_deg.", "E1_datasheet")
            continue
        if None in (d, a, b, c, lo, hi):
            continue
        sweep = _four_bar_sweep(d, a, b, c, lo, hi)
        rep.update(sweep)
        if not sweep["closure_ok"]:
            _fail(
                failures, rule,
                label + ": four-bar loop cannot close at " + str(sweep["unreachable_count"])
                + " sampled crank angle(s), e.g. " + str(sweep["unreachable_crank_deg"][:3])
                + " deg (triangle condition |b-c| <= s <= b+c violated).",
            )
        mu_min = sweep["min_transmission_angle_deg"]
        if mu_min is not None:
            if mu_min < MU_FAIL_DEG - EPS:
                _fail(
                    failures, rule,
                    label + ": min transmission angle " + _fmt(mu_min, 2)
                    + " deg < 25.0 deg; mechanism enters dead-point lock and the servo will snap links.",
                )
            elif mu_min < MU_MIN_DEG - EPS:
                _warn(
                    warnings, rule,
                    label + ": min transmission angle " + _fmt(mu_min, 2) + " deg below the 30.0 deg red line.",
                )
    return reports


def _check_sweeps_and_cables(
    sweeps: dict[str, Any],
    failures: list[str],
    warnings: list[str],
    evaluated: set[str],
) -> dict[str, Any]:
    # MECH-SWEEP-02: envelope clearance.
    rule2 = "MECH-SWEEP-02"
    evaluated.add(rule2)
    clearance = _num(sweeps, "min_sweep_clearance_mm", "sweeps_and_cables", rule2, failures)
    if clearance is not None:
        if clearance < SWEEP_CLEARANCE_FAIL_MM - EPS:
            _fail(
                failures, rule2,
                "min sweep clearance " + _fmt(clearance, 2) + " mm < 1.0 mm; moving parts will collide.",
            )
        elif clearance < SWEEP_CLEARANCE_MIN_MM - EPS:
            _warn(
                warnings, rule2,
                "min sweep clearance " + _fmt(clearance, 2) + " mm in [1.0, 1.5); FDM tolerance stack-up may close the gap.",
            )

    # MECH-SWEEP-05: cable passages.
    rule5 = "MECH-SWEEP-05"
    passages = sweeps.get("cable_passages")
    cable_reports: list[dict[str, Any]] = []
    if passages is None:
        _warn(warnings, rule5, "sweeps_and_cables.cable_passages not declared; declare [] if no cable crosses a rotating joint.", "E1_datasheet")
    elif not isinstance(passages, list):
        _fail(failures, rule5, "sweeps_and_cables.cable_passages must be a list.", "E1_datasheet")
    else:
        for idx, raw in enumerate(passages):
            evaluated.add(rule5)
            if not isinstance(raw, dict):
                _fail(failures, rule5, "cable_passages[" + str(idx) + "] is not an object.", "E1_datasheet")
                continue
            cable = raw
            label = _name(cable, "cable_passages[" + str(idx) + "]")
            rep: dict[str, Any] = {"name": label}
            cable_reports.append(rep)
            slip = _bool(cable, "slip_ring", label, rule5, failures)
            rotation = _num(cable, "max_rotation_deg", label, rule5, failures, minimum=0.0)
            slack = _num(cable, "slack_mm", label, rule5, failures, minimum=0.0)
            bend = _num(cable, "min_bend_radius_mm", label, rule5, failures, strictly_positive=True)
            if rotation is not None and slip is False and rotation > CABLE_ROTATION_MAX_DEG + EPS:
                _fail(
                    failures, rule5,
                    label + ": max rotation " + _fmt(rotation, 1)
                    + " deg > 270 deg without a slip ring; the harness will twist off.",
                )
            if slack is not None and slack < CABLE_SLACK_MIN_MM - EPS:
                _fail(failures, rule5, label + ": cable slack " + _fmt(slack, 1) + " mm < 15.0 mm.")
            if bend is not None and bend < CABLE_BEND_MIN_MM - EPS:
                _fail(failures, rule5, label + ": min bend radius " + _fmt(bend, 1) + " mm < 8.0 mm.")
            rep["rotation_ok"] = None if rotation is None or slip is None else (slip is True or rotation <= CABLE_ROTATION_MAX_DEG + EPS)
            rep["slack_ok"] = None if slack is None else slack >= CABLE_SLACK_MIN_MM - EPS
            rep["bend_ok"] = None if bend is None else bend >= CABLE_BEND_MIN_MM - EPS
    return {"min_sweep_clearance_mm": clearance, "cable_passages": cable_reports}


# ---------------------------------------------------------------------------
# Top-level entry
# ---------------------------------------------------------------------------


def check_mech_spec(spec: Any) -> dict[str, Any]:
    failures: list[str] = []
    warnings: list[str] = []
    evaluated: set[str] = set()
    metrics: dict[str, Any] = {}

    if not isinstance(spec, dict):
        _fail(failures, "MECH-TORQ-01", "mech-spec root must be a JSON object.", "E1_datasheet")
        return _report(failures, warnings, metrics, evaluated)

    power_rail = spec.get("power_rail")
    if not isinstance(power_rail, dict):
        _fail(failures, "MECH-TORQ-02", "power_rail section is missing or not an object.", "E1_datasheet")
        power_rail = {}

    actuators = spec.get("actuators")
    if not isinstance(actuators, list) or not actuators:
        _fail(failures, "MECH-TORQ-01", "actuators section is missing or empty; a motion spec needs at least one actuator.", "E1_datasheet")
        actuators = []
    metrics.update(_check_actuators(actuators, power_rail, failures, warnings, evaluated))

    gear_pairs = spec.get("gear_pairs")
    if gear_pairs is None:
        _warn(warnings, "MECH-GEAR-01", "gear_pairs not declared; MECH-GEAR-01/02/03/05 not evaluated (declare [] if not applicable).", "E1_datasheet")
        metrics["gear_pairs"] = []
    elif not isinstance(gear_pairs, list):
        _fail(failures, "MECH-GEAR-01", "gear_pairs must be a list.", "E1_datasheet")
        metrics["gear_pairs"] = []
    else:
        metrics["gear_pairs"] = _check_gears(gear_pairs, failures, warnings, evaluated)

    bearings = spec.get("bearings_and_shafts")
    if bearings is None:
        _warn(warnings, "MECH-GEAR-04", "bearings_and_shafts not declared; MECH-GEAR-04 not evaluated (declare [] if not applicable).", "E1_datasheet")
        metrics["bearings_and_shafts"] = []
    elif not isinstance(bearings, list):
        _fail(failures, "MECH-GEAR-04", "bearings_and_shafts must be a list.", "E1_datasheet")
        metrics["bearings_and_shafts"] = []
    else:
        metrics["bearings_and_shafts"] = _check_bearings(bearings, failures, warnings, evaluated)

    linkages = spec.get("linkages")
    if linkages is None:
        _warn(warnings, "MECH-SWEEP-03", "linkages not declared; MECH-SWEEP-03 not evaluated (declare [] if not applicable).", "E1_datasheet")
        metrics["linkages"] = []
    elif not isinstance(linkages, list):
        _fail(failures, "MECH-SWEEP-03", "linkages must be a list.", "E1_datasheet")
        metrics["linkages"] = []
    else:
        metrics["linkages"] = _check_linkages(linkages, failures, warnings, evaluated)

    sweeps = spec.get("sweeps_and_cables")
    if not isinstance(sweeps, dict):
        _fail(failures, "MECH-SWEEP-02", "sweeps_and_cables section is missing or not an object.", "E1_datasheet")
        sweeps = {}
    metrics["sweeps_and_cables"] = _check_sweeps_and_cables(sweeps, failures, warnings, evaluated)

    return _report(failures, warnings, metrics, evaluated)


def _report(
    failures: list[str],
    warnings: list[str],
    metrics: dict[str, Any],
    evaluated: set[str],
) -> dict[str, Any]:
    metrics["rules_evaluated"] = [rid for rid in ALL_RULES if rid in evaluated]
    metrics["rules_not_evaluated"] = [rid for rid in ALL_RULES if rid not in evaluated]
    return {
        "status": "FAIL" if failures else ("WARN" if warnings else "PASS"),
        "failure_count": len(failures),
        "warning_count": len(warnings),
        "failures": failures,
        "warnings": warnings,
        "metrics": metrics,
    }


# Friendly aliases for repository callers and gate runners.
run_mech_gate = check_mech_spec
evaluate_spec = check_mech_spec


def _input_error_report(message: str) -> dict[str, Any]:
    failure = "MECH-TORQ-01 [FAIL] [E1_datasheet]: " + message
    return {
        "status": "FAIL",
        "failure_count": 1,
        "warning_count": 0,
        "failures": [failure],
        "warnings": [],
        "metrics": {},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-dependency motion-mechanism safety gate")
    parser.add_argument("spec", type=Path, help="Path to mech-spec.json")
    parser.add_argument("--out", type=Path, default=None, help="Also write the standard JSON report to this path")
    args = parser.parse_args(argv)

    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report = _input_error_report("Cannot read/parse mech specification '" + str(args.spec) + "': " + str(exc))
    else:
        report = check_mech_spec(spec)

    if args.out is not None:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            report = _input_error_report("Cannot write report '" + str(args.out) + "': " + str(exc))

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["failure_count"] else 0


if __name__ == "__main__":
    sys.exit(main())