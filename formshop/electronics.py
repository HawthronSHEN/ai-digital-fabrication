"""FORMSHOP lotus, Route B only. Derived from Chaihuo × Seeed Project 01."""
import csv
import json
import math
import re
import runpy
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "projects/01-fab-genome"
PCB = SOURCE / "electronics/pcb"
FW = SOURCE / "firmware"


def _replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"原版固件已变化，请检查 {old}")
    return text.replace(old, new)


# Same constructor, config and state machine as main.cpp. Simulated sensor
# measurements use a binary-exact time step to avoid a biased deadline.
TEST = r"""
#include "mimosa_fsm.h"
#include <cassert>
#include <cstdio>
using namespace mimosa;

int main() {
    MimosaFsm fsm(ActiveVariant(), kNearMm, kFarMm);
    constexpr float dt = 1.f / 128;
    auto tick = [&](float mm, float lux=100.f) {
        auto c = fsm.Step(SensorSample{mm, lux, true, true}, dt);
        assert(!c.motor_in1_pwm_pct && !c.motor_in2_pwm_pct);
        return c.state;
    };
    for(int i=0; i<300; ++i) assert(tick(500, 80) == StateId::Dormant);
    for(int i=0; i<255; ++i) assert(tick(500, 81) == StateId::Dormant);
    assert(tick(500, 81) == StateId::Observing);
    for(int i=0; i<128; ++i) tick(500);
    assert(tick(180) == StateId::Observing);
    for(int i=0; i<63; ++i) assert(tick(179) == StateId::Observing);
    assert(tick(179) == StateId::Shy);
    for(int i=0; i<256; ++i) assert(tick(200) == StateId::Shy);
    assert(tick(170) == StateId::Shy); // interrupted wait starts over
    int ticks = 0;
    while(fsm.state() == StateId::Shy && ticks<13*128) {
        tick(180);
        ++ticks;
    }
    const float wait = ticks * dt;
    assert(fsm.state() == StateId::Observing);
    assert(wait >= EXPECTED_WAIT && wait - EXPECTED_WAIT < dt);
    for(int i=0; i<640; ++i) assert(tick(481) == StateId::Observing);
    for(int i=0; i<383; ++i) assert(tick(480) == StateId::Observing);
    assert(tick(480) == StateId::Blooming);
    for(int i=0; i<1024; ++i) assert(tick(500, 35) == StateId::Blooming);
    for(int i=0; i<1024; ++i) tick(500, 34);
    assert(fsm.state() == StateId::Dormant);
    std::printf("PASS four states, distance thresholds, reset, limit inputs; observed wait %.6f s\n", wait);
}
"""


def _test(fw, seconds):
    compiler = shutil.which("c++") or shutil.which("clang++") or shutil.which("g++")
    if not compiler:
        raise ValueError("缺 C++17 主机编译器，无法验证莲灯状态机")
    test = fw / "tests/lotus.cpp"
    test.parent.mkdir()
    test.write_text(TEST.replace("EXPECTED_WAIT", f"{seconds:.8f}f"), encoding="utf-8")
    with tempfile.TemporaryDirectory() as tmp:
        exe = str(Path(tmp) / "test")
        try:
            subprocess.run([compiler, "-std=c++17", "-Isrc", "-Iinclude",
                            "tests/lotus.cpp", "-o", exe], cwd=fw, timeout=30,
                           capture_output=True, check=True, text=True)
            result = subprocess.run([exe], cwd=tmp, timeout=5, capture_output=True,
                                    check=True, text=True)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as exc:
            raise ValueError(f"主机编译或状态机验证失败 {str(getattr(exc, 'stderr', exc))[:400]}") from exc
    (fw / "tests/result.txt").write_text(result.stdout, encoding="utf-8")


def _firmware(spec, fw):
    seconds = float(spec["recovery_s"])
    if not 4 <= seconds <= 12:
        raise ValueError("折纸莲的恢复等待范围为 4 至 12 秒")
    (fw / "src").mkdir(parents=True)
    (fw / "include").mkdir()
    gene = json.loads((SOURCE / "genomes/genome-02-origami-lotus.json").read_text())
    transitions = gene["behavior"]["transitions"]
    gene["personality"]["recovery_time_s"] = transitions[2]["min_duration_s"] = seconds
    if [(t["condition"], t["min_duration_s"]) for t in transitions] != [
        ("lux > 80", 2), ("distance_mm < 180", .5), ("distance_mm >= 180", seconds),
        ("distance_mm >= 180 && distance_mm <= 480 && dwell_s >= 3", 3), ("lux < 35", 8)
    ]:
        raise ValueError("折纸莲状态条件已变化，请重新核对阈值")
    # Do not silently carry over the upstream envelope, opening, tolerances
    # or acceptance tests for a different petal / holder design.
    morph = gene["morphology"]
    gene = {
        "source": "projects/01-fab-genome/genomes/genome-02-origami-lotus.json",
        "identity": {"genome_id": "formshop-lotus-route-b"},
        "personality": {"recovery_time_s": seconds},
        "morphology": {"form_family": morph["form_family"], "petal_count": spec["count"],
                       "petal_length_mm": spec["length_mm"], "pushrod_stroke_mm": morph["pushrod_stroke_mm"]},
        "behavior": gene["behavior"],
    }
    (fw / "lotus.json").write_text(json.dumps(gene, ensure_ascii=False, indent=2), encoding="utf-8")
    emit = runpy.run_path(str(SOURCE / "generators/generate_firmware.py"))["emit_variant_struct"]
    header, sep, _ = (FW / "include/genome_config.h").read_text().partition(
        "static const VariantProfile kVariantBirchMimosa")
    if not sep:
        raise ValueError("找不到上游固件配置模板")
    header = header.replace("generators/generate_firmware.py", "formshop/electronics.py")
    header += _replace(emit("kVariantOrigamiLotus", gene), f"    {seconds:.2f}f,", f"    {seconds:.8f}f,")
    header += """
constexpr float kNearMm = 180.f;
constexpr float kFarMm = 480.f;
inline const VariantProfile& ActiveVariant() { return kVariantOrigamiLotus; }
}  // namespace mimosa
"""
    (fw / "include/genome_config.h").write_text(header)
    main = _replace((FW / "src/main.cpp").read_text(), "g_fsm(mimosa::ActiveVariant());",
                    "g_fsm(mimosa::ActiveVariant(), mimosa::kNearMm, mimosa::kFarMm);")
    (fw / "src/main.cpp").write_text(main)
    state = (FW / "src/mimosa_fsm.h").read_text()
    for old, new in [
        ("float shy_dist_mm = 220.0f, float bloom_max_mm = 450.0f", "float shy_dist_mm, float bloom_max_mm"),
        ("profile_.recovery_time_s * 0.5f", "profile_.recovery_time_s"),
        ("float clear_s_;", "float clear_s_;\n    float near_s_ = 0.0f;"),
        ("switch (state_)", "near_s_ = in.distance_mm < shy_dist_mm_ ? near_s_ + dt_s : 0.f;\n        switch (state_)"),
        ("state_ = next;", "state_ = next;\n            near_s_ = 0.f;"),
        ("state_elapsed_s_ >= 0.5f", "near_s_ >= 0.5f"),
        ("ambient_lux > 60.0f", "ambient_lux > 80.0f"),
        ("ambient_lux < 30.0f", "ambient_lux < 35.0f"),
        ("bright_s_ >= profile_.hysteresis_s", "bright_s_ >= 2.0f"),
        ("dwell_s_ >= profile_.hysteresis_s + 1.5f", "dwell_s_ >= 3.0f"),
    ]:
        state = _replace(state, old, new)
    (fw / "src/mimosa_fsm.h").write_text(state)
    config = (FW / "platformio.ini").read_text().split("; Default Route")[0]
    config = re.sub(r"(?m)^ +madhephaestus/ESP32Servo.*\n", "", config)
    (fw / "platformio.ini").write_text(config + """
[env:origami_lotus_route_b]
build_unflags = -std=gnu++11
build_flags = -std=gnu++17 -DVARIANT_ORIGAMI_LOTUS -DDRIVE_ROUTE_B
""")
    _test(fw, seconds)


def _board(dest):
    dest.mkdir()
    layout = json.loads((PCB / "mimosa-base-layout.json").read_text())
    board = (PCB / "mimosa-base.kicad_pcb").read_text()
    locations = {}
    nets = {}
    # Parse this upstream KiCad 9 export, fail closed on changes of format.
    for fp in board.split("\n\t(footprint ")[1:]:
        ref = re.search(r'\(property "Reference" "([^"]+)"', fp)
        if not ref:
            raise ValueError("KiCad 元件缺位号")
        name = ref[1]
        if name.startswith("MH"):
            location = re.search(r'\(at ([\d.]+) ([\d.]+)\)', fp)
            if not location or "(drill 3.2)" not in fp:
                raise ValueError("PCB 安装孔已变化")
            locations[name] = tuple(map(float, location.groups()))
        for pad in fp.split("\n\t\t(pad ")[1:]:
            net = re.search(r'\(net \d+ "([^"]+)"\)', pad)
            nets[name, pad.split('"')[1]] = net[1] if net else None
    if layout["drive_mode"] != "B" or len(locations) != 4:
        raise ValueError("请核对路线 B 原板")
    mounting = []
    for ref, (x, y) in locations.items():
        x, y = x - layout["board_mm"]["cx"], layout["board_mm"]["cy"] - y
        if abs(math.hypot(x, y) - 34) > .02 or abs(abs(x) - abs(y)) > .02:
            raise ValueError("安装孔偏离 R34")
        mounting.append((ref, x, y))
    if len({(x > 0, y > 0) for _, x, y in mounting}) != 4:
        raise ValueError("PCB 安装孔分布异常")
    read_stl = runpy.run_path(str(SOURCE / "generators/verify_stl_assembly_gate.py"))["read_stl_tris"]
    verify = runpy.run_path(str(SOURCE / "generators/generate_3d_stl.py"))["verify_through_hole_clear"]
    for file in ("mimosa-base-shell.stl", "mimosa-mid-deck.stl"):
        tris = [t[1:] for t in read_stl(SOURCE / "design/exports" / file)]
        verify(file, tris, mounting)
    with (dest / "wiring.csv").open("w", newline="", encoding="utf-8-sig") as output:
        writer = csv.writer(output)
        writer.writerow(["器件", "引脚", "网络", "参考型号"])
        for comp in layout["components"]:
            if comp["ref"] not in ("U1", "U2") and not comp["ref"].startswith("J_"):
                continue
            for pad in comp["pads"]:
                reserved = pad["net"].startswith("NC") or pad["net"].endswith("_RSVD")
                if nets.get((comp["ref"], pad["num"]), "missing") != (None if reserved else pad["net"]):
                    raise ValueError(f"板文件与布局网络冲突 {comp['ref']} {pad['num']}")
                writer.writerow([comp["ref"], pad["num"], pad["net"], comp["value"]])
    with (PCB / "bom.csv").open() as src, (dest / "bom.csv").open("w", newline="", encoding="utf-8-sig") as dst:
        table = csv.reader(src)
        writer = csv.writer(dst)
        writer.writerow(next(table)[:6])
        writer.writerows(row[:6] for row in table if row[0] in ("PCB", "OFFBOARD"))
    for file in ("mimosa-base.kicad_pcb", "mimosa-base.kicad_dru", "mimosa-base-schematic.svg", "constraints.yaml"):
        shutil.copyfile(PCB / file, dest / file)


def build(spec: dict, out: Path) -> list[str]:
    """Use a fresh, unpublished output directory for each build."""
    _firmware(spec, out / "firmware")
    _board(out / "electronics")
    shutil.copyfile(ROOT / "LICENSE", out / "firmware/LICENSE")
    (out / "electronics/README.md").write_text(f"""# 折纸莲 · 路线 B 工程参考

源自 [Chaihuo Makerspace × Seeed Studio 及贡献者](https://github.com/mouseart2025/ai-digital-fabrication/tree/main/projects/01-fab-genome)。
硬件、文档及其改编沿用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)，程序沿用 MIT。

FORMSHOP 保留原版路线 B 电路板，提取板上件与外接件清单。接线表按连接器脚号排列。板框以路线 B 的 KiCad 文件为准，旧平台 JSON 的矩形板尺寸不适用。需人工核对实物模组、引脚方向、极性、线束、安装空间和用电预算。未重跑 KiCad DRC，未投板。

固件仅启用折纸莲路线 B。观察态距离小于 180 mm 连续半秒会收合，退至至少 180 mm 连续 {spec['recovery_s']} 秒恢复观察，在 180 至 480 mm 范围再停留 3 秒后进入舒展。已舒展时沿用原版 153 mm 防抖收合阈值。距离按滤波后读数计算，等待时间不含机械行程。光照值需标定，驱动指令未测量实际位置。

在 firmware 目录执行 `c++ -std=c++17 -Isrc -Iinclude tests/lotus.cpp -o test-lotus && ./test-lotus` 可复测主机状态机。板端编译命令为 `pio run -e origami_lotus_route_b`。本次未编译目标板、未烧录、未验证真实运动与连续运行。先检查行程、双限位和传感器反馈，再进行受控台架测试。
""", encoding="utf-8")
    return [f"C++ 主机验证通过，松开后等待 {spec['recovery_s']} 秒恢复观察。未烧录。",
            "路线 B 连接器网络与布局一致，4 个板孔中心线穿过原版底碗和中盘。板件待复核。"]
