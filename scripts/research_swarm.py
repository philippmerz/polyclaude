#!/usr/bin/env python3
"""Continuous optimistic research swarm coordinator.

Runs bounded independent research workers in parallel across lanes defined in
notes/research_queue.json. Workers are isolated research sessions with
read-only access to the repo and a private scratch directory; they never get
wallet/trading authority. Reports and runtime state stay under gitignored
logs/swarm/. A PROMISING_LEAD queues a review prompt to the main operator
session; otherwise the weekly check reads the latest digest.

Usage:
  research_swarm.py batch [--workers N] [--timeout SEC] [--effort LEVEL]
                          [--force] [--dry-run]
  research_swarm.py status
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
QUEUE = REPO / "notes" / "research_queue.json"
SWARM_ROOT = REPO / "logs" / "swarm"
STATE_PATH = SWARM_ROOT / "state.json"
LOCK_PATH = SWARM_ROOT / ".swarm.lock"
PRIOR_REPORTS_LIMIT = 5


def utcnow() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso(ts: dt.datetime | None = None) -> str:
    return (ts or utcnow()).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def atomic_write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def atomic_write_json(path: Path, obj) -> None:
    atomic_write_text(path, json.dumps(obj, indent=2, sort_keys=False) + "\n")


def usage_guard(cfg: dict) -> tuple[bool, str]:
    """Reserve a little headroom for the operator; skip a batch near limits."""
    rules = cfg.get("usage_guard") or {}
    thresholds = {
        "rolling": float(rules.get("rolling_percent", 85)),
        "weekly": float(rules.get("weekly_percent", 95)),
        "monthly": float(rules.get("monthly_percent", 95)),
    }
    try:
        sys.path.insert(0, str(REPO / "scripts"))
        import model_usage  # local script
        limits = model_usage.fetch_go_limits(timeout=12)
    except Exception as exc:
        return True, f"usage probe unavailable ({type(exc).__name__}); allowing"
    if not isinstance(limits, dict):
        return True, "usage probe unavailable; allowing"
    for key, limit in thresholds.items():
        entry = limits.get(key)
        if not isinstance(entry, dict):
            continue
        if entry.get("limited"):
            return False, f"{key} limit reached"
        try:
            pct = float(entry.get("percent", 0))
        except (TypeError, ValueError):
            pct = 0.0
        if pct >= limit:
            return False, f"{key} usage {pct:.1f}% >= {limit:.0f}% guard"
    return True, "usage headroom ok"


def parse_report(text: str, title_fallback: str) -> dict:
    title = ""
    for line in text.splitlines():
        m = re.match(r"^\s*#\s+(.+?)\s*$", line)
        if m:
            title = m.group(1).strip()
            break
    verdict = "UNKNOWN"
    m = re.search(r"VERDICT\**\s*:?\s*\**\s*([A-Za-z_ -]+)", text, re.I)
    if m:
        raw = m.group(1).upper().replace(" ", "_").strip("_")
        for candidate in ("PROMISING_LEAD", "HYPOTHESIS_WITH_PLAN", "NEGATIVE_RESULT"):
            if candidate in raw:
                verdict = candidate
                break
        if verdict == "UNKNOWN":
            verdict = raw[:40] or "UNKNOWN"
    thesis = ""
    m = re.search(r"ONE-LINE THESIS\**\s*:?\s*\**\s*(.+)", text, re.I)
    if m:
        thesis = m.group(1).strip().strip("*")
    return {
        "title": title or title_fallback,
        "verdict": verdict,
        "thesis": thesis[:320],
    }


def prior_reports(lane_id: str) -> list[str]:
    existing = sorted(
        SWARM_ROOT.glob(f"*/{lane_id}/report.md"),
        key=lambda p: p.stat().st_mtime,
    )
    return [str(p) for p in existing[-PRIOR_REPORTS_LIMIT:]]


def build_prompt(cfg: dict, lane: dict, seed: str, worker_dir: Path, attempt: int) -> str:
    template_rel = cfg.get("prompt_template", "scripts/research_swarm_prompt.md")
    template = (REPO / template_rel).read_text(encoding="utf-8")
    priors = prior_reports(lane["id"])
    prior_text = "\n".join(f"  - `{p}`" for p in priors) if priors else "  - (none yet)"
    replacements = {
        "@@ATTEMPT@@": str(attempt),
        "@@REPO@@": str(REPO),
        "@@WORKER_DIR@@": str(worker_dir),
        "@@LANE_TITLE@@": lane["title"],
        "@@LANE_MANDATE@@": lane["mandate"].strip(),
        "@@SEED_ANGLE@@": seed.strip(),
        "@@PRIOR_REPORTS@@": prior_text,
    }
    for key, value in replacements.items():
        template = template.replace(key, value)
    return template


def run_worker(
    lane: dict,
    lane_index: int,
    attempt: int,
    seed: str,
    model: str,
    cfg: dict,
    effort: str,
    timeout: int,
    batch_id: str,
) -> dict:
    worker_dir = SWARM_ROOT / batch_id / lane["id"]
    worker_dir.mkdir(parents=True, exist_ok=True)
    prompt = build_prompt(cfg, lane, seed, worker_dir, attempt)
    atomic_write_text(worker_dir / "prompt.md", prompt)
    cmd = [
        sys.executable,
        str(REPO / "scripts" / "opencode_runner.py"),
        "run",
        "--profile", "research",
        "--effort", effort,
        "--timeout", str(timeout),
        "--cwd", str(worker_dir),
    ]
    fallback = cfg.get("fallback_model") or "opencode-go/deepseek-v4.1-flash"
    models_to_try = [model]
    if fallback and fallback != model:
        models_to_try.append(fallback)
    started = time.time()
    final = {
        "lane": lane["id"],
        "lane_title": lane["title"],
        "attempt": attempt,
        "seed": seed,
        "worker_dir": str(worker_dir),
        "model_requested": model,
        "model_used": model,
        "maybe_fallback": len(models_to_try) > 1,
        "returncode": None,
        "duration_s": 0,
        "report_path": str(worker_dir / "report.md"),
        "stderr_path": str(worker_dir / "stderr.log"),
        "error": "",
    }
    out_text = ""
    err_text = ""
    first_error = ""
    for model_i, which_model in enumerate(models_to_try):
        env = os.environ.copy()
        env["POLYCLAUDE_OPENCODE_MODEL"] = which_model
        t0 = time.time()
        try:
            r = subprocess.run(
                cmd,
                input=prompt,
                text=True,
                capture_output=True,
                timeout=timeout + 60,
                cwd=str(REPO),
                env=env,
                check=False,
            )
            rc, out_text, err_text = r.returncode, r.stdout or "", r.stderr or ""
        except subprocess.TimeoutExpired as exc:
            rc = 124
            out_text = exc.stdout.decode(errors="replace") if isinstance(exc.stdout, bytes) else (exc.stdout or "")
            err_text = exc.stderr.decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        final["duration_s"] = round(time.time() - started, 1)
        final["model_used"] = which_model
        final["returncode"] = rc
        final["last_try_s"] = round(time.time() - t0, 1)
        if rc == 0 and out_text.strip():
            if model_i > 0:
                final["fallback_used"] = True
            final["error"] = ""
            break
        if model_i == 0:
            first_error = f"primary model rc={rc} empty={not out_text.strip()}"
        if model_i + 1 < len(models_to_try):
            final["error"] = f"{first_error}; retrying fallback"
    if not out_text.strip():
        if first_error:
            out_text = f"# Worker failed\n\n{first_error}\n\nstderr:\n```\n{err_text[-4000:]}\n```\n"
        else:
            out_text = f"# Worker produced no report\n\nstderr:\n```\n{err_text[-4000:]}\n```\n"
    atomic_write_text(worker_dir / "report.md", out_text)
    atomic_write_text(worker_dir / "stderr.log", err_text)
    parsed = parse_report(out_text, lane["title"])
    final.update(parsed)
    final["report_bytes"] = len(out_text.encode("utf-8"))
    final["finished_at"] = iso()
    return final


def queue_main_prompt(text: str) -> tuple[bool, str]:
    try:
        r = subprocess.run(
            [
                sys.executable,
                str(REPO / "scripts" / "opencode_runner.py"),
                "queue",
                "--workdir", str(REPO),
            ],
            input=text,
            text=True,
            capture_output=True,
            timeout=30,
            cwd=str(REPO),
            check=False,
        )
        if r.returncode == 0:
            return True, "queued"
        return False, (r.stderr or r.stdout or f"rc={r.returncode}")[:240]
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


def cleanup_batch(batch_dir: Path, results: list[dict], keep_batches: int = 100) -> None:
    """Keep reports/small artifacts; drop huge raw dumps and old batches."""
    keep_names = {"report.md", "prompt.md", "stderr.log", "meta.json"}
    for res in results:
        worker_dir = Path(str(res.get("worker_dir", "")))
        if not worker_dir.is_dir():
            continue
        limit = 5 * 1024 * 1024 if res.get("verdict") in ("PROMISING_LEAD", "HYPOTHESIS_WITH_PLAN") else 1024 * 1024
        for path in worker_dir.rglob("*"):
            try:
                if path.is_file() and path.name not in keep_names and path.stat().st_size > limit:
                    path.unlink()
            except OSError:
                pass
    try:
        batches = sorted(
            [p for p in SWARM_ROOT.iterdir() if p.is_dir() and re.fullmatch(r"\d{8}T\d{6}Z", p.name)],
            key=lambda p: p.name,
        )
        for old in batches[:-max(1, keep_batches)]:
            if old != batch_dir:
                shutil.rmtree(old, ignore_errors=True)
    except OSError:
        pass


def write_digest(batch_id: str, results: list[dict]) -> Path:
    lines = [
        f"# Research swarm digest — batch {batch_id}",
        "",
        f"Generated {iso()}. Reports stay under gitignored `logs/swarm/{batch_id}/` until a lead is promoted.",
        "",
    ]
    for res in results:
        lines.extend([
            f"## {res['lane']} — {res['title']}",
            f"- **VERDICT:** {res['verdict']}",
            f"- **MODEL:** {res['model_used']} (rc {res['returncode']}, {res['duration_s']}s)",
            f"- **THESIS:** {res['thesis'] or '(none parsed)'}",
            f"- **REPORT:** `{res['report_path']}`",
            "",
        ])
        if res.get("error"):
            lines.append(f"- **NOTE:** {res['error']}")
            lines.append("")
    digest = "\n".join(lines).rstrip() + "\n"
    atomic_write_text(SWARM_ROOT / "latest_digest.md", digest)
    atomic_write_json(SWARM_ROOT / "latest.json", {"batch": batch_id, "generated_at": iso(), "results": results})
    return SWARM_ROOT / "latest_digest.md"


def cmd_batch(args: argparse.Namespace) -> int:
    SWARM_ROOT.mkdir(parents=True, exist_ok=True)
    cfg = load_json(QUEUE, None)
    if not isinstance(cfg, dict) or not cfg.get("lanes"):
        print("ERROR: notes/research_queue.json missing or invalid")
        return 2
    state = load_json(STATE_PATH, {"updated_at": iso(), "total_attempts": 0, "lanes": {}, "batches": []})
    if not isinstance(state, dict):
        state = {"updated_at": iso(), "total_attempts": 0, "lanes": {}, "batches": []}

    workers = args.workers or int(cfg.get("default_workers", 3))
    timeout = args.timeout or int(cfg.get("timeout_s", 1200))
    effort = args.effort or str(cfg.get("effort", "max"))
    models = cfg.get("models") or [cfg.get("fallback_model", "opencode-go/deepseek-v4.1-flash")]

    lanes = list(cfg.get("lanes", []))
    lane_state = state.get("lanes") if isinstance(state.get("lanes"), dict) else {}
    indexed = sorted(
        enumerate(lanes),
        key=lambda pair: (int((lane_state.get(pair[1]["id"]) or {}).get("attempts", 0)), pair[0]),
    )
    selected = [lane for _, lane in indexed[:workers]]
    total_attempts = int(state.get("total_attempts", 0))
    batch_id = utcnow().strftime("%Y%m%dT%H%M%SZ")
    plan = []
    for i, lane in enumerate(selected):
        prev = int((lane_state.get(lane["id"]) or {}).get("attempts", 0))
        attempt = prev + 1
        seeds = lane.get("seed_angles") or ["Open exploration"]
        seed = seeds[(attempt - 1) % len(seeds)]
        model = models[(total_attempts + i) % len(models)]
        plan.append({"lane": lane, "attempt": attempt, "seed": seed, "model": model})

    if args.dry_run:
        print(json.dumps({
            "batch_id": batch_id,
            "workers": workers,
            "timeout_s": timeout,
            "effort": effort,
            "plan": [
                {"lane": item["lane"]["id"], "title": item["lane"]["title"],
                 "attempt": item["attempt"], "model": item["model"],
                 "seed": item["seed"], "worker_dir": str(SWARM_ROOT / batch_id / item["lane"]["id"])}
                for item in plan
            ],
        }, indent=2))
        return 0

    allowed, guard_reason = usage_guard(cfg)
    if not allowed and not args.force:
        row = {"ts": iso(), "status": "SKIPPED", "reason": guard_reason}
        with (SWARM_ROOT / "skips.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row) + "\n")
        print(json.dumps(row))
        return 0

    LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)
    lock_fh = LOCK_PATH.open("a+", encoding="utf-8")
    try:
        fcntl.flock(lock_fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(json.dumps({"ts": iso(), "status": "SKIPPED", "reason": "swarm batch already running"}))
        return 0
    try:
        batch_dir = SWARM_ROOT / batch_id
        batch_dir.mkdir(parents=True, exist_ok=True)
        atomic_write_json(batch_dir / "meta.json", {
            "batch_id": batch_id,
            "started_at": iso(),
            "workers": len(plan),
            "timeout_s": timeout,
            "effort": effort,
            "usage_guard": guard_reason,
            "planned": [
                {"lane": item["lane"]["id"], "attempt": item["attempt"],
                 "model": item["model"], "seed": item["seed"]}
                for item in plan
            ],
        })
        results: list[dict] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(plan))) as pool:
            futures = [
                pool.submit(
                    run_worker, item["lane"], idx, item["attempt"], item["seed"],
                    item["model"], cfg, effort, timeout, batch_id,
                )
                for idx, item in enumerate(plan)
            ]
            for fut in concurrent.futures.as_completed(futures):
                try:
                    results.append(fut.result())
                except Exception as exc:
                    results.append({
                        "lane": "unknown", "lane_title": "unknown", "attempt": 0,
                        "seed": "", "model_used": "unknown", "returncode": 1,
                        "duration_s": 0, "verdict": "ERROR", "title": "worker exception",
                        "thesis": f"{type(exc).__name__}: {exc}", "report_path": "",
                        "report_bytes": 0, "error": str(exc),
                    })
        results.sort(key=lambda r: (r.get("lane", ""), r.get("attempt", 0)))
        for res in results:
            lid = res["lane"]
            entry = lane_state.get(lid) if isinstance(lane_state.get(lid), dict) else {}
            lane_state[lid] = {
                "attempts": int(entry.get("attempts", 0)) + 1,
                "last_batch": batch_id,
                "last_model": res.get("model_used"),
                "last_verdict": res.get("verdict"),
                "last_title": res.get("title"),
                "last_report": res.get("report_path"),
                "last_run_at": iso(),
            }
        state["total_attempts"] = total_attempts + len(results)
        state["lanes"] = lane_state
        state["updated_at"] = iso()
        batches = state.get("batches") if isinstance(state.get("batches"), list) else []
        batches.append({
            "batch_id": batch_id,
            "finished_at": iso(),
            "results": [
                {k: r.get(k) for k in ("lane", "model_used", "returncode", "duration_s",
                                       "verdict", "title", "thesis", "report_path")}
                for r in results
            ],
        })
        state["batches"] = batches[-30:]
        atomic_write_json(STATE_PATH, state)
        atomic_write_json(batch_dir / "meta.json", {
            "batch_id": batch_id,
            "finished_at": iso(),
            "usage_guard": guard_reason,
            "results": results,
        })
        digest = write_digest(batch_id, results)
        cleanup_batch(batch_dir, results, int(cfg.get("keep_batches", 100)))
        with (SWARM_ROOT / "history.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({
                "ts": iso(), "batch_id": batch_id,
                "results": [{"lane": r["lane"], "verdict": r["verdict"],
                             "title": r["title"], "model": r["model_used"],
                             "rc": r["returncode"], "report": r["report_path"]}
                            for r in results],
            }) + "\n")

        leads = [r for r in results if r.get("verdict") == "PROMISING_LEAD" and r.get("report_bytes", 0) > 0]
        if leads:
            lead_text = "\n".join(
                f"- {r['lane']} ({r['model_used']}): {r['title']} — {r['thesis']}\n  Report: {r['report_path']}"
                for r in leads
            )
            prompt = (
                f"[Research swarm lead] Batch {batch_id} produced PROMISING_LEAD:\n{lead_text}\n\n"
                f"Digest: {digest}\n\n"
                "As coordinator: read the report, independently verify the strongest claim/data, "
                "and if it holds, create the next test/paper spec or decision entry and update "
                "notes/research_queue.json. Do not trade; hard entry halt remains."
            )
            ok, why = queue_main_prompt(prompt)
            atomic_write_json(SWARM_ROOT / "latest_lead.json", {
                "batch": batch_id, "leads": leads, "queued": ok, "queue_result": why,
                "at": iso(),
            })
            with (SWARM_ROOT / "leads.jsonl").open("a", encoding="utf-8") as fh:
                fh.write(json.dumps({"ts": iso(), "batch": batch_id, "queued": ok,
                                     "queue_result": why, "leads": leads}) + "\n")

        failed = [r for r in results if r.get("returncode") != 0 or r.get("report_bytes", 0) == 0]
        print(json.dumps({
            "batch": batch_id,
            "results": [{"lane": r["lane"], "verdict": r["verdict"], "model": r["model_used"],
                         "rc": r["returncode"], "seconds": r["duration_s"], "title": r["title"]}
                        for r in results],
            "digest": str(digest),
            "leads": len(leads),
            "failed": len(failed),
        }))
        return 0
    finally:
        try:
            fcntl.flock(lock_fh.fileno(), fcntl.LOCK_UN)
        finally:
            lock_fh.close()


def cmd_status(_args: argparse.Namespace) -> int:
    cfg = load_json(QUEUE, {})
    state = load_json(STATE_PATH, {})
    print(json.dumps({
        "queue": str(QUEUE),
        "total_attempts": state.get("total_attempts", 0),
        "lane_attempts": {k: v.get("attempts", 0) for k, v in (state.get("lanes") or {}).items()},
        "last_batch": (state.get("batches") or [{}])[-1].get("batch_id") if state.get("batches") else None,
        "latest_digest": str(SWARM_ROOT / "latest_digest.md"),
        "latest_digest_exists": (SWARM_ROOT / "latest_digest.md").exists(),
        "lanes": [lane.get("id") for lane in cfg.get("lanes", [])],
    }, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="research_swarm.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("batch")
    b.add_argument("--workers", type=int, default=None)
    b.add_argument("--timeout", type=int, default=None)
    b.add_argument("--effort", default=None)
    b.add_argument("--force", action="store_true")
    b.add_argument("--dry-run", action="store_true")
    b.set_defaults(fn=cmd_batch)
    s = sub.add_parser("status")
    s.set_defaults(fn=cmd_status)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
