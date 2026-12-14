import csv
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from . import engine


class Pipeline(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def generate(self, data):
        d = engine.build(data, self.root)
        folder = self.root / d["id"]
        with zipfile.ZipFile(folder / "project.zip") as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(d, json.loads(z.read("design.json")))
            self.assertIn("index.html", z.namelist())
            self.assertIn("field-test.csv", z.namelist())
        return folder / "project"

    def test_free_brief(self):
        out = self.generate(engine.plan("给教室设计一台画画机器人 <script>"))
        self.assertNotIn("<script>", (out/"index.html").read_text())
        self.assertFalse((out/"mechanical").exists())
        self.assertEqual(json.loads((out/"checks.json").read_text())["status"], "draft")

    def test_stand(self):
        data = engine.plan("做手机支架，含壳宽7.6厘米，厚 11mm，倾角65度")
        self.assertFalse(data["defaults"])
        self.assertEqual(data["spec"]["width_mm"], 76)
        a = self.generate(data)
        data["spec"]["thickness_mm"] = 13.2
        b = self.generate(data)
        for name in ("stand.stl", "fit-test.stl"):
            self.assertNotEqual(engine.digest(a/"mechanical"/name), engine.digest(b/"mechanical"/name))

    def test_plates(self):
        data = engine.plan("激光切割 2 块矩形板，宽 80 mm，高 50 mm，厚 3 mm，中心孔径 6 mm。")
        self.assertFalse(data["defaults"])
        out = self.generate(data)
        tree = ET.parse(out/"mechanical/cut.svg")
        self.assertEqual(len(tree.findall(".//{*}circle")), 2)
        data = json.loads((engine.ROOT / "formshop/panel.json").read_text())
        out = self.generate(data)
        self.assertEqual(len(ET.parse(out/"mechanical/cut.svg").findall(".//{*}circle")), 4)
        data["spec"]["parts"][0]["holes"][0] = [1,1,5]
        with self.assertRaises(ValueError):
            self.generate(data)

    def test_invalid_no_release(self):
        for text in ["七瓣折纸莲，长70mm，6秒", "折纸莲灯，五瓣，长90毫米，恢复6秒",
                     "手机支架，宽99mm，厚10mm，倾角70度", "矩形板，宽20，高20，厚3，孔径30，2块"]:
            with self.assertRaises(ValueError):
                self.generate(engine.plan(text))
        self.assertFalse(list(self.root.iterdir()))

    def test_lotus(self):
        for count, length, wait in [(5,72,4), (6,78,12)]:
            d = engine.plan(f"{count}瓣折纸莲灯，花瓣长{length}mm，退开{wait}秒恢复")
            self.assertFalse(d["defaults"])
            out = self.generate(d)
            with (out/"bom.csv").open(encoding="utf-8-sig") as f:
                qty = {r["名称"]: int(r["数量"]) for r in csv.DictReader(f)}
            self.assertTrue(all(qty[k] == count for k in ["扇形齿座","铰链销","莲瓣","瓣根螺钉及螺母"]))
            self.assertEqual(len(list((out/"mechanical").glob("*.stl"))), 3)
            self.assertTrue((out/f"mechanical/lotus-collar-{count}.stl").is_file())
            self.assertIn(f"{wait}.000000 s", (out/"firmware/tests/result.txt").read_text())
            self.assertIn("mimosa::kNearMm", (out/"firmware/src/main.cpp").read_text())
            self.assertEqual(json.loads((out/"firmware/lotus.json").read_text())["morphology"]["petal_count"],count)
            self.assertTrue((out/"reference/base-mesh-audit.json").is_file())
            self.assertIn(f"{count} 个齿座", (out/"assembly.md").read_text())
            self.assertEqual(len(json.loads((out/"checks.json").read_text())["meshes"]),3)


if __name__ == "__main__":
    unittest.main()
