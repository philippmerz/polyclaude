#!/usr/bin/env python3
"""Part A.1 & A.2: Audit hl_negfund_paper, hl_unlock_paper, and box_supervisor suspend telemetry."""
from __future__ import annotations
import json, re, datetime
from pathlib import Path
from collections import Counter

REPO = Path("/workspace/polyclaude-live")
PLOG = REPO / "research/2026-12-22-sub1k-crypto/paper_logs"
LOGS = REPO / "logs"

def pct(vals, p):
    if not vals:
        return None
    s = sorted(vals)
    i = (len(s) - 1) * p
    lo = int(i)
    hi = min(lo + 1, len(s) - 1)
    return s[lo] + (s[hi] - s[lo]) * (i - lo)

def stats(vals):
    if not vals:
        return {}
    return {
        "n": len(vals),
        "min": round(min(vals), 1),
        "p25": round(pct(vals, 0.25), 1),
        "median": round(pct(vals, 0.50), 1),
        "p75": round(pct(vals, 0.75), 1),
        "p90": round(pct(vals, 0.90), 1),
        "max": round(max(vals), 1),
        "mean": round(sum(vals) / len(vals), 1),
    }

def parse_iso(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))

# 1. negfund_bars.jsonl
bars = [json.loads(l) for l in (PLOG / "negfund_bars.jsonl").read_text().splitlines() if l.strip()]
mode_counts = Counter()
delays_by_mode = {}
all_delays = []
tagged_delays = []
for b in bars:
    m = b.get("bar_mode") or "legacy_untagged"
    mode_counts[m] += 1
    if isinstance(b.get("delay_sec"), (int, float)):
        d = float(b["delay_sec"])
    else:
        d = (parse_iso(b["ts"]) - parse_iso(b["bar_end_iso"])).total_seconds()
    all_delays.append(d)
    delays_by_mode.setdefault(m, []).append(d)
    if m != "legacy_untagged":
        tagged_delays.append(d)

print("=== NEGFUND BARS ===")
print(f"Total logged bars: {len(bars)}")
print(f"First bar_end: {bars[0]['bar_end_iso']}  Last bar_end: {bars[-1]['bar_end_iso']}")
span_bars_expected = int((parse_iso(bars[-1]['bar_end_iso']) - parse_iso(bars[0]['bar_end_iso'])).total_seconds() // 14400) + 1
print(f"Expected 4h bars in span: {span_bars_expected}  (missing={span_bars_expected - len(bars)})")
print("Mode breakdown:", dict(mode_counts))
print("Delay ALL (sec):", stats(all_delays))
print("Delay TAGGED (live+delayed+backfill, sec):", stats(tagged_delays))
for m in ["live", "delayed", "backfill", "legacy_untagged"]:
    if m in delays_by_mode:
        print(f"  Delay [{m}] (sec): {stats(delays_by_mode[m])}")

# Check missed 4h boundaries in span
seen = {b["bar_end_iso"] for b in bars}
cur = parse_iso(bars[0]["bar_end_iso"])
end = parse_iso(bars[-1]["bar_end_iso"])
missed = []
while cur <= end:
    iso = cur.strftime("%Y-%m-%dT%H:%M:%SZ")
    if iso not in seen:
        missed.append(iso)
    cur += datetime.timedelta(hours=4)
print("Missed 4h bars completely absent from jsonl:", missed)

# 2. negfund_trades.jsonl
trades = [json.loads(l) for l in (PLOG / "negfund_trades.jsonl").read_text().splitlines() if l.strip()]
print("\n=== NEGFUND TRADES (primary_capped_filtered) ===")
pcf = [t for t in trades if t.get("variant") == "primary_capped_filtered"]
open_map = {}
closed_pairs = []
for t in pcf:
    c = t["coin"]
    m = t.get("bar_mode") or "legacy_untagged"
    if t["action"] == "entry":
        open_map[c] = {**t, "_mode": m}
    elif t["action"] == "exit":
        en = open_map.pop(c, None)
        closed_pairs.append((en, {**t, "_mode": m}))
print(f"Closed pairs: {len(closed_pairs)}, Still open: {len(open_map)}")
pair_modes = Counter()
for en, ex in closed_pairs:
    pm = f"{en['_mode'] if en else 'unknown'}->{ex['_mode']}"
    pair_modes[pm] += 1
    print(f"  CLOSED {ex['coin']:8s} | {pm:28s} | in={en['bar_end_iso'] if en else '?'} out={ex['bar_end_iso']} | net={ex.get('net_pnl_usd',0):+.4f} (price={ex.get('price_pnl_usd',0):+.4f}, fund={ex.get('fund_pnl_usd',0):+.4f}, cost={ex.get('cost_usd',0):.4f}) | hold_b={ex.get('hold_bars')} | reason={ex.get('exit_reason')}")
for c, en in open_map.items():
    print(f"  OPEN   {c:8s} | {en['_mode']:28s} | in={en['bar_end_iso']} delay={en.get('delay_sec')} ann={en.get('ann_f4h',0)*100:.1f}% notional={en.get('notional_usd')}")
print("Closed pair mode counts:", dict(pair_modes))

# Sum pnl by pair mode
by_pm = {}
for en, ex in closed_pairs:
    pm = f"{en['_mode'] if en else 'unknown'}->{ex['_mode']}"
    by_pm.setdefault(pm, []).append(ex.get("net_pnl_usd", 0.0))
for pm, vals in by_pm.items():
    print(f"  Sum PnL [{pm}]: n={len(vals)}, sum={sum(vals):+.4f} USD, mean={sum(vals)/len(vals):+.4f} USD")

# 3. Box suspend telemetry
print("\n=== BOX SUPERVISOR SUSPENDS (2026-12-22 to 2026-12-25) ===")
sup_lines = (LOGS / "box_supervisor.log").read_text().splitlines()
gaps = []
for l in sup_lines:
    if "2026-12-22" <= l[:10] <= "2026-12-25" and "resume detected: gap=" in l:
        m = re.search(r"^(\S+)\s+resume detected:\s+gap=(\d+)s", l)
        if m:
            gaps.append((m.group(1), int(m.group(2))))
t0 = parse_iso("2026-12-22T00:00:00Z")
t_neg = parse_iso("2026-12-22T09:45:51Z")
t_now = parse_iso("2026-12-25T07:58:41Z")
span_all_s = (t_now - t0).total_seconds()
span_neg_s = (t_now - t_neg).total_seconds()
sleep_all_s = sum(g[1] for g in gaps)
gaps_neg = [g for g in gaps if parse_iso(g[0]) >= t_neg]
sleep_neg_s = sum(g[1] for g in gaps_neg)
print(f"Full Dec 22 00:00Z -> Dec 25 07:58Z ({span_all_s/3600:.2f}h): n={len(gaps)}, sleep={sleep_all_s/3600:.2f}h ({sleep_all_s/span_all_s*100:.1f}%), awake={(span_all_s-sleep_all_s)/3600:.2f}h ({(1-sleep_all_s/span_all_s)*100:.1f}%)")
print("  Gap dist (sec):", stats([g[1] for g in gaps]))
print(f"Since negfund start Dec 22 09:45Z -> Dec 25 07:58Z ({span_neg_s/3600:.2f}h): n={len(gaps_neg)}, sleep={sleep_neg_s/3600:.2f}h ({sleep_neg_s/span_neg_s*100:.1f}%), awake={(span_neg_s-sleep_neg_s)/3600:.2f}h ({(1-sleep_neg_s/span_neg_s)*100:.1f}%)")
print("  Gap dist (sec):", stats([g[1] for g in gaps_neg]))
print(f"  Gaps >=1h: {sum(1 for _,s in gaps_neg if s>=3600)}, >=2h: {sum(1 for _,s in gaps_neg if s>=7200)}, >=4h: {sum(1 for _,s in gaps_neg if s>=14400)}, >=8h: {sum(1 for _,s in gaps_neg if s>=28800)}")

# Check which 4h UTC boundaries the box was actually awake within 10 min after (Dec 22 08:00Z -> Dec 25 08:00Z)
awake_intervals = []
# reconstruct approximate sleep windows: [resume_ts - gap, resume_ts]
sleep_wins = []
for ts_s, gap_s in gaps:
    end_dt = parse_iso(ts_s)
    st_dt = end_dt - datetime.timedelta(seconds=gap_s)
    sleep_wins.append((st_dt, end_dt))
print("\n=== 4h BOUNDARY REACHABILITY (<=10m live grace) ===")
bcur = parse_iso("2026-12-22T08:00:00Z")
n_tot = 0
n_awake = 0
while bcur <= t_now:
    n_tot += 1
    in_sleep = False
    for st, en in sleep_wins:
        # sleep overlaps [bcur, bcur+600s]
        if st <= bcur + datetime.timedelta(seconds=600) and en >= bcur:
            in_sleep = True
            delay_if_sleep = (en - bcur).total_seconds()
            break
    if not in_sleep:
        n_awake += 1
        status = "AWAKE (live eligible)"
    else:
        status = f"ASLEEP (woke +{delay_if_sleep/3600:.2f}h)"
    print(f"  {bcur.strftime('%Y-%m-%d %H:%MZ')}: {status}")
    bcur += datetime.timedelta(hours=4)
print(f"Awake at 4h boundary (<=10m): {n_awake}/{n_tot} ({n_awake/n_tot*100:.1f}%)")

# 4. hl_unlock_paper cross-check
print("\n=== UNLOCK PAPER CROSS-CHECK ===")
utrades = [json.loads(l) for l in (PLOG / "unlock_trades.jsonl").read_text().splitlines() if l.strip()]
for ut in utrades:
    print(" ", ut)
ustate = json.loads((PLOG / "unlock_state.json").read_text())
print("portfolios:", {k: {fk: v[fk] for fk in ["equity_usd", "closed_trades", "wins", "entered_event_keys", "missed_entry_keys"]} for k, v in ustate["portfolios"].items()})
print("schedule_diffs_detected:", ustate.get("schedule_diffs_detected"), "matched_active_hl_coins:", ustate.get("matched_active_hl_coins"))
# Check how many >=5% and >=3% events upcoming in next 90d
up = ustate.get("upcoming_events", [])
print(f"Upcoming events tracked: {len(up)}, >=5%: {sum(1 for e in up if e.get('pct_unlocked',0)>=5)}, >=3%: {sum(1 for e in up if e.get('pct_unlocked',0)>=3)}")
# Check daily 00:00Z wake delay on Dec 23, Dec 24, Dec 25
for d_iso in ["2026-12-23T00:00:00Z", "2026-12-24T00:00:00Z", "2026-12-25T00:00:00Z"]:
    dt = parse_iso(d_iso)
    delay = 0.0
    for st, en in sleep_wins:
        if st <= dt <= en:
            delay = (en - dt).total_seconds()
            break
    print(f"  00:00Z {d_iso[:10]}: wake delay = +{delay/3600:.2f}h ({delay:.0f}s)")
