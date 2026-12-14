#!/usr/bin/env python3
"""Deterministic desktop-IoT electrical, HMI and enclosure gate (Wave 1-3).

Public rule mapping (15 rules):
  IOT-PIN-01  ESP32-C3/S3 strapping-pin boot safety
  IOT-PIN-02  No ADC2 analogue acquisition while Wi-Fi is enabled
  IOT-PIN-03  Unique 7-bit I2C addresses and equivalent pull-up 2.2-10 kOhm
  IOT-PIN-04  MCU + peripheral peak current <= 80% of the 3.3 V LDO rating
  IOT-PIN-05  No GPIO reuse; protect native USB and UART0 download/debug pins
  IOT-HMI-01  Full display AA exposure and >=1.0 mm glass/bezel overlap
  IOT-HMI-02  FPC bend radius >=1.5 mm and outlet relief >=3.0 mm
  IOT-HMI-03  Encoder/button operating clearance, pitch and cap gap
  IOT-HMI-04  LED light-pipe wall and buzzer-hole alignment/open area
  IOT-HMI-05  Explicit mechanical-contact pull-up and debounce strategy
  IOT-ENCL-01 USB-C overmold opening >=14.0 x 8.2 mm; recess floor <=2.0 mm
  IOT-ENCL-02 Antenna metal clearance >=5.0 mm and no overhead metal
  IOT-ENCL-03 Sensor heat separation or isolated, top/bottom-vented chamber
  IOT-ENCL-04 Serviceable snap-fit or M2.5/M3 heat-set fastening, no glue seal
  IOT-ENCL-05 Recommended 15-45 degree panel and CG >=10 mm inside footprint

Usage:
    python3 iot_gate.py <iot-spec.json> [--out report.json]

Units are mm, degrees, mA and kOhm. Missing or malformed critical inputs emit
explicit FAIL/WARN findings; malformed data is never converted into a PASS.
Only Python 3.9's standard library is required.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple


RULE_IDS: Tuple[str, ...] = (
    "IOT-PIN-01", "IOT-PIN-02", "IOT-PIN-03", "IOT-PIN-04", "IOT-PIN-05",
    "IOT-HMI-01", "IOT-HMI-02", "IOT-HMI-03", "IOT-HMI-04", "IOT-HMI-05",
    "IOT-ENCL-01", "IOT-ENCL-02", "IOT-ENCL-03", "IOT-ENCL-04", "IOT-ENCL-05",
)

EPS = 1e-9
LDO_UTILIZATION_LIMIT = 0.80
MIN_I2C_PULLUP_KOHM = 2.2
MAX_I2C_PULLUP_KOHM = 10.0
MIN_BEZEL_OVERLAP_MM = 1.0
MIN_FPC_BEND_RADIUS_MM = 1.5
MIN_FPC_CLEARANCE_MM = 3.0
MIN_ENCODER_RADIAL_CLEARANCE_MM = 8.0
MIN_BUTTON_PITCH_MM = 12.0
MIN_BUTTON_CAP_GAP_MM = 0.25
MAX_BUTTON_CAP_GAP_MM = 0.40
MAX_LED_WALL_MM = 1.2
MAX_BUZZER_OFFSET_MM = 1.0
MIN_BUZZER_AREA_RATIO = 0.80
MIN_USB_C_W_MM = 14.0
MIN_USB_C_H_MM = 8.2
MAX_USB_C_WALL_MM = 2.0
MIN_ANTENNA_METAL_DIST_MM = 5.0
MIN_SENSOR_HEAT_DIST_MM = 15.0
MIN_SNAP_L_OVER_T = 5.0
MIN_SNAP_UNDERCUT_MM = 0.6
MAX_SNAP_UNDERCUT_MM = 1.2
MIN_PANEL_TILT_DEG = 15.0
MAX_PANEL_TILT_DEG = 45.0
MIN_CG_EDGE_MARGIN_MM = 10.0

# D0-D10 mappings and ADC ownership are explicit so analogue/strap checks do
# not depend on a peripheral name or an informal pin label.
BOARD_PROFILES: Dict[str, Dict[str, Any]] = {
    "xiao_esp32c3": {
        "family": "esp32",
        "d_map": {0: 2, 1: 3, 2: 4, 3: 5, 4: 6, 5: 7, 6: 21, 7: 20, 8: 8, 9: 9, 10: 10},
        "strapping": {2, 8, 9},
        "adc1": {0, 1, 2, 3, 4},
        "adc2": {5},
        "debug": {18: "usb_d_minus", 19: "usb_d_plus", 20: "uart0_rx", 21: "uart0_tx"},
    },
    "xiao_esp32s3": {
        "family": "esp32",
        "d_map": {0: 1, 1: 2, 2: 3, 3: 4, 4: 5, 5: 6, 6: 43, 7: 44, 8: 7, 9: 8, 10: 9},
        "strapping": {0, 3, 45, 46},
        "adc1": {1, 2, 3, 4, 5, 6, 7, 8, 9, 10},
        "adc2": {11, 12, 13, 14, 15, 16, 17, 18, 19, 20},
        "debug": {19: "usb_d_minus", 20: "usb_d_plus", 43: "uart0_tx", 44: "uart0_rx"},
    },
    "xiao_rp2040": {
        "family": "rp2040",
        "d_map": {0: 26, 1: 27, 2: 28, 3: 29, 4: 6, 5: 7, 6: 0, 7: 1, 8: 8, 9: 9, 10: 10},
        "strapping": set(),
        "adc1": {26, 27, 28, 29},
        "adc2": set(),
        "debug": {0: "uart0_tx", 1: "uart0_rx"},
    },
}
BOARD_ALIASES = {
    "xiao_esp32_c3": "xiao_esp32c3",
    "esp32c3": "xiao_esp32c3",
    "seeed_xiao_esp32c3": "xiao_esp32c3",
    "xiao_esp32_s3": "xiao_esp32s3",
    "esp32s3": "xiao_esp32s3",
    "seeed_xiao_esp32s3": "xiao_esp32s3",
    "rp2040": "xiao_rp2040",
    "seeed_xiao_rp2040": "xiao_rp2040",
}


def _fail(failures: List[str], rule: str, message: str, evidence: str = "E2_calc") -> None:
    failures.append("%s [FAIL] [%s]: %s" % (rule, evidence, message))


def _warn(warnings: List[str], rule: str, message: str, evidence: str = "E2_calc") -> None:
    warnings.append("%s [WARN] [%s]: %s" % (rule, evidence, message))


def _value(mapping: Dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping:
            return mapping[key]
    return None


def _as_float(value: Any) -> Optional[float]:
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _number(
    mapping: Dict[str, Any],
    keys: Any,
    label: str,
    rule: str,
    failures: List[str],
    minimum: Optional[float] = None,
    strictly_positive: bool = False,
) -> Optional[float]:
    key_tuple = (keys,) if isinstance(keys, str) else tuple(keys)
    number = _as_float(_value(mapping, *key_tuple))
    if number is None:
        _fail(failures, rule, "%s is missing or is not a finite number." % label, "E1_datasheet")
        return None
    if strictly_positive and number <= 0.0:
        _fail(failures, rule, "%s must be > 0; got %s." % (label, number), "E1_datasheet")
        return None
    if minimum is not None and number < minimum - EPS:
        _fail(failures, rule, "%s must be >= %s; got %s." % (label, minimum, number), "E1_datasheet")
        return None
    return number


def _text(mapping: Dict[str, Any], keys: Any, label: str, rule: str, failures: List[str]) -> Optional[str]:
    key_tuple = (keys,) if isinstance(keys, str) else tuple(keys)
    value = _value(mapping, *key_tuple)
    if not isinstance(value, str) or not value.strip():
        _fail(failures, rule, "%s is missing or empty." % label, "E1_datasheet")
        return None
    return value.strip()


def _boolean(mapping: Dict[str, Any], key: str, label: str, rule: str, failures: List[str]) -> Optional[bool]:
    value = mapping.get(key)
    if not isinstance(value, bool):
        _fail(failures, rule, "%s must be an explicit JSON boolean." % label, "E1_datasheet")
        return None
    return value


def _vector(
    mapping: Dict[str, Any],
    key: str,
    label: str,
    length: int,
    rule: str,
    failures: List[str],
    positive: bool = False,
) -> Optional[List[float]]:
    value = mapping.get(key)
    if not isinstance(value, (list, tuple)) or len(value) != length:
        _fail(failures, rule, "%s must be a %d-element numeric array." % (label, length), "E1_datasheet")
        return None
    result: List[float] = []
    for item in value:
        number = _as_float(item)
        if number is None:
            _fail(failures, rule, "%s contains a non-finite/non-numeric value." % label, "E1_datasheet")
            return None
        result.append(number)
    if positive and any(item <= 0.0 for item in result):
        _fail(failures, rule, "%s entries must all be > 0; got %s." % (label, result), "E1_datasheet")
        return None
    return result


def _section(spec: Dict[str, Any], key: str, rule: str, failures: List[str]) -> Optional[Dict[str, Any]]:
    value = spec.get(key)
    if not isinstance(value, dict):
        _fail(failures, rule, "Top-level '%s' must be a JSON object." % key, "E1_datasheet")
        return None
    return value


def _required_list(mapping: Dict[str, Any], key: str, rule: str, failures: List[str]) -> Optional[List[Any]]:
    value = mapping.get(key)
    if not isinstance(value, list):
        _fail(failures, rule, "%s must be a JSON array." % key, "E1_datasheet")
        return None
    return value


def _normalize(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def _label(prefix: str, index: int, item: Dict[str, Any]) -> str:
    name = item.get("name")
    if isinstance(name, str) and name.strip():
        return "%s[%d] (%s)" % (prefix, index, name.strip())
    return "%s[%d]" % (prefix, index)


def _gpio_number(raw: Any, profile: Dict[str, Any]) -> Optional[int]:
    if isinstance(raw, bool) or raw is None:
        return None
    if isinstance(raw, int):
        return raw if raw >= 0 else None
    if isinstance(raw, float):
        return int(raw) if math.isfinite(raw) and raw >= 0 and raw.is_integer() else None
    if not isinstance(raw, str):
        return None
    text = raw.strip().upper().replace(" ", "")
    match = re.fullmatch(r"D(\d+)", text)
    if match:
        return profile["d_map"].get(int(match.group(1)))
    match = re.fullmatch(r"(?:GPIO)?(\d+)", text)
    if match:
        return int(match.group(1))
    return None


def _parse_addr(value: Any) -> Optional[int]:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, int):
        address = value
    elif isinstance(value, float) and value.is_integer():
        address = int(value)
    elif isinstance(value, str):
        text = value.strip().lower().replace("0x", "")
        if not text or not re.fullmatch(r"[0-9a-f]+", text):
            return None
        try:
            address = int(text, 16)
        except ValueError:
            return None
    else:
        return None
    return address if 0 <= address <= 0x7F else None


def _is_analogue(role: str, peripheral: str) -> bool:
    combined = role + " " + peripheral
    return "adc" in combined or "analog" in combined or "analogue" in combined


def _contact_declaration(item: Dict[str, Any], label: str, failures: List[str]) -> Dict[str, Any]:
    pull_raw = item.get("pull_mode")
    debounce_raw = item.get("debounce")
    pull = _normalize(pull_raw)
    if not pull or pull in {"none", "floating", "high_z", "unknown", "n_a"} or "down" in pull:
        _fail(
            failures,
            "IOT-HMI-05",
            "%s must explicitly declare a pull-up mode; got %r." % (label + ".pull_mode", pull_raw),
            "E1_datasheet",
        )
    debounce_ok = False
    if isinstance(debounce_raw, dict):
        strategy = _normalize(_value(debounce_raw, "type", "strategy", "mode"))
        debounce_ok = bool(strategy) and strategy not in {"none", "unknown", "n_a"}
    elif isinstance(debounce_raw, (int, float)) and not isinstance(debounce_raw, bool):
        debounce_ok = math.isfinite(float(debounce_raw)) and float(debounce_raw) > 0.0
    elif isinstance(debounce_raw, str):
        strategy = _normalize(debounce_raw)
        debounce_ok = bool(strategy) and strategy not in {"none", "unknown", "n_a", "no_debounce"}
        debounce_ok = debounce_ok and any(
            token in strategy for token in ("rc", "software", "firmware", "filter", "schmitt", "debounce")
        )
    if not debounce_ok:
        _fail(
            failures,
            "IOT-HMI-05",
            "%s must explicitly declare an RC or software debounce strategy; got %r." % (label + ".debounce", debounce_raw),
            "E1_datasheet",
        )
    return {"pull_mode": pull_raw, "debounce": debounce_raw}


def _parallel_resistance_kohm(values: Sequence[Any]) -> Optional[float]:
    resistances: List[float] = []
    for value in values:
        number = _as_float(value)
        if number is None or number <= 0.0:
            return None
        resistances.append(number)
    if not resistances:
        return None
    return 1.0 / sum(1.0 / value for value in resistances)


def _check_mcu(
    mcu: Dict[str, Any],
    failures: List[str],
    warnings: List[str],
    evaluated: set,
) -> Dict[str, Any]:
    evaluated.update({"IOT-PIN-01", "IOT-PIN-02", "IOT-PIN-03", "IOT-PIN-04", "IOT-PIN-05"})
    report: Dict[str, Any] = {}
    board_raw = _text(mcu, "board", "mcu.board", "IOT-PIN-01", failures)
    board = _normalize(board_raw)
    board = BOARD_ALIASES.get(board, board)
    profile = BOARD_PROFILES.get(board)
    if board_raw is not None and profile is None:
        _fail(
            failures,
            "IOT-PIN-01",
            "Unsupported mcu.board %r; expected xiao_esp32c3, xiao_esp32s3 or xiao_rp2040." % board_raw,
            "E1_datasheet",
        )
    if profile is None:
        profile = BOARD_PROFILES["xiao_esp32c3"]
    report["board"] = board or None
    wifi = _boolean(mcu, "wifi_enabled", "mcu.wifi_enabled", "IOT-PIN-02", failures)
    report["wifi_enabled"] = wifi

    pins = _required_list(mcu, "pin_map", "IOT-PIN-05", failures)
    pin_reports: List[Dict[str, Any]] = []
    seen_pins: Dict[int, str] = {}
    if pins is not None and not pins:
        _warn(warnings, "IOT-PIN-05", "mcu.pin_map is empty; GPIO reuse and debug-pin use are unverified.", "E1_datasheet")
    for index, raw_pin in enumerate(pins or []):
        label = "mcu.pin_map[%d]" % index
        if not isinstance(raw_pin, dict):
            _fail(failures, "IOT-PIN-05", "%s must be an object." % label, "E1_datasheet")
            continue
        role_raw = _text(raw_pin, "role", label + ".role", "IOT-PIN-05", failures)
        peripheral_raw = _text(raw_pin, "peripheral", label + ".peripheral", "IOT-PIN-05", failures)
        role = _normalize(role_raw)
        peripheral = _normalize(peripheral_raw)
        if "gpio" not in raw_pin:
            _fail(failures, "IOT-PIN-05", "%s.gpio is required (integer, 'GPIO n' or XIAO 'D n')." % label, "E1_datasheet")
            gpio = None
        else:
            gpio = _gpio_number(raw_pin.get("gpio"), profile)
            if gpio is None:
                _fail(failures, "IOT-PIN-05", "%s.gpio %r is not valid for %s." % (label, raw_pin.get("gpio"), board), "E1_datasheet")
        if "pull_mode" not in raw_pin:
            _warn(warnings, "IOT-PIN-05", "%s.pull_mode is undeclared; use 'none' explicitly if no external/internal pull is fitted." % label, "E1_datasheet")

        adc_group = "ADC1" if gpio in profile["adc1"] else "ADC2" if gpio in profile["adc2"] else None
        pin_report = {
            "index": index,
            "gpio": gpio,
            "role": role_raw,
            "peripheral": peripheral_raw,
            "adc_group": adc_group,
            "strapping": gpio in profile["strapping"],
            "debug_function": profile["debug"].get(gpio),
        }
        pin_reports.append(pin_report)

        if gpio is not None:
            identity = peripheral_raw or role_raw or label
            if gpio in seen_pins:
                _fail(
                    failures,
                    "IOT-PIN-05",
                    "GPIO%d is assigned to both %s and %s; one physical pin cannot drive two peripherals."
                    % (gpio, seen_pins[gpio], identity),
                )
            else:
                seen_pins[gpio] = identity

        if gpio in profile["strapping"]:
            pull_raw = raw_pin.get("pull_mode")
            pull = _normalize(pull_raw)
            if pull_raw is None:
                _fail(failures, "IOT-PIN-01", "%s uses strapping GPIO%d without a declared pull_mode." % (label, gpio), "E1_datasheet")
            elif "down" in pull or pull in {"pd", "pull_down", "strong_pulldown", "external_pulldown"}:
                _fail(
                    failures,
                    "IOT-PIN-01",
                    "%s places pull-down %r on strapping GPIO%d; this can force the wrong boot mode."
                    % (label, pull_raw, gpio),
                    "E1_datasheet",
                )
            elif pull in {"none", "floating", "high_z", "unknown", "n_a"}:
                _warn(
                    warnings,
                    "IOT-PIN-01",
                    "%s leaves strapping GPIO%d floating; external circuitry must still guarantee the boot level." % (label, gpio),
                    "E1_datasheet",
                )
            if raw_pin.get("boot_conflict") is True or raw_pin.get("boot_safe") is False:
                _fail(failures, "IOT-PIN-01", "%s explicitly declares a boot conflict on GPIO%d." % (label, gpio), "E1_datasheet")
            if any(token in role + "_" + peripheral for token in ("button", "switch", "encoder", "buzzer", "relay", "motor", "backlight")):
                _fail(
                    failures,
                    "IOT-PIN-01",
                    "%s assigns boot-conflict peripheral %r to strapping GPIO%d; move it to a non-strapping GPIO."
                    % (label, peripheral_raw or role_raw, gpio),
                    "E1_datasheet",
                )

        if wifi is True and profile["family"] == "esp32" and _is_analogue(role, peripheral):
            explicit_adc2 = "adc2" in role or "adc2" in peripheral
            if gpio in profile["adc2"] or explicit_adc2:
                _fail(
                    failures,
                    "IOT-PIN-02",
                    "%s reads %s on GPIO%d while Wi-Fi is enabled; ESP32 ADC2 is shared with the radio. Move the input to ADC1."
                    % (label, adc_group or "ADC2", gpio if gpio is not None else -1),
                    "E1_datasheet",
                )
            elif gpio is not None and gpio not in profile["adc1"]:
                _fail(
                    failures,
                    "IOT-PIN-02",
                    "%s declares analogue input on GPIO%d, which is not an ADC1 pin on %s." % (label, gpio, board),
                    "E1_datasheet",
                )

        debug_function = profile["debug"].get(gpio)
        if debug_function:
            combined = role + "_" + peripheral
            if debug_function.startswith("uart0"):
                allowed = any(token in combined for token in ("uart0", "debug", "console", "download"))
            else:
                allowed = "usb" in combined or "download" in combined
            if not allowed:
                _fail(
                    failures,
                    "IOT-PIN-05",
                    "%s assigns %r to protected %s GPIO%d; keep the download/debug interface free of strong external loads."
                    % (label, peripheral_raw or role_raw, debug_function, gpio),
                    "E1_datasheet",
                )
    report["pin_map"] = pin_reports

    devices = _required_list(mcu, "i2c_devices", "IOT-PIN-03", failures)
    device_reports: List[Dict[str, Any]] = []
    addresses: Dict[Tuple[str, int], str] = {}
    buses: List[str] = []
    for index, raw_device in enumerate(devices or []):
        label = "mcu.i2c_devices[%d]" % index
        if not isinstance(raw_device, dict):
            _fail(failures, "IOT-PIN-03", "%s must be an object." % label, "E1_datasheet")
            continue
        name_raw = raw_device.get("name")
        name = name_raw.strip() if isinstance(name_raw, str) and name_raw.strip() else label
        if "addr_hex" not in raw_device:
            _fail(failures, "IOT-PIN-03", "%s.addr_hex is required." % label, "E1_datasheet")
            address = None
        else:
            address = _parse_addr(raw_device.get("addr_hex"))
            if address is None:
                _fail(failures, "IOT-PIN-03", "%s.addr_hex %r is not a 7-bit I2C address (0x00-0x7F)." % (label, raw_device.get("addr_hex")), "E1_datasheet")
        bus_raw = raw_device.get("bus_id")
        if isinstance(bus_raw, (str, int)) and not isinstance(bus_raw, bool) and str(bus_raw).strip():
            bus = str(bus_raw).strip()
        else:
            _fail(failures, "IOT-PIN-03", "%s.bus_id is required and must be a string or integer." % label, "E1_datasheet")
            bus = "invalid_%d" % index
        if bus not in buses:
            buses.append(bus)
        device_reports.append({"name": name, "addr_hex": "0x%02X" % address if address is not None else None, "bus_id": bus})
        if address is not None:
            key = (bus, address)
            if key in addresses:
                _fail(
                    failures,
                    "IOT-PIN-03",
                    "I2C bus %s address 0x%02X is shared by %s and %s; same-bus 7-bit addresses must be unique."
                    % (bus, address, addresses[key], name),
                )
            else:
                addresses[key] = name
            if address <= 0x07 or address >= 0x78:
                _warn(warnings, "IOT-PIN-03", "%s uses reserved 7-bit I2C address 0x%02X." % (name, address), "E1_datasheet")
    report["i2c_devices"] = device_reports

    pullup_raw = mcu.get("i2c_pullup_kohm")
    pullups: Dict[str, Optional[float]] = {}
    if device_reports:
        if pullup_raw is None:
            _fail(failures, "IOT-PIN-03", "mcu.i2c_pullup_kohm is required when I2C devices are present; equivalent pull-up cannot be verified.", "E1_datasheet")
        for bus in buses:
            raw_value: Any = pullup_raw
            if isinstance(pullup_raw, dict):
                raw_value = pullup_raw.get(bus, pullup_raw.get("default"))
            if isinstance(raw_value, list):
                equivalent = _parallel_resistance_kohm(raw_value)
            else:
                equivalent = _as_float(raw_value)
            pullups[bus] = equivalent
            if equivalent is None or equivalent <= 0.0:
                _fail(failures, "IOT-PIN-03", "I2C bus %s has no valid equivalent pull-up resistance in kOhm." % bus, "E1_datasheet")
            elif equivalent < MIN_I2C_PULLUP_KOHM - EPS or equivalent > MAX_I2C_PULLUP_KOHM + EPS:
                _fail(
                    failures,
                    "IOT-PIN-03",
                    "I2C bus %s equivalent pull-up %.3f kOhm is outside %.1f-%.1f kOhm."
                    % (bus, equivalent, MIN_I2C_PULLUP_KOHM, MAX_I2C_PULLUP_KOHM),
                )
    report["i2c_pullup_kohm_by_bus"] = pullups

    ldo = _number(mcu, "ldo_max_ma", "mcu.ldo_max_ma", "IOT-PIN-04", failures, strictly_positive=True)
    budget = mcu.get("power_budget_ma")
    mcu_peak = peripheral_peak = total_peak = None
    if not isinstance(budget, dict):
        _fail(failures, "IOT-PIN-04", "mcu.power_budget_ma must be an object with mcu_peak_ma and peripherals_peak_ma.", "E1_datasheet")
    else:
        mcu_peak = _number(budget, "mcu_peak_ma", "power_budget_ma.mcu_peak_ma", "IOT-PIN-04", failures, minimum=0.0)
        peripheral_peak = _number(budget, "peripherals_peak_ma", "power_budget_ma.peripherals_peak_ma", "IOT-PIN-04", failures, minimum=0.0)
        if mcu_peak is not None and peripheral_peak is not None:
            total_peak = mcu_peak + peripheral_peak
    report["power"] = {
        "ldo_max_ma": ldo,
        "mcu_peak_ma": mcu_peak,
        "peripherals_peak_ma": peripheral_peak,
        "total_peak_ma": round(total_peak, 6) if total_peak is not None else None,
    }
    if ldo is not None and total_peak is not None:
        allowed = LDO_UTILIZATION_LIMIT * ldo
        utilization = total_peak / ldo
        report["power"].update(
            {
                "allowed_peak_ma": round(allowed, 6),
                "ldo_utilization_pct": round(100.0 * utilization, 6),
            }
        )
        if total_peak > allowed + EPS:
            _fail(
                failures,
                "IOT-PIN-04",
                "Peak 3.3 V load %.3f mA exceeds 80%% of the %.3f mA LDO rating (limit %.3f mA). Add headroom or independently supply pulse loads."
                % (total_peak, ldo, allowed),
            )
    return report


def _check_hmi(hmi: Dict[str, Any], failures: List[str], warnings: List[str], evaluated: set) -> Dict[str, Any]:
    evaluated.update({"IOT-HMI-01", "IOT-HMI-02", "IOT-HMI-03", "IOT-HMI-04", "IOT-HMI-05"})
    report: Dict[str, Any] = {}
    displays = _required_list(hmi, "displays", "IOT-HMI-01", failures)
    display_reports: List[Dict[str, Any]] = []
    for index, raw_display in enumerate(displays or []):
        if not isinstance(raw_display, dict):
            _fail(failures, "IOT-HMI-01", "hmi.displays[%d] must be an object." % index, "E1_datasheet")
            continue
        label = _label("hmi.displays", index, raw_display)
        aa = _vector(raw_display, "aa_mm", label + ".aa_mm", 2, "IOT-HMI-01", failures, positive=True)
        glass = _vector(raw_display, "glass_mm", label + ".glass_mm", 2, "IOT-HMI-01", failures, positive=True)
        window = _vector(raw_display, "window_mm", label + ".window_mm", 2, "IOT-HMI-01", failures, positive=True)
        offset = _vector(raw_display, "offset_mm", label + ".offset_mm", 2, "IOT-HMI-01", failures)
        item_report: Dict[str, Any] = {"name": raw_display.get("name"), "aa_mm": aa, "glass_mm": glass, "window_mm": window, "offset_mm": offset}
        if aa is not None and glass is not None and window is not None and offset is not None:
            exposure = [(window[i] - aa[i]) / 2.0 - abs(offset[i]) for i in range(2)]
            aa_in_glass = [(glass[i] - aa[i]) / 2.0 - abs(offset[i]) for i in range(2)]
            bezel = [(glass[i] - window[i]) / 2.0 - abs(offset[i]) for i in range(2)]
            item_report.update(
                {
                    "aa_exposure_margin_mm": [round(value, 6) for value in exposure],
                    "aa_inside_glass_margin_mm": [round(value, 6) for value in aa_in_glass],
                    "bezel_overlap_mm": [round(value, 6) for value in bezel],
                }
            )
            if any(value < -EPS for value in exposure) or any(value < -EPS for value in aa_in_glass):
                _fail(
                    failures,
                    "IOT-HMI-01",
                    "%s window/offset does not expose 100%% of the AA inside the glass; exposure margins are %s mm."
                    % (label, [round(value, 3) for value in exposure]),
                )
            if any(value < MIN_BEZEL_OVERLAP_MM - EPS for value in bezel):
                _fail(
                    failures,
                    "IOT-HMI-01",
                    "%s glass/bezel overlap %s mm leaves < %.1f mm on at least one side; cover only the black border, never press the glass edge."
                    % (label, [round(value, 3) for value in bezel], MIN_BEZEL_OVERLAP_MM),
                )
        radius = _number(raw_display, "fpc_bend_radius_mm", label + ".fpc_bend_radius_mm", "IOT-HMI-02", failures, strictly_positive=True)
        clearance = _number(raw_display, "fpc_clearance_mm", label + ".fpc_clearance_mm", "IOT-HMI-02", failures, strictly_positive=True)
        item_report["fpc_bend_radius_mm"] = radius
        item_report["fpc_clearance_mm"] = clearance
        if radius is not None and radius < MIN_FPC_BEND_RADIUS_MM - EPS:
            _fail(failures, "IOT-HMI-02", "%s FPC bend radius R%.3f mm < R%.1f mm; use a smooth bend, never a 180-degree dead fold." % (label, radius, MIN_FPC_BEND_RADIUS_MM))
        if clearance is not None and clearance < MIN_FPC_CLEARANCE_MM - EPS:
            _fail(failures, "IOT-HMI-02", "%s FPC outlet relief %.3f mm < %.1f mm; add a relief slot before the first bend." % (label, clearance, MIN_FPC_CLEARANCE_MM))
        if raw_display.get("fpc_dead_fold") is True or raw_display.get("fpc_sharp_edge") is True:
            _fail(failures, "IOT-HMI-02", "%s declares an FPC dead fold or sharp-edge contact; both are prohibited." % label, "E1_datasheet")
        display_reports.append(item_report)
    report["displays"] = display_reports

    encoders = _required_list(hmi, "rotary_encoders", "IOT-HMI-03", failures)
    encoder_reports: List[Dict[str, Any]] = []
    for index, raw_encoder in enumerate(encoders or []):
        if not isinstance(raw_encoder, dict):
            _fail(failures, "IOT-HMI-03", "hmi.rotary_encoders[%d] must be an object." % index, "E1_datasheet")
            continue
        label = _label("hmi.rotary_encoders", index, raw_encoder)
        knob = _number(raw_encoder, "knob_dia_mm", label + ".knob_dia_mm", "IOT-HMI-03", failures, strictly_positive=True)
        clearance = _number(raw_encoder, "radial_clearance_mm", label + ".radial_clearance_mm", "IOT-HMI-03", failures, minimum=0.0)
        if clearance is not None and clearance < MIN_ENCODER_RADIAL_CLEARANCE_MM - EPS:
            _fail(failures, "IOT-HMI-03", "%s radial knob clearance %.3f mm < %.1f mm around the knob outer diameter." % (label, clearance, MIN_ENCODER_RADIAL_CLEARANCE_MM))
        contact = _contact_declaration(raw_encoder, label, failures)
        encoder_reports.append({"name": raw_encoder.get("name"), "knob_dia_mm": knob, "radial_clearance_mm": clearance, "contact": contact})
    report["rotary_encoders"] = encoder_reports

    buttons = _required_list(hmi, "buttons", "IOT-HMI-03", failures)
    button_reports: List[Dict[str, Any]] = []
    button_positions: List[Tuple[str, List[float]]] = []
    for index, raw_button in enumerate(buttons or []):
        if not isinstance(raw_button, dict):
            _fail(failures, "IOT-HMI-03", "hmi.buttons[%d] must be an object." % index, "E1_datasheet")
            continue
        label = _label("hmi.buttons", index, raw_button)
        position = _vector(raw_button, "pos_mm", label + ".pos_mm", 2, "IOT-HMI-03", failures)
        gap = _number(raw_button, "cap_gap_mm", label + ".cap_gap_mm", "IOT-HMI-03", failures, minimum=0.0)
        if gap is not None and (gap < MIN_BUTTON_CAP_GAP_MM - EPS or gap > MAX_BUTTON_CAP_GAP_MM + EPS):
            _fail(failures, "IOT-HMI-03", "%s cap gap %.3f mm is outside the per-side anti-jam range %.2f-%.2f mm." % (label, gap, MIN_BUTTON_CAP_GAP_MM, MAX_BUTTON_CAP_GAP_MM))
        if position is not None:
            button_positions.append((label, position))
        contact = _contact_declaration(raw_button, label, failures)
        button_reports.append({"name": raw_button.get("name"), "pos_mm": position, "cap_gap_mm": gap, "contact": contact})
    pair_reports: List[Dict[str, Any]] = []
    for first in range(len(button_positions)):
        for second in range(first + 1, len(button_positions)):
            name_a, pos_a = button_positions[first]
            name_b, pos_b = button_positions[second]
            distance = math.hypot(pos_a[0] - pos_b[0], pos_a[1] - pos_b[1])
            pair_reports.append({"a": name_a, "b": name_b, "pitch_mm": round(distance, 6)})
            if distance < MIN_BUTTON_PITCH_MM - EPS:
                _fail(failures, "IOT-HMI-03", "%s and %s centre pitch %.3f mm < %.1f mm." % (name_a, name_b, distance, MIN_BUTTON_PITCH_MM))
    report["buttons"] = button_reports
    report["button_pairs"] = pair_reports

    indicators = _required_list(hmi, "indicators", "IOT-HMI-04", failures)
    indicator_reports: List[Dict[str, Any]] = []
    for index, raw_indicator in enumerate(indicators or []):
        if not isinstance(raw_indicator, dict):
            _fail(failures, "IOT-HMI-04", "hmi.indicators[%d] must be an object." % index, "E1_datasheet")
            continue
        label = _label("hmi.indicators", index, raw_indicator)
        kind = _normalize(raw_indicator.get("type"))
        item_report = {"name": raw_indicator.get("name"), "type": raw_indicator.get("type")}
        if any(token in kind for token in ("buzzer", "speaker", "sounder")):
            offset = _number(raw_indicator, "offset_mm", label + ".offset_mm", "IOT-HMI-04", failures, minimum=0.0)
            ratio = _number(raw_indicator, "area_ratio", label + ".area_ratio", "IOT-HMI-04", failures, minimum=0.0)
            item_report.update({"offset_mm": offset, "area_ratio": ratio})
            if offset is not None and offset > MAX_BUZZER_OFFSET_MM + EPS:
                _fail(failures, "IOT-HMI-04", "%s buzzer-hole coaxial offset %.3f mm > %.1f mm." % (label, offset, MAX_BUZZER_OFFSET_MM))
            if ratio is not None and ratio < MIN_BUZZER_AREA_RATIO - EPS:
                _fail(failures, "IOT-HMI-04", "%s buzzer open-area ratio %.3f < %.2f (80%% of the acoustic port area)." % (label, ratio, MIN_BUZZER_AREA_RATIO))
        elif any(token in kind for token in ("led", "lightpipe", "light_pipe", "indicator")):
            wall = _number(raw_indicator, "wall_mm", label + ".wall_mm", "IOT-HMI-04", failures, strictly_positive=True)
            item_report["wall_mm"] = wall
            if wall is not None and wall > MAX_LED_WALL_MM + EPS:
                _fail(failures, "IOT-HMI-04", "%s LED diffuser/light-pipe wall %.3f mm > %.1f mm." % (label, wall, MAX_LED_WALL_MM))
        else:
            _fail(failures, "IOT-HMI-04", "%s.type %r must identify an LED/light pipe or buzzer." % (label, raw_indicator.get("type")), "E1_datasheet")
        indicator_reports.append(item_report)
    report["indicators"] = indicator_reports
    return report


def _vent_face_ok(value: Any) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return math.isfinite(float(value)) and value >= 1
    if isinstance(value, str):
        return _normalize(value) not in {"", "none", "no", "false"}
    if isinstance(value, (list, tuple, dict)):
        return bool(value)
    return False


def _vent_holes_ok(value: Any) -> bool:
    if isinstance(value, bool) or value is None:
        return False
    if isinstance(value, (int, float)):
        return math.isfinite(float(value)) and value >= 2
    if isinstance(value, str):
        text = _normalize(value)
        return ("top" in text and "bottom" in text) or "upper_lower" in text or "convection" in text
    if isinstance(value, dict):
        top = _value(value, "top", "upper", "exhaust")
        bottom = _value(value, "bottom", "lower", "intake")
        return _vent_face_ok(top) and _vent_face_ok(bottom)
    if isinstance(value, list):
        if len(value) < 2:
            return False
        labels = [_normalize(item) for item in value if isinstance(item, str)]
        if labels and len(labels) == len(value):
            return any("top" in item or "upper" in item for item in labels) and any("bottom" in item or "lower" in item for item in labels)
        face_labels = [_normalize(_value(item, "face", "position", "side")) for item in value if isinstance(item, dict)]
        if face_labels:
            return any("top" in item or "upper" in item for item in face_labels) and any("bottom" in item or "lower" in item for item in face_labels)
        return True
    return False


def _check_enclosure(enclosure: Dict[str, Any], failures: List[str], warnings: List[str], evaluated: set) -> Dict[str, Any]:
    evaluated.update({"IOT-ENCL-01", "IOT-ENCL-02", "IOT-ENCL-03", "IOT-ENCL-04", "IOT-ENCL-05"})
    report: Dict[str, Any] = {}

    usb = enclosure.get("usb_c_cutout")
    usb_report: Dict[str, Any] = {}
    if not isinstance(usb, dict):
        _fail(failures, "IOT-ENCL-01", "enclosure.usb_c_cutout must be an object.", "E1_datasheet")
    else:
        width = _number(usb, "w_mm", "usb_c_cutout.w_mm", "IOT-ENCL-01", failures, strictly_positive=True)
        height = _number(usb, "h_mm", "usb_c_cutout.h_mm", "IOT-ENCL-01", failures, strictly_positive=True)
        wall = _number(usb, "wall_thickness_mm", "usb_c_cutout.wall_thickness_mm", "IOT-ENCL-01", failures, strictly_positive=True)
        usb_report = {"w_mm": width, "h_mm": height, "wall_thickness_mm": wall}
        if width is not None and width < MIN_USB_C_W_MM - EPS:
            _fail(failures, "IOT-ENCL-01", "USB-C overmold opening width %.3f mm < %.1f mm; the cable cannot seat." % (width, MIN_USB_C_W_MM))
        if height is not None and height < MIN_USB_C_H_MM - EPS:
            _fail(failures, "IOT-ENCL-01", "USB-C overmold opening height %.3f mm < %.1f mm; the cable cannot seat." % (height, MIN_USB_C_H_MM))
        if wall is not None and wall > MAX_USB_C_WALL_MM + EPS:
            _fail(failures, "IOT-ENCL-01", "USB-C recess floor %.3f mm > %.1f mm; the overmold hits the shell before the connector seats." % (wall, MAX_USB_C_WALL_MM))
    report["usb_c_cutout"] = usb_report

    antenna = enclosure.get("antenna_keepout")
    antenna_report: Dict[str, Any] = {}
    if not isinstance(antenna, dict):
        _fail(failures, "IOT-ENCL-02", "enclosure.antenna_keepout must be an object.", "E1_datasheet")
    else:
        distance = _number(antenna, "min_metal_dist_mm", "antenna_keepout.min_metal_dist_mm", "IOT-ENCL-02", failures, minimum=0.0)
        overhead = _boolean(antenna, "overhead_metal", "antenna_keepout.overhead_metal", "IOT-ENCL-02", failures)
        antenna_report = {"min_metal_dist_mm": distance, "overhead_metal": overhead}
        if distance is not None and distance < MIN_ANTENNA_METAL_DIST_MM - EPS:
            _fail(failures, "IOT-ENCL-02", "Nearest antenna metal distance %.3f mm < %.1f mm; remove screws, inserts, batteries and copper from the keep-out." % (distance, MIN_ANTENNA_METAL_DIST_MM))
        if overhead is True:
            _fail(failures, "IOT-ENCL-02", "Metal is declared directly above the 2.4 GHz antenna; the overhead keep-out must be empty.", "E1_datasheet")
    report["antenna_keepout"] = antenna_report

    sensors = _required_list(enclosure, "thermal_sensors", "IOT-ENCL-03", failures)
    sensor_reports: List[Dict[str, Any]] = []
    for index, raw_sensor in enumerate(sensors or []):
        if not isinstance(raw_sensor, dict):
            _fail(failures, "IOT-ENCL-03", "enclosure.thermal_sensors[%d] must be an object." % index, "E1_datasheet")
            continue
        label = _label("enclosure.thermal_sensors", index, raw_sensor)
        distance = _number(raw_sensor, "dist_to_heat_source_mm", label + ".dist_to_heat_source_mm", "IOT-ENCL-03", failures, minimum=0.0)
        isolated = _boolean(raw_sensor, "isolated_chamber", label + ".isolated_chamber", "IOT-ENCL-03", failures)
        vent_raw = raw_sensor.get("vent_holes")
        vented = _vent_holes_ok(vent_raw)
        far_enough = distance is not None and distance >= MIN_SENSOR_HEAT_DIST_MM - EPS
        if not far_enough:
            if distance is not None and not isolated:
                _fail(failures, "IOT-ENCL-03", "%s is %.3f mm from ESP32/LDO/display heat (< %.1f mm) without an isolated chamber." % (label, distance, MIN_SENSOR_HEAT_DIST_MM))
            if distance is not None and isolated and not vented:
                _fail(failures, "IOT-ENCL-03", "%s is closer than %.1f mm and its isolated chamber lacks declared upper+lower convection vents." % (label, MIN_SENSOR_HEAT_DIST_MM))
        elif isolated and "vent_holes" in raw_sensor and not vented:
            _fail(failures, "IOT-ENCL-03", "%s declares an isolated chamber but vent_holes does not contain upper and lower convection openings." % label, "E1_datasheet")
        sensor_reports.append({"name": raw_sensor.get("name"), "dist_to_heat_source_mm": distance, "isolated_chamber": isolated, "vent_holes": vent_raw, "upper_lower_venting_verified": vented})
    report["thermal_sensors"] = sensor_reports

    fastening = enclosure.get("fastening")
    fastening_report: Dict[str, Any] = {}
    if not isinstance(fastening, dict):
        _fail(failures, "IOT-ENCL-04", "enclosure.fastening must be an object.", "E1_datasheet")
    else:
        method_raw = _text(fastening, "method", "fastening.method", "IOT-ENCL-04", failures)
        method = _normalize(method_raw)
        glue = _boolean(fastening, "glue_sealed", "fastening.glue_sealed", "IOT-ENCL-04", failures)
        fastening_report = {"method": method_raw, "glue_sealed": glue}
        if glue is True:
            _fail(failures, "IOT-ENCL-04", "The enclosure is glue-sealed; use a serviceable snap-fit or screw/heat-set-insert closure.", "E1_datasheet")
        if "snap" in method or "cantilever" in method:
            length = _number(fastening, "snap_length_mm", "fastening.snap_length_mm", "IOT-ENCL-04", failures, strictly_positive=True)
            thickness = _number(fastening, "snap_thickness_mm", "fastening.snap_thickness_mm", "IOT-ENCL-04", failures, strictly_positive=True)
            undercut = _number(fastening, "undercut_mm", "fastening.undercut_mm", "IOT-ENCL-04", failures, strictly_positive=True)
            fastening_report.update({"snap_length_mm": length, "snap_thickness_mm": thickness, "undercut_mm": undercut})
            if length is not None and thickness is not None:
                ratio = length / thickness
                fastening_report["snap_l_over_t"] = round(ratio, 6)
                if ratio < MIN_SNAP_L_OVER_T - EPS:
                    _fail(failures, "IOT-ENCL-04", "Snap cantilever L/t %.3f < %.1f; the root is over-strained during assembly." % (ratio, MIN_SNAP_L_OVER_T))
            if undercut is not None and (undercut < MIN_SNAP_UNDERCUT_MM - EPS or undercut > MAX_SNAP_UNDERCUT_MM + EPS):
                _fail(failures, "IOT-ENCL-04", "Snap undercut %.3f mm is outside %.1f-%.1f mm." % (undercut, MIN_SNAP_UNDERCUT_MM, MAX_SNAP_UNDERCUT_MM))
        elif any(token in method for token in ("screw", "heatset", "heat_set", "threaded_insert")):
            screw_raw = _text(fastening, "screw_size", "fastening.screw_size", "IOT-ENCL-04", failures)
            screw = screw_raw.upper().replace(" ", "") if screw_raw else None
            fastening_report["screw_size"] = screw_raw
            if screw is not None and screw not in {"M2.5", "M3"}:
                _fail(failures, "IOT-ENCL-04", "Serviceable heat-set fastening must use M2.5 or M3; got %r." % screw_raw, "E1_datasheet")
        elif method_raw is not None:
            _fail(failures, "IOT-ENCL-04", "fastening.method %r is neither snap-fit nor serviceable M2.5/M3 screw + heat-set construction." % method_raw, "E1_datasheet")
    report["fastening"] = fastening_report

    ergonomics = enclosure.get("ergonomics")
    ergonomics_report: Dict[str, Any] = {}
    if not isinstance(ergonomics, dict):
        _fail(failures, "IOT-ENCL-05", "enclosure.ergonomics must be an object.", "E1_datasheet")
    else:
        tilt = _number(ergonomics, "panel_tilt_deg", "ergonomics.panel_tilt_deg", "IOT-ENCL-05", failures)
        cg = _vector(ergonomics, "cg_xy_mm", "ergonomics.cg_xy_mm", 2, "IOT-ENCL-05", failures)
        footprint = _vector(ergonomics, "footprint_rect_mm", "ergonomics.footprint_rect_mm", 4, "IOT-ENCL-05", failures)
        ergonomics_report = {"panel_tilt_deg": tilt, "cg_xy_mm": cg, "footprint_rect_mm": footprint}
        if tilt is not None:
            if tilt < 0.0 or tilt > 90.0:
                _fail(failures, "IOT-ENCL-05", "Panel tilt %.3f deg is outside the physically meaningful 0-90 degree range." % tilt, "E1_datasheet")
            elif tilt < MIN_PANEL_TILT_DEG - EPS or tilt > MAX_PANEL_TILT_DEG + EPS:
                _warn(warnings, "IOT-ENCL-05", "Panel tilt %.3f deg is outside the recommended %.0f-%.0f degree desktop range." % (tilt, MIN_PANEL_TILT_DEG, MAX_PANEL_TILT_DEG))
        if footprint is not None:
            xmin, ymin, xmax, ymax = footprint
            if xmax <= xmin or ymax <= ymin:
                _fail(failures, "IOT-ENCL-05", "footprint_rect_mm must be [xmin, ymin, xmax, ymax] with positive width and height.", "E1_datasheet")
            elif cg is not None:
                margin = min(cg[0] - xmin, xmax - cg[0], cg[1] - ymin, ymax - cg[1])
                ergonomics_report["cg_edge_margin_mm"] = round(margin, 6)
                ergonomics_report["cg_inside_footprint"] = margin >= 0.0
                if margin < MIN_CG_EDGE_MARGIN_MM - EPS:
                    _fail(failures, "IOT-ENCL-05", "CG projection is only %.3f mm from the support-polygon boundary (or outside it); required margin >= %.1f mm." % (margin, MIN_CG_EDGE_MARGIN_MM))
        if ergonomics.get("cable_insertion_tips") is True:
            _fail(failures, "IOT-ENCL-05", "Cable insertion is declared to tip the terminal; enlarge/reposition the support footprint.", "E3_measured")
    report["ergonomics"] = ergonomics_report
    return report


def _rule_coverage(evaluated: set, failures: List[str], warnings: List[str]) -> Dict[str, str]:
    failed_rules = {rule for rule in RULE_IDS if any(item.startswith(rule + " ") for item in failures)}
    warned_rules = {rule for rule in RULE_IDS if any(item.startswith(rule + " ") for item in warnings)}
    coverage: Dict[str, str] = {}
    for rule in RULE_IDS:
        if rule in failed_rules:
            coverage[rule] = "FAIL"
        elif rule in warned_rules:
            coverage[rule] = "WARN"
        elif rule in evaluated:
            coverage[rule] = "PASS"
        else:
            coverage[rule] = "NOT_EVALUATED"
    return coverage


def check_iot_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate an IoT specification and return the standard JSON report."""
    failures: List[str] = []
    warnings: List[str] = []
    evaluated: set = set()
    metrics: Dict[str, Any] = {
        "thresholds": {
            "ldo_utilization_max": LDO_UTILIZATION_LIMIT,
            "i2c_pullup_range_kohm": [MIN_I2C_PULLUP_KOHM, MAX_I2C_PULLUP_KOHM],
            "min_bezel_overlap_mm": MIN_BEZEL_OVERLAP_MM,
            "min_fpc_bend_radius_mm": MIN_FPC_BEND_RADIUS_MM,
            "min_fpc_clearance_mm": MIN_FPC_CLEARANCE_MM,
            "min_encoder_radial_clearance_mm": MIN_ENCODER_RADIAL_CLEARANCE_MM,
            "min_button_pitch_mm": MIN_BUTTON_PITCH_MM,
            "button_cap_gap_range_mm": [MIN_BUTTON_CAP_GAP_MM, MAX_BUTTON_CAP_GAP_MM],
            "max_led_wall_mm": MAX_LED_WALL_MM,
            "max_buzzer_offset_mm": MAX_BUZZER_OFFSET_MM,
            "min_buzzer_area_ratio": MIN_BUZZER_AREA_RATIO,
            "min_usb_c_opening_mm": [MIN_USB_C_W_MM, MIN_USB_C_H_MM],
            "max_usb_c_recess_floor_mm": MAX_USB_C_WALL_MM,
            "min_antenna_metal_dist_mm": MIN_ANTENNA_METAL_DIST_MM,
            "min_sensor_heat_dist_mm": MIN_SENSOR_HEAT_DIST_MM,
            "min_snap_l_over_t": MIN_SNAP_L_OVER_T,
            "snap_undercut_range_mm": [MIN_SNAP_UNDERCUT_MM, MAX_SNAP_UNDERCUT_MM],
            "recommended_panel_tilt_deg": [MIN_PANEL_TILT_DEG, MAX_PANEL_TILT_DEG],
            "min_cg_edge_margin_mm": MIN_CG_EDGE_MARGIN_MM,
        }
    }
    if not isinstance(spec, dict):
        _fail(failures, "IOT-PIN-01", "IoT specification root must be a JSON object.", "E1_datasheet")
        coverage = _rule_coverage(evaluated, failures, warnings)
        metrics["rule_coverage"] = coverage
        metrics["rules_evaluated"] = 0
        return {
            "status": "FAIL",
            "failure_count": len(failures),
            "warning_count": len(warnings),
            "failures": failures,
            "warnings": warnings,
            "metrics": metrics,
        }

    mcu = _section(spec, "mcu", "IOT-PIN-01", failures)
    hmi = _section(spec, "hmi", "IOT-HMI-01", failures)
    enclosure = _section(spec, "enclosure", "IOT-ENCL-01", failures)
    metrics["mcu"] = _check_mcu(mcu, failures, warnings, evaluated) if mcu is not None else {}
    metrics["hmi"] = _check_hmi(hmi, failures, warnings, evaluated) if hmi is not None else {}
    metrics["enclosure"] = _check_enclosure(enclosure, failures, warnings, evaluated) if enclosure is not None else {}
    coverage = _rule_coverage(evaluated, failures, warnings)
    metrics["rule_coverage"] = coverage
    metrics["rules_evaluated"] = sum(1 for value in coverage.values() if value != "NOT_EVALUATED")
    return {
        "status": "FAIL" if failures else ("WARN" if warnings else "PASS"),
        "failure_count": len(failures),
        "warning_count": len(warnings),
        "failures": failures,
        "warnings": warnings,
        "metrics": metrics,
    }


# Friendly aliases for repository callers and third-party gate runners.
run_iot_gate = check_iot_spec
evaluate_spec = check_iot_spec


def _input_error_report(message: str) -> Dict[str, Any]:
    return {
        "status": "FAIL",
        "failure_count": 1,
        "warning_count": 0,
        "failures": ["IOT-PIN-01 [FAIL] [E1_datasheet]: " + message],
        "warnings": [],
        "metrics": {},
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-dependency desktop-IoT electrical/HMI/enclosure gate")
    parser.add_argument("spec", type=Path, help="Path to iot-spec.json")
    parser.add_argument("--out", type=Path, default=None, help="Also write the standard JSON report to this path")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report = _input_error_report("Cannot read/parse IoT specification '%s': %s" % (args.spec, exc))
    else:
        try:
            report = check_iot_spec(spec)
        except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, ZeroDivisionError) as exc:
            report = _input_error_report("Gate evaluation aborted on malformed input: %s: %s" % (type(exc).__name__, exc))

    if args.out is not None:
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            report = _input_error_report("Cannot write report '%s': %s" % (args.out, exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["failure_count"] else 0


if __name__ == "__main__":
    sys.exit(main())
