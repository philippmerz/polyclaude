"""Telegram bridge for polyclaude.

Reads bot token from POLYCLAUDE_TELEGRAM_TOKEN and caches the operator's chat_id
to POLYCLAUDE_TELEGRAM_STATE (both env vars resolved via _secrets, 0600).
Subcommands:

    setup --expected-chat-id ID
                     Store only an explicitly pre-authorized private chat.
    msg TEXT         Send an already-tokenized argv message. Long text
                     auto-splits at ~3500 chars; shell callers use --stdin.
    msg --stdin      Read message text literally from stdin (safe for shell
                     metacharacters such as $, backticks, and $()).
    msg --input-file PATH
                     Read message text literally from a UTF-8 file.
    file <path> [-c "caption"]
                     Send a file as a document. Up to 50 MB.
    md <path>        Send a markdown file. If small, send as text; if large,
                     send as document (preserving fences/structure).

All subcommands exit 0 on success, non-zero with a JSON error blob on failure.

Outbound Telegram is enabled by default. Set POLYCLAUDE_TELEGRAM_OUTBOUND=0
(or false/no/off) to disable it explicitly; in that mode msg/file/md never
contact Telegram: every send is recorded as an operator alert through
scripts/wake_webhook.py (queued in logs/wake_outbox.jsonl until webhook
delivery is configured) and exits 0 once durably recorded. Source for routed
alerts is POLYCLAUDE_WAKE_SOURCE, else the calling script's name.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import httpx

import _paths as _secrets

_secrets.install_scrubbing_excepthook()

TOKEN_PATH = _secrets.path("POLYCLAUDE_TELEGRAM_TOKEN")
STATE_PATH = _secrets.path("POLYCLAUDE_TELEGRAM_STATE")
API = "https://api.telegram.org"
TEXT_CHUNK = 3500  # < 4096 Telegram limit, leaves room for markdown formatting
SMALL_MD_LIMIT = 3000  # send shorter md as text


def _outbound_enabled() -> bool:
    value = os.environ.get("POLYCLAUDE_TELEGRAM_OUTBOUND")
    if value is None or not value.strip():
        return True
    return value.strip().lower() not in {"0", "false", "no", "off"}


def _caller_source() -> str:
    explicit = os.environ.get("POLYCLAUDE_WAKE_SOURCE")
    if explicit:
        return explicit
    try:
        argv = Path(f"/proc/{os.getppid()}/cmdline").read_bytes().split(b"\0")
        for arg in argv[1:] + argv[:1]:
            name = Path(arg.decode(errors="replace")).name
            if name.endswith((".py", ".sh")) and name != "telegram.py":
                return name.rsplit(".", 1)[0]
    except OSError:
        pass
    return "telegram_helper"


def _route_to_wake(text: str) -> int:
    import wake_webhook
    try:
        wid, status = wake_webhook.record_alert(text, source=_caller_source())
    except Exception as exc:  # never fall back to Telegram
        print(json.dumps({"ok": False, "routed": "wake_webhook",
                          "error": _secrets.scrub(str(exc))[:200]}))
        return 1
    print(json.dumps({"ok": True, "routed": "wake_webhook", "id": wid, "status": status}))
    return 0


def _token() -> str:
    return TOKEN_PATH.read_text().strip()


def _state() -> dict:
    if not STATE_PATH.exists():
        return {}
    return json.loads(STATE_PATH.read_text())


def _save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(STATE_PATH.parent, 0o700)
    tmp = STATE_PATH.with_name(f".{STATE_PATH.name}.{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(state, handle, indent=2)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, STATE_PATH)
        os.chmod(STATE_PATH, 0o600)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


def _chat_id() -> int:
    s = _state()
    cid = s.get("chat_id")
    if not cid:
        print("ERROR: chat_id not configured. Have the operator message the bot, then run: telegram.py setup", file=sys.stderr)
        sys.exit(2)
    return int(cid)


def cmd_setup(args: argparse.Namespace) -> int:
    if not _outbound_enabled():
        print("telegram setup disabled: outbound Telegram is disabled by configuration", file=sys.stderr)
        return 3
    prior = _state()
    expected_chat_id = args.expected_chat_id or prior.get("chat_id")
    if not expected_chat_id:
        print("ERROR: setup requires --expected-chat-id from a trusted out-of-band source", file=sys.stderr)
        return 2
    expected_chat_id = int(expected_chat_id)
    token = _token()
    with httpx.Client(timeout=15) as c:
        r = c.get(f"{API}/bot{token}/getUpdates", params={"timeout": 0})
        r.raise_for_status()
        data = r.json()
    if not data.get("ok"):
        print(json.dumps(data, indent=2)); return 1
    updates = data["result"]
    if not updates:
        print("No updates yet. Have the operator send any message to the bot, then re-run setup.", file=sys.stderr)
        return 3
    # Find only the explicitly authorized private chat. Selecting whichever
    # stranger happened to message the bot most recently can hijack setup.
    candidates = []
    for u in updates:
        msg = u.get("message") or u.get("edited_message")
        if not msg: continue
        chat = msg.get("chat", {})
        if chat.get("type") == "private" and int(chat.get("id") or 0) == expected_chat_id:
            candidates.append((u["update_id"], chat))
    if not candidates:
        print("No update from the expected private chat. Message the bot from that chat and retry.", file=sys.stderr)
        return 3
    candidates.sort(key=lambda x: x[0])
    chat = candidates[-1][1]
    state = _state()
    state["chat_id"] = chat["id"]
    state["operator_username"] = chat.get("username")
    state["operator_first_name"] = chat.get("first_name")
    _save_state(state)
    print(f"chat_id stored: {chat['id']}  (@{chat.get('username')}, {chat.get('first_name')})")
    return 0


def _split(text: str, n: int = TEXT_CHUNK) -> list[str]:
    if len(text) <= n:
        return [text]
    parts: list[str] = []
    while text:
        if len(text) <= n:
            parts.append(text); break
        # try to break at a newline
        cut = text.rfind("\n", 0, n)
        if cut < n // 2:
            cut = n
        parts.append(text[:cut])
        text = text[cut:].lstrip("\n")
    return parts


def _message_text(args: argparse.Namespace) -> str:
    """Resolve exactly one message source without invoking a shell."""
    positional = getattr(args, "text", None)
    use_stdin = bool(getattr(args, "stdin", False))
    input_file = getattr(args, "input_file", None)
    source_count = sum((positional is not None, use_stdin, input_file is not None))
    if source_count != 1:
        raise ValueError("provide exactly one of TEXT, --stdin, or --input-file")

    if positional is not None:
        text = positional
    elif use_stdin:
        text = sys.stdin.read()
    else:
        path = Path(input_file).expanduser()
        with path.open("r", encoding="utf-8", newline="") as handle:
            text = handle.read()

    if not text:
        raise ValueError("message text is empty")
    return text


def cmd_msg(args: argparse.Namespace) -> int:
    try:
        text = _message_text(args)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if not _outbound_enabled():
        return _route_to_wake(text)
    token = _token(); chat_id = _chat_id()
    parse_mode = args.parse_mode
    chunks = _split(text)
    with httpx.Client(timeout=20) as c:
        for i, chunk in enumerate(chunks):
            payload = {"chat_id": chat_id, "text": chunk, "disable_web_page_preview": True}
            if parse_mode:
                payload["parse_mode"] = parse_mode
            r = c.post(f"{API}/bot{token}/sendMessage", json=payload)
            j = r.json()
            if not j.get("ok"):
                print(json.dumps(j, indent=2)); return 1
            if i == 0:
                print(f"sent message_id {j['result']['message_id']} ({len(chunks)} part{'s' if len(chunks)>1 else ''})")
    return 0


def cmd_file(args: argparse.Namespace) -> int:
    p = Path(args.path).expanduser().resolve()
    if not _outbound_enabled():
        return _route_to_wake(f"{args.caption or 'file'} (file: {p})")
    token = _token(); chat_id = _chat_id()
    if not p.exists():
        print(f"ERROR: {p} not found", file=sys.stderr); return 1
    if p.stat().st_size > 50 * 1024 * 1024:
        print(f"ERROR: {p} > 50 MB (Telegram limit for bot uploads)", file=sys.stderr); return 1
    with httpx.Client(timeout=120) as c:
        with p.open("rb") as f:
            files = {"document": (p.name, f)}
            data = {"chat_id": str(chat_id)}
            if args.caption:
                data["caption"] = args.caption
            r = c.post(f"{API}/bot{token}/sendDocument", files=files, data=data)
        j = r.json()
        if not j.get("ok"):
            print(json.dumps(j, indent=2)); return 1
        print(f"sent document_id {j['result']['message_id']}  ({p.name}, {p.stat().st_size} bytes)")
    return 0


def cmd_md(args: argparse.Namespace) -> int:
    p = Path(args.path).expanduser().resolve()
    if not p.exists():
        print(f"ERROR: {p} not found", file=sys.stderr); return 1
    body = p.read_text()
    if len(body) <= SMALL_MD_LIMIT:
        ns = argparse.Namespace(
            text=body, stdin=False, input_file=None, parse_mode=None
        )
        return cmd_msg(ns)
    ns = argparse.Namespace(path=str(p), caption=args.caption or p.name)
    return cmd_file(ns)


def main() -> int:
    os.umask(0o077)
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("setup", help="Verify and store an explicitly authorized private chat")
    s.add_argument("--expected-chat-id", type=int, default=None,
                   help="trusted Telegram numeric chat ID (existing configured ID is reused if omitted)")
    s.set_defaults(func=cmd_setup)

    s = sub.add_parser("msg", help="Send a text message")
    s.add_argument(
        "text", nargs="?", default=None,
        help="message passed as one argv element; shell-composed text should use --stdin",
    )
    s.add_argument("--stdin", action="store_true",
                   help="read the message body literally from stdin")
    s.add_argument("--input-file", type=Path, default=None,
                   help="read the message body literally from a UTF-8 file")
    s.add_argument("--parse-mode", default=None, choices=[None, "Markdown", "MarkdownV2", "HTML"])
    s.set_defaults(func=cmd_msg)

    s = sub.add_parser("file", help="Send a file as a document")
    s.add_argument("path")
    s.add_argument("-c", "--caption", default=None)
    s.set_defaults(func=cmd_file)

    s = sub.add_parser("md", help="Send a markdown file (text if small, document if large)")
    s.add_argument("path")
    s.add_argument("-c", "--caption", default=None)
    s.set_defaults(func=cmd_md)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
