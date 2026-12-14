#!/usr/bin/env python3
"""FORMSHOP Fab local entrypoint."""
import argparse
import json
import sys
from pathlib import Path

from formshop import engine


def main():
    cli = argparse.ArgumentParser(description="FORMSHOP · 从描述到试制")
    sub = cli.add_subparsers(dest="action", required=True)
    ui = sub.add_parser("serve", help="打开本机工作台")
    ui.add_argument("--no-browser", action="store_true")
    ui.add_argument("--port", type=int, default=0)
    sub.add_parser("sync", help="同步本机对话里的项目到工作台").add_argument("slug")
    for action in ("plan", "build"):
        p = sub.add_parser(action)
        p.add_argument("idea")
        p.add_argument("--kind", choices=[*engine.FIELDS, "custom"])
    sub.add_parser("rebuild").add_argument("file", type=Path)
    args = cli.parse_args()
    if args.action == "serve":
        from formshop.server import serve
        serve(args.no_browser, args.port)
        return
    if args.action == "sync":
        from formshop.projects import sync
        data = sync(args.slug)
        print(data["title"], "Stage", data["stage"], "· 已同步到本机工作台")
        return
    if args.action == "rebuild":
        data = json.loads(args.file.read_text(encoding="utf-8"))
    else:
        data = engine.plan(args.idea, args.kind)
        if args.action == "plan":
            print(json.dumps(data, ensure_ascii=False, indent=2))
            return
        if data["defaults"]:
            raise ValueError("缺少设计值，请在工作台确认或补上 " +
                             "、".join(engine.FIELDS[data["kind"]][k][0] for k in data["defaults"]))
    d = engine.build(data)
    path = engine.WORK / d["id"]
    print(engine.NAMES[d["kind"]], engine.FIRST[d["kind"]])
    print(path / "project" / "index.html")
    print(path / "project.zip")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, TypeError, ImportError) as exc:
        sys.exit(f"没有交付新版本。{exc}")
