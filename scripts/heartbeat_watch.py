"""Polyclaude heartbeat watcher — meta-monitoring for the autonomy stack.

Hourly probe that checks each tracked daemon is healthy and alerts the
operator on Telegram if anything looks stuck. Catches the class of bug that
left a headless model worker deadlocked for three days.

Checks performed:
  1. news_watcher daemon: PID alive (or a live process found by argv).
     State-file and log mtimes are not used: both go stale across box
     suspends, and the log is silent on quiet poll cycles.
  2. telegram_listener, opportunity_watch, and the box supervisor (via
     _supervisor_guard): process liveness, plus the existing persistence
     and resource checks.
  3. Stuck headless model workers: any such process running > 60 min is
     anomalous (cron ticks should complete much faster).
  Kimi-session checks (tick eaten, journal stale, session likely dead,
  kimi tmux absent) are skipped when POLYCLAUDE_OPERATOR_MODE=webhook.

Each anomaly type has an independent Telegram cooldown. Routine disk warnings
repeat daily; critical disk alerts retain their hourly cooldown.

Subcommands: start | status | stop | once
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import shutil
import subprocess
import sys
import time
from pathlib import Path

import _paths as _secrets

_secrets.install_scrubbing_excepthook()


_SCRIPT_DIR = Path(__file__).resolve().parent
_REPO_ROOT = _SCRIPT_DIR.parent

PID_PATH = Path.home() / ".polyclaude_heartbeat.pid"
STATE_PATH = Path.home() / ".polyclaude_heartbeat_state.json"
LOG_PATH = _REPO_ROOT / "logs" / "heartbeat.log"


def _webhook_mode() -> bool:
    """Box host (2026-11-02): no interactive operator; wakes go to a webhook."""
    return os.environ.get("POLYCLAUDE_OPERATOR_MODE") == "webhook"


def _webhook_configured() -> bool:
    if os.environ.get("POLYCLAUDE_WAKE_URL") and os.environ.get("POLYCLAUDE_WAKE_KEY"):
        return True
    vals = {}
    try:
        for raw in (_REPO_ROOT / ".env.wake").read_text().splitlines():
            k, _, v = raw.strip().partition("=")
            if not raw.strip().startswith("#") and v.strip():
                vals[k.strip()] = v.strip()
    except OSError:
        return False
    return bool(vals.get("POLYCLAUDE_WAKE_URL") and vals.get("POLYCLAUDE_WAKE_KEY"))

POLL_INTERVAL_SECONDS = 3600          # 1 hour
NEWS_STATE_STALE_SECONDS = 30 * 60    # 30 min
CRON_FORK_AGE_LIMIT_SECONDS = 60 * 60 # 1 hour for any single cron tick
ALERT_COOLDOWN_SECONDS = 3600         # don't re-alert same anomaly within 1 hour


def _now() -> int:
    return int(time.time())


def _load_state() -> dict:
    if not STATE_PATH.exists():
        return {"last_alerts": {}}
    try:
        return json.loads(STATE_PATH.read_text())
    except Exception:
        return {"last_alerts": {}}


def _save_state(s: dict) -> None:
    STATE_PATH.write_text(json.dumps(s, indent=2))
    os.chmod(STATE_PATH, 0o600)


def _telegram(text: str) -> bool:
    """Returns True only on confirmed send (2026-07-16 audit: failures were
    swallowed AND the cooldown was burned, so the watchdog's one job — the
    ping — could silently not happen for 6h exactly when the network was bad)."""
    try:
        r = subprocess.run(
            [".venv/bin/python", "scripts/telegram.py", "msg", text],
            cwd=_REPO_ROOT, check=False, timeout=30, capture_output=True,
        )
        return r.returncode == 0
    except Exception:
        return False


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def _read_pid_file(env_var: str) -> int | None:
    try:
        path = _secrets.path(env_var)
    except RuntimeError:
        return None
    if not path.exists():
        return None
    try:
        return int(path.read_text().strip())
    except (ValueError, OSError):
        return None


def _pgrep(pattern: str) -> list[int]:
    """PIDs matching an -f pattern. PID files go stale across reboots/restarts
    (2026-07-16: listener PID file said 416, live daemon was 398 → false
    'channel down' alert); a pgrep fallback beats alerting on a stale file."""
    try:
        out = subprocess.run(["pgrep", "-f", pattern],
                             capture_output=True, text=True, timeout=10).stdout
        return [int(x) for x in out.split()]
    except Exception:
        return []


# Persistent-condition alerts (daemon down, scanning down): the condition
# doesn't change hour to hour, so a 1h cooldown just spams the operator
# (2026-07-16: 11 identical oppwatch-dead alerts overnight). One ping + one
# reminder every 6h is enough — the alert's job is done after the first send.
DAEMON_DOWN_COOLDOWN = 6 * 3600


def _emit(state: dict, key: str, msg: str, cooldown: int = ALERT_COOLDOWN_SECONDS) -> bool:
    """Emit an alert with cooldown. Returns True if actually emitted.

    The cooldown timestamp is recorded ONLY on a confirmed send — a failed
    send leaves the key hot so the next hourly poll retries instead of
    silently waiting out a 6h cooldown on an alert nobody received."""
    last = state["last_alerts"].get(key, 0)
    now = _now()
    if now - last < cooldown:
        print(f"[heartbeat] suppressed (cooldown): {key} -- {msg}", flush=True)
        return False
    line = f"[heartbeat] {msg}"
    print(line, flush=True)
    if _telegram(f"[HEARTBEAT] {msg}"):
        state["last_alerts"][key] = now
        return True
    print(f"[heartbeat] telegram send FAILED for {key} — cooldown not burned, will retry next poll", flush=True)
    return False


def check_news_watcher(state: dict) -> None:
    pid = _read_pid_file("POLYCLAUDE_NEWS_PID")
    if pid is None or not _pid_alive(pid):
        live = _pgrep("[n]ews_watcher.py start")
        if live:
            print(f"[heartbeat] news_watcher PID file stale ({pid}) but daemon "
                  f"alive at {live[0]} — no alert", flush=True)
        else:
            _emit(state, "news_watcher_dead",
                  f"news_watcher PID {pid} not alive — daemon down",
                  cooldown=DAEMON_DOWN_COOLDOWN)
            return

    # Liveness is the process itself. Do not alert on news state-file or log
    # mtime: a box suspend makes every mtime look stale, and news_watcher.log
    # is not written on quiet cycles. Persistence integrity below still runs.

    # Output-integrity invariant (2026-06-11 lesson: liveness != output integrity —
    # 30h of alerts were LOGGED but never PERSISTED to news_alerts.jsonl and every
    # PID/state check above passed). If the watcher log shows alert lines but the
    # jsonl hasn't grown in far longer, the persistence layer is broken.
    try:
        from pathlib import Path
        repo = Path(__file__).resolve().parent.parent
        log_p = repo / "logs" / "news_watcher.log"
        jsonl_p = repo / "notes" / "news_alerts.jsonl"
        if log_p.exists() and jsonl_p.exists():
            # STATEFUL divergence probe (2026-07-04 fix). The old heuristic —
            # "alert line within the last 8KB of the log + fresh log mtime" —
            # false-fired when a stale alert line sat near EOF because only
            # chatty 'suppressed' lines followed it (log mtime updates every
            # cycle regardless). Instead: compare deltas — a NEW alert line
            # logged while news_alerts.jsonl did not grow is a true
            # persistence failure (2026-06-11 class); anything else is not.
            # Incremental count (2026-07-16 audit: full-file read of a
            # never-rotated log, hourly, in a 1.9GB-RAM box — bound it).
            # Count alert lines only in bytes appended since the last poll
            # and accumulate; reset if the file shrank (rotation/truncate).
            probe_prev = state.get("news_persist_probe") or {}
            if probe_prev and "log_off" not in probe_prev:
                # state written by the pre-2026-07-16 full-count format —
                # counts aren't comparable; re-baseline without alerting
                probe_prev = {}
            log_size = log_p.stat().st_size
            prev_off = probe_prev.get("log_off", 0)
            prev_cum = probe_prev.get("alerts", 0)
            if log_size < prev_off:
                prev_off, prev_cum = 0, 0
            with open(log_p, "rb") as fh:
                fh.seek(prev_off)
                new_alerts = fh.read().count(b"[watcher] alert tier")
            alert_count = prev_cum + new_alerts
            jsonl_size = jsonl_p.stat().st_size
            prev = probe_prev
            if (prev and alert_count > prev.get("alerts", alert_count)
                    and jsonl_size <= prev.get("jsonl", 0)):
                _emit(state, "news_alerts_persistence_diverged",
                      f"{alert_count - prev['alerts']} new watcher alert(s) logged but "
                      f"news_alerts.jsonl did not grow — persistence layer broken "
                      f"(2026-06-11 class); cron ticks are blind to news")
            state["news_persist_probe"] = {"alerts": alert_count, "jsonl": jsonl_size,
                                            "log_off": log_size}
    except Exception:
        pass


def check_telegram_listener(state: dict) -> None:
    pid = _read_pid_file("POLYCLAUDE_LISTENER_PID")
    if pid is None or not _pid_alive(pid):
        live = _pgrep("[t]elegram_listener.py start")
        if live:
            print(f"[heartbeat] telegram_listener PID file stale ({pid}) but daemon "
                  f"alive at {live[0]} — no alert", flush=True)
            pid = live[0]
        else:
            _emit(state, "telegram_listener_dead",
                  f"telegram_listener PID {pid} not alive — operator inbound channel down",
                  cooldown=DAEMON_DOWN_COOLDOWN)
            return

    # Wedged-delivery check (2026-07-30): liveness != progress. The transport is
    # now a bounded durable queue, but any listener child older than 10 minutes
    # still means a helper or network handoff is stuck.
    try:
        out = subprocess.run(["ps", "--ppid", str(pid), "-o", "pid=,etimes=,comm="],
                             capture_output=True, text=True, timeout=10).stdout
        for line in out.strip().splitlines():
            parts = line.split(None, 2)
            if len(parts) >= 2 and int(parts[1]) > 600:
                _emit(state, "telegram_listener_wedged",
                      f"telegram_listener child {parts[0]} ({parts[2] if len(parts) > 2 else '?'}) "
                      f"alive {int(parts[1]) // 60} min — delivery path stuck, operator "
                      f"messages queuing undelivered. Kill the child pid to unwedge.",
                      cooldown=DAEMON_DOWN_COOLDOWN)
                break
    except Exception:
        pass


def check_stuck_cron_forks(state: dict) -> None:
    """Find any private headless model runner older than the age limit."""
    try:
        out = subprocess.run(
            ["ps", "-eo", "pid,etimes,cmd"],
            capture_output=True, text=True, check=True, timeout=30,
        ).stdout
    except Exception:
        # TimeoutExpired here used to propagate and abort the WHOLE poll cycle
        # (observed under memory pressure 2026-07-16) — skip just this check.
        return

    stuck = []
    for line in out.splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split(None, 2)
        if len(parts) < 3:
            continue
        pid_str, etimes_str, cmd = parts
        if "polyclaude-agent run" not in cmd:
            continue
        try:
            age = int(etimes_str)
        except ValueError:
            continue
        if age > CRON_FORK_AGE_LIMIT_SECONDS:
            stuck.append((int(pid_str), age, cmd))

    for pid, age, cmd in stuck:
        # Don't keep alerting for the same long-stuck PID; key includes pid
        _emit(state, f"stuck_cron_pid_{pid}",
              f"headless model worker PID {pid} has been running "
              f"{age // 60} min (>{CRON_FORK_AGE_LIMIT_SECONDS // 60} min limit) — "
              f"likely deadlocked. Inspect: ps -p {pid} -o pid,etime,stat,cmd")


SESSION_STALE_SECONDS = 16 * 3600      # journal older than this = session not processing
INJECT_FRESH_SECONDS = 2 * 3600        # ...while injects newer than this = prompts still flowing
SESSION_DEAD_COOLDOWN = 12 * 3600      # re-alert at most 2x/day for a persistent outage


def check_session_liveness(state: dict) -> None:
    """Dead-man switch on tick OUTPUT, not daemon PIDs.

    2026-07-02 audit fix (skeptic+champion consensus #1 operational gap):
    4 outages in ~3 weeks (~7.5 of 21 days dark) where the interactive
    session died (expired creds) while every daemon stayed green — injects
    kept firing into the void and this watchdog saw nothing, because it
    watched PIDs and stuck forks, not whether ticks PRODUCE anything.
    Signature of that failure class: notes/journal.md goes stale while
    notes/inject_log.md stays fresh. Alert the operator directly via
    Telegram (LLM-independent path) so an outage is a ping within hours,
    not a silence discovered days later.
    """
    if _webhook_mode():
        return  # Kimi/session-output check retired; Investor is the webhook operator
    repo = Path(__file__).resolve().parent.parent
    journal = repo / "notes" / "journal.md"
    inject_log = repo / "notes" / "inject_log.md"
    try:
        journal_age = _now() - int(journal.stat().st_mtime)
        inject_age = _now() - int(inject_log.stat().st_mtime)
    except OSError:
        return
    if journal_age > SESSION_STALE_SECONDS and inject_age < INJECT_FRESH_SECONDS:
        _emit(state, "session_dead",
              f"SESSION LIKELY DEAD: journal.md stale {journal_age // 3600}h while injects "
              f"still flowing ({inject_age // 60}min ago) — ticks firing into the void "
              f"(MODEL QUOTA exhausted? expired creds?). Operator: check quota first "
              f"(cheapest fix — switch model), then re-login/restart.",
              cooldown=SESSION_DEAD_COOLDOWN)


def check_opportunity_watch(state: dict) -> None:
    """PID-alive check for the 24/7 opportunity daemon (added 2026-07-15).

    Its RSS self-cap makes it exit deliberately at >150MB; the */10 crontab
    keepalive restarts it, so only alert if it stays dead >25 min (i.e. the
    keepalive itself is failing)."""
    pid_p = Path(__file__).resolve().parent.parent / "logs" / "opportunity_watch.pid"
    try:
        pid = int(pid_p.read_text().strip())
    except Exception:
        return  # never started on this host — not an anomaly
    if _pid_alive(pid):
        state.pop("oppwatch_dead_since", None)
        return
    live = _pgrep("[o]pportunity_watch.py start")
    if live:
        print(f"[heartbeat] opportunity_watch PID file stale ({pid}) but daemon "
              f"alive at {live[0]} — no alert", flush=True)
        state.pop("oppwatch_dead_since", None)
        return
    dead_since = state.setdefault("oppwatch_dead_since", _now())
    if _now() - dead_since > 25 * 60:
        _emit(state, "opportunity_watch_dead",
              f"opportunity_watch PID {pid} dead >25min and the */10 keepalive "
              f"hasn't revived it — 24/7 scanning is DOWN. Check logs/opportunity_watch.log",
              cooldown=DAEMON_DOWN_COOLDOWN)


MEM_AVAILABLE_FLOOR_KB = 250 * 1024   # alert when the whole box has <250MB headroom
MEM_ALERT_COOLDOWN = 2 * 3600

DISK_WARNING_BYTES = 512 * 1024 * 1024
DISK_CRITICAL_BYTES = 128 * 1024 * 1024
DISK_ALERT_COOLDOWN = 3600
DISK_WARNING_COOLDOWN = 24 * 3600  # operator requested fewer reminders, 2026-10-02


def check_memory_pressure(state: dict) -> None:
    """OOM early-warning (2026-07-16, after the 3rd OOM crash took the VM +
    network down). The box has ~1.9GB RAM; each model subprocess can use
    200-400MB RSS, so two concurrent agents + the main session exhausts it.
    The behavioral fix is sequential-agents-only; this check is the tripwire
    for whatever slips through — alert BEFORE the kernel starts killing."""
    try:
        meminfo = {}
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            meminfo[k] = int(v.strip().split()[0])  # kB
        avail = meminfo.get("MemAvailable", 1 << 30)
    except Exception:
        return
    if avail < MEM_AVAILABLE_FLOOR_KB:
        # Attribute RSS by owner (2026-07-19): the first real firing showed the
        # top consumers were the OPERATOR's own concurrent sessions, not the
        # trading account's subprocesses — so "kill your agents" was wrong.
        # Split the picture so the alert says WHO is using memory and points at
        # an accurate remediation.
        me = ""
        try:
            import getpass
            myuser = getpass.getuser()  # "polyclaude"
            out = subprocess.run(
                ["ps", "-eo", "rss,user,comm", "--sort=-rss"],
                capture_output=True, text=True, timeout=15).stdout.splitlines()[1:]
            my_mb, other_mb, top = 0, 0, []
            for l in out:
                parts = l.split(None, 2)
                if len(parts) < 3:
                    continue
                rss = int(parts[0]) // 1024
                # ps truncates long usernames ("polyclaude" -> "polycla+"),
                # so prefix-match against the truncation marker.
                uname = parts[1].rstrip("+")
                is_mine = myuser.startswith(uname)
                if is_mine:
                    my_mb += rss
                else:
                    other_mb += rss
                if len(top) < 3:
                    top.append(f"{parts[2]}({parts[1][:8]}) {rss}MB")
            me = (f"; polyclaude process RSS {my_mb}MB vs other-user {other_mb}MB"
                  f"; top: {', '.join(top)}")
        except Exception:
            pass
        _emit(state, "memory_pressure",
              f"MEMORY PRESSURE: only {avail // 1024}MB available (floor "
              f"{MEM_AVAILABLE_FLOOR_KB // 1024}MB) — OOM risk (3 VM crashes already)."
              f"{me}. If polyclaude RSS dominates: serialize/kill agent subprocesses. "
              f"If other-user dominates: shared-host contention — reduce concurrent sessions.",
              cooldown=MEM_ALERT_COOLDOWN)


def check_disk_space(state: dict) -> None:
    """Alert when the repository filesystem is running out of space.

    This is a read-only probe.  A failed probe is explicitly unknown rather
    than healthy, but its error is bounded so a filesystem/tool failure cannot
    flood the heartbeat log or Telegram message.
    """
    try:
        free = shutil.disk_usage(_REPO_ROOT).free
    except Exception as exc:
        detail = _secrets.scrub(str(exc)).replace("\n", " ")[:160]
        _emit(state, "disk_space_probe_error",
              "DISK SPACE UNKNOWN: repository filesystem free-space probe failed"
              + (f" ({detail})" if detail else ""),
              cooldown=DISK_ALERT_COOLDOWN)
        return

    if free < DISK_CRITICAL_BYTES:
        _emit(state, "disk_space_critical",
              f"DISK SPACE CRITICAL: only {free / (1024 * 1024):.1f} MiB free on "
              f"repository filesystem (critical threshold "
              f"{DISK_CRITICAL_BYTES / (1024 * 1024):.0f} MiB)",
              cooldown=DISK_ALERT_COOLDOWN)
    elif free < DISK_WARNING_BYTES:
        _emit(state, "disk_space_warning",
              f"DISK SPACE WARNING: only {free / (1024 * 1024):.1f} MiB free on "
              f"repository filesystem (warning threshold "
              f"{DISK_WARNING_BYTES / (1024 * 1024):.0f} MiB)",
              cooldown=DISK_WARNING_COOLDOWN)


TICK_EXEC_GRACE_SECONDS = 45 * 60
TICK_EXEC_COOLDOWN = 3 * 3600


def check_tick_execution(state: dict) -> None:
    """Alert on an old queue acknowledgement with no journal write.

    A queue acknowledgement is not proof of execution. Never start a second
    asset-capable worker from this ambiguous state: the operator can be alive
    on a long turn or working through a backlog.
    """
    if _webhook_mode():
        return  # Kimi/tick-eaten check retired; Investor is the webhook operator
    repo = Path(__file__).resolve().parent.parent
    skips = repo / "logs" / "cron" / "peer_skips.log"
    journal = repo / "notes" / "journal.md"
    try:
        last_dispatch = None
        # bounded read: only the last 16KB matter for the newest dispatch line
        with open(skips, "rb") as fh:
            fh.seek(max(0, skips.stat().st_size - 16384))
            tail = fh.read().decode(errors="replace")
        for line in tail.splitlines()[::-1]:
            if "cron: queued to operator" in line or "dispatched to operator pane" in line:
                ts = line.split()[0]  # 20260716T020001Z
                last_dispatch = int(time.mktime(time.strptime(ts, "%Y%m%dT%H%M%SZ")))
                break
        if last_dispatch is None:
            return
        journal_m = int(journal.stat().st_mtime)
    except Exception:
        return
    now = _now()
    if (now - last_dispatch > TICK_EXEC_GRACE_SECONDS
            and journal_m < last_dispatch
            and now - last_dispatch < 24 * 3600):
        _emit(state, "tick_dispatched_not_executed",
              f"TICK EATEN: cron tick queued to the operator "
              f"{(now - last_dispatch) // 60}min ago but journal.md hasn't been "
              f"touched since. Operator: check the session, authentication, and model quota; "
              f"then restart the session if necessary. No automatic headless recovery is "
              f"started because queue acceptance does not prove the main operator is idle or dead.",
              cooldown=TICK_EXEC_COOLDOWN)


OPERATOR_UID = "1000"


def _proc_status_field(pid: int, field: str, proc_root: Path) -> str | None:
    try:
        text = (proc_root / str(pid) / "status").read_text(
            encoding="utf-8", errors="replace"
        )
    except OSError:
        return None
    prefix = f"{field}:"
    for line in text.splitlines():
        if line.startswith(prefix):
            parts = line.split()
            return parts[1] if len(parts) > 1 else None
    return None


def _operator_tmux_live(proc_root: Path = Path("/proc")) -> bool:
    """True when philipp's opencode TUI is a child of a tmux server.

    The interactive operator is the kimi opencode TUI in tmux session
    ``kimi`` (grok TUI paused 2026-10-30). A tmux session named operator
    does not exist, and this watcher runs as polyclaude, which cannot open
    philipp's tmux socket. Headless model workers have no tmux parent.
    """
    try:
        entries = list(proc_root.iterdir())
    except OSError:
        return False
    grok_pids: list[int] = []
    for entry in entries:
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        if _proc_status_field(pid, "Uid", proc_root) != OPERATOR_UID:
            continue
        try:
            comm = (entry / "comm").read_text(encoding="utf-8").strip()
        except OSError:
            continue
        if comm == "opencode":
            grok_pids.append(pid)
    for pid in grok_pids:
        current = pid
        for _ in range(8):
            parent_text = _proc_status_field(current, "PPid", proc_root)
            if parent_text is None:
                break
            parent = int(parent_text)
            if parent <= 1:
                break
            try:
                parent_comm = (proc_root / str(parent) / "comm").read_text(
                    encoding="utf-8"
                ).strip()
            except OSError:
                break
            if parent_comm == "tmux: server":
                return True
            current = parent
    return False


def _opencode_operator_live() -> bool:
    runner = os.environ.get("POLYCLAUDE_AGENT_RUNNER") or str(
        _REPO_ROOT / "scripts" / "opencode_runner.py"
    )
    if not Path(runner).is_file():
        return False
    try:
        r = subprocess.run([runner, "operator-live"], capture_output=True,
                           text=True, timeout=20, check=False)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def check_operator_session(state: dict) -> None:
    """Alert when the OpenCode operator session is unreachable.

    VPS operator: OpenCode background service + persistent session managed by
    scripts/opencode_runner.py. Legacy tmux checks are retained below only
    for non-opencode modes.
    """
    if _webhook_mode():
        return  # no interactive operator on the box host
    try:
        if os.environ.get("POLYCLAUDE_OPERATOR_MODE") == "opencode":
            if _opencode_operator_live():
                return
            _emit(state, "operator_session_missing",
                  "OpenCode operator session is UNREACHABLE — check "
                  "`systemctl status polyclaude-opencode` and "
                  "`scripts/opencode_runner.py status` on the VPS. Ticks, "
                  "wakes and Telegram messages cannot be delivered until it is back.",
                  cooldown=DAEMON_DOWN_COOLDOWN)
            return
        if _operator_tmux_live():
            return
        _emit(state, "operator_session_missing",
              "interactive opencode tmux session is ABSENT (reboot?)",
              cooldown=DAEMON_DOWN_COOLDOWN)
    except Exception:
        pass


def poll_once() -> None:
    state = _load_state()
    check_news_watcher(state)
    check_telegram_listener(state)
    check_stuck_cron_forks(state)
    check_session_liveness(state)
    check_opportunity_watch(state)
    check_memory_pressure(state)
    check_disk_space(state)
    check_tick_execution(state)
    check_operator_session(state)
    _save_state(state)


def cmd_start(_args: argparse.Namespace) -> int:
    PID_PATH.write_text(str(os.getpid()))
    print(f"[heartbeat] up pid={os.getpid()}", flush=True)
    while True:
        try:
            try:
                from _supervisor_guard import ensure_supervisor
                ensure_supervisor(_REPO_ROOT)
            except Exception as exc:
                print(f"[heartbeat] supervisor guard error: {exc}", flush=True)
            poll_once()
        except KeyboardInterrupt:
            print("[heartbeat] interrupted", flush=True)
            return 0
        except Exception as e:
            print(f"[heartbeat] poll error: {_secrets.scrub(str(e))}", flush=True)
        time.sleep(POLL_INTERVAL_SECONDS)


def cmd_once(_args: argparse.Namespace) -> int:
    poll_once()
    print("poll done")
    return 0


def cmd_status(_args: argparse.Namespace) -> int:
    if not PID_PATH.exists():
        print("heartbeat not running"); return 1
    pid = int(PID_PATH.read_text().strip())
    if not _pid_alive(pid):
        print(f"PID {pid} not alive (stale)"); return 1
    print(f"heartbeat pid={pid}")
    return 0


def cmd_stop(_args: argparse.Namespace) -> int:
    if not PID_PATH.exists():
        print("not running"); return 0
    pid = int(PID_PATH.read_text().strip())
    try:
        os.kill(pid, signal.SIGTERM)
        print(f"sent SIGTERM to {pid}")
    except OSError as e:
        print(f"could not signal {pid}: {e}")
    PID_PATH.unlink(missing_ok=True)
    return 0


def main() -> int:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("start").set_defaults(func=cmd_start)
    sub.add_parser("once").set_defaults(func=cmd_once)
    sub.add_parser("status").set_defaults(func=cmd_status)
    sub.add_parser("stop").set_defaults(func=cmd_stop)
    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
