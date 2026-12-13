#!/usr/bin/env python3
"""Zero-dependency power-path, lithium-battery and enclosure safety gate.

Public rule mapping (power-battery Wave 1):
  PWR-SAFE-01  Charge/load-sharing topology
  PWR-SAFE-02  Reverse-polarity protection
  PWR-SAFE-03  Over-current protection
  PWR-SAFE-04  UVLO hysteresis
  PWR-SAFE-05  Multi-cell BMS / battery input validity
  PWR-SAFE-06  Regulator input/output topology
  PWR-THERM-01 Harness voltage drop and ampacity
  PWR-THERM-02 LDO dissipation and temperature rise
  PWR-THERM-03 PLA proximity / thermal separation
  PWR-MECH-01  Fastener-to-battery true 3D clearance
  PWR-MECH-02  Pouch-cell chamber fit and expansion allowance
  PWR-MECH-03  18650 holder retention / anti-reverse declaration
  PWR-MECH-04  Cable strain relief and outlet fillet
  PWR-BOM-01   Current rating margin
  PWR-BOM-02   Connector polarity declaration

Usage:
    python3 power_gate.py <power-spec.json> [--out report.json]

All calculations use mm, V, A, mA, W and degrees C. Missing or malformed
safety-critical inputs produce explicit FAIL/WARN findings; no exception is
silently converted into a PASS.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any, Iterable


CURRENT_MARGIN = 1.25
MAX_HARNESS_DROP_PCT = 3.0
MAX_LDO_RISE_C = 45.0
MIN_UVLO_HYSTERESIS_V = 0.15
MIN_FASTENER_CLEARANCE_MM = 3.0
MIN_POUCH_EXPANSION_PCT = 10.0
MIN_EXIT_FILLET_MM = 1.5
MIN_PLA_CLEARANCE_MM = 5.0
EPS = 1e-9

# 20 deg C copper resistance and deliberately conservative short/bundled
# prototype-harness ampacities. Resistance is a physical wire property; the
# ampacity values are gate limits, not a claim of datasheet certification.
AWG_TABLE: dict[int, dict[str, float]] = {
    14: {"ohm_per_km": 8.286, "ampacity_a": 15.0},
    15: {"ohm_per_km": 10.45, "ampacity_a": 13.5},
    16: {"ohm_per_km": 13.17, "ampacity_a": 10.0},
    17: {"ohm_per_km": 16.61, "ampacity_a": 9.0},
    18: {"ohm_per_km": 20.95, "ampacity_a": 7.0},
    19: {"ohm_per_km": 26.42, "ampacity_a": 6.0},
    20: {"ohm_per_km": 33.31, "ampacity_a": 5.0},
    21: {"ohm_per_km": 42.00, "ampacity_a": 4.0},
    22: {"ohm_per_km": 52.96, "ampacity_a": 3.0},
    23: {"ohm_per_km": 66.79, "ampacity_a": 2.5},
    24: {"ohm_per_km": 84.22, "ampacity_a": 2.0},
    25: {"ohm_per_km": 106.2, "ampacity_a": 1.5},
    26: {"ohm_per_km": 133.9, "ampacity_a": 1.0},
    27: {"ohm_per_km": 168.9, "ampacity_a": 0.75},
    28: {"ohm_per_km": 212.9, "ampacity_a": 0.5},
}

CHEMISTRIES = {"lipo", "lihv", "18650", "none"}
POUCH_CHEMISTRIES = {"lipo", "lihv"}
NOMINAL_CELL_V = {"lipo": 3.7, "lihv": 3.8, "18650": 3.6}
INPUT_SOURCES = {"usb_5v", "usb_pd", "solar", "dc_jack"}
REGULATORS = {"ldo", "buck", "boost"}


def _fail(failures: list[str], rule: str, message: str, evidence: str = "E2_calc") -> None:
    failures.append(f"{rule} [FAIL] [{evidence}]: {message}")


def _warn(warnings: list[str], rule: str, message: str, evidence: str = "E2_calc") -> None:
    warnings.append(f"{rule} [WARN] [{evidence}]: {message}")


def _value(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping:
            return mapping[key]
    return None


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _number(
    mapping: dict[str, Any],
    keys: str | Iterable[str],
    label: str,
    rule: str,
    failures: list[str],
    *,
    minimum: float | None = None,
    strictly_positive: bool = False,
) -> float | None:
    key_tuple = (keys,) if isinstance(keys, str) else tuple(keys)
    value = _value(mapping, *key_tuple)
    number = _as_float(value)
    if number is None:
        _fail(failures, rule, f"{label} is missing or is not a finite number.", "E1_datasheet")
        return None
    if strictly_positive and number <= 0.0:
        _fail(failures, rule, f"{label} must be > 0; got {number}.", "E1_datasheet")
        return None
    if minimum is not None and number < minimum - EPS:
        _fail(failures, rule, f"{label} must be >= {minimum}; got {number}.", "E1_datasheet")
        return None
    return number


def _text(
    mapping: dict[str, Any],
    keys: str | Iterable[str],
    label: str,
    rule: str,
    failures: list[str],
) -> str | None:
    key_tuple = (keys,) if isinstance(keys, str) else tuple(keys)
    value = _value(mapping, *key_tuple)
    if not isinstance(value, str) or not value.strip():
        _fail(failures, rule, f"{label} is missing or empty.", "E1_datasheet")
        return None
    return value.strip()


def _boolean(
    mapping: dict[str, Any],
    keys: str | Iterable[str],
    label: str,
    rule: str,
    failures: list[str],
) -> bool | None:
    key_tuple = (keys,) if isinstance(keys, str) else tuple(keys)
    value = _value(mapping, *key_tuple)
    if not isinstance(value, bool):
        _fail(failures, rule, f"{label} must be an explicit JSON boolean.", "E1_datasheet")
        return None
    return value


def _vector(
    mapping: dict[str, Any],
    key: str,
    label: str,
    length: int,
    rule: str,
    failures: list[str],
    *,
    positive: bool = False,
) -> list[float] | None:
    value = mapping.get(key)
    if not isinstance(value, (list, tuple)) or len(value) != length:
        _fail(failures, rule, f"{label} must be a {length}-element numeric array.", "E3_measured")
        return None
    result: list[float] = []
    for item in value:
        number = _as_float(item)
        if number is None:
            _fail(failures, rule, f"{label} contains a non-finite/non-numeric value.", "E3_measured")
            return None
        result.append(number)
    if positive and any(item <= 0.0 for item in result):
        _fail(failures, rule, f"{label} entries must all be > 0; got {result}.", "E3_measured")
        return None
    return result


def _section(
    spec: dict[str, Any],
    key: str,
    rule: str,
    failures: list[str],
    *,
    array: bool = False,
) -> Any:
    value = spec.get(key)
    expected = list if array else dict
    if not isinstance(value, expected):
        _fail(failures, rule, f"Top-level '{key}' must be a JSON {'array' if array else 'object'}.", "E1_datasheet")
        return None
    return value


def _integer(value: float | None) -> int | None:
    if value is None or abs(value - round(value)) > EPS:
        return None
    return int(round(value))


def cylinder_to_aabb_distance_mm(
    center_xy: list[float] | tuple[float, float],
    z_min: float,
    z_max: float,
    radius_mm: float,
    box_min: list[float] | tuple[float, float, float],
    box_max: list[float] | tuple[float, float, float],
) -> float:
    """Exact minimum distance between a finite Z cylinder and an AABB.

    A finite cylinder is the Cartesian product of an XY disk and a Z interval.
    Therefore its distance to the box is the hypotenuse of (1) the 2D distance
    from the disk to the box's XY rectangle and (2) the Z interval gap. This
    covers radial, axial and corner/edge approaches without sampling.
    """
    cx, cy = center_xy
    dx = max(box_min[0] - cx, 0.0, cx - box_max[0])
    dy = max(box_min[1] - cy, 0.0, cy - box_max[1])
    disk_gap = max(0.0, math.hypot(dx, dy) - radius_mm)
    z_gap = max(box_min[2] - z_max, 0.0, z_min - box_max[2])
    return math.hypot(disk_gap, z_gap)


def _check_rails(
    rails: list[Any] | None,
    failures: list[str],
    warnings: list[str],
) -> tuple[list[dict[str, Any]], float, list[float]]:
    reports: list[dict[str, Any]] = []
    peak_currents_a: list[float] = []
    input_voltages: list[float] = []
    if rails is None:
        return reports, 0.0, input_voltages
    if not rails:
        _fail(failures, "PWR-BOM-01", "'rails' is empty; at least one declared load rail is required.", "E1_datasheet")
        return reports, 0.0, input_voltages

    for index, raw_rail in enumerate(rails):
        label = f"rails[{index}]"
        if not isinstance(raw_rail, dict):
            _fail(failures, "PWR-BOM-01", f"{label} must be an object.", "E1_datasheet")
            continue
        rail = raw_rail
        name_value = rail.get("name", label)
        name = str(name_value) if isinstance(name_value, (str, int)) else label
        label = f"{label} ({name})"

        vin = _number(rail, ("vin_v", "input_v", "input_voltage_v"), f"{label} input voltage", "PWR-SAFE-06", failures, strictly_positive=True)
        vout = _number(rail, ("vout_v", "output_v", "output_voltage_v"), f"{label} output voltage", "PWR-SAFE-06", failures, strictly_positive=True)
        i_typ = _number(rail, "i_typ_ma", f"{label}.i_typ_ma", "PWR-BOM-01", failures, minimum=0.0)
        i_peak = _number(rail, "i_peak_ma", f"{label}.i_peak_ma", "PWR-BOM-01", failures, strictly_positive=True)
        rated = _number(rail, "rated_ma", f"{label}.rated_ma", "PWR-BOM-01", failures, strictly_positive=True)
        regulator = _text(rail, ("regulator_type", "regulator", "type"), f"{label} regulator type", "PWR-SAFE-06", failures)
        if regulator is not None:
            regulator = regulator.lower()
            if regulator not in REGULATORS:
                _fail(failures, "PWR-SAFE-06", f"{label} regulator '{regulator}' is not one of {sorted(REGULATORS)}.", "E1_datasheet")

        if i_peak is not None:
            peak_currents_a.append(i_peak / 1000.0)
        if vin is not None:
            input_voltages.append(vin)
        if i_typ is not None and i_peak is not None and i_typ > i_peak + EPS:
            _fail(failures, "PWR-BOM-01", f"{label} steady current {i_typ:.3f} mA exceeds peak current {i_peak:.3f} mA.", "E1_datasheet")

        required_rated = CURRENT_MARGIN * i_peak if i_peak is not None else None
        if rated is not None and required_rated is not None and rated + EPS < required_rated:
            _fail(
                failures,
                "PWR-BOM-01",
                f"{label} rated current {rated:.3f} mA < 1.25x peak {required_rated:.3f} mA.",
            )

        if vin is not None and vout is not None and regulator in REGULATORS:
            if regulator == "ldo" and vin <= vout + EPS:
                _fail(failures, "PWR-SAFE-06", f"{label} LDO requires Vin > Vout; got {vin:.3f} V -> {vout:.3f} V.", "E1_datasheet")
            elif regulator == "buck" and vin < vout - EPS:
                _fail(failures, "PWR-SAFE-06", f"{label} buck requires Vin >= Vout; got {vin:.3f} V -> {vout:.3f} V.", "E1_datasheet")
            elif regulator == "boost" and vin > vout + EPS:
                _fail(failures, "PWR-SAFE-06", f"{label} boost requires Vin <= Vout; got {vin:.3f} V -> {vout:.3f} V.", "E1_datasheet")

        report: dict[str, Any] = {
            "index": index,
            "name": name,
            "vin_v": vin,
            "vout_v": vout,
            "i_typ_ma": i_typ,
            "i_peak_ma": i_peak,
            "rated_ma": rated,
            "required_rated_ma": round(required_rated, 6) if required_rated is not None else None,
            "regulator_type": regulator,
        }

        if regulator == "ldo":
            theta = _number(rail, "theta_ja_c_per_w", f"{label}.theta_ja_c_per_w", "PWR-THERM-02", failures, strictly_positive=True)
            if vin is not None and vout is not None and i_typ is not None and theta is not None and vin > vout:
                power_w = (vin - vout) * i_typ / 1000.0
                rise_c = power_w * theta
                report["ldo_power_w"] = round(power_w, 6)
                report["ldo_temp_rise_c"] = round(rise_c, 6)
                if rise_c > MAX_LDO_RISE_C + EPS:
                    _fail(
                        failures,
                        "PWR-THERM-02",
                        f"{label} LDO dissipates {power_w:.3f} W; estimated rise {rise_c:.2f} C > {MAX_LDO_RISE_C:.1f} C.",
                    )

        # PLA proximity is an explicit input requirement whenever thermal
        # separation is to be judged. Silence is not treated as separation.
        proximity_keys = ("near_pla", "adjacent_material", "housing_material", "pla_clearance_mm", "distance_to_pla_mm")
        if not any(key in rail for key in proximity_keys):
            _warn(warnings, "PWR-THERM-03", f"{label} has no PLA proximity/material declaration; thermal separation is unverified.", "E1_datasheet")
        else:
            near_pla = rail.get("near_pla") is True
            material_value = _value(rail, "adjacent_material", "housing_material")
            material = material_value.strip().lower() if isinstance(material_value, str) else ""
            clearance_raw = _value(rail, "pla_clearance_mm", "distance_to_pla_mm")
            clearance = _as_float(clearance_raw) if clearance_raw is not None else None
            if clearance_raw is not None and (clearance is None or clearance < 0.0):
                _warn(warnings, "PWR-THERM-03", f"{label} PLA clearance is invalid; proximity cannot be verified.", "E3_measured")
                clearance = None
            report["pla_clearance_mm"] = clearance
            if clearance is not None:
                if clearance < MIN_PLA_CLEARANCE_MM - EPS:
                    _warn(warnings, "PWR-THERM-03", f"{label} is {clearance:.2f} mm from PLA < {MIN_PLA_CLEARANCE_MM:.1f} mm thermal separation guide.", "E3_measured")
            elif near_pla or material == "pla":
                _warn(warnings, "PWR-THERM-03", f"{label} is adjacent to PLA without a verified >= {MIN_PLA_CLEARANCE_MM:.1f} mm gap.", "E1_datasheet")

        reports.append(report)

    return reports, sum(peak_currents_a), input_voltages


def _supply_reference_v(
    harness: dict[str, Any],
    power_path: dict[str, Any],
    source: str | None,
    rail_input_voltages: list[float],
    battery: dict[str, Any],
    failures: list[str],
    warnings: list[str],
) -> tuple[float | None, str]:
    if any(key in harness for key in ("voltage_v", "bus_v", "supply_v")):
        value = _number(harness, ("voltage_v", "bus_v", "supply_v"), "harness supply voltage", "PWR-THERM-01", failures, strictly_positive=True)
        return value, "harness"
    if any(key in power_path for key in ("input_voltage_v", "bus_v")):
        value = _number(power_path, ("input_voltage_v", "bus_v"), "power_path input voltage", "PWR-THERM-01", failures, strictly_positive=True)
        return value, "power_path"
    if source == "usb_5v":
        return 5.0, "usb_5v"
    if rail_input_voltages:
        return min(rail_input_voltages), "minimum rail input (conservative)"
    chemistry = battery.get("chemistry")
    cells = battery.get("cells_s")
    if chemistry in NOMINAL_CELL_V and isinstance(cells, int) and cells > 0:
        return cells * NOMINAL_CELL_V[chemistry], "nominal battery pack"
    _warn(warnings, "PWR-THERM-01", "No supply-voltage reference is available; the 3% voltage-drop check is indeterminate.", "E1_datasheet")
    return None, "unavailable"


def _check_strain_relief(
    harness: dict[str, Any],
    failures: list[str],
    warnings: list[str],
) -> dict[str, Any]:
    relief = harness.get("strain_relief")
    relief_type: str | None = None
    radius_raw = _value(harness, "exit_fillet_r_mm", "exit_radius_mm")
    enabled: bool | None = None
    if isinstance(relief, dict):
        enabled = relief.get("enabled", True) if isinstance(relief.get("enabled", True), bool) else None
        raw_type = _value(relief, "type", "kind")
        relief_type = raw_type.strip() if isinstance(raw_type, str) and raw_type.strip() else None
        if radius_raw is None:
            radius_raw = _value(relief, "exit_fillet_r_mm", "exit_radius_mm")
    elif isinstance(relief, bool):
        enabled = relief
    elif isinstance(relief, str) and relief.strip():
        enabled = True
        relief_type = relief.strip()

    if relief is None:
        _warn(warnings, "PWR-MECH-04", "harness.strain_relief is missing; cable pull/strain control is unverified.", "E1_datasheet")
    elif enabled is not True:
        _fail(failures, "PWR-MECH-04", "A defined, enabled strain-relief feature is required for the main power harness.", "E1_datasheet")
    elif relief_type is None:
        _warn(warnings, "PWR-MECH-04", "Strain relief is enabled but its geometry/type is not declared.", "E1_datasheet")

    radius = _as_float(radius_raw) if radius_raw is not None else None
    if radius_raw is None:
        _warn(warnings, "PWR-MECH-04", "Cable exit fillet radius is missing; the R >= 1.5 mm requirement is unverified.", "E1_datasheet")
    elif radius is None:
        _fail(failures, "PWR-MECH-04", "Cable exit fillet radius must be a finite number.", "E1_datasheet")
    elif radius < MIN_EXIT_FILLET_MM - EPS:
        _fail(failures, "PWR-MECH-04", f"Cable exit fillet R{radius:.3f} mm < R{MIN_EXIT_FILLET_MM:.1f} mm minimum.", "E3_measured")

    return {
        "declared": relief is not None,
        "enabled": enabled,
        "type": relief_type,
        "exit_fillet_r_mm": radius,
    }


def _check_harness(
    harness: dict[str, Any] | None,
    power_path: dict[str, Any],
    source: str | None,
    rail_input_voltages: list[float],
    battery: dict[str, Any],
    failures: list[str],
    warnings: list[str],
) -> tuple[dict[str, Any], float | None]:
    if harness is None:
        return {}, None
    awg_number = _number(harness, "awg", "harness.awg", "PWR-THERM-01", failures, strictly_positive=True)
    awg = _integer(awg_number)
    if awg_number is not None and awg is None:
        _fail(failures, "PWR-THERM-01", f"harness.awg must be an integer from 14 to 28; got {awg_number}.", "E1_datasheet")
    length = _number(harness, "length_mm", "harness.length_mm", "PWR-THERM-01", failures, strictly_positive=True)
    peak_a = _number(harness, "i_peak_a", "harness.i_peak_a", "PWR-THERM-01", failures, strictly_positive=True)
    connector_type = _text(harness, ("connector_type", "connector", "type"), "harness connector type", "PWR-BOM-02", failures)
    connector_rating = _number(
        harness,
        ("connector_rated_a", "connector_rating_a", "rated_a", "rated_current_a"),
        "harness connector current rating",
        "PWR-BOM-01",
        failures,
        strictly_positive=True,
    )

    report: dict[str, Any] = {
        "awg": awg,
        "length_mm": length,
        "i_peak_a": peak_a,
        "connector_type": connector_type,
        "connector_rated_a": connector_rating,
    }

    if awg is not None and awg not in AWG_TABLE:
        _fail(failures, "PWR-THERM-01", f"AWG {awg} is outside the built-in 14-28 AWG copper table.", "E1_datasheet")
    if awg in AWG_TABLE and length is not None and peak_a is not None:
        wire = AWG_TABLE[awg]
        loop_resistance = 2.0 * (length / 1_000_000.0) * wire["ohm_per_km"]
        drop_v = peak_a * loop_resistance
        reference_v, reference_source = _supply_reference_v(
            harness, power_path, source, rail_input_voltages, battery, failures, warnings
        )
        drop_pct = 100.0 * drop_v / reference_v if reference_v is not None else None
        report.update(
            {
                "copper_ohm_per_km": wire["ohm_per_km"],
                "round_trip_resistance_ohm": round(loop_resistance, 9),
                "voltage_drop_v": round(drop_v, 6),
                "drop_reference_v": reference_v,
                "drop_reference_source": reference_source,
                "voltage_drop_pct": round(drop_pct, 6) if drop_pct is not None else None,
                "ampacity_limit_a": wire["ampacity_a"],
            }
        )
        if drop_pct is not None and drop_pct > MAX_HARNESS_DROP_PCT + EPS:
            _fail(
                failures,
                "PWR-THERM-01",
                f"AWG {awg}, one-way {length:.1f} mm at {peak_a:.3f} A gives {drop_v:.4f} V round-trip drop "
                f"({drop_pct:.3f}% of {reference_v:.3f} V) > {MAX_HARNESS_DROP_PCT:.1f}%.",
            )
        if peak_a > wire["ampacity_a"] + EPS:
            _fail(
                failures,
                "PWR-THERM-01",
                f"AWG {awg} peak current {peak_a:.3f} A exceeds the gate ampacity limit {wire['ampacity_a']:.3f} A.",
            )

    if connector_rating is not None and peak_a is not None:
        required = CURRENT_MARGIN * peak_a
        report["connector_required_rated_a"] = round(required, 6)
        if connector_rating + EPS < required:
            _fail(
                failures,
                "PWR-BOM-01",
                f"Harness connector rating {connector_rating:.3f} A < 1.25x peak {required:.3f} A.",
            )

    polarity = _value(harness, "connector_polarity", "polarity", "pinout")
    if not isinstance(polarity, str) or not polarity.strip() or polarity.strip().lower() in {"unknown", "none", "n/a"}:
        extra = " JST-PH red/black wire order is vendor-dependent and must not be inferred from wire color." if connector_type and "jst" in connector_type.lower() else ""
        _warn(warnings, "PWR-BOM-02", "Harness connector polarity/pinout is not explicitly declared." + extra, "E1_datasheet")
    else:
        report["connector_polarity"] = polarity.strip()

    report["strain_relief"] = _check_strain_relief(harness, failures, warnings)
    return report, peak_a


def _check_power_path(
    power_path: dict[str, Any] | None,
    source: str | None,
    battery: dict[str, Any],
    system_peak_a: float,
    failures: list[str],
    warnings: list[str],
) -> dict[str, Any]:
    if power_path is None:
        return {}
    report: dict[str, Any] = {"input_source": source}
    has_battery = battery.get("chemistry") in NOMINAL_CELL_V

    charger = _text(
        power_path,
        ("charge_ic", "charger_ic", "charging_ic"),
        "power_path charge IC",
        "PWR-SAFE-01",
        failures,
    ) if has_battery else None
    if charger:
        report["charge_ic"] = charger

    load_sharing = _boolean(power_path, "load_sharing", "power_path.load_sharing", "PWR-SAFE-01", failures) if has_battery else None
    simultaneous_raw = _value(
        power_path,
        "allow_load_during_charge",
        "charge_while_discharging",
        "simultaneous_load_and_charge",
        "supports_load_during_charge",
    )
    simultaneous: bool | None = None
    if simultaneous_raw is not None:
        if not isinstance(simultaneous_raw, bool):
            _fail(failures, "PWR-SAFE-01", "Load-during-charge intent must be an explicit JSON boolean.", "E1_datasheet")
        else:
            simultaneous = simultaneous_raw
    if charger and load_sharing is False:
        normalized = charger.lower().replace("-", "").replace("_", "").replace(" ", "")
        if "tp4056" in normalized:
            _fail(
                failures,
                "PWR-SAFE-01",
                "TP4056 has no load sharing: load current can prevent charge termination during simultaneous charge/discharge. "
                "Use a power-path controller or P-MOS + Schottky load-sharing topology.",
                "E1_datasheet",
            )
        elif simultaneous is True:
            _fail(failures, "PWR-SAFE-01", f"{charger} is declared for simultaneous load/charge without load_sharing.", "E1_datasheet")
    report["load_sharing"] = load_sharing
    report["load_during_charge"] = simultaneous

    reverse_raw = _value(power_path, "reverse_polarity_protection", "reverse_protection")
    reverse_ok = reverse_raw is True or (
        isinstance(reverse_raw, str) and bool(reverse_raw.strip()) and reverse_raw.strip().lower() not in {"none", "false", "no", "missing"}
    )
    if not reverse_ok:
        _fail(failures, "PWR-SAFE-02", "No effective reverse-polarity protection mechanism is declared.", "E1_datasheet")
    report["reverse_polarity_protection"] = reverse_raw

    fuse_a = _number(power_path, "fuse_or_ptc_a", "power_path.fuse_or_ptc_a", "PWR-SAFE-03", failures, strictly_positive=True)
    report["fuse_or_ptc_a"] = fuse_a
    if fuse_a is not None and system_peak_a > 0.0 and fuse_a < system_peak_a - EPS:
        _warn(warnings, "PWR-SAFE-03", f"Fuse/PTC rating {fuse_a:.3f} A is below the declared system peak {system_peak_a:.3f} A; nuisance interruption is likely.")

    if has_battery:
        cut = _number(power_path, "uvlo_cut_v", "power_path.uvlo_cut_v", "PWR-SAFE-04", failures, strictly_positive=True)
        recover = _number(power_path, "uvlo_recover_v", "power_path.uvlo_recover_v", "PWR-SAFE-04", failures, strictly_positive=True)
        report["uvlo_cut_v"] = cut
        report["uvlo_recover_v"] = recover
        if cut is not None and recover is not None:
            hysteresis = recover - cut
            report["uvlo_hysteresis_v"] = round(hysteresis, 6)
            if hysteresis < MIN_UVLO_HYSTERESIS_V - EPS:
                _fail(
                    failures,
                    "PWR-SAFE-04",
                    f"UVLO hysteresis recover-cut = {hysteresis:.3f} V < {MIN_UVLO_HYSTERESIS_V:.2f} V minimum.",
                )
    return report


def _check_battery_and_mechanics(
    battery: dict[str, Any] | None,
    fasteners: list[Any] | None,
    system_peak_a: float,
    failures: list[str],
    warnings: list[str],
) -> tuple[dict[str, Any], dict[str, Any]]:
    battery_report: dict[str, Any] = {}
    mechanical_report: dict[str, Any] = {}
    if battery is None:
        return battery_report, mechanical_report

    chemistry = _text(battery, "chemistry", "battery.chemistry", "PWR-SAFE-05", failures)
    if chemistry is not None:
        chemistry = chemistry.lower()
    battery_report["chemistry"] = chemistry
    if chemistry not in CHEMISTRIES:
        if chemistry is not None:
            _fail(failures, "PWR-SAFE-05", f"battery chemistry '{chemistry}' is not one of {sorted(CHEMISTRIES)}.", "E1_datasheet")
        return battery_report, mechanical_report
    if chemistry == "none":
        return battery_report, mechanical_report

    cells_number = _number(battery, "cells_s", "battery.cells_s", "PWR-SAFE-05", failures, strictly_positive=True)
    cells = _integer(cells_number)
    if cells_number is not None and cells is None:
        _fail(failures, "PWR-SAFE-05", f"battery.cells_s must be an integer; got {cells_number}.", "E1_datasheet")
    capacity = _number(battery, "capacity_mah", "battery.capacity_mah", "PWR-BOM-01", failures, strictly_positive=True)
    max_c = _number(battery, "max_c", "battery.max_c", "PWR-BOM-01", failures, strictly_positive=True)
    has_bms = _boolean(battery, "has_bms", "battery.has_bms", "PWR-SAFE-05", failures)
    bbox = _vector(battery, "bbox_mm", "battery.bbox_mm", 3, "PWR-MECH-01", failures, positive=True)
    center = _vector(battery, "center_mm", "battery.center_mm", 3, "PWR-MECH-01", failures)
    chamber = _vector(battery, "chamber_inner_mm", "battery.chamber_inner_mm", 3, "PWR-MECH-02", failures, positive=True)

    battery_report.update(
        {
            "cells_s": cells,
            "capacity_mah": capacity,
            "max_c": max_c,
            "has_bms": has_bms,
            "bbox_mm": bbox,
            "center_mm": center,
            "chamber_inner_mm": chamber,
        }
    )

    if cells is not None and cells >= 2 and has_bms is not True:
        _fail(failures, "PWR-SAFE-05", f"{cells}S lithium pack must have a balancing/protection BMS; has_bms={has_bms}.", "E1_datasheet")

    if capacity is not None and max_c is not None:
        max_discharge_a = capacity / 1000.0 * max_c
        required_a = CURRENT_MARGIN * system_peak_a
        battery_report["max_discharge_a"] = round(max_discharge_a, 6)
        battery_report["system_peak_a"] = round(system_peak_a, 6)
        battery_report["required_discharge_a"] = round(required_a, 6)
        if max_discharge_a + EPS < required_a:
            _fail(
                failures,
                "PWR-BOM-01",
                f"Battery max discharge {max_discharge_a:.3f} A < 1.25x system peak {required_a:.3f} A.",
            )

    if bbox is not None and chamber is not None:
        clearances = [chamber[i] - bbox[i] for i in range(3)]
        battery_report["chamber_clearance_mm"] = [round(value, 6) for value in clearances]
        if clearances[0] < -EPS or clearances[1] < -EPS:
            _fail(failures, "PWR-MECH-02", f"Chamber XY {chamber[:2]} mm does not fit battery XY {bbox[:2]} mm.", "E3_measured")
        if chemistry in POUCH_CHEMISTRIES:
            expansion_pct = 100.0 * clearances[2] / bbox[2]
            battery_report["thickness_expansion_allowance_pct"] = round(expansion_pct, 6)
            if expansion_pct < MIN_POUCH_EXPANSION_PCT - EPS:
                _fail(
                    failures,
                    "PWR-MECH-02",
                    f"Pouch-cell thickness allowance {expansion_pct:.3f}% < {MIN_POUCH_EXPANSION_PCT:.1f}% "
                    f"(cell {bbox[2]:.3f} mm, chamber {chamber[2]:.3f} mm).",
                    "E3_measured",
                )

    if chemistry == "18650":
        retention = _value(battery, "holder_retention", "retention")
        anti_reverse = _value(battery, "anti_reverse", "reverse_insertion_protection")
        if retention is None or anti_reverse is None:
            _warn(warnings, "PWR-MECH-03", "18650 holder retention and reverse-insertion protection must both be explicitly declared.", "E1_datasheet")
        if retention is False:
            _fail(failures, "PWR-MECH-03", "18650 holder has no positive axial retention.", "E1_datasheet")
        if anti_reverse is False:
            _fail(failures, "PWR-MECH-03", "18650 holder has no reverse-insertion protection.", "E1_datasheet")
        battery_report["holder_retention"] = retention
        battery_report["anti_reverse"] = anti_reverse

    if fasteners is not None and bbox is not None and center is not None:
        box_min = [center[i] - bbox[i] / 2.0 for i in range(3)]
        box_max = [center[i] + bbox[i] / 2.0 for i in range(3)]
        mechanical_report["battery_box_min_mm"] = [round(value, 6) for value in box_min]
        mechanical_report["battery_box_max_mm"] = [round(value, 6) for value in box_max]
        distance_reports: list[dict[str, Any]] = []
        for index, fastener in enumerate(fasteners):
            label = f"fasteners[{index}]"
            if not isinstance(fastener, dict):
                _fail(failures, "PWR-MECH-01", f"{label} must be an object.", "E1_datasheet")
                continue
            name = str(fastener.get("name", label))
            center_xy = _vector(fastener, "center_xy", f"{label}.center_xy", 2, "PWR-MECH-01", failures)
            radius = _number(fastener, "radius_mm", f"{label}.radius_mm", "PWR-MECH-01", failures, strictly_positive=True)
            z_min = _number(fastener, "z_min", f"{label}.z_min", "PWR-MECH-01", failures)
            z_max = _number(fastener, "z_max", f"{label}.z_max", "PWR-MECH-01", failures)
            if z_min is not None and z_max is not None and z_max < z_min - EPS:
                _fail(failures, "PWR-MECH-01", f"{name} has z_max < z_min.", "E1_datasheet")
                continue
            if center_xy is None or radius is None or z_min is None or z_max is None:
                continue
            distance = cylinder_to_aabb_distance_mm(center_xy, z_min, z_max, radius, box_min, box_max)
            distance_reports.append({"name": name, "distance_mm": round(distance, 6)})
            if distance < MIN_FASTENER_CLEARANCE_MM - EPS:
                _fail(
                    failures,
                    "PWR-MECH-01",
                    f"Fastener '{name}' true 3D clearance to battery envelope is {distance:.3f} mm < "
                    f"{MIN_FASTENER_CLEARANCE_MM:.1f} mm (cylinder radius {radius:.3f} mm included).",
                    "E3_measured",
                )
        mechanical_report["fasteners"] = distance_reports
        mechanical_report["minimum_fastener_distance_mm"] = (
            round(min(item["distance_mm"] for item in distance_reports), 6) if distance_reports else None
        )

    return battery_report, mechanical_report


def check_power_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a power specification and return the standard JSON report."""
    failures: list[str] = []
    warnings: list[str] = []
    metrics: dict[str, Any] = {
        "thresholds": {
            "current_margin": CURRENT_MARGIN,
            "max_harness_drop_pct": MAX_HARNESS_DROP_PCT,
            "max_ldo_rise_c": MAX_LDO_RISE_C,
            "min_uvlo_hysteresis_v": MIN_UVLO_HYSTERESIS_V,
            "min_fastener_clearance_mm": MIN_FASTENER_CLEARANCE_MM,
            "min_pouch_expansion_pct": MIN_POUCH_EXPANSION_PCT,
            "min_exit_fillet_mm": MIN_EXIT_FILLET_MM,
            "min_pla_clearance_mm": MIN_PLA_CLEARANCE_MM,
        }
    }
    if not isinstance(spec, dict):
        _fail(failures, "PWR-SAFE-01", "Power specification root must be a JSON object.", "E1_datasheet")
        return {
            "status": "FAIL",
            "failure_count": len(failures),
            "warning_count": 0,
            "failures": failures,
            "warnings": warnings,
            "metrics": metrics,
        }

    battery = _section(spec, "battery", "PWR-SAFE-05", failures)
    power_path = _section(spec, "power_path", "PWR-SAFE-01", failures)
    rails = _section(spec, "rails", "PWR-BOM-01", failures, array=True)
    harness = _section(spec, "harness", "PWR-THERM-01", failures)
    fasteners = _section(spec, "fasteners", "PWR-MECH-01", failures, array=True)

    source = _text(
        power_path or {},
        ("input_source", "source", "input"),
        "power_path input source",
        "PWR-SAFE-01",
        failures,
    ) if power_path is not None else None
    if source is not None:
        source = source.lower()
        if source not in INPUT_SOURCES:
            _fail(failures, "PWR-SAFE-01", f"Unknown power input source '{source}'; expected one of {sorted(INPUT_SOURCES)}.", "E1_datasheet")

    rail_reports, rail_peak_sum_a, rail_input_voltages = _check_rails(rails, failures, warnings)

    # Parse enough battery identity data for the harness voltage reference;
    # full validation and all battery findings are emitted below exactly once.
    battery_reference: dict[str, Any] = {}
    if isinstance(battery, dict):
        chemistry = battery.get("chemistry")
        if isinstance(chemistry, str):
            battery_reference["chemistry"] = chemistry.lower()
        cells = _as_float(battery.get("cells_s"))
        if cells is not None and abs(cells - round(cells)) <= EPS:
            battery_reference["cells_s"] = int(round(cells))

    harness_report, harness_peak_a = _check_harness(
        harness,
        power_path or {},
        source,
        rail_input_voltages,
        battery_reference,
        failures,
        warnings,
    )
    rail_input_peak_est_a = 0.0
    for r_rep in rail_reports:
        vin_v = r_rep.get("vin_v")
        vout_v = r_rep.get("vout_v")
        i_peak_ma = r_rep.get("i_peak_ma")
        reg_type = str(r_rep.get("regulator_type", "")).lower()
        if vin_v and vout_v and i_peak_ma is not None and vin_v > EPS and vout_v > 0.0 and i_peak_ma >= 0.0:
            i_out_a = i_peak_ma / 1000.0
            if reg_type == "ldo":
                i_in_a = i_out_a
            else:
                eta = r_rep.get("efficiency")
                eta_val = float(eta) if isinstance(eta, (int, float)) and 0.3 <= float(eta) <= 1.0 else 0.85
                i_in_a = (vout_v * i_out_a) / (vin_v * eta_val)
            r_rep["estimated_input_peak_a"] = round(i_in_a, 6)
            rail_input_peak_est_a += i_in_a

    if harness_peak_a is not None and rail_input_peak_est_a > 0.0 and harness_peak_a < rail_input_peak_est_a - 0.05:
        _fail(
            failures,
            "PWR-BOM-01",
            (
                f"Declared harness peak current {harness_peak_a:.3f} A is below power-conservation "
                f"input-current estimate {rail_input_peak_est_a:.3f} A across rails "
                f"(accounting for converter Vin/Vout and efficiency); harness/battery peak load is under-reported."
            ),
            "E2_calc",
        )

    system_peak_a = max(rail_peak_sum_a, rail_input_peak_est_a, harness_peak_a or 0.0)

    battery_report, mechanical_report = _check_battery_and_mechanics(
        battery, fasteners, system_peak_a, failures, warnings
    )
    power_path_report = _check_power_path(
        power_path, source, battery_report, system_peak_a, failures, warnings
    )

    metrics.update(
        {
            "battery": battery_report,
            "power_path": power_path_report,
            "rails": rail_reports,
            "rail_peak_sum_a": round(rail_peak_sum_a, 6),
            "rail_input_peak_est_a": round(rail_input_peak_est_a, 6),
            "system_peak_a": round(system_peak_a, 6),
            "system_peak_basis": "max(harness.i_peak_a, sum(rails.i_peak_ma), sum(rail_input_peak_est_a)); power-conservation input current is checked against harness.i_peak_a",
            "harness": harness_report,
            "mechanics": mechanical_report,
        }
    )
    return {
        "status": "FAIL" if failures else ("WARN" if warnings else "PASS"),
        "failure_count": len(failures),
        "warning_count": len(warnings),
        "failures": failures,
        "warnings": warnings,
        "metrics": metrics,
    }


# Friendly aliases for repository callers and third-party gate runners.
run_power_gate = check_power_spec
evaluate_spec = check_power_spec


def _input_error_report(message: str) -> dict[str, Any]:
    failure = f"PWR-SAFE-01 [FAIL] [E1_datasheet]: {message}"
    return {
        "status": "FAIL",
        "failure_count": 1,
        "warning_count": 0,
        "failures": [failure],
        "warnings": [],
        "metrics": {},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-dependency power and lithium-battery safety gate")
    parser.add_argument("spec", type=Path, help="Path to power-spec.json")
    parser.add_argument("--out", type=Path, default=None, help="Also write the standard JSON report to this path")
    args = parser.parse_args(argv)

    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report = _input_error_report(f"Cannot read/parse power specification '{args.spec}': {exc}")
    else:
        report = check_power_spec(spec)

    if args.out is not None:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            report = _input_error_report(f"Cannot write report '{args.out}': {exc}")

    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["failure_count"] else 0


if __name__ == "__main__":
    sys.exit(main())
