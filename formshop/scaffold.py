"""Seed a private Stage 0 project using the upstream tools before the first AI turn."""
import json
from pathlib import Path
import re
import subprocess
import sys


def seed(work: Path, slug: str, idea: str) -> Path:
    """Run only in a fresh copy of the trusted toolkit, before adding generated files."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,48}", slug) or not idea.strip():
        raise ValueError("请提供有效的项目编号和创意。")
    title = re.sub(r"[^\w -]+", " ", idea).strip()[:36] or "新作品"
    project = work / "projects" / slug

    def invoke(*args):
        subprocess.run([sys.executable, "-I", "-B", *args], cwd=work, check=True,
                       timeout=30, stdout=subprocess.DEVNULL)

    invoke("scripts/init_project.py", slug, "--title=" + title)
    # The initializer's dimensions, electronics and states are instructional examples.
    (project / "electronics/pcb/constraints.yaml").write_text(
        f"# Stage 0 · 尚未锁定参数\nproject:\n  slug: {slug}\n"
        f"  title: {json.dumps(title, ensure_ascii=False)}\n", encoding="utf-8")
    ledger = project / "log/pitfalls.yaml"
    if ledger.exists():
        header = ledger.read_text(encoding="utf-8").split("\nentries:", 1)[0]
        ledger.write_text(header + "\nentries: []\n", encoding="utf-8")
    # Keep the user's prose inside a literal block in both Markdown and its HTML view.
    literal = idea.replace("```", "｀｀｀")
    (project / "prd.md").write_text(
        f"# 需求草稿 · 待确认\n\n## 初始想法\n\n```\n{literal}\n```\n\n"
        "## 当前进度\n\n尚未确认需求。方案、制造参数和验收条件均未锁定。\n",
        encoding="utf-8")
    path = project / "guide/cockpit-manifest.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(
        stage=0, subtitle="初始想法 · 等待确认需求", checklist=[],
        prd_summary={"goal": idea, "states": [], "in_scope": [], "out_of_scope": []},
        maker_summary={"audience": "待确认", "equipment": ["待确认"],
                       "power": "待确认", "serviceability": "待确认"},
        pending_actions=[{"kind": "decision", "title": "确认一页需求草稿",
                          "blocks": "Stage 1 方案比选", "owner": "创作者"}],
        manufacturing_plan={"bringup_steps": ["尚未确定是否涉及电子系统。"]},
    )
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    invoke("tools/fab_cockpit/build_cockpit.py", str(path.relative_to(work)))
    return project
