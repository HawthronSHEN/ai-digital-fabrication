"""Loopback UI. Only explicit, authenticated design turns invoke Codex."""
import json
import mimetypes
import re
import secrets
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import quote, unquote, urlsplit

from . import engine, projects, runner

ID = r"[0-9]{8}-[0-9]{6}-[0-9a-f]{6}"
LOCK = threading.Lock()
TOKEN = secrets.token_hex(32)
POLICY = "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'"
PREVIEW = "sandbox; default-src 'none'; img-src data:; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"


def recent():
    entries = []
    for f in sorted(engine.WORK.glob("*/project/design.json"), reverse=True):
        if not re.fullmatch(ID, f.parents[1].name):
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
            engine.validate(d)
            if d["id"] == f.parents[1].name:
                entries.append(d)
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if len(entries) >= 16:
            break
    return entries


class Handler(BaseHTTPRequestHandler):
    def reply(self, body, mime="application/json", code=200, *, filename=None, preview=False):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", PREVIEW if preview else POLICY)
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "same-origin")
        if filename:
            self.send_header("Content-Disposition", "attachment; filename*=UTF-8''" + quote(filename))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = "127.0.0.1:%s" % self.server.server_port
        return self.headers.get("Host") == host and self.headers.get("Origin", "http://" + host) == "http://" + host

    def do_GET(self):
        if not self.allowed():
            return self.send_error(403)
        url = unquote(urlsplit(self.path).path)
        if url in ("/", "/samples"):
            page = "studio.html" if url == "/" else "samples.html"
            body = (engine.ROOT / "formshop" / page).read_bytes().replace(b"__FAB_TOKEN__", TOKEN.encode())
            return self.reply(body, "text/html; charset=utf-8")
        if url == "/api/projects":
            return self.reply(dict(projects=projects.recent(), available=bool(runner.executable())))
        if url.startswith("/api/"):
            try:
                match = re.fullmatch(r"/api/project/(" + projects.ID + r")(/guide/[^/]+)?", url)
                if match:
                    with projects.LOCK:
                        state = projects.read(match[1])
                    if not match[2]:
                        return self.reply(state)
                    key, revision, item = match[1], state["zip_url"].split("/")[-2], match[2][1:]
                else:
                    match = re.fullmatch(r"/api/artifact/(" + projects.ID + r")/([a-f0-9]{16})/(zip|[0-9]{1,4}|guide/[^/]+)", url)
                    if not match:
                        raise ValueError
                    key, revision, item = match.groups()
                name, content = projects.download(key, revision, item)
                if item.startswith("guide/"):
                    return self.reply(content, "text/html; charset=utf-8", preview=True)
                return self.reply(content, "application/octet-stream", filename=name)
            except (ValueError, OSError, AttributeError):
                return self.reply({"error": "未找到项目或快照。"}, code=404)
        if url == "/data":
            return self.reply(dict(fields=engine.FIELDS, names=engine.NAMES, first=engine.FIRST,
                                   recent=recent(), questions=engine.QUESTIONS))
        match = re.fullmatch(r"/p/(" + ID + r")/(project.zip|project/[a-zA-Z0-9_./-]+)", url)
        if match and ".." not in url:
            root = engine.WORK / match[1]
            f = root / match[2]
            if f.resolve().is_relative_to(engine.WORK.resolve()) and f.is_file():
                mime = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
                if mime.startswith("text/"):
                    mime += "; charset=utf-8"
                return self.reply(f.read_bytes(), mime)
        self.send_error(404)

    def do_POST(self):
        if (not self.allowed() or self.headers.get("Content-Type") != "application/json"
                or not secrets.compare_digest(self.headers.get("X-Fab-Token", "").encode(), TOKEN.encode())):
            return self.reply({"error": "请刷新本机工作台后再试。"}, code=403)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n < 65536:
                return self.reply({"error": "请输入不超过 8000 字的要求。"}, code=413)
            d = json.loads(self.rfile.read(n))
            if not isinstance(d, dict):
                raise ValueError("需要项目数据。")
            if self.path == "/api/turn":
                return self.reply(projects.turn(d.get("id"), d["text"]))
            if self.path == "/api/stop":
                return self.reply(projects.stop(d["id"]))
            if self.path == "/plan":
                return self.reply(engine.plan(d["idea"], d.get("kind")))
            if self.path == "/build":
                with LOCK:
                    data = engine.build(d)
                return self.reply(data)
            self.send_error(404)
        except (KeyError, TypeError, ValueError, OverflowError, RecursionError, ImportError, OSError) as exc:
            self.reply({"error": str(exc)[:450]}, code=400)
        except Exception:
            self.reply({"error": "生成器中止，未打包。请在终端查看详情。"}, code=500)
            raise


def serve(no_browser=False, port=0):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        addr = f"http://127.0.0.1:{server.server_port}/"
        print(f"FORMSHOP Fab  {addr}   保留终端，按 Ctrl+C 关闭。", flush=True)
        if not no_browser:
            webbrowser.open(addr)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            with projects.LOCK:
                for event in projects.ACTIVE.values():
                    event.set()
