#!/usr/bin/env python3
"""Standard-library tests for iot_gate.py and iot_primitives.py (Python 3.9)."""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from iot_gate import RULE_IDS, check_iot_spec  # noqa: E402


def _load_iot_primitives():
    candidates = [
        HERE / "iot_primitives.py",  # staging hand-off directory
        HERE.parent / "fab_cad" / "iot_primitives.py",  # merged tools/fab_gates layout
    ]
    for candidate in candidates:
        if candidate.is_file():
            spec = importlib.util.spec_from_file_location("iot_primitives", candidate)
            if spec is None or spec.loader is None:
                break
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise RuntimeError("Cannot locate iot_primitives.py in staging or merged repository layout")


iot_primitives = _load_iot_primitives()
GATE_PATH = HERE / "iot_gate.py"
RULE_RE = re.compile(r"IOT-(?:PIN|HMI|ENCL)-\d{2}")


def pass_fixture():
    """Fresh all-green XIAO ESP32-C3 desktop environment-hub fixture."""
    return {
        "mcu": {
            "board": "xiao_esp32c3",
            "wifi_enabled": True,
            "ldo_max_ma": 500,
            "pin_map": [
                {"gpio": "D4", "role": "i2c_sda", "peripheral": "i2c_bus0", "pull_mode": "external_pullup", "debounce": "n/a"},
                {"gpio": "D5", "role": "i2c_scl", "peripheral": "i2c_bus0", "pull_mode": "external_pullup", "debounce": "n/a"},
                {"gpio": "D2", "role": "analog_input", "peripheral": "light_sensor_adc1", "pull_mode": "none", "debounce": "n/a"},
                {"gpio": "D10", "role": "ec11_a", "peripheral": "rotary_encoder", "pull_mode": "internal_pullup", "debounce": "software_20ms"},
            ],
            "i2c_devices": [
                {"name": "oled", "addr_hex": "0x3C", "bus_id": 0},
                {"name": "sht40", "addr_hex": "0x44", "bus_id": 0},
            ],
            "i2c_pullup_kohm": 4.7,
            # 380 mA is below the inclusive 80% limit of 400 mA.
            "power_budget_ma": {"mcu_peak_ma": 300, "peripherals_peak_ma": 80},
        },
        "hmi": {
            "displays": [
                {
                    "name": "oled_1p3",
                    "aa_mm": [29.42, 14.7],
                    "glass_mm": [35.4, 33.5],
                    "window_mm": [29.82, 15.1],
                    "offset_mm": [0, 0],
                    "fpc_bend_radius_mm": 1.5,
                    "fpc_clearance_mm": 3.5,
                }
            ],
            "rotary_encoders": [
                {"name": "ec11", "knob_dia_mm": 25, "radial_clearance_mm": 8.0, "pull_mode": "internal_pullup", "debounce": "software_20ms"}
            ],
            "buttons": [
                {"name": "left", "pos_mm": [0, 0], "cap_gap_mm": 0.30, "pull_mode": "internal_pullup", "debounce": "rc_10ms_plus_software"},
                {"name": "right", "pos_mm": [12, 0], "cap_gap_mm": 0.40, "pull_mode": "external_pullup", "debounce": "software_25ms"},
            ],
            "indicators": [
                {"name": "status", "type": "status_led", "wall_mm": 1.2, "offset_mm": 0, "area_ratio": 1.0},
                {"name": "buzzer", "type": "passive_buzzer", "wall_mm": 1.6, "offset_mm": 1.0, "area_ratio": 0.8},
            ],
        },
        "enclosure": {
            "usb_c_cutout": {"w_mm": 14.0, "h_mm": 8.2, "wall_thickness_mm": 2.0},
            "antenna_keepout": {"min_metal_dist_mm": 5.0, "overhead_metal": False},
            "thermal_sensors": [
                {"name": "sht40", "dist_to_heat_source_mm": 15.0, "isolated_chamber": False, "vent_holes": []}
            ],
            "fastening": {
                "method": "snap_fit",
                "snap_length_mm": 10.0,
                "snap_thickness_mm": 1.6,
                "undercut_mm": 0.9,
                "screw_size": "M2.5",
                "glue_sealed": False,
            },
            "ergonomics": {"panel_tilt_deg": 25, "cg_xy_mm": [0, 0], "footprint_rect_mm": [-20, -20, 20, 20]},
        },
    }


def failure_rule_ids(report):
    result = set()
    for finding in report["failures"]:
        match = RULE_RE.search(finding)
        if match:
            result.add(match.group(0))
    return result


class IoTGateFixtureTests(unittest.TestCase):
    maxDiff = None

    def assert_only_failure_rule(self, report, expected_rule):
        self.assertEqual(report["status"], "FAIL", report)
        self.assertGreater(report["failure_count"], 0, report)
        self.assertIn(expected_rule, failure_rule_ids(report), report["failures"])
        self.assertEqual(failure_rule_ids(report), {expected_rule}, report["failures"])

    def test_01_full_green_pass_covers_all_15_rules(self):
        report = check_iot_spec(pass_fixture())
        self.assertEqual(report["status"], "PASS", report)
        self.assertEqual(report["failure_count"], 0, report)
        self.assertEqual(report["warning_count"], 0, report)
        self.assertEqual(report["failures"], [])
        self.assertEqual(report["warnings"], [])
        self.assertEqual(len(RULE_IDS), 15)
        coverage = report["metrics"]["rule_coverage"]
        self.assertEqual(set(coverage), set(RULE_IDS))
        self.assertEqual({rule: state for rule, state in coverage.items() if state != "PASS"}, {}, coverage)
        self.assertEqual(report["metrics"]["rules_evaluated"], 15)
        self.assertEqual(report["metrics"]["mcu"]["power"]["total_peak_ma"], 380)
        self.assertLessEqual(report["metrics"]["mcu"]["power"]["ldo_utilization_pct"], 80.0)

    def test_02_strapping_pin_pulldown_fails_pin_01(self):
        spec = pass_fixture()
        spec["mcu"]["pin_map"].append(
            {"gpio": 9, "role": "buzzer_output", "peripheral": "buzzer", "pull_mode": "strong_pulldown", "debounce": "n/a"}
        )
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-PIN-01")

    def test_03_wifi_adc2_analogue_input_fails_pin_02(self):
        spec = pass_fixture()
        spec["mcu"]["pin_map"][2]["gpio"] = "D3"  # XIAO ESP32-C3 D3 = GPIO5 = ADC2
        report = check_iot_spec(spec)
        self.assert_only_failure_rule(report, "IOT-PIN-02")
        self.assertEqual(report["metrics"]["mcu"]["pin_map"][2]["adc_group"], "ADC2")

    def test_04_i2c_address_conflict_fails_pin_03(self):
        spec = pass_fixture()
        spec["mcu"]["i2c_devices"][1]["addr_hex"] = "0x3C"
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-PIN-03")

    def test_05_ldo_peak_over_80_percent_fails_pin_04(self):
        spec = pass_fixture()
        spec["mcu"]["power_budget_ma"]["mcu_peak_ma"] = 350  # 350 + 80 = 430 > 400
        report = check_iot_spec(spec)
        self.assert_only_failure_rule(report, "IOT-PIN-04")
        self.assertGreater(report["metrics"]["mcu"]["power"]["ldo_utilization_pct"], 80.0)

    def test_06_fpc_radius_and_relief_fail_hmi_02(self):
        spec = pass_fixture()
        spec["hmi"]["displays"][0]["fpc_bend_radius_mm"] = 1.4
        spec["hmi"]["displays"][0]["fpc_clearance_mm"] = 2.5
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-HMI-02")

    def test_07_usb_c_small_opening_and_thick_floor_fail_encl_01(self):
        spec = pass_fixture()
        spec["enclosure"]["usb_c_cutout"].update({"w_mm": 13.5, "h_mm": 8.0, "wall_thickness_mm": 2.4})
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-ENCL-01")

    def test_08_antenna_metal_intrusion_fails_encl_02(self):
        spec = pass_fixture()
        spec["enclosure"]["antenna_keepout"] = {"min_metal_dist_mm": 3.0, "overhead_metal": True}
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-ENCL-02")

    def test_09_sensor_near_heat_without_isolated_ventilation_fails_encl_03(self):
        spec = pass_fixture()
        spec["enclosure"]["thermal_sensors"][0].update(
            {"dist_to_heat_source_mm": 8.0, "isolated_chamber": False, "vent_holes": []}
        )
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-ENCL-03")

    def test_10_display_aa_occlusion_fails_hmi_01(self):
        spec = pass_fixture()
        spec["hmi"]["displays"][0]["window_mm"] = [29.0, 14.0]
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-HMI-01")

    def test_11_button_pitch_fails_hmi_03(self):
        spec = pass_fixture()
        spec["hmi"]["buttons"][1]["pos_mm"] = [11.0, 0]
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-HMI-03")

    def test_12_buzzer_alignment_and_area_fail_hmi_04(self):
        spec = pass_fixture()
        spec["hmi"]["indicators"][1].update({"offset_mm": 1.2, "area_ratio": 0.75})
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-HMI-04")

    def test_13_missing_mechanical_debounce_fails_hmi_05(self):
        spec = pass_fixture()
        del spec["hmi"]["rotary_encoders"][0]["debounce"]
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-HMI-05")

    def test_14_short_snap_cantilever_fails_encl_04(self):
        spec = pass_fixture()
        spec["enclosure"]["fastening"]["snap_length_mm"] = 6.0
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-ENCL-04")

    def test_15_cg_margin_under_10mm_fails_encl_05(self):
        spec = pass_fixture()
        spec["enclosure"]["ergonomics"]["cg_xy_mm"] = [11, 0]
        report = check_iot_spec(spec)
        self.assert_only_failure_rule(report, "IOT-ENCL-05")
        self.assertEqual(report["metrics"]["enclosure"]["ergonomics"]["cg_edge_margin_mm"], 9.0)

    def test_16_gpio_reuse_fails_pin_05(self):
        spec = pass_fixture()
        spec["mcu"]["pin_map"][3]["gpio"] = "D4"
        self.assert_only_failure_rule(check_iot_spec(spec), "IOT-PIN-05")

    def test_17_missing_critical_field_never_silently_passes(self):
        spec = pass_fixture()
        del spec["mcu"]["ldo_max_ma"]
        report = check_iot_spec(spec)
        self.assert_only_failure_rule(report, "IOT-PIN-04")
        self.assertTrue(any("ldo_max_ma" in finding for finding in report["failures"]))
        root_report = check_iot_spec([])
        self.assertEqual(root_report["status"], "FAIL")
        self.assertGreater(root_report["failure_count"], 0)

    def test_18_wifi_disabled_allows_adc2_and_isolated_sensor_can_pass(self):
        spec = pass_fixture()
        spec["mcu"]["wifi_enabled"] = False
        spec["mcu"]["pin_map"][2]["gpio"] = "D3"
        spec["enclosure"]["thermal_sensors"][0].update(
            {"dist_to_heat_source_mm": 8.0, "isolated_chamber": True, "vent_holes": {"top": 1, "bottom": 1}}
        )
        report = check_iot_spec(spec)
        self.assertEqual(report["status"], "PASS", report)

    def test_19_s3_pin_mapping_and_parallel_i2c_pullups(self):
        spec = pass_fixture()
        spec["mcu"]["board"] = "xiao_esp32s3"
        for pin, gpio in zip(spec["mcu"]["pin_map"], [6, 7, 5, 9]):
            pin["gpio"] = gpio
        spec["mcu"]["i2c_pullup_kohm"] = [10.0, 10.0, 100.0]  # parallel = 4.7619 kOhm
        report = check_iot_spec(spec)
        self.assertEqual(report["status"], "PASS", report)
        self.assertAlmostEqual(report["metrics"]["mcu"]["i2c_pullup_kohm_by_bus"]["0"], 4.7619047619)

    def test_20_cli_json_file_and_exit_codes(self):
        with tempfile.TemporaryDirectory(prefix="iot-gate-test-") as temp_dir:
            root = Path(temp_dir)
            spec_path = root / "iot-spec.json"
            report_path = root / "report.json"
            spec_path.write_text(json.dumps(pass_fixture()), encoding="utf-8")
            passed = subprocess.run(
                [sys.executable, str(GATE_PATH), str(spec_path), "--out", str(report_path)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
            self.assertEqual(json.loads(passed.stdout)["status"], "PASS")
            self.assertEqual(json.loads(report_path.read_text(encoding="utf-8"))["status"], "PASS")

            bad = pass_fixture()
            bad["enclosure"]["antenna_keepout"]["min_metal_dist_mm"] = 1.0
            spec_path.write_text(json.dumps(bad), encoding="utf-8")
            failed = subprocess.run(
                [sys.executable, str(GATE_PATH), str(spec_path)], text=True, capture_output=True, check=False
            )
            self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
            self.assertEqual(json.loads(failed.stdout)["status"], "FAIL")

            spec_path.write_text("{bad json", encoding="utf-8")
            malformed = subprocess.run(
                [sys.executable, str(GATE_PATH), str(spec_path)], text=True, capture_output=True, check=False
            )
            self.assertEqual(malformed.returncode, 1, malformed.stdout + malformed.stderr)
            self.assertEqual(json.loads(malformed.stdout)["failure_count"], 1)


class IoTPrimitiveTests(unittest.TestCase):
    def test_21_screen_bezel_window_step_and_fpc_relief(self):
        result = iot_primitives.screen_bezel_spec(29.42, 14.7, 35.4, 33.5)
        self.assertEqual(result["window_mm"], [29.42, 14.7])
        self.assertEqual(result["locating_step_mm"], [35.8, 33.9])
        self.assertEqual(result["fpc_edge"], "bottom")
        self.assertEqual(result["fpc_clearance_mm"], 3.5)
        self.assertEqual(result["minimum_fpc_bend_radius_mm"], 1.5)
        self.assertGreaterEqual(min(result["bezel_overlap_per_side_mm"]), 1.2)
        self.assertTrue(result["glass_edge_pressure_forbidden"])

    def test_22_usb_c_recess_has_safe_floor_and_gate_compatible_dimensions(self):
        result = iot_primitives.usb_c_recess_spec()
        self.assertEqual(result["recess_mm"], [14.8, 9.0])
        self.assertEqual(result["recess_depth_mm"], 1.5)
        self.assertEqual(result["wall_thickness_mm"], 2.0)
        spec = pass_fixture()
        spec["enclosure"]["usb_c_cutout"] = result["gate_cutout"]
        self.assertEqual(check_iot_spec(spec)["status"], "PASS")

    def test_23_snap_fit_ratio_and_strain_estimate(self):
        result = iot_primitives.snap_fit_cantilever_spec()
        self.assertEqual(result["length_thickness_ratio"], 6.25)
        self.assertAlmostEqual(result["max_strain_pct"], 2.16)
        self.assertTrue(result["valid"])
        self.assertLessEqual(result["max_strain"], result["allowable_strain"])

    def test_24_sensor_louvers_have_symmetric_top_bottom_convection(self):
        result = iot_primitives.sensor_vent_louver_spec()
        self.assertEqual(result["slot_count_per_face"], 4)
        self.assertEqual(result["total_slot_count"], 8)
        self.assertEqual(result["slot_length_mm"], 16.0)
        self.assertEqual(result["vent_holes"], {"top": 4, "bottom": 4})
        self.assertEqual(result["top_coordinates_xy"], result["bottom_coordinates_xy"])
        self.assertEqual(result["coordinates_xy"][0], [0.0, -4.8])
        spec = pass_fixture()
        spec["enclosure"]["thermal_sensors"][0].update(
            {"dist_to_heat_source_mm": 8.0, "isolated_chamber": True, "vent_holes": result["vent_holes"]}
        )
        self.assertEqual(check_iot_spec(spec)["status"], "PASS")

    def test_25_primitives_reject_unsafe_or_impossible_dimensions(self):
        with self.assertRaises(ValueError):
            iot_primitives.screen_bezel_spec(10, 10, 11, 11)
        with self.assertRaises(ValueError):
            iot_primitives.screen_bezel_spec(10, 10, 14, 14, fpc_clearance_mm=2.0)
        with self.assertRaises(ValueError):
            iot_primitives.usb_c_recess_spec(wall_mm=2.1)
        with self.assertRaises(ValueError):
            iot_primitives.snap_fit_cantilever_spec(beam_len_mm=5.0)
        with self.assertRaises(ValueError):
            iot_primitives.snap_fit_cantilever_spec(undercut_mm=1.3)
        with self.assertRaises(ValueError):
            iot_primitives.sensor_vent_louver_spec(slot_pitch_mm=1.6)

    def test_26_screen_bezel_exact_boundary_tolerates_float_rounding(self):
        # (31.82 - 29.42) / 2 == 1.1999999999999993 in IEEE 754 float64; must not fail margin=1.2.
        result = iot_primitives.screen_bezel_spec(29.42, 14.7, 31.82, 17.1, bezel_margin_mm=1.2)
        self.assertEqual(result["bezel_overlap_per_side_mm"], [1.2, 1.2])
        with self.assertRaises(ValueError):
            iot_primitives.screen_bezel_spec(29.42, 14.7, 31.80, 17.1, bezel_margin_mm=1.2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
