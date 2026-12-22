import os, sys, json, math
import numpy as np
import pandas as pd

BASE_DIR = "/workspace/polyclaude-live/research/2026-12-22-sub1k-crypto/l2_clmm"
sys.path.insert(0, f"{BASE_DIR}/code")
from pools_config import POOLS

Q96 = 2 ** 96
Q128 = 2 ** 128
U256 = 2 ** 256

STABLES = {"USDC", "USDT", "USD₮0", "DAI"}
GAS_USD = {"arbitrum": 0.02, "base": 0.02}  # conservative vs $0.013 Arb / $0.004-$0.015 Base

def load_all_data():
    with open(f"{BASE_DIR}/data/pool_meta.json") as f:
        meta = json.load(f)
    with open(f"{BASE_DIR}/data/hl_funding.json") as f:
        hl_funding = json.load(f)

    dfs = {}
    for pid in meta:
        path = f"{BASE_DIR}/data/pools/{pid}.csv"
        if os.path.exists(path):
            df = pd.read_csv(path, dtype={"sqrtP": str, "liq": str, "sliq": str, "fg0": str, "fg1": str, "rwg": str})
            if (df["sqrtP"] != "0").sum() >= 350:
                dfs[pid] = df

    def extract_price(pid, invert=False):
        df = dfs[pid]
        m = meta[pid]
        d0, d1 = m["dec0"], m["dec1"]
        p = np.array([(int(s) / Q96) ** 2 * (10 ** (d0 - d1)) if s != "0" else np.nan for s in df["sqrtP"]], dtype=float)
        if invert:
            p = 1.0 / p
        return pd.Series(p, index=df["ts"]).ffill().bfill()

    ref_prices = {}
    if "base_uni_weth_usdc_5bp" in dfs:
        ref_prices["WETH"] = extract_price("base_uni_weth_usdc_5bp", invert=False)
    elif "arb_uni_weth_usdc_5bp" in dfs:
        ref_prices["WETH"] = extract_price("arb_uni_weth_usdc_5bp", invert=False)

    if "base_uni_cbbtc_usdc_5bp" in dfs:
        inv = meta["base_uni_cbbtc_usdc_5bp"]["sym0"] in STABLES
        ref_prices["BTC"] = extract_price("base_uni_cbbtc_usdc_5bp", invert=inv)
    elif "arb_uni_wbtc_usdc_5bp" in dfs:
        inv = meta["arb_uni_wbtc_usdc_5bp"]["sym0"] in STABLES
        ref_prices["BTC"] = extract_price("arb_uni_wbtc_usdc_5bp", invert=inv)

    if "base_uni_aero_usdc_5bp" in dfs:
        inv = meta["base_uni_aero_usdc_5bp"]["sym0"] in STABLES
        ref_prices["AERO"] = extract_price("base_uni_aero_usdc_5bp", invert=inv)

    # Pre-index HL hourly funding by (t_sec, rate) arrays for arbitrary step grids
    hl_arrays = {}
    for coin, rows in hl_funding.items():
        t_arr = np.array([r[0] / 1000.0 for r in rows])
        r_arr = np.array([r[1] for r in rows])
        hl_arrays[coin] = (t_arr, r_arr)

    return meta, dfs, ref_prices, hl_arrays

def get_hl_step_funding(hl_arrays, coin, ts_arr):
    if coin not in hl_arrays:
        return np.zeros(len(ts_arr))
    t_arr, r_arr = hl_arrays[coin]
    out = np.zeros(len(ts_arr))
    # Use searchsorted for O(N log M) exact interval sum
    hi_idx = np.searchsorted(t_arr, ts_arr, side="right")
    csum = np.concatenate([[0.0], np.cumsum(r_arr)])
    for k in range(1, len(ts_arr)):
        out[k] = csum[hi_idx[k]] - csum[hi_idx[k - 1]]
    return out

def get_token_usd_prices(pid, df, m, ref_prices):
    d0, d1 = m["dec0"], m["dec1"]
    s0, s1 = m["sym0"], m["sym1"]
    sqrtP_arr = np.array([int(s) / Q96 if s != "0" else np.nan for s in df["sqrtP"]], dtype=float)
    sqrtP_arr = pd.Series(sqrtP_arr).ffill().bfill().values
    p_raw = sqrtP_arr ** 2
    p_hum = p_raw * (10 ** (d0 - d1))

    ts = df["ts"].values
    def ref(sym):
        if sym in STABLES: return np.ones(len(ts))
        if sym == "WETH": return ref_prices["WETH"].reindex(ts, method="nearest").values
        if sym in ("WBTC", "cbBTC"): return ref_prices["BTC"].reindex(ts, method="nearest").values
        return None

    p0_usd = ref(s0)
    p1_usd = ref(s1)
    if p0_usd is None and p1_usd is not None:
        p0_usd = p_hum * p1_usd
    elif p1_usd is None and p0_usd is not None:
        p1_usd = p0_usd / np.maximum(p_hum, 1e-18)
    elif p0_usd is None and p1_usd is None:
        raise ValueError(f"Cannot price pair {s0}/{s1} for {pid}")

    if s0 in STABLES and s1 in STABLES:
        p1_usd = np.ones(len(ts))
        p0_usd = p_hum * p1_usd
    elif s0 in ("WBTC", "cbBTC") and s1 in ("WBTC", "cbBTC"):
        p1_usd = ref_prices["BTC"].reindex(ts, method="nearest").values
        p0_usd = p_hum * p1_usd

    return sqrtP_arr, p_raw, p_hum, p0_usd, p1_usd

def snap_ticks(p_raw, half_width_frac, tick_spacing):
    log_base = math.log(1.0001)
    t_mid = math.log(p_raw) / log_base
    t_lo = math.log(p_raw / (1.0 + half_width_frac)) / log_base
    t_hi = math.log(p_raw * (1.0 + half_width_frac)) / log_base
    s = max(1, int(tick_spacing))
    ta = math.floor(t_lo / s) * s
    tb = math.ceil(t_hi / s) * s
    if ta >= math.floor(t_mid / s) * s:
        ta = (math.floor(t_mid / s) - 1) * s
    if tb <= math.ceil(t_mid / s) * s:
        tb = (math.ceil(t_mid / s) + 1) * s
    sa = 1.0001 ** (ta / 2.0)
    sb = 1.0001 ** (tb / 2.0)
    return ta, tb, sa, sb

def lp_inventory(L, sP, sa, sb):
    if sP <= sa:
        return L * (1.0 / sa - 1.0 / sb), 0.0
    elif sP >= sb:
        return 0.0, L * (sb - sa)
    else:
        return L * (1.0 / sP - 1.0 / sb), L * (sP - sa)

def mint_position(V_usd, sP, sa, sb, p0_raw_usd, p1_raw_usd):
    x1, y1 = lp_inventory(1.0, sP, sa, sb)
    v1 = x1 * p0_raw_usd + y1 * p1_raw_usd
    L = V_usd / v1
    return L, L * x1, L * y1

def simulate_clmm(
    pid, df, m, ref_prices, hl_arrays,
    start_idx, end_idx,
    policy="fixed",          # "passive", "fixed", "vol_scaled"
    half_width=0.10,
    vol_k=1.5,
    rebalance=True,
    V0=500.0,
    staked_slipstream=False,
    delta_hedge=False,
    hl_leverage=2.0,
    phantom_filter=True,     # True = apply marginal self-dilution + causal empty-tick wick filter
    gas_mult=1.0,
):
    sqrtP, p_raw, p_hum, p0_usd, p1_usd = get_token_usd_prices(pid, df, m, ref_prices)
    d0, d1 = m["dec0"], m["dec1"]
    p0_raw_usd = p0_usd / (10 ** d0)
    p1_raw_usd = p1_usd / (10 ** d1)
    ts_arr = df["ts"].values
    dt_days = float(np.median(np.diff(ts_arr))) / 86400.0
    steps_per_yr = 365.0 / dt_days
    win_14d = max(7, int(round(14.0 / dt_days)))
    win_30d = max(15, int(round(30.0 / dt_days)))

    fg0_int = [int(x) for x in df["fg0"]]
    fg1_int = [int(x) for x in df["fg1"]]
    rwg_int = [int(x) for x in df["rwg"]]
    dyn_fee_arr = df["dyn_fee"].values.astype(float)
    liq_arr = np.array([float(int(x)) for x in df["liq"]], dtype=float)
    sliq_arr = np.array([float(int(x)) for x in df["sliq"]], dtype=float)

    # Causal rolling 30d median active liquidity (to detect empty-tick flash wicks!)
    liq_med30 = pd.Series(liq_arr).rolling(win_30d, min_periods=5).median().bfill().values

    if m["dex"] == "algebra":
        pool_fee_arr = np.where(dyn_fee_arr > 0, dyn_fee_arr / 1e6, 0.001)
    else:
        pool_fee_arr = np.full(len(df), max(m["fee"], 100) / 1e6)

    aero_usd = ref_prices["AERO"].reindex(ts_arr, method="nearest").values if "AERO" in ref_prices else np.zeros(len(df))

    # Causal 14d realized volatility
    log_ret = np.zeros(len(df))
    log_ret[1:] = np.diff(np.log(np.maximum(p_raw, 1e-30)))
    vol14 = pd.Series(log_ret).rolling(win_14d, min_periods=5).std().bfill().values * math.sqrt(steps_per_yr)

    def get_width(k):
        if policy == "vol_scaled":
            w = vol_k * vol14[k] * math.sqrt(14.0 / 365.0)
            w_min = 0.001 if m["regime"] == "correlated" else 0.03
            w_max = 0.05 if m["regime"] == "correlated" else 0.50
            return float(np.clip(w, w_min, w_max))
        return half_width

    gas_cost_per_rebal = GAS_USD[m["chain"]] * gas_mult
    if delta_hedge:
        lp_cap0 = V0 * (hl_leverage / (hl_leverage + 1.0))
        hl_margin = V0 - lp_cap0
    else:
        lp_cap0 = V0
        hl_margin = 0.0

    w0 = get_width(start_idx)
    ta, tb, sa, sb = snap_ticks(p_raw[start_idx], w0, m["tickSpacing"])
    L, x_init, y_init = mint_position(lp_cap0, sqrtP[start_idx], sa, sb, p0_raw_usd[start_idx], p1_raw_usd[start_idx])
    liq_share_init = L / max(1.0, liq_arr[start_idx])

    hodl_lp_val0 = x_init * p0_raw_usd[start_idx] + y_init * p1_raw_usd[start_idx]

    def sym_to_hl(sym):
        if sym in STABLES: return None
        if sym == "WETH": return "ETH"
        if sym in ("WBTC", "cbBTC"): return "BTC"
        if sym in hl_arrays: return sym
        return None

    c0 = sym_to_hl(m["sym0"])
    c1 = sym_to_hl(m["sym1"])
    hl_f0 = get_hl_step_funding(hl_arrays, c0, ts_arr) if (delta_hedge and c0) else np.zeros(len(df))
    hl_f1 = get_hl_step_funding(hl_arrays, c1, ts_arr) if (delta_hedge and c1) else np.zeros(len(df))

    short_q0 = (x_init / (10 ** d0)) if (delta_hedge and c0) else 0.0
    short_q1 = (y_init / (10 ** d1)) if (delta_hedge and c1) else 0.0
    hl_taker_fee = 0.00045
    init_hedge_cost = (short_q0 * p0_usd[start_idx] + short_q1 * p1_usd[start_idx]) * hl_taker_fee if delta_hedge else 0.0
    hl_cash = hl_margin - init_hedge_cost

    cum_fees = 0.0
    cum_phantom_removed = 0.0
    cum_gas = gas_cost_per_rebal
    cum_swap_cost = 0.0
    cum_hl_funding = 0.0
    cum_hl_fees = init_hedge_cost
    cum_hl_pnl = 0.0
    n_rebal = 0
    in_range_steps = 0.0
    total_steps = end_idx - start_idx

    step_excess = []
    step_hedged_ret = []
    recent_clean_rates = []  # causal history of clean per-step fee rates (as frac of lp_cap0)

    prev_lp_total = lp_cap0 - cum_gas
    prev_hodl_lp = hodl_lp_val0
    prev_total_eq = lp_cap0 - cum_gas + hl_cash
    lp_cash = -cum_gas

    for k in range(start_idx + 1, end_idx + 1):
        p_prev, p_cur = p_raw[k - 1], p_raw[k]
        pa, pb = sa * sa, sb * sb
        if pa <= p_prev <= pb and pa <= p_cur <= pb:
            f_in = 1.0
        elif (p_prev < pa and p_cur < pa) or (p_prev > pb and p_cur > pb):
            f_in = 0.0
        else:
            lo_p, hi_p = min(p_prev, p_cur), max(p_prev, p_cur)
            overlap = max(0.0, min(hi_p, pb) - max(lo_p, pa))
            f_in = overlap / max(hi_p - lo_p, 1e-30)

        if f_in > 0:
            in_range_steps += f_in

        raw_step_fee = 0.0
        if f_in > 0:
            if staked_slipstream and m["dex"] == "slipstream":
                d_rwg = ((rwg_int[k] - rwg_int[k - 1]) % U256) / Q128
                if d_rwg < 1e30:
                    # Exact marginal self-dilution against stakedLiquidity
                    dil = (sliq_arr[k] / (sliq_arr[k] + L)) if (phantom_filter and sliq_arr[k] > 0) else 1.0
                    raw_step_fee = f_in * L * dil * d_rwg * (aero_usd[k] / 1e18)
            else:
                d_fg0 = ((fg0_int[k] - fg0_int[k - 1]) % U256) / Q128
                d_fg1 = ((fg1_int[k] - fg1_int[k - 1]) % U256) / Q128
                if d_fg0 < 1e30 and d_fg1 < 1e30:
                    dil = (liq_arr[k] / (liq_arr[k] + L)) if (phantom_filter and liq_arr[k] > 0) else 1.0
                    raw_step_fee = f_in * L * dil * (d_fg0 * p0_raw_usd[k] + d_fg1 * p1_raw_usd[k])

        if raw_step_fee > 0.30 * lp_cap0:
            raw_step_fee = 0.0

        step_fee = raw_step_fee
        if phantom_filter and f_in > 0 and raw_step_fee > 0:
            # Causal empty-tick wick filter:
            # If active pool liquidity collapsed to <15% of its causal 30d median, OR if fee rate > 10x causal p90 (when >10 obs),
            # the feeGrowthGlobal jump came from an out-of-range empty tick during an intra-period wick.
            liq_ratio = liq_arr[k] / max(liq_med30[k], 1.0)
            rate = raw_step_fee / max(lp_cap0, 1.0)
            cap_rate = None
            spike_floor = 0.0005 if m["regime"] == "correlated" else 0.015
            cap_floor = 0.0002 if m["regime"] == "correlated" else 0.005
            if len(recent_clean_rates) >= 10:
                p90 = float(np.percentile(recent_clean_rates[-win_30d:], 90))
                p50 = float(np.percentile(recent_clean_rates[-win_30d:], 50))
                if liq_ratio < 0.20:
                    cap_rate = max(p90, p50 * 2.0)
                elif rate > max(p90 * 8.0, spike_floor):
                    # Extreme isolated spike (>8x trailing p90 AND >regime floor) from intra-bar empty-tick wick
                    cap_rate = max(p90 * 2.5, cap_floor)
            elif liq_ratio < 0.15:
                cap_rate = 0.0
            if cap_rate is not None and rate > cap_rate:
                step_fee = cap_rate * lp_cap0
                cum_phantom_removed += (raw_step_fee - step_fee)
            recent_clean_rates.append(step_fee / max(lp_cap0, 1.0))
        elif f_in > 0:
            recent_clean_rates.append(step_fee / max(lp_cap0, 1.0))

        cum_fees += step_fee
        lp_cash += step_fee

        x_k, y_k = lp_inventory(L, sqrtP[k], sa, sb)
        lp_inv_usd = x_k * p0_raw_usd[k] + y_k * p1_raw_usd[k]

        if delta_hedge:
            pnl0 = -short_q0 * (p0_usd[k] - p0_usd[k - 1]) if c0 else 0.0
            pnl1 = -short_q1 * (p1_usd[k] - p1_usd[k - 1]) if c1 else 0.0
            fund0 = short_q0 * p0_usd[k] * hl_f0[k] if c0 else 0.0
            fund1 = short_q1 * p1_usd[k] * hl_f1[k] if c1 else 0.0
            hl_cash += (pnl0 + pnl1 + fund0 + fund1)
            cum_hl_pnl += (pnl0 + pnl1)
            cum_hl_funding += (fund0 + fund1)

        did_rebal = False
        if rebalance and (sqrtP[k] <= sa or sqrtP[k] >= sb):
            did_rebal = True
            n_rebal += 1
            w_new = get_width(k)
            ta, tb, sa, sb = snap_ticks(p_raw[k], w_new, m["tickSpacing"])
            L_new, x_new, y_new = mint_position(lp_inv_usd, sqrtP[k], sa, sb, p0_raw_usd[k], p1_raw_usd[k])
            swap_notional = abs(x_new - x_k) * p0_raw_usd[k]
            swap_cost = swap_notional * (pool_fee_arr[k] + 0.0002)
            cum_swap_cost += swap_cost
            cum_gas += gas_cost_per_rebal
            lp_cash -= (swap_cost + gas_cost_per_rebal)
            L, x_k, y_k = L_new, x_new, y_new
            lp_inv_usd = x_k * p0_raw_usd[k] + y_k * p1_raw_usd[k]

        if delta_hedge:
            target_q0 = (x_k / (10 ** d0)) if c0 else 0.0
            target_q1 = (y_k / (10 ** d1)) if c1 else 0.0
            drift_usd = (abs(target_q0 - short_q0) * p0_usd[k] if c0 else 0.0) + (abs(target_q1 - short_q1) * p1_usd[k] if c1 else 0.0)
            if did_rebal or drift_usd > 0.05 * max(lp_inv_usd, 1.0):
                h_fee = drift_usd * hl_taker_fee
                hl_cash -= h_fee
                cum_hl_fees += h_fee
                short_q0, short_q1 = target_q0, target_q1

        lp_total_k = lp_inv_usd + lp_cash
        hodl_lp_k = x_init * p0_raw_usd[k] + y_init * p1_raw_usd[k]
        total_eq_k = lp_total_k + hl_cash

        step_excess.append(((lp_total_k - prev_lp_total) - (hodl_lp_k - prev_hodl_lp)) / lp_cap0)
        step_hedged_ret.append((total_eq_k - prev_total_eq) / V0)
        prev_lp_total = lp_total_k
        prev_hodl_lp = hodl_lp_k
        prev_total_eq = total_eq_k

    days = (ts_arr[end_idx] - ts_arr[start_idx]) / 86400.0
    ann = 365.0 / days

    final_lp = lp_inv_usd + lp_cash
    final_hodl_lp = x_init * p0_raw_usd[end_idx] + y_init * p1_raw_usd[end_idx]
    final_eq = final_lp + hl_cash

    excess_usd = final_lp - final_hodl_lp
    il_usd = lp_inv_usd - final_hodl_lp
    id_err = abs(excess_usd - (cum_fees + il_usd - cum_swap_cost - cum_gas))
    assert id_err < 1e-6, f"Accounting identity error {id_err} on {pid}"

    res = {
        "pid": pid, "name": m["name"], "chain": m["chain"], "dex": m["dex"], "regime": m["regime"],
        "staked": staked_slipstream, "policy": policy, "width": half_width if policy != "vol_scaled" else vol_k,
        "days": days, "dt_days": dt_days, "in_range_pct": 100.0 * in_range_steps / max(1, total_steps),
        "n_rebal": n_rebal, "liq_share_pct": 100.0 * liq_share_init,
        "fee_apr": 100.0 * (cum_fees / lp_cap0) * ann,
        "phantom_apr": 100.0 * (cum_phantom_removed / lp_cap0) * ann,
        "il_apr": 100.0 * (il_usd / lp_cap0) * ann,
        "swap_apr": -100.0 * (cum_swap_cost / lp_cap0) * ann,
        "gas_apr": -100.0 * (cum_gas / lp_cap0) * ann,
        "excess_vs_hodl_apr": 100.0 * (excess_usd / lp_cap0) * ann,
        "hodl_apr": 100.0 * ((final_hodl_lp - lp_cap0) / lp_cap0) * ann,
        "hodl_5050_apr": 100.0 * ((0.5 * (p0_usd[end_idx] / p0_usd[start_idx]) + 0.5 * (p1_usd[end_idx] / p1_usd[start_idx]) - 1.0)) * ann,
        "lp_apr": 100.0 * ((final_lp - lp_cap0) / lp_cap0) * ann,
        "step_excess": np.array(step_excess),
        "step_ts": ts_arr[start_idx + 1 : end_idx + 1],
    }
    if delta_hedge:
        # Identity check for total hedged equity:
        # final_eq - V0 == cum_fees + (lp_inv_usd - lp_cap0 + cum_hl_pnl) + cum_hl_funding - cum_hl_fees - cum_swap_cost - cum_gas
        h_err = abs((final_eq - V0) - (cum_fees + (lp_inv_usd - lp_cap0 + cum_hl_pnl) + cum_hl_funding - cum_hl_fees - cum_swap_cost - cum_gas))
        assert h_err < 1e-6, f"Hedged identity error {h_err} on {pid}"
        res.update({
            "hedged_net_apr": 100.0 * ((final_eq - V0) / V0) * ann,
            "hedged_fee_apr": 100.0 * (cum_fees / V0) * ann,
            "hl_funding_apr": 100.0 * (cum_hl_funding / V0) * ann,
            "hl_fee_apr": -100.0 * (cum_hl_fees / V0) * ann,
            "lvr_drag_apr": 100.0 * ((lp_inv_usd - lp_cap0 + cum_hl_pnl) / V0) * ann,
            "step_hedged_ret": np.array(step_hedged_ret),
        })
    return res

def block_bootstrap_ci(step_series, dt_days=0.5, block_days=14.0, n_boot=2000, seed=42):
    rng = np.random.default_rng(seed)
    n = len(step_series)
    block_len = max(2, int(round(block_days / dt_days)))
    if n < block_len:
        return (np.nan, np.nan)
    n_blocks = math.ceil(n / block_len)
    ann = 365.0 / dt_days
    boots = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n, size=n_blocks)
        idx = np.concatenate([(np.arange(s, s + block_len) % n) for s in starts])[:n]
        boots[b] = step_series[idx].mean() * ann * 100.0
    return float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))
