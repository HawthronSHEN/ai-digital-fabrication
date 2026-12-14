import io
import json
from pathlib import Path
import shutil
import tempfile
import threading
import unittest
from unittest.mock import patch
import zipfile

from . import engine, projects


class OpenProjects(unittest.TestCase):
    idea = "做一架折叠晾纸架 </script><script>bad()</script>"

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        for name in ("catalog", "knowledge", "docs", "research", "scripts"):
            (root / name).mkdir()
        for name in ("scripts/init_project.py", "AGENTS.md", "README.md", "LICENSE", "LICENSE-CONTENT.md"):
            shutil.copyfile(engine.ROOT / name, root / name)
        for name in ("tools/fab_cockpit", "templates"):
            shutil.copytree(engine.ROOT / name, root / name)
        local = patch.multiple(engine, ROOT=root, WORK=root / "workshop")
        local.start()
        self.addCleanup(local.stop)
        mock = patch.object(projects.runner, "run", return_value="待确认使用场景")
        self.run_model = mock.start()
        self.addCleanup(mock.stop)
        self.key = None

    def turn(self, text):
        # Join the actual worker, without waiting for timing-dependent polling.
        threads = []
        factory = threading.Thread

        def capture(**kwargs):
            threads.append(factory(**kwargs))
            return threads[-1]

        with patch.object(projects.threading, "Thread", side_effect=capture):
            self.key = projects.turn(self.key, text)["id"]
        threads[0].join(15)
        self.assertFalse(threads[0].is_alive())
        return projects.read(self.key)

    def test_revision(self):
        first = self.turn(self.idea)
        self.assertEqual(first["status"], "ready", first["error"])
        version = first["zip_url"].split("/")[-2]
        _, html = projects.download(self.key, version, projects.INDEX)
        self.assertIn("折叠晾纸架", html.decode())
        self.assertNotIn(b"<script>bad()", html)
        revision = "每层能放一张 A3 纸"

        def revise(work, prompt, notify, cancel):
            src, = (work / "projects").iterdir()
            (src / "prd.md").write_text(revision, encoding="utf-8")
            return "已更新需求"

        self.run_model.side_effect = revise
        second = self.turn(revision)
        self.assertEqual(second["status"], "ready", second["error"])
        self.assertNotEqual(second["zip_url"], first["zip_url"])
        self.assertEqual([m["text"] for m in second["messages"]],
                         [self.idea, "待确认使用场景", revision, "已更新需求"])
        self.assertIn(self.idea, self.run_model.call_args.args[1])
        self.assertEqual(projects.recent()[0]["id"], self.key)
        _, archive = projects.download(self.key, version, "zip")
        with zipfile.ZipFile(io.BytesIO(archive)) as z:
            self.assertIn(self.idea, z.read("prd.md").decode())
            self.assertEqual(json.loads(z.read(projects.MANIFEST))["stage"], 0)
        url = next(f["url"] for f in second["files"] if f["name"] == "prd.md")
        self.assertEqual(projects.download(self.key, *url.split("/")[-2:])[1].decode(), revision)

    def test_rejected_changes(self):
        good = self.turn(self.idea)
        self.assertEqual(good["status"], "ready", good["error"])
        original = projects.inventory(projects.project(self.key))
        for action, expected in (("stop", "stopped"), ("error", "error"), ("link", "error")):
            with self.subTest(action=action):
                def invalid(work, prompt, notify, cancel):
                    src, = (work / "projects").iterdir()
                    (src / "prd.md").write_text("本轮不应保存", encoding="utf-8")
                    if action == "stop":
                        projects.stop(self.key)
                    elif action == "error":
                        raise ValueError("模拟中断")
                    else:
                        (src / "escape").symlink_to(work / "README.md")
                    return "未保存"

                self.run_model.side_effect = invalid
                result = self.turn(action)
                self.assertEqual(result["status"], expected)
                self.assertEqual(result["zip_url"], good["zip_url"])
                self.assertEqual(projects.inventory(projects.project(self.key)), original)
                self.assertEqual(result["messages"][-1]["role"], "user")
                if action == "link":
                    self.assertIn("链接", result["error"])
