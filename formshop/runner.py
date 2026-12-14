"""Run one Codex design turn in a fresh project sandbox. Never pass input to a shell."""
import json
import os
import shutil
import signal
import subprocess
import threading
import time

CLI = (
    "/Applications/ChatGPT.app/Contents/Resources/codex-cli/CodexCLI.app/Contents/MacOS/codex",
    "/Applications/Codex.app/Contents/Resources/codex",
    "/opt/homebrew/bin/codex", "/usr/local/bin/codex",
)
TIMEOUT = 1800


def executable():
    return next((f for f in CLI if os.path.isfile(f) and os.access(f, os.X_OK)), shutil.which("codex"))


def run(work, prompt, notify, cancel):
    exe = executable()
    if not exe:
        raise ValueError("未找到本机 Codex CLI。安装并登录后可继续这个项目。")
    answer = work.parent / "reply.txt"
    cmd = [exe, "--no-daemon", "exec", "--ephemeral", "--ignore-user-config",
           "--skip-git-repo-check", "--sandbox", "workspace-write", "--json",
           "--color", "never", "-c", "model_reasoning_effort=\"medium\"",
           "-c", "project_doc_max_bytes=0", "-c", "web_search=\"disabled\"",
           "-c", 'shell_environment_policy.inherit="none"',
           "-c", "mcp_servers={}", "-c", "sandbox_workspace_write.network_access=false",
           "-c", "sandbox_workspace_write.exclude_slash_tmp=true",
           "-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true"]
    for flag in ("plugins", "apps", "hooks", "memories", "multi_agent", "multi_agent_v2",
                 "browser_use", "browser_use_external", "in_app_browser", "in_app_local_automation",
                 "image_generation", "skill_mcp_dependency_install", "mcp_connection_sharing"):
        cmd.extend(["-c", "features." + flag + "=false"])
    cmd.extend(["--output-last-message", str(answer), "-"])
    env = {k: os.environ[k] for k in ("HOME", "USER", "LOGNAME", "LANG", "LC_CTYPE", "CODEX_HOME") if k in os.environ}
    env.update(PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin",
               PWD=str(work), TMPDIR=str(work.parent))
    deadline = time.monotonic() + TIMEOUT
    with subprocess.Popen(cmd, cwd=work, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, start_new_session=True) as proc:
        events = []
        def reader():
            with proc.stdout:
                for line in proc.stdout:
                    try:
                        e = json.loads(line)
                    except (ValueError, RecursionError):
                        continue
                    if not isinstance(e, dict):
                        continue
                    item = e.get("item") or {}
                    if e.get("type") == "turn.started":
                        notify("已提交，等待 Codex 响应")
                    elif item.get("type") in ("file_change", "command_execution"):
                        notify("正在更新工程文件" if item["type"] == "file_change" else "正在读取资料或运行工程命令")
                    elif e.get("type") in ("error", "turn.failed"):
                        events[:] = [str(e.get("message", e.get("error","")))[:500]]
                        if "reconnecting" in events[0].lower():
                            notify("连接重试中，项目草稿已保留")
        thread = threading.Thread(target=reader, daemon=True)
        thread.start()
        try:
            with proc.stdin:
                proc.stdin.write(prompt.encode("utf-8"))
            while proc.poll() is None:
                if cancel.wait(.25) or time.monotonic() >= deadline:
                    raise ValueError("已停止本轮。" if cancel.is_set() else "本轮超时，上一版本仍保留。")
        finally:
            if proc.poll() is None:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                    proc.wait(3)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
            thread.join(2)
        if proc.returncode or not answer.is_file() or not answer.stat().st_size:
            msg = " ".join(events).lower()
            if "quota" in msg or "limit" in msg:
                raise ValueError("Codex 额度受限，请检查当前账号的使用额度。")
            if "401" in msg or "auth" in msg:
                raise ValueError("Codex 登录已失效，请在本机重新登录。")
            raise ValueError("Codex 未返回结果，请检查本机登录、网络及 CLI 版本。未生成替代样件。")
        return answer.read_text(encoding="utf-8").strip()
