#!/usr/bin/env python3
"""OpenCode runner for polyclaude (operator queue + isolated worker runs).

Implements the runner CLI expected by scripts/inject_prompt.sh,
telegram_listener.py, resting_watch.py and agent_runtime.py:

  queue --workdir DIR [--reference-id N] [--expires-at TS]   prompt on stdin
  run --profile main|research|fast --effort LEVEL --timeout SEC --cwd DIR [--access autonomous]
  alert --source NAME [--severity info|warning|critical]    text on stdin
  status
  operator-live

Queue delivery uses the OpenCode background service (local HTTP API via the
`opencode api` CLI). A single persistent operator session holds the
conversation; prompts are queued with delivery="queue" so they never interrupt
an in-flight turn or race on terminal input. Session state lives in
$POLYCLAUDE_OPENCODE_SESSION_ID or ~/.polyclaude/opencode_session_id.
"""
from __future__ import annotations

import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
HOME = Path.home()
DEFAULT_MODEL = "opencode-go/deepseek-v4.1-flash"
SESSION_FILE = HOME / ".polyclaude" / "opencode_session_id"
SESSION_TITLE = "polyclaude operator"
OPERATOR_VARIANT = "max"


def opencode_bin() -> str:
    candidate = os.environ.get("POLYCLAUDE_OPENCODE_BIN")
    if candidate and Path(candidate).is_file():
        return candidate
    for p in (HOME / ".opencode" / "bin" / "opencode", HOME / ".local" / "bin" / "opencode"):
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    found = shutil.which("opencode")
    if found:
        return found
    raise RuntimeError("opencode binary not found")


def _env() -> dict[str, str]:
    env = dict(os.environ)
    binary = Path(opencode_bin())
    path = env.get("PATH", "")
    if str(binary.parent) not in path.split(":"):
        env["PATH"] = f"{binary.parent}:{path}" if path else str(binary.parent)
    return env


def api(workdir: str, method: str, path: str, data: dict | None = None,
        timeout: int = 30) -> tuple[int, dict | None, str]:
    cmd = [opencode_bin(), "api", method.lower(), path]
    if data is not None:
        cmd += ["--data", json.dumps(data, separators=(",", ":"))]
    try:
        r = subprocess.run(cmd, cwd=workdir, env=_env(), capture_output=True,
                           text=True, timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return 124, None, "opencode api timed out"
    except OSError as exc:
        return 127, None, str(exc)
    out = (r.stdout or "").strip()
    parsed = None
    if out:
        try:
            parsed = json.loads(out)
        except ValueError:
            parsed = None
    return r.returncode, parsed, (r.stderr or out)[:400]


def read_session_id() -> str | None:
    sid = os.environ.get("POLYCLAUDE_OPENCODE_SESSION_ID", "").strip()
    if sid:
        return sid
    try:
        return SESSION_FILE.read_text().strip() or None
    except OSError:
        return None


def write_session_id(session_id: str) -> None:
    SESSION_FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = SESSION_FILE.with_name(f".{SESSION_FILE.name}.{os.getpid()}.tmp")
    tmp.write_text(session_id + "\n")
    os.chmod(tmp, 0o600)
    os.replace(tmp, SESSION_FILE)


def create_operator_session(workdir: str) -> str:
    model = os.environ.get("POLYCLAUDE_OPENCODE_MODEL", DEFAULT_MODEL)
    provider, _, model_id = model.partition("/")
    if not model_id:
        provider, model_id = "opencode-go", model
    payload = {
        "title": SESSION_TITLE,
        "model": {"id": model_id, "providerID": provider, "variant": OPERATOR_VARIANT},
        "location": {"directory": str(Path(workdir).resolve())},
    }
    rc, data, err = api(workdir, "post", "/api/session", payload)
    sid = ((data or {}).get("data") or {}).get("id") if rc == 0 and isinstance(data, dict) else None
    if not sid:
        raise RuntimeError(f"could not create OpenCode session: rc={rc} {err}")
    write_session_id(sid)
    return sid


def ensure_session(workdir: str) -> str:
    sid = read_session_id()
    if sid:
        rc, _data, _err = api(workdir, "get", f"/api/session/{sid}")
        if rc == 0:
            return sid
    SESSION_FILE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    lock = SESSION_FILE.with_suffix(SESSION_FILE.suffix + ".lock")
    with lock.open("a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        sid = read_session_id()
        if sid:
            rc, _data, _err = api(workdir, "get", f"/api/session/{sid}")
            if rc == 0:
                return sid
        return create_operator_session(workdir)


def cmd_queue(args: argparse.Namespace) -> int:
    text = sys.stdin.read()
    if not text.strip():
        print("ERROR: empty prompt", file=sys.stderr)
        return 2
    workdir = str(Path(args.workdir or REPO).resolve())
    try:
        sid = ensure_session(workdir)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 69
    msg_id = None
    if args.reference_id is not None:
        digest = hashlib.sha256(f"{workdir}:{args.reference_id}".encode()).hexdigest()[:24]
        msg_id = f"msg_{digest}"
    payload: dict = {"text": text, "delivery": os.environ.get("POLYCLAUDE_OPENCODE_DELIVERY", "queue")}
    if msg_id:
        payload["id"] = msg_id
    rc, data, err = api(workdir, "post", f"/api/session/{sid}/prompt", payload)
    if rc != 0:
        # Recreate only when the session itself is gone (e.g. after a DB reset).
        probe_rc, _pdata, _perr = api(workdir, "get", f"/api/session/{sid}")
        if probe_rc != 0:
            try:
                sid = create_operator_session(workdir)
            except Exception as exc:
                print(f"ERROR: {exc}", file=sys.stderr)
                return 69
            rc, data, err = api(workdir, "post", f"/api/session/{sid}/prompt", payload)
    if rc != 0:
        print(f"ERROR: OpenCode queue failed rc={rc}: {err}", file=sys.stderr)
        return 75
    item = ((data or {}).get("data") or {}) if isinstance(data, dict) else {}
    print(json.dumps({"ok": True, "session": sid, "id": item.get("id")}))
    return 0


def cmd_alert(args: argparse.Namespace) -> int:
    text = sys.stdin.read().strip()
    if not text:
        print("ERROR: empty alert", file=sys.stderr)
        return 2
    workdir = str(Path(args.workdir or REPO).resolve())
    header = f"[alert source={args.source} severity={args.severity}]\n\n"
    try:
        sid = ensure_session(workdir)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 69
    payload = {"text": header + text, "delivery": "queue"}
    rc, data, err = api(workdir, "post", f"/api/session/{sid}/prompt", payload)
    if rc != 0:
        print(f"ERROR: OpenCode alert failed rc={rc}: {err}", file=sys.stderr)
        return 75
    print(json.dumps({"ok": True, "session": sid}))
    return 0


def variant_for(effort: str, profile: str) -> str:
    e = (effort or "").lower()
    if profile == "fast":
        return "low"
    if e in ("low",):
        return "low"
    if e in ("medium", "high"):
        return "high"
    return "max"


def cmd_run(args: argparse.Namespace) -> int:
    prompt = sys.stdin.read()
    if not prompt.strip():
        print("ERROR: empty prompt", file=sys.stderr)
        return 2
    workdir = args.cwd or "/tmp"
    model_base = os.environ.get("POLYCLAUDE_OPENCODE_MODEL", DEFAULT_MODEL).split("#", 1)[0]
    if model_base.startswith("opencode-go/"):
        model_base = model_base[len("opencode-go/"):]
    profile = args.profile
    model = f"opencode-go/{model_base}#{variant_for(args.effort, profile)}"
    cmd = [
        opencode_bin(), "run", "--model", model, "--auto", "--format", "json",
        "--archived", "--title", f"polyclaude worker {profile}",
    ]
    try:
        r = subprocess.run(cmd, cwd=workdir, env=_env(), input=prompt,
                           capture_output=True, text=True,
                           timeout=max(1, int(args.timeout)), check=False)
    except subprocess.TimeoutExpired:
        print(f"ERROR: OpenCode worker timed out after {args.timeout}s", file=sys.stderr)
        return 124
    except OSError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 127
    texts: list[str] = []
    seen: dict[str, int] = {}
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("type") != "text":
            continue
        part = event.get("part") or {}
        text = part.get("text")
        if not isinstance(text, str):
            continue
        pid = str(part.get("id") or len(texts))
        if pid in seen:
            texts[seen[pid]] = text
        else:
            seen[pid] = len(texts)
            texts.append(text)
    out = "\n".join(t for t in texts if t).strip()
    if out:
        print(out)
    if r.returncode != 0 and r.stderr:
        print(r.stderr, file=sys.stderr)
    return r.returncode


def cmd_status(_args: argparse.Namespace) -> int:
    try:
        sid = read_session_id()
        r = subprocess.run([opencode_bin(), "service", "status"], capture_output=True, text=True,
                           timeout=10, env=_env(), check=False)
        print(json.dumps({"service": (r.stdout or r.stderr).strip(), "session": sid,
                          "session_file": str(SESSION_FILE)}))
        return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))
        return 1


def cmd_operator_live(_args: argparse.Namespace) -> int:
    sid = read_session_id()
    if not sid:
        return 1
    rc, _data, _err = api(str(REPO), "get", f"/api/session/{sid}", timeout=10)
    return 0 if rc == 0 else 1


def main(argv: list[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    p = argparse.ArgumentParser(prog="opencode_runner.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("queue")
    q.add_argument("--workdir")
    q.add_argument("--reference-id")
    q.add_argument("--expires-at")
    q.set_defaults(func=cmd_queue)
    a = sub.add_parser("alert")
    a.add_argument("--workdir")
    a.add_argument("--source", default="other")
    a.add_argument("--severity", default="info", choices=["critical", "warning", "info"])
    a.set_defaults(func=cmd_alert)
    r = sub.add_parser("run")
    r.add_argument("--profile", required=True, choices=["main", "research", "fast"])
    r.add_argument("--effort", required=True,
                   choices=["low", "medium", "high", "xhigh", "max", "ultra"])
    r.add_argument("--timeout", required=True, type=int)
    r.add_argument("--cwd", default="/tmp")
    r.add_argument("--access", default="")
    r.set_defaults(func=cmd_run)
    s = sub.add_parser("status")
    s.set_defaults(func=cmd_status)
    o = sub.add_parser("operator-live")
    o.set_defaults(func=cmd_operator_live)
    args = p.parse_args(raw)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
