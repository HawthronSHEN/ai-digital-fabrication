#!/usr/bin/env python3
"""Zero-dependency acoustic gate for speaker cavities, MEMS microphone arrays,
I2S amplifiers and their power path (acoustic-audio Wave 2-2, Track B).

Public rule mapping (15 rules, shared contract):

  AUDIO-CAV-01  Acoustic short-circuit isolation (sealed cavity + gasket)
  AUDIO-CAV-02  Effective rear-cavity volume (>= 0.025 * D^2 cm3)
  AUDIO-CAV-03  Grille open-area ratio, hole size and grille thickness
  AUDIO-CAV-04  Cavity wall thickness and unsupported-span ribbing
  AUDIO-CAV-05  Cone-to-grille clearance (anti bottoming)
  AUDIO-MIC-01  Mic port coaxiality and sealed acoustic path
  AUDIO-MIC-02  Mic duct length/diameter ratio (resonance avoidance)
  AUDIO-MIC-03  Mic-speaker isolation / AEC / no shared rigid baffle
  AUDIO-MIC-04  Multi-mic spacing and acoustic field-of-view clearance
  AUDIO-MIC-05  Dust/wind mesh and bottom-port PCB hole verification
  AUDIO-PWR-01  Amplifier-speaker impedance and power matching
  AUDIO-PWR-02  Supply headroom, decoupling and 3.3V LDO prohibition
  AUDIO-PWR-03  BTL output grounding / shorting prohibition
  AUDIO-PWR-04  I2S pin conflicts, strapping and debug-port keep-out
  AUDIO-PWR-05  Star ground return and pop/click suppression

Usage:
    python3 audio_gate.py <audio-spec.json> [--out report.json]

Units: mm, cm3, Ohm, W, A, V, uF, dB.  Every missing safety-critical field
yields an explicit FAIL (or WARN when the field is only informational); no
exception or absent input is silently converted into a PASS.

Interpretation notes (deterministic, documented on purpose):
  * ``amp_output_w`` is the per-channel declared output; the *effective*
    power into a given speaker is capped by the rail: BTL Vpk = Vsupply,
    single-ended Vpk = Vsupply / 2, P = Vpk^2 / (2 R).  This matches
    MAX98357A (5 V, 4 Ohm -> 3.1 W) and prevents an SE stage from being
    credited with BTL-level output.
  * ``AUDIO-CAV-05`` is tiered like CAV-03/04: clearance < 2.0 mm is the hard
    bottoming FAIL, 2.0 mm <= clearance < max(2.5, 2*xmax) is a WARN.
  * Two I2S bus entries that share one ``bus_id`` describe one peripheral
    (e.g. stereo L/R INMP441 sharing BCLK/LRCLK with separate data pins);
    identical clock pins on *different* bus ids are a conflict.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

RULE_IDS = (
    "AUDIO-CAV-01",
    "AUDIO-CAV-02",
    "AUDIO-CAV-03",
    "AUDIO-CAV-04",
    "AUDIO-CAV-05",
    "AUDIO-MIC-01",
    "AUDIO-MIC-02",
    "AUDIO-MIC-03",
    "AUDIO-MIC-04",
    "AUDIO-MIC-05",
    "AUDIO-PWR-01",
    "AUDIO-PWR-02",
    "AUDIO-PWR-03",
    "AUDIO-PWR-04",
    "AUDIO-PWR-05",
)

EPS = 1e-9

# AUDIO-CAV-*
CAVITY_VOLUME_FACTOR = 0.025  # cm3 per mm^2 of speaker diameter
GRILLE_RATIO_PASS = 0.45
GRILLE_RATIO_HARD_FAIL = 0.35
MIN_GRILLE_HOLE_MM = 1.8
MAX_GRILLE_THICKNESS_MM = 2.5
WALL_PASS_MM = 2.4
WALL_HARD_FAIL_MM = 2.0
MAX_UNSUPPORTED_SPAN_MM = 60.0
MIN_CONE_CLEARANCE_MM = 2.5
CONE_CLEARANCE_HARD_FAIL_MM = 2.0
CONE_CLEARANCE_XMAX_FACTOR = 2.0

# AUDIO-MIC-*
MAX_PORT_OFFSET_MM = 0.5
DUCT_RATIO_PASS = 3.0
DUCT_RATIO_HARD_FAIL = 4.0
PORT_DIA_PASS_MM = 1.5
PORT_DIA_HARD_FAIL_MM = 1.0
MIN_MIC_SPEAKER_DIST_MM = 40.0
MIN_MIC_SPACING_MM = 20.0
PORT_TYPES = {"bottom_port", "top_port"}
MIC_ROLE_KEYS = ("mic", "array", "input", "capture")
AMP_ROLE_KEYS = ("amp", "speaker", "dac", "output", "playback")

# AUDIO-PWR-*
SPEAKER_POWER_MARGIN = 0.8
TOTAL_PEAK_FRACTION = 0.80
LDO_PROHIBITED_ABOVE_W = 1.0
MIN_BULK_CAP_UF = 220.0
MIN_DECOUPLING_CAP_UF = 0.1
AMP_RAIL_V_MIN = 4.5
AMP_RAIL_V_MAX = 5.5
AMP_EFFICIENCY_ESTIMATE = 0.9
POP_SUPPRESSION_NONE = {"none", "off", "no", "disabled", ""}
TOPOLOGIES = {"btl", "se"}

# Board-specific keep-outs used only as heuristic WARNs (declarations in the
# spec remain the authoritative FAIL source).
ESP32_CLASSIC_STRAPPING = {0, 2, 5, 12, 15}
ESP32_S3_STRAPPING = {0, 3, 45, 46}
ESP32_CLASSIC_DEBUG = {1: "UART0 TX", 3: "UART0 RX"}
ESP32_S3_DEBUG = {43: "UART0 TX", 44: "UART0 RX", 19: "USB D-", 20: "USB D+"}


class _Findings:
    """Accumulates rule-tagged FAIL / WARN strings."""

    def __init__(self) -> None:
        self.failures: list[str] = []
        self.warnings: list[str] = []
        self.evaluated: set[str] = set()

    def fail(self, rule: str, message: str, evidence: str = "E2_calc") -> None:
        self.failures.append(f"{rule} [FAIL] [{evidence}]: {message}")

    def warn(self, rule: str, message: str, evidence: str = "E2_calc") -> None:
        self.warnings.append(f"{rule} [WARN] [{evidence}]: {message}")


def _as_float(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, str):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _number(
    mapping: dict[str, Any],
    key: str,
    label: str,
    rule: str,
    f: _Findings,
    *,
    minimum: float | None = None,
    strictly_positive: bool = False,
    missing: str = "FAIL",
) -> float | None:
    value = _as_float(mapping.get(key)) if isinstance(mapping, dict) else None
    if value is None:
        message = f"{label} '{key}' is missing or is not a finite number."
        if missing == "FAIL":
            f.fail(rule, message, "E1_datasheet")
        elif missing == "WARN":
            f.warn(rule, message, "E1_datasheet")
        return None
    if strictly_positive and value <= 0.0:
        f.fail(rule, f"{label} '{key}' must be > 0; got {value}.", "E1_datasheet")
        return None
    if minimum is not None and value < minimum - EPS:
        f.fail(rule, f"{label} '{key}' must be >= {minimum}; got {value}.", "E1_datasheet")
        return None
    return value


def _boolean(
    mapping: dict[str, Any],
    key: str,
    label: str,
    rule: str,
    f: _Findings,
    *,
    missing: str = "FAIL",
) -> bool | None:
    value = mapping.get(key) if isinstance(mapping, dict) else None
    if not isinstance(value, bool):
        message = f"{label} '{key}' must be an explicit JSON boolean (true/false)."
        if missing == "FAIL":
            f.fail(rule, message, "E1_datasheet")
        elif missing == "WARN":
            f.warn(rule, message, "E1_datasheet")
        return None
    return value


def _text(mapping: dict[str, Any], key: str, label: str, rule: str, f: _Findings, *, missing: str = "FAIL") -> str | None:
    value = mapping.get(key) if isinstance(mapping, dict) else None
    if not isinstance(value, str) or not value.strip():
        message = f"{label} '{key}' is missing or empty."
        if missing == "FAIL":
            f.fail(rule, message, "E1_datasheet")
        elif missing == "WARN":
            f.warn(rule, message, "E1_datasheet")
        return None
    return value.strip()


def _vector2(mapping: dict[str, Any], key: str, label: str, rule: str, f: _Findings) -> list[float] | None:
    value = mapping.get(key) if isinstance(mapping, dict) else None
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        f.fail(rule, f"{label} '{key}' must be a two-element numeric array [x, y] in mm.", "E1_datasheet")
        return None
    x = _as_float(value[0])
    y = _as_float(value[1])
    if x is None or y is None:
        f.fail(rule, f"{label} '{key}' contains a non-finite/non-numeric value.", "E1_datasheet")
        return None
    return [x, y]


def _section(spec: dict[str, Any], key: str, rule: str, f: _Findings, *, array: bool = False) -> Any:
    value = spec.get(key)
    expected = list if array else dict
    if not isinstance(value, expected):
        f.fail(rule, f"Top-level '{key}' must be a JSON {'array' if array else 'object'}.", "E1_datasheet")
        return None
    return value


def _round(value: float | None, digits: int = 6) -> float | None:
    return None if value is None else round(value, digits)


# ---------------------------------------------------------------------------
# Speaker cavity / grille rules
# ---------------------------------------------------------------------------


def _effective_amp_w(amp: dict[str, Any] | None, speaker_ohm: float | None, topology: str | None, amp_output_w: float | None, supply_v: float | None) -> float | None:
    """Effective per-channel power into ``speaker_ohm`` (declared, capped by rail)."""
    if amp_output_w is None:
        return None
    if topology in TOPOLOGIES and supply_v is not None and speaker_ohm is not None and speaker_ohm > 0.0:
        v_peak = supply_v if topology == "btl" else supply_v / 2.0
        rail_limited_w = (v_peak * v_peak) / (2.0 * speaker_ohm)
        return min(amp_output_w, rail_limited_w)
    return amp_output_w


def _check_speaker(spk: Any, index: int, amp: dict[str, Any] | None, f: _Findings) -> dict[str, Any]:
    tag = f"speakers[{index}]"
    if not isinstance(spk, dict):
        f.fail("AUDIO-CAV-01", f"{tag} must be a JSON object.", "E1_datasheet")
        return {"index": index, "status": "FAIL"}
    name = spk.get("name")
    label = f"{tag} {name!r}" if isinstance(name, str) and name.strip() else tag
    report: dict[str, Any] = {"index": index, "name": name if isinstance(name, str) else None}

    diameter = _number(spk, "diameter_mm", label, "AUDIO-CAV-02", f, strictly_positive=True)
    integrated = _boolean(spk, "has_integrated_enclosure", label, "AUDIO-CAV-01", f)
    bare = integrated is not True

    # AUDIO-CAV-01: front/back wave isolation for bare-cone drivers.
    if integrated is True:
        f.evaluated.add("AUDIO-CAV-01")
        report["cavity_mode"] = "integrated_enclosure"
    else:
        sealed = _boolean(spk, "acoustic_short_circuit_sealed", label, "AUDIO-CAV-01", f)
        gasket = _boolean(spk, "gasket_present", label, "AUDIO-CAV-01", f)
        if sealed is not None and gasket is not None:
            f.evaluated.add("AUDIO-CAV-01")
        if sealed is False:
            f.fail("AUDIO-CAV-01", f"{label}: bare-cone driver without sealed front/back isolation (acoustic_short_circuit_sealed=false); rear waves cancel the bass.")
        if gasket is False:
            f.fail("AUDIO-CAV-01", f"{label}: no sealing gasket/bead between driver flange and cavity (gasket_present=false); air leaks cause acoustic short circuit.")
        report["cavity_mode"] = "sealed_bare_driver" if sealed else "unsealed_bare_driver"

    # AUDIO-CAV-02: effective rear-cavity volume.
    if not bare:
        report["cavity_volume_cm3"] = None
        report["cavity_volume_rule"] = "exempt_integrated_enclosure"
    else:
        volume = _number(spk, "cavity_volume_cm3", label, "AUDIO-CAV-02", f, strictly_positive=True)
        min_volume = None if diameter is None else CAVITY_VOLUME_FACTOR * diameter * diameter
        if volume is not None and min_volume is not None:
            f.evaluated.add("AUDIO-CAV-02")
            if volume < min_volume - EPS:
                f.fail(
                    "AUDIO-CAV-02",
                    f"{label}: rear cavity {volume:.2f} cm3 is below the minimum {min_volume:.2f} cm3 for a {diameter:.1f} mm driver (0.025 * D^2); bass rolls off and sounds thin.",
                )
        report["cavity_volume_cm3"] = volume
        report["min_cavity_volume_cm3"] = _round(min_volume, 3)
        report["cavity_volume_rule"] = "sealed_bare_driver"

    # AUDIO-CAV-03: grille open-area ratio, hole size, grille thickness.
    ratio = _number(spk, "grille_open_area_ratio", label, "AUDIO-CAV-03", f)
    hole = _number(spk, "grille_hole_min_mm", label, "AUDIO-CAV-03", f, strictly_positive=True)
    thickness = _number(spk, "grille_thickness_mm", label, "AUDIO-CAV-03", f, strictly_positive=True)
    if ratio is not None:
        f.evaluated.add("AUDIO-CAV-03")
        if ratio < GRILLE_RATIO_HARD_FAIL - EPS:
            f.fail("AUDIO-CAV-03", f"{label}: grille open-area ratio {ratio:.3f} < {GRILLE_RATIO_HARD_FAIL}; output is choked and treble is muffled.")
        elif ratio < GRILLE_RATIO_PASS - EPS:
            f.warn("AUDIO-CAV-03", f"{label}: grille open-area ratio {ratio:.3f} is between {GRILLE_RATIO_HARD_FAIL} and {GRILLE_RATIO_PASS}; raise it to >= {GRILLE_RATIO_PASS}.")
    if hole is not None and hole < MIN_GRILLE_HOLE_MM - EPS:
        f.fail("AUDIO-CAV-03", f"{label}: smallest grille opening {hole:.2f} mm < {MIN_GRILLE_HOLE_MM} mm; FDM nozzles bridge it shut and highs are attenuated.")
    if thickness is not None and thickness > MAX_GRILLE_THICKNESS_MM + EPS:
        f.fail("AUDIO-CAV-03", f"{label}: grille thickness {thickness:.2f} mm > {MAX_GRILLE_THICKNESS_MM} mm; deep holes form an acoustic impedance wall.")
    report["grille"] = {"open_area_ratio": ratio, "hole_min_mm": hole, "thickness_mm": thickness}

    # AUDIO-CAV-04: wall thickness and unsupported-span ribbing.
    wall = _number(spk, "wall_thickness_mm", label, "AUDIO-CAV-04", f, strictly_positive=True)
    span = _number(spk, "max_unsupported_span_mm", label, "AUDIO-CAV-04", f, strictly_positive=True)
    if wall is not None:
        f.evaluated.add("AUDIO-CAV-04")
        if wall < WALL_HARD_FAIL_MM - EPS:
            f.fail("AUDIO-CAV-04", f"{label}: cavity wall {wall:.2f} mm < {WALL_HARD_FAIL_MM} mm; the FDM box resonates and buzzes.")
        elif wall < WALL_PASS_MM - EPS:
            f.warn("AUDIO-CAV-04", f"{label}: cavity wall {wall:.2f} mm is below {WALL_PASS_MM} mm; box resonance risk, thicken to >= {WALL_PASS_MM} mm.")
    ribs = None
    if span is not None:
        f.evaluated.add("AUDIO-CAV-04")
        ribs = _boolean(spk, "internal_ribs", label, "AUDIO-CAV-04", f)
        if span > MAX_UNSUPPORTED_SPAN_MM + EPS and ribs is not True:
            f.fail(
                "AUDIO-CAV-04",
                f"{label}: unsupported span {span:.1f} mm > {MAX_UNSUPPORTED_SPAN_MM} mm but internal_ribs is not true; add ribs or a brace.",
            )
    report["wall_thickness_mm"] = wall
    report["max_unsupported_span_mm"] = span
    report["internal_ribs"] = ribs

    # AUDIO-CAV-05: cone clearance to the grille.
    xmax = _number(spk, "xmax_mm", label, "AUDIO-CAV-05", f, minimum=0.0)
    clearance = _number(spk, "cone_clearance_mm", label, "AUDIO-CAV-05", f)
    if xmax is not None and clearance is not None:
        f.evaluated.add("AUDIO-CAV-05")
        required = max(MIN_CONE_CLEARANCE_MM, CONE_CLEARANCE_XMAX_FACTOR * xmax)
        if clearance < CONE_CLEARANCE_HARD_FAIL_MM - EPS:
            f.fail("AUDIO-CAV-05", f"{label}: cone-to-grille clearance {clearance:.2f} mm < {CONE_CLEARANCE_HARD_FAIL_MM} mm; the cone bottoms out on the grille at volume (distortion/破音).")
        elif clearance < required - EPS:
            f.warn("AUDIO-CAV-05", f"{label}: cone clearance {clearance:.2f} mm is below max(2.5, 2.0 * xmax) = {required:.2f} mm; raise the grille standoff.")
        report["cone_clearance_required_mm"] = _round(required, 3)
    report["cone_clearance_mm"] = clearance
    report["xmax_mm"] = xmax

    # AUDIO-PWR-01: impedance and power matching against the amplifier.
    ohm = _number(spk, "rated_ohm", label, "AUDIO-PWR-01", f, strictly_positive=True)
    watts = _number(spk, "rated_w", label, "AUDIO-PWR-01", f, strictly_positive=True)
    report["effective_amp_w"] = None
    if amp is not None:
        amp_min_ohm = _as_float(amp.get("amp_min_ohm"))
        amp_output_w = _as_float(amp.get("amp_output_w"))
        supply_v = _as_float(amp.get("supply_v"))
        topology_raw = amp.get("topology")
        topology = topology_raw.strip().lower() if isinstance(topology_raw, str) else None
        if ohm is not None and amp_min_ohm is not None:
            f.evaluated.add("AUDIO-PWR-01")
            if ohm < amp_min_ohm - EPS:
                f.fail("AUDIO-PWR-01", f"{label}: {ohm:.1f} Ohm driver is below the amplifier minimum load {amp_min_ohm:.1f} Ohm; low-impedance overload triggers shutdown or overheats the amp.")
        effective = _effective_amp_w(amp, ohm, topology, amp_output_w, supply_v)
        if effective is not None:
            report["effective_amp_w"] = _round(effective, 4)
        if watts is not None and effective is not None:
            f.evaluated.add("AUDIO-PWR-01")
            limit_w = SPEAKER_POWER_MARGIN * effective
            if watts < limit_w - EPS:
                gain = _number(amp, "software_gain_limit_db", "power_and_amp", "AUDIO-PWR-01", f)
                if gain is None or gain >= 0.0:
                    f.fail(
                        "AUDIO-PWR-01",
                        f"{label}: rated {watts:.2f} W < {SPEAKER_POWER_MARGIN} x effective amp output {effective:.2f} W = {limit_w:.2f} W, and software_gain_limit_db is not a negative limit (got {gain}); declare a < 0 dB software limiter or use a stronger driver.",
                    )
                else:
                    report["software_gain_limit_db"] = gain
    report["rated_ohm"] = ohm
    report["rated_w"] = watts
    return report


# ---------------------------------------------------------------------------
# Microphone rules
# ---------------------------------------------------------------------------


def _check_microphone(mic: Any, index: int, f: _Findings) -> dict[str, Any]:
    tag = f"microphones[{index}]"
    if not isinstance(mic, dict):
        f.fail("AUDIO-MIC-01", f"{tag} must be a JSON object.", "E1_datasheet")
        return {"index": index, "status": "FAIL"}
    name = mic.get("name")
    label = f"{tag} {name!r}" if isinstance(name, str) and name.strip() else tag
    report: dict[str, Any] = {"index": index, "name": name if isinstance(name, str) else None}

    # AUDIO-MIC-01: coaxial port alignment and sealed path.
    offset = _number(mic, "port_offset_mm", label, "AUDIO-MIC-01", f, minimum=0.0)
    gasket = _boolean(mic, "port_gasket_sealed", label, "AUDIO-MIC-01", f)
    if offset is not None and gasket is not None:
        f.evaluated.add("AUDIO-MIC-01")
    if offset is not None and offset > MAX_PORT_OFFSET_MM + EPS:
        f.fail("AUDIO-MIC-01", f"{label}: MEMS port to housing port offset {offset:.2f} mm > {MAX_PORT_OFFSET_MM} mm; the acoustic path is throttled and sensitivity drops.")
    if gasket is False:
        f.fail("AUDIO-MIC-01", f"{label}: no gasket/acoustic duct sealing the mic port (port_gasket_sealed=false); in-case speaker leakage floods the mic and causes echo/howling.")
    report["port_offset_mm"] = offset
    report["port_gasket_sealed"] = gasket

    # AUDIO-MIC-02: duct length/diameter ratio.
    port_dia = _number(mic, "port_dia_mm", label, "AUDIO-MIC-02", f, strictly_positive=True)
    duct_len = _number(mic, "duct_length_mm", label, "AUDIO-MIC-02", f, minimum=0.0)
    ratio = None
    if port_dia is not None:
        f.evaluated.add("AUDIO-MIC-02")
        if port_dia < PORT_DIA_HARD_FAIL_MM - EPS:
            f.fail("AUDIO-MIC-02", f"{label}: port diameter {port_dia:.2f} mm < {PORT_DIA_HARD_FAIL_MM} mm; the port muffles speech.")
        elif port_dia < PORT_DIA_PASS_MM - EPS:
            f.warn("AUDIO-MIC-02", f"{label}: port diameter {port_dia:.2f} mm is below {PORT_DIA_PASS_MM} mm; sensitivity loss risk.")
        if duct_len is not None:
            ratio = duct_len / port_dia
            if ratio > DUCT_RATIO_HARD_FAIL + EPS:
                f.fail("AUDIO-MIC-02", f"{label}: duct L/D = {ratio:.2f} > {DUCT_RATIO_HARD_FAIL}; narrow-band pipe resonance colours the voice.")
            elif ratio > DUCT_RATIO_PASS + EPS:
                f.warn("AUDIO-MIC-02", f"{label}: duct L/D = {ratio:.2f} is between {DUCT_RATIO_PASS} and {DUCT_RATIO_HARD_FAIL}; keep L/D <= {DUCT_RATIO_PASS}.")
    report["port_dia_mm"] = port_dia
    report["duct_length_mm"] = duct_len
    report["duct_ratio"] = _round(ratio, 4)

    # AUDIO-MIC-03: distance to speaker, AEC and rigid-baffle isolation.
    distance = _number(mic, "mic_to_speaker_dist_mm", label, "AUDIO-MIC-03", f, minimum=0.0)
    shared_baffle = _boolean(mic, "shared_rigid_baffle_without_isolation", label, "AUDIO-MIC-03", f)
    if distance is not None and shared_baffle is not None:
        f.evaluated.add("AUDIO-MIC-03")
    if shared_baffle is True:
        f.fail("AUDIO-MIC-03", f"{label}: mic and speaker share an un-isolated rigid thin panel (shared_rigid_baffle_without_isolation=true); structure-borne vibration couples playback into the mic.")
    aec = None
    if distance is not None:
        if distance < MIN_MIC_SPEAKER_DIST_MM - EPS:
            aec = _boolean(mic, "aec_enabled", label, "AUDIO-MIC-03", f)
            if aec is not True:
                f.fail("AUDIO-MIC-03", f"{label}: mic-speaker distance {distance:.1f} mm < {MIN_MIC_SPEAKER_DIST_MM} mm without aec_enabled=true; declare AEC/hardware echo cancellation.")
            if shared_baffle is not False:
                f.fail("AUDIO-MIC-03", f"{label}: mic-speaker distance {distance:.1f} mm < {MIN_MIC_SPEAKER_DIST_MM} mm requires an isolated mount (shared_rigid_baffle_without_isolation=false).")
        else:
            aec = _boolean(mic, "aec_enabled", label, "AUDIO-MIC-03", f, missing="WARN")
    report["mic_to_speaker_dist_mm"] = distance
    report["aec_enabled"] = aec
    report["shared_rigid_baffle_without_isolation"] = shared_baffle

    # AUDIO-MIC-04: acoustic field of view.
    fov = _boolean(mic, "acoustic_fov_clear", label, "AUDIO-MIC-04", f)
    if fov is not None:
        f.evaluated.add("AUDIO-MIC-04")
    if fov is False:
        f.fail("AUDIO-MIC-04", f"{label}: acoustic_fov_clear=false; a protrusion blocks the +/-60 deg pickup cone in front of the port.")
    report["acoustic_fov_clear"] = fov

    # AUDIO-MIC-05: mesh / foam and bottom-port PCB hole.
    port_type = _text(mic, "port_type", label, "AUDIO-MIC-05", f)
    port_type = port_type.lower() if port_type else None
    mesh = _boolean(mic, "mesh_or_foam_declared", label, "AUDIO-MIC-05", f)
    if port_type is not None and mesh is not None:
        f.evaluated.add("AUDIO-MIC-05")
    if mesh is False:
        f.fail("AUDIO-MIC-05", f"{label}: no dust/wind mesh or foam declared in front of the port (mesh_or_foam_declared=false); wind noise and dust ingress.")
    if port_type is not None and port_type not in PORT_TYPES:
        f.warn("AUDIO-MIC-05", f"{label}: unknown port_type '{port_type}'; expected one of {sorted(PORT_TYPES)}.")
    pcb_hole = None
    if port_type == "bottom_port":
        pcb_hole = _boolean(mic, "bottom_port_pcb_hole_verified", label, "AUDIO-MIC-05", f)
        if pcb_hole is False:
            f.fail("AUDIO-MIC-05", f"{label}: bottom-port MEMS without a verified PCB back-side through-hole (bottom_port_pcb_hole_verified=false); the port is sealed by solder mask/copper.")
    report["port_type"] = port_type
    report["mesh_or_foam_declared"] = mesh
    report["bottom_port_pcb_hole_verified"] = pcb_hole
    return report


def _check_mic_spacing(mics: list[Any], f: _Findings) -> dict[str, Any]:
    positions: list[tuple[int, list[float]]] = []
    for index, mic in enumerate(mics):
        if isinstance(mic, dict):
            pos = _vector2(mic, "pos_xy_mm", f"microphones[{index}]", "AUDIO-MIC-04", f)
            if pos is not None:
                positions.append((index, pos))
    count = len(mics)
    if count < 2:
        return {"mic_count": count, "min_spacing_mm": None, "note": "single microphone; spacing rule not applicable"}
    if len(positions) < 2:
        f.fail("AUDIO-MIC-04", f"{count} microphones declared but fewer than two valid pos_xy_mm entries; adjacent spacing cannot be verified.", "E1_datasheet")
        return {"mic_count": count, "min_spacing_mm": None}
    if len(positions) < count:
        f.warn("AUDIO-MIC-04", f"spacing verified for {len(positions)} of {count} microphones (missing pos_xy_mm).", "E1_datasheet")
    nearest: list[float] = []
    for i, (_, a) in enumerate(positions):
        others = [math.hypot(a[0] - b[0], a[1] - b[1]) for j, (_, b) in enumerate(positions) if j != i]
        nearest.append(min(others))
    min_spacing = min(nearest)
    f.evaluated.add("AUDIO-MIC-04")
    if min_spacing < MIN_MIC_SPACING_MM - EPS:
        f.fail("AUDIO-MIC-04", f"adjacent microphone spacing {min_spacing:.1f} mm < {MIN_MIC_SPACING_MM} mm; array gain and beamforming collapse.")
    return {"mic_count": count, "min_spacing_mm": _round(min_spacing, 3)}


# ---------------------------------------------------------------------------
# Power / amplifier / I2S rules
# ---------------------------------------------------------------------------


def _check_power(spec: dict[str, Any], speaker_reports: list[dict[str, Any]], f: _Findings) -> dict[str, Any]:
    amp = _section(spec, "power_and_amp", "AUDIO-PWR-01", f)
    report: dict[str, Any] = {"amp_model": None}
    if amp is None:
        return report
    amp = dict(amp)
    model = _text(amp, "amp_model", "power_and_amp", "AUDIO-PWR-01", f, missing="WARN")
    report["amp_model"] = model

    topology_raw = _text(amp, "topology", "power_and_amp", "AUDIO-PWR-03", f)
    topology = topology_raw.lower() if topology_raw else None
    if topology is not None:
        f.evaluated.add("AUDIO-PWR-03")
        if topology not in TOPOLOGIES:
            f.warn("AUDIO-PWR-03", f"power_and_amp topology '{topology}' is not one of {sorted(TOPOLOGIES)}; BTL grounding rule evaluated conservatively.")
            topology = "btl" if "btl" in topology else topology
    report["topology"] = topology

    amp_min_ohm = _number(amp, "amp_min_ohm", "power_and_amp", "AUDIO-PWR-01", f, strictly_positive=True)
    amp_output_w = _number(amp, "amp_output_w", "power_and_amp", "AUDIO-PWR-01", f, strictly_positive=True)
    supply_v = _number(amp, "supply_v", "power_and_amp", "AUDIO-PWR-02", f, strictly_positive=True)
    supply_max_a = _number(amp, "supply_max_a", "power_and_amp", "AUDIO-PWR-02", f, strictly_positive=True)
    mcu_peak_a = _number(amp, "mcu_peak_a", "power_and_amp", "AUDIO-PWR-02", f, minimum=0.0)
    amp_peak_a = _number(amp, "amp_peak_current_a", "power_and_amp", "AUDIO-PWR-02", f, minimum=0.0, missing="WARN")
    on_ldo = _boolean(amp, "amp_on_mcu_3v3_ldo", "power_and_amp", "AUDIO-PWR-02", f)
    bulk_uf = _number(amp, "bulk_cap_uf", "power_and_amp", "AUDIO-PWR-02", f, minimum=0.0)
    dec_uf = _number(amp, "decoupling_cap_uf", "power_and_amp", "AUDIO-PWR-02", f, minimum=0.0)

    # AUDIO-PWR-03: BTL outputs must never be grounded / shared.
    if topology == "btl":
        btl_bad = _boolean(amp, "btl_output_grounded_or_shared", "power_and_amp", "AUDIO-PWR-03", f)
    else:
        btl_bad = _boolean(amp, "btl_output_grounded_or_shared", "power_and_amp", "AUDIO-PWR-03", f, missing="WARN")
    if btl_bad is not None:
        f.evaluated.add("AUDIO-PWR-03")
    if topology == "btl" and btl_bad is True:
        f.fail("AUDIO-PWR-03", "BTL amplifier output OUT+ / OUT- is grounded or shared with another channel (btl_output_grounded_or_shared=true); this shorts the H-bridge and destroys the amp.")
    report["btl_output_grounded_or_shared"] = btl_bad

    # AUDIO-PWR-02: rail, LDO prohibition, decoupling, peak current.
    effective_values = [item.get("effective_amp_w") for item in speaker_reports if item.get("effective_amp_w") is not None]
    total_amp_w = sum(effective_values) if effective_values else amp_output_w
    report["total_amp_w"] = _round(total_amp_w, 4)
    report["amp_on_mcu_3v3_ldo"] = on_ldo
    report["bulk_cap_uf"] = bulk_uf
    report["decoupling_cap_uf"] = dec_uf
    heavy = total_amp_w is not None and total_amp_w > LDO_PROHIBITED_ABOVE_W + EPS
    if on_ldo is not None and total_amp_w is not None:
        f.evaluated.add("AUDIO-PWR-02")
        if heavy and on_ldo is True:
            f.fail("AUDIO-PWR-02", f"amplifier output {total_amp_w:.2f} W > {LDO_PROHIBITED_ABOVE_W} W is powered from the MCU 3.3 V LDO (amp_on_mcu_3v3_ldo=true); loud passages sag the rail and brown-out the MCU. Use a dedicated 5 V rail.")
        if not heavy and on_ldo is True:
            f.warn("AUDIO-PWR-02", f"amplifier ({total_amp_w:.2f} W) hangs on the MCU 3.3 V LDO; allowed only for <= {LDO_PROHIBITED_ABOVE_W} W, verify LDO thermal margin.")
    if heavy:
        if bulk_uf is not None and bulk_uf < MIN_BULK_CAP_UF - EPS:
            f.fail("AUDIO-PWR-02", f"bulk capacitor {bulk_uf:.1f} uF < {MIN_BULK_CAP_UF} uF next to a {total_amp_w:.2f} W amplifier; bass transients sag the rail.")
        if dec_uf is not None and dec_uf < MIN_DECOUPLING_CAP_UF - EPS:
            f.fail("AUDIO-PWR-02", f"ceramic decoupling {dec_uf:.3f} uF < {MIN_DECOUPLING_CAP_UF} uF at the amplifier supply pins.")
        if supply_v is not None and not (AMP_RAIL_V_MIN - EPS <= supply_v <= AMP_RAIL_V_MAX + EPS):
            f.warn("AUDIO-PWR-02", f"amplifier rail {supply_v:.2f} V is outside the {AMP_RAIL_V_MIN}-{AMP_RAIL_V_MAX} V window expected for a dedicated 5 V track; confirm the supply and peak-current figures.")
    elif total_amp_w is not None:
        if bulk_uf is not None and bulk_uf < MIN_BULK_CAP_UF - EPS:
            f.warn("AUDIO-PWR-02", f"bulk capacitor {bulk_uf:.1f} uF is below the {MIN_BULK_CAP_UF} uF reference value (not mandatory below {LDO_PROHIBITED_ABOVE_W} W).")
        if dec_uf is not None and dec_uf < MIN_DECOUPLING_CAP_UF - EPS:
            f.warn("AUDIO-PWR-02", f"ceramic decoupling {dec_uf:.3f} uF is below the {MIN_DECOUPLING_CAP_UF} uF reference value (not mandatory below {LDO_PROHIBITED_ABOVE_W} W).")

    amp_peak_estimate = None
    if amp_peak_a is None and amp_output_w is not None and supply_v is not None and supply_v > 0.0:
        amp_peak_estimate = amp_output_w / (supply_v * AMP_EFFICIENCY_ESTIMATE)
        f.warn("AUDIO-PWR-02", f"amp_peak_current_a not declared; estimated {amp_peak_estimate:.3f} A from {amp_output_w:.2f} W / {supply_v:.2f} V / {AMP_EFFICIENCY_ESTIMATE} efficiency. Declare the measured/datasheet peak.", "E2_calc")
        amp_peak_a = amp_peak_estimate
    peak_limit = None if supply_max_a is None else TOTAL_PEAK_FRACTION * supply_max_a
    total_peak = None
    if amp_peak_a is not None and mcu_peak_a is not None:
        total_peak = amp_peak_a + mcu_peak_a
        if peak_limit is not None:
            f.evaluated.add("AUDIO-PWR-02")
            if total_peak > peak_limit + EPS:
                f.fail("AUDIO-PWR-02", f"total peak current {total_peak:.3f} A (amp {amp_peak_a:.3f} A + MCU {mcu_peak_a:.3f} A) exceeds {TOTAL_PEAK_FRACTION:.2f} x supply_max_a = {peak_limit:.3f} A; the supply clips or resets.")
    elif supply_max_a is not None:
        f.fail("AUDIO-PWR-02", "total peak current cannot be verified: amp_peak_current_a or mcu_peak_a is missing while supply_max_a is declared.", "E1_datasheet")
    report.update(
        {
            "supply_v": supply_v,
            "supply_max_a": supply_max_a,
            "mcu_peak_a": mcu_peak_a,
            "amp_peak_current_a": _round(amp_peak_a, 6),
            "amp_peak_estimated": amp_peak_estimate is not None,
            "total_peak_a": _round(total_peak, 6),
            "peak_current_limit_a": _round(peak_limit, 6),
            "amp_min_ohm": amp_min_ohm,
            "amp_output_w": amp_output_w,
        }
    )

    # AUDIO-PWR-05: star ground and pop suppression.
    star = _boolean(amp, "star_ground_or_separated_return", "power_and_amp", "AUDIO-PWR-05", f)
    pop = _text(amp, "pop_suppression", "power_and_amp", "AUDIO-PWR-05", f)
    if star is not None and pop is not None:
        f.evaluated.add("AUDIO-PWR-05")
    if star is False:
        f.fail("AUDIO-PWR-05", "mic reference ground and amplifier high-current ground share one return (star_ground_or_separated_return=false); playback current pollutes the mic reference (hum/buzz).")
    if pop is not None and pop.strip().lower() in POP_SUPPRESSION_NONE:
        f.fail("AUDIO-PWR-05", f"pop_suppression is '{pop}'; declare a start-up/click strategy such as 'sd_mode_soft_start' or 'software_ramp'.")
    report["star_ground_or_separated_return"] = star
    report["pop_suppression"] = pop

    report["effective_amp_w_per_speaker"] = effective_values
    return report


def _classify_role(role: str, bus_id: str, f: _Findings) -> str | None:
    lowered = role.lower()
    if any(key in lowered for key in MIC_ROLE_KEYS):
        return "mic"
    if any(key in lowered for key in AMP_ROLE_KEYS):
        return "amp"
    f.warn("AUDIO-PWR-04", f"i2s bus {bus_id!r} role '{role}' is not recognisable as mic or amp; shared-clock check may be incomplete.")
    return None


def _check_i2s(spec: dict[str, Any], f: _Findings) -> dict[str, Any]:
    bus_spec = _section(spec, "i2s_bus", "AUDIO-PWR-04", f)
    report: dict[str, Any] = {"board": None, "bus_count": 0, "roles": [], "pins": {}}
    if bus_spec is None:
        return report
    board_raw = bus_spec.get("board")
    board = board_raw.strip().lower() if isinstance(board_raw, str) else ""
    report["board"] = board or None
    if board_raw is not None and not board:
        f.warn("AUDIO-PWR-04", "i2s_bus board is not a non-empty string; board-specific strapping/UART/USB keep-outs are skipped.", "E1_datasheet")

    buses = bus_spec.get("buses")
    if not isinstance(buses, list) or not buses:
        f.fail("AUDIO-PWR-04", "i2s_bus.buses must be a non-empty JSON array of {bus_id, role, bclk_gpio, lrclk_gpio, data_gpio}.", "E1_datasheet")
        buses = []
    report["bus_count"] = len(buses)

    pin_owner: dict[int, tuple[str | None, str]] = {}
    bus_clocks: dict[str, tuple[int, int]] = {}
    bus_ids: set[str] = set()
    roles: set[str] = set()
    for index, bus in enumerate(buses):
        label = f"i2s_bus.buses[{index}]"
        if not isinstance(bus, dict):
            f.fail("AUDIO-PWR-04", f"{label} must be a JSON object.", "E1_datasheet")
            continue
        bus_id = _text(bus, "bus_id", label, "AUDIO-PWR-04", f)
        role = _text(bus, "role", label, "AUDIO-PWR-04", f)
        if bus_id is not None:
            bus_ids.add(bus_id)
        if role is not None and bus_id is not None:
            kind = _classify_role(role, bus_id, f)
            if kind:
                roles.add(kind)
        pins: dict[str, int | None] = {}
        for signal in ("bclk", "lrclk", "data"):
            number = _number(bus, f"{signal}_gpio", label, "AUDIO-PWR-04", f, minimum=0.0)
            pin = None
            if number is not None:
                if abs(number - round(number)) > EPS:
                    f.fail("AUDIO-PWR-04", f"{label} {signal}_gpio {number} is not an integer GPIO number.", "E1_datasheet")
                else:
                    pin = int(round(number))
            pins[signal] = pin
        if bus_id is not None and pins["bclk"] is not None and pins["lrclk"] is not None:
            if bus_id in bus_clocks and bus_clocks[bus_id] != (pins["bclk"], pins["lrclk"]):
                f.fail("AUDIO-PWR-04", f"{label}: bus_id {bus_id!r} already uses BCLK/LRCLK {bus_clocks[bus_id]} but this entry declares {(pins['bclk'], pins['lrclk'])}; entries sharing a bus_id must share clock pins.")
            bus_clocks.setdefault(bus_id, (pins["bclk"], pins["lrclk"]))
        for signal, pin in pins.items():
            if pin is None:
                continue
            owner = pin_owner.get(pin)
            if owner is None:
                pin_owner[pin] = (bus_id, signal)
            else:
                other_bus, other_signal = owner
                shared_clock = bus_id is not None and other_bus == bus_id and signal in ("bclk", "lrclk") and other_signal == signal
                if not shared_clock:
                    f.fail(
                        "AUDIO-PWR-04",
                        f"{label}: {signal.upper()} GPIO {pin} is already used by bus {other_bus!r} as {other_signal.upper()}; I2S pins must be unique (list L/R mics under one shared bus_id or move the signal).",
                    )
    report["roles"] = sorted(roles)
    report["pins"] = {str(pin): {"bus_id": owner[0], "signal": owner[1]} for pin, owner in sorted(pin_owner.items())}

    # Heuristic board keep-outs (WARN only).
    if "esp32" in board:
        is_s3 = "s3" in board
        strapping = ESP32_S3_STRAPPING if is_s3 else ESP32_CLASSIC_STRAPPING
        debug = ESP32_S3_DEBUG if is_s3 else ESP32_CLASSIC_DEBUG
        for pin in sorted(pin_owner):
            if pin in strapping:
                f.warn("AUDIO-PWR-04", f"GPIO {pin} is an ESP32{'-S3' if is_s3 else ''} strapping pin; it can disturb boot mode or be disturbed at reset. Prefer a free GPIO.")
            if pin in debug:
                f.warn("AUDIO-PWR-04", f"GPIO {pin} is the {debug[pin]} pin; occupying it breaks flashing/serial debug.")

    strap_conflict = _boolean(bus_spec, "strapping_conflict", "i2s_bus", "AUDIO-PWR-04", f)
    debug_conflict = _boolean(bus_spec, "debug_port_conflict", "i2s_bus", "AUDIO-PWR-04", f)
    if strap_conflict is not None and debug_conflict is not None:
        f.evaluated.add("AUDIO-PWR-04")
    if strap_conflict is True:
        f.fail("AUDIO-PWR-04", "i2s_bus.strapping_conflict=true; an I2S signal sits on a strapping pin and corrupts boot mode selection.")
    if debug_conflict is True:
        f.fail("AUDIO-PWR-04", "i2s_bus.debug_port_conflict=true; an I2S signal occupies the UART0/USB download port and blocks flashing.")
    report["strapping_conflict"] = strap_conflict
    report["debug_port_conflict"] = debug_conflict

    shared_declared = None
    if roles == {"mic", "amp"} and len(bus_ids) < 2:
        shared_declared = _boolean(bus_spec, "shared_clock_declared", "i2s_bus", "AUDIO-PWR-04", f)
        if shared_declared is not True:
            f.fail("AUDIO-PWR-04", "I2S microphones and amplifier share a single bus without shared_clock_declared=true; declare the shared clock explicitly or use independent I2S0/I2S1 buses.")
    report["shared_clock_declared"] = shared_declared
    report["bus_ids"] = sorted(bus_ids)
    return report


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def check_audio_spec(spec: dict[str, Any]) -> dict[str, Any]:
    """Evaluate an acoustic-audio specification and return the standard JSON report."""
    f = _Findings()
    metrics: dict[str, Any] = {
        "thresholds": {
            "cavity_volume_factor_cm3_per_mm2": CAVITY_VOLUME_FACTOR,
            "grille_open_area_ratio_pass": GRILLE_RATIO_PASS,
            "grille_open_area_ratio_hard_fail": GRILLE_RATIO_HARD_FAIL,
            "min_grille_hole_mm": MIN_GRILLE_HOLE_MM,
            "max_grille_thickness_mm": MAX_GRILLE_THICKNESS_MM,
            "wall_pass_mm": WALL_PASS_MM,
            "wall_hard_fail_mm": WALL_HARD_FAIL_MM,
            "max_unsupported_span_mm": MAX_UNSUPPORTED_SPAN_MM,
            "min_cone_clearance_mm": MIN_CONE_CLEARANCE_MM,
            "cone_clearance_hard_fail_mm": CONE_CLEARANCE_HARD_FAIL_MM,
            "max_port_offset_mm": MAX_PORT_OFFSET_MM,
            "duct_ratio_pass": DUCT_RATIO_PASS,
            "duct_ratio_hard_fail": DUCT_RATIO_HARD_FAIL,
            "port_dia_pass_mm": PORT_DIA_PASS_MM,
            "port_dia_hard_fail_mm": PORT_DIA_HARD_FAIL_MM,
            "min_mic_to_speaker_dist_mm": MIN_MIC_SPEAKER_DIST_MM,
            "min_mic_spacing_mm": MIN_MIC_SPACING_MM,
            "speaker_power_margin": SPEAKER_POWER_MARGIN,
            "total_peak_fraction": TOTAL_PEAK_FRACTION,
            "ldo_prohibited_above_w": LDO_PROHIBITED_ABOVE_W,
            "min_bulk_cap_uf": MIN_BULK_CAP_UF,
            "min_decoupling_cap_uf": MIN_DECOUPLING_CAP_UF,
        }
    }
    if not isinstance(spec, dict):
        f.fail("AUDIO-CAV-01", "Audio specification root must be a JSON object.", "E1_datasheet")
        return _report(f, metrics)

    speakers = _section(spec, "speakers", "AUDIO-CAV-01", f, array=True)
    if speakers is not None and not speakers:
        f.warn("AUDIO-CAV-01", "No speakers declared; AUDIO-CAV-01..05 and AUDIO-PWR-01 have nothing to check.", "E1_datasheet")
    microphones = _section(spec, "microphones", "AUDIO-MIC-01", f, array=True)
    if microphones is None:
        f.warn("AUDIO-MIC-01", "No 'microphones' array declared; AUDIO-MIC-01..05 are not evaluated.", "E1_datasheet")
        microphones = []
    elif not microphones:
        f.warn("AUDIO-MIC-01", "Microphone array is empty; AUDIO-MIC-01..05 are not evaluated.", "E1_datasheet")

    amp_raw = spec.get("power_and_amp")
    amp = amp_raw if isinstance(amp_raw, dict) else None
    speaker_reports = [_check_speaker(item, index, amp, f) for index, item in enumerate(speakers or [])]
    mic_reports = [_check_microphone(item, index, f) for index, item in enumerate(microphones)]
    mic_array = _check_mic_spacing(microphones, f)
    power_report = _check_power(spec, speaker_reports, f)
    i2s_report = _check_i2s(spec, f)

    metrics.update(
        {
            "speakers": speaker_reports,
            "microphones": mic_reports,
            "mic_array": mic_array,
            "power_and_amp": power_report,
            "i2s_bus": i2s_report,
            "rules_evaluated": sorted(f.evaluated),
            "rules_not_evaluated": sorted(set(RULE_IDS) - f.evaluated),
        }
    )
    return _report(f, metrics)


def _report(f: _Findings, metrics: dict[str, Any]) -> dict[str, Any]:
    return {
        "status": "FAIL" if f.failures else ("WARN" if f.warnings else "PASS"),
        "failure_count": len(f.failures),
        "warning_count": len(f.warnings),
        "failures": list(f.failures),
        "warnings": list(f.warnings),
        "metrics": metrics,
    }


# Friendly aliases for repository callers and third-party gate runners.
run_audio_gate = check_audio_spec
evaluate_spec = check_audio_spec


def _input_error_report(message: str) -> dict[str, Any]:
    return {
        "status": "FAIL",
        "failure_count": 1,
        "warning_count": 0,
        "failures": [f"AUDIO-CAV-01 [FAIL] [E1_datasheet]: {message}"],
        "warnings": [],
        "metrics": {},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Zero-dependency speaker cavity / microphone array / I2S amplifier acoustic gate")
    parser.add_argument("spec", type=Path, help="Path to audio-spec.json")
    parser.add_argument("--out", type=Path, default=None, help="Also write the standard JSON report to this path")
    args = parser.parse_args(argv)

    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        report = _input_error_report(f"Cannot read/parse audio specification '{args.spec}': {exc}")
    else:
        report = check_audio_spec(spec)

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
