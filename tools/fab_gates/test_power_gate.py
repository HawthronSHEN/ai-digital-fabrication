#!/usr/bin/env python3
"""Standard-library unit tests and deterministic fixtures for power_gate.py."""

from __future__ import annotations

import copy
import importlib.util
import json
import math
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from power_gate import (  # noqa: E402
    check_power_spec,
    cylinder_to_aabb_distance_mm,
)


def _load_power_primitives():
    candidates = [
        HERE / "power_primitives.py",  # staging hand-off directory
        HERE.parent / "fab_cad" / "power_primitives.py",  # merged tools/fab_gates layout
    ]
    for candidate in candidates:
        if candidate.is_file():
            spec = importlib.util.spec_from_file_location("power_primitives", candidate)
            if spec is None or spec.loader is None:
                break
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise RuntimeError("Cannot locate power_primitives.py in staging or merged repository layout")


power_primitives = _load_power_primitives()
GATE_PATH = HERE / "power_gate.py"
RULE_RE = re.compile(r"PWR-[A-Z]+-\d{2}")


def pass_fixture() -> dict:
    """Return a fresh, fully green 1S LiPo fixture (no shared mutable state)."""
    return {
        "battery": {
            "chemistry": "lipo",
            "cells_s": 1,
            "capacity_mah": 2000,
            "max_c": 10,
            "bbox_mm": [70, 45, 10],
            "center_mm": [0, 0, 15],
            "has_bms": True,
            "chamber_inner_mm": [72, 47, 12],
        },
        "power_path": {
            "input_source": "usb_5v",
            "charge_ic": "BQ24074",
            "allow_load_during_charge": True,
            "load_sharing": True,
            "reverse_polarity_protection": "P-MOS ideal-diode reverse protection",
            "fuse_or_ptc_a": 5.0,
            "uvlo_cut_v": 3.0,
            "uvlo_recover_v": 3.2,
        },
        "rails": [
            {
                "name": "3V3_LOGIC",
                "vin_v": 5.0,
                "vout_v": 3.3,
                "i_typ_ma": 200,
                "i_peak_ma": 400,
                "regulator_type": "ldo",
                # Exactly 1.25x peak also tests the inclusive margin boundary.
                "rated_ma": 500,
                "theta_ja_c_per_w": 50,
                "adjacent_material": "PETG",
                "near_pla": False,
                "pla_clearance_mm": 8.0,
            }
        ],
        "harness": {
            "awg": 22,
            "length_mm": 200,
            "i_peak_a": 1.0,
            "connector_type": "XT30U",
            "connector_rated_a": 5.0,
            "connector_polarity": "Keyed XT30U; battery positive to VBUS+, negative to VBUS-; continuity verified",
            "strain_relief": {
                "enabled": True,
                "type": "s_labyrinth",
                "exit_fillet_r_mm": 1.5,
            },
        },
        "fasteners": [
            {
                "name": "M3_RIGHT",
                "center_xy": [50, 0],
                "z_min": 10,
                "z_max": 20,
                "radius_mm": 1.5,
            },
            {
                "name": "M3_REAR",
                "center_xy": [0, 40],
                "z_min": 10,
                "z_max": 20,
                "radius_mm": 1.5,
            },
        ],
    }


def failure_rule_ids(report: dict) -> set[str]:
    return {match.group(0) for finding in report["failures"] if (match := RULE_RE.search(finding))}


class PowerGateFixtureTests(unittest.TestCase):
    maxDiff = None

    def assert_only_failure_rule(self, report: dict, expected_rule: str) -> None:
        self.assertEqual(report["status"], "FAIL", report)
        self.assertGreater(report["failure_count"], 0, report)
        self.assertIn(expected_rule, failure_rule_ids(report), report["failures"])
        self.assertEqual(failure_rule_ids(report), {expected_rule}, report["failures"])

    def test_01_full_green_pass_fixture(self) -> None:
        report = check_power_spec(pass_fixture())
        self.assertEqual(report["status"], "PASS", report)
        self.assertEqual(report["failure_count"], 0, report)
        self.assertEqual(report["warning_count"], 0, report)
        self.assertEqual(report["failures"], [])
        self.assertEqual(report["warnings"], [])
        self.assertAlmostEqual(report["metrics"]["rails"][0]["ldo_temp_rise_c"], 17.0)
        self.assertLess(report["metrics"]["harness"]["voltage_drop_pct"], 3.0)

    def test_02_fastener_puncture_under_3mm_fails(self) -> None:
        spec = pass_fixture()
        # Battery right face is X=35; screw axis at X=38 and radius 1.5
        # leaves only 1.5 mm to the actual battery envelope.
        spec["fasteners"][0]["center_xy"] = [38, 0]
        report = check_power_spec(spec)
        self.assert_only_failure_rule(report, "PWR-MECH-01")
        self.assertLess(report["metrics"]["mechanics"]["minimum_fastener_distance_mm"], 3.0)

    def test_03_2s_without_bms_fails(self) -> None:
        spec = pass_fixture()
        spec["battery"]["cells_s"] = 2
        spec["battery"]["has_bms"] = False
        report = check_power_spec(spec)
        self.assert_only_failure_rule(report, "PWR-SAFE-05")

    def test_04_tp4056_without_load_sharing_fails(self) -> None:
        spec = pass_fixture()
        spec["power_path"]["charge_ic"] = "TP4056"
        spec["power_path"]["load_sharing"] = False
        report = check_power_spec(spec)
        self.assert_only_failure_rule(report, "PWR-SAFE-01")

    def test_05_thin_wire_voltage_drop_and_ampacity_fail(self) -> None:
        spec = pass_fixture()
        spec["harness"]["awg"] = 28
        spec["harness"]["length_mm"] = 1000
        report = check_power_spec(spec)
        self.assert_only_failure_rule(report, "PWR-THERM-01")
        self.assertGreater(report["metrics"]["harness"]["voltage_drop_pct"], 3.0)
        self.assertGreater(
            report["metrics"]["harness"]["i_peak_a"],
            report["metrics"]["harness"]["ampacity_limit_a"],
        )

    def test_06_missing_critical_field_never_silently_passes(self) -> None:
        spec = pass_fixture()
        del spec["battery"]["max_c"]
        report = check_power_spec(spec)
        self.assert_only_failure_rule(report, "PWR-BOM-01")
        self.assertTrue(any("max_c" in finding for finding in report["failures"]))

    def test_07_ldo_overtemperature_and_uvlo_hysteresis_fail(self) -> None:
        spec = pass_fixture()
        spec["rails"][0]["theta_ja_c_per_w"] = 300  # 0.34 W -> 102 C rise
        spec["power_path"]["uvlo_recover_v"] = 3.1  # 0.10 V hysteresis
        report = check_power_spec(spec)
        self.assertEqual(report["status"], "FAIL")
        self.assertEqual(failure_rule_ids(report), {"PWR-THERM-02", "PWR-SAFE-04"})
        self.assertGreater(report["metrics"]["rails"][0]["ldo_temp_rise_c"], 45.0)

    def test_08_pouch_expansion_under_10_percent_fails(self) -> None:
        spec = pass_fixture()
        spec["battery"]["chamber_inner_mm"][2] = 10.9
        report = check_power_spec(spec)
        self.assert_only_failure_rule(report, "PWR-MECH-02")
        self.assertLess(report["metrics"]["battery"]["thickness_expansion_allowance_pct"], 10.0)

    def test_09_exact_cylinder_aabb_distance_radial_axial_and_corner(self) -> None:
        box_min, box_max = [0, 0, 0], [10, 10, 10]
        radial = cylinder_to_aabb_distance_mm([15, 0], 0, 10, 2, box_min, box_max)
        axial = cylinder_to_aabb_distance_mm([0, 0], 13, 15, 1, box_min, box_max)
        combined = cylinder_to_aabb_distance_mm([15, 0], 13, 15, 2, box_min, box_max)
        self.assertAlmostEqual(radial, 3.0)
        self.assertAlmostEqual(axial, 3.0)
        self.assertAlmostEqual(combined, math.sqrt(18.0))

    def test_10_cli_json_file_and_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory(prefix="power-gate-test-") as temp_dir:
            root = Path(temp_dir)
            spec_path = root / "power-spec.json"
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

            bad_spec = pass_fixture()
            bad_spec["battery"]["cells_s"] = 2
            bad_spec["battery"]["has_bms"] = False
            spec_path.write_text(json.dumps(bad_spec), encoding="utf-8")
            failed = subprocess.run(
                [sys.executable, str(GATE_PATH), str(spec_path)],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
            self.assertEqual(json.loads(failed.stdout)["status"], "FAIL")


    def test_14_boost_underreported_harness_peak_fails(self) -> None:
        spec = pass_fixture()
        spec["rails"] = [
            {
                "name": "boost_12v_2a",
                "vin_v": 6.0,
                "vout_v": 12.0,
                "i_typ_ma": 1500,
                "i_peak_ma": 2000,
                "rated_ma": 3000,
                "regulator_type": "boost",
                "pla_clearance_mm": 6.0,
            }
        ]
        # 12V * 2A / (6V * 0.85) = 4.706A input current; declaring 2.2A must fail PWR-BOM-01
        spec["harness"]["i_peak_a"] = 2.2
        report = check_power_spec(spec)
        self.assertEqual(report["status"], "FAIL")
        self.assertIn("PWR-BOM-01", failure_rule_ids(report))
        self.assertGreater(report["metrics"]["rail_input_peak_est_a"], 4.5)


class PowerPrimitiveTests(unittest.TestCase):
    def test_11_battery_chamber_dimensions_keepout_and_manifold_contract(self) -> None:
        result = power_primitives.battery_chamber_spec([70, 45, 10], "lipo", wall_mm=2.0)
        self.assertEqual(result["inner_mm"], [71.0, 46.0, 11.0])
        self.assertEqual(result["outer_mm"], [75.0, 50.0, 13.0])
        self.assertEqual(result["keepout_bbox_mm"], [76.0, 51.0, 17.0])
        self.assertEqual(result["fastener_keepout_mm"], 3.0)
        self.assertTrue(result["topology_contract"]["two_manifold"])
        self.assertEqual(result["topology_contract"]["open_edges"], 0)

    def test_12_strain_relief_is_true_two_arc_s_with_safe_exit_radius(self) -> None:
        result = power_primitives.strain_relief_channel_spec(3.0, wall_mm=2.0)
        arcs = result["centerline"]["arcs"]
        self.assertEqual(len(arcs), 2)
        self.assertEqual({arc["direction"] for arc in arcs}, {"cw", "ccw"})
        self.assertEqual(arcs[0]["end_xy"], arcs[1]["start_xy"])
        self.assertGreaterEqual(result["exit_fillet_r_mm"], 1.5)
        self.assertGreater(result["centerline_length_mm"], 0.0)
        self.assertTrue(result["topology_contract"]["two_manifold"])

    def test_13_primitive_rejects_invalid_dimensions(self) -> None:
        with self.assertRaises(ValueError):
            power_primitives.battery_chamber_spec([70, 45, 0], "lipo")
        with self.assertRaises(ValueError):
            power_primitives.strain_relief_channel_spec(0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
