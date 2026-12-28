#!/usr/bin/env python3
"""Quick adversarial robustness check: leave-one-out on DELISTING, 50%-stop $120 sim on COMBINED, and INIT MTM."""
import json
from pathlib import Path

OUT_DIR = Path("/workspace/polyclaude-live/research/2026-12-28-upbit-delisting-short")
records = json.loads((OUT_DIR / "hl_delist_data_4h1d.json").read_text())

def bar_at_or_after(bars, target_ms, max_gap_ms=8*3600_000):
    for c in bars:
        t = int(c["t"])
        if t >= target_ms:
            return c if (t - target_ms) <= max_gap_ms else None
    return None

def funding_sum(flist, t1, t2):
    return sum(r for (t, r) in flist if t1 < t <= t2)

# 1. Per-event DELISTING d4_h168 (and INIT latest MTM)
print("=== DELISTING PER-EVENT (d4_h168 BTC-hedged SHORT, plus INIT live MTM) ===")
delists = [r for r in records if r["event_type"] == "DELISTING" and r["n_pre4"] >= 1]
rets_5 = []
for r in delists:
    t0 = r["t0_ms"]
    c_in = bar_at_or_after(r["c4"], t0 + 4 * 3600_000)
    t_in = int(c_in["t"])
    p_in = float(c_in["o"])
    c_out = bar_at_or_after(r["c4"], t_in + 168 * 3600_000)
    ongoing = False
    if not c_out:
        c_out = r["c4"][-1]
        ongoing = True
    t_out = int(c_out["t"])
    p_out = float(c_out["c"]) if ongoing else float(c_out["o"])
    px = (p_in - p_out) / p_in
    fu = funding_sum(r["funding"], t_in, t_out)
    bc_in = bar_at_or_after(r["btc_c4"], t_in)
    bc_out = bar_at_or_after(r["btc_c4"], t_out)
    bpx = (float(bc_out["c" if ongoing else "o"]) - float(bc_in["o"])) / float(bc_in["o"])
    bfu = -funding_sum(r["btc_funding"], t_in, t_out)
    net = px + fu + bpx + bfu - 0.0018
    hrs = (t_out - t_in) / 3600_000
    tag = f" [ONGOING {hrs:.0f}h]" if ongoing else ""
    print(f"  {r['first_listed_at'][:10]} {r['hl_coin']:8s} | px={px*100:+6.2f}% fund={fu*100:+7.2f}% btc={(bpx+bfu)*100:+6.2f}% NET={net*100:+7.2f}%{tag}")
    if not ongoing:
        rets_5.append((r["hl_coin"], net))
    else:
        init_net = net

print(f"  Mean 5 completed: {sum(x[1] for x in rets_5)/len(rets_5)*100:+.2f}%")
ex_soph = [x[1] for x in rets_5 if x[0] != "SOPH"]
print(f"  Mean 4 ex-SOPH  : {sum(ex_soph)/len(ex_soph)*100:+.2f}%")
with_init = [x[1] for x in rets_5] + [init_net]
print(f"  Mean 6 incl INIT: {sum(with_init)/len(with_init)*100:+.2f}%")

# 2. $120 portfolio sim on COMBINED_DELIST+WARN (BTC_d4_h168, $30/leg, 50% stop-loss)
comb = sorted(
    [r for r in records if r["event_type"] in ("DELISTING", "WARNING_DESIGNATE") and r["n_pre4"] >= 1],
    key=lambda x: x["t0_ms"]
)
eq = 120.0
peak = 120.0
max_dd = 0.0
n_tr = 0
stops = 0
for r in comb:
    t0 = r["t0_ms"]
    c_in = bar_at_or_after(r["c4"], t0 + 4 * 3600_000)
    if not c_in: continue
    t_in, p_in = int(c_in["t"]), float(c_in["o"])
    c_out = bar_at_or_after(r["c4"], t_in + 168 * 3600_000)
    if not c_out: continue
    t_out, p_out = int(c_out["t"]), float(c_out["o"])
    # Check 50% stop on 4h high
    stopped = False
    for c in r["c4"]:
        if t_in <= int(c["t"]) < t_out and (p_in - float(c["h"])) / p_in <= -0.50:
            t_out = int(c["t"]) + 4 * 3600_000
            p_out = p_in * 1.50
            stopped = True
            stops += 1
            break
    px = (p_in - p_out) / p_in
    fu = funding_sum(r["funding"], t_in, t_out)
    bc_in = bar_at_or_after(r["btc_c4"], t_in)
    bc_out = bar_at_or_after(r["btc_c4"], t_out)
    if not bc_in or not bc_out: continue
    b_ret = (float(bc_out["o"]) - float(bc_in["o"])) / float(bc_in["o"]) - funding_sum(r["btc_funding"], t_in, t_out)
    net = px + fu + b_ret - 0.0018
    size = min(30.0, eq * 0.25) # $30/leg ($60 gross = 0.5x on $120)
    eq += size * net
    peak = max(peak, eq)
    max_dd = min(max_dd, (eq - peak) / peak)
    n_tr += 1

tot_ret = (eq / 120.0 - 1.0) * 100
print(f"\n=== $120 SIM (COMBINED BTC_d4_h168, $30/leg, 50%-stop, 2025-04..2026-12) ===")
print(f"  trades={n_tr}, stops={stops}, end_eq=${eq:.2f}, total_ret={tot_ret:+.2f}%, maxDD={max_dd*100:.2f}% (vs HLP ~7.7%/yr)")
