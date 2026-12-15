#!/usr/bin/env python3
"""Log-only forward paper trader for the balanced touch strangle (spec v1, SPEC.md).

NEVER places orders. Reads Gamma/CLOB/data-api through the Mullvad NL proxy only
(POLYCLAUDE_PROXY; refuses to run without it), Binance and Yahoo directly.

  paper_strangle.py start   # daemon loop (revived by scripts/daemon_keepalive.sh)
  paper_strangle.py once    # process due/missed slots + settle, then exit
  paper_strangle.py status

Idempotent: every 3h UTC slot is processed exactly once (log/slots.jsonl); missed
slots (box suspended > 90 min past the slot) are backfilled from trade prints
strictly before the slot time (flagged mode=backfill, separate series).
"""
from __future__ import annotations
import datetime as dt, hashlib, json, os, re, sys, time, traceback
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import _paths  # noqa: F401,E402  (loads ~/.polyclaude/env, installs PM proxy routing)
import pm_net  # noqa: E402
import httpx  # noqa: E402

LOG = HERE / "log"
SPEC_HASH = hashlib.sha256((HERE / "SPEC.md").read_bytes()).hexdigest()
REGISTERED = (HERE / "SPEC.sha256").read_text().split()[0]
UTC = dt.timezone.utc
FIRST_SLOT = dt.datetime(2026, 12, 16, 0, 0, tzinfo=UTC)
SLOT_H = 3
LIVE_GRACE = 90 * 60
BACKFILL_MAX = 8 * 86400
ET = ZoneInfo("America/New_York")
STAKE = 2.50
EDGE_MIN = 0.05

PRIMARY = {"bitcoin": "BTCUSDT", "ethereum": "ETHUSDT", "solana": "SOLUSDT", "xrp": "XRPUSDT"}
SECONDARY_CRYPTO = {"hyperliquid": "HYPEUSDT", "dogecoin": "DOGEUSDT", "bnb": "BNBUSDT"}
EQUITY = {"nvidia": "NVDA", "tesla": "TSLA", "spy": "SPY", "meta": "META", "google": "GOOGL",
          "amazon": "AMZN", "microsoft": "MSFT", "apple": "AAPL", "palantir": "PLTR", "netflix": "NFLX"}

def series_list():
    out = []
    for n, s in PRIMARY.items():
        out += [(f"{n}-hit-price-weekly", "primary", "crypto", s, "weekly"),
                (f"{n}-hit-price-monthly", "primary", "crypto", s, "monthly")]
    for n, s in SECONDARY_CRYPTO.items():
        out.append((f"{n}-hit-price-monthly", "secondary", "crypto", s, "monthly"))
    for n, s in EQUITY.items():
        out += [(f"{n}-hit-price-weekly", "secondary", "equity", s, "weekly"),
                (f"{n}-hit-price-monthly", "secondary", "equity", s, "monthly")]
    out.append(("spy-hit-month", "secondary", "equity", "SPY", "monthly"))
    return out

def now_utc(): return dt.datetime.now(UTC)
def iso(t): return t.astimezone(UTC).isoformat(timespec="seconds")
def pts(s):
    if not s: return None
    s = s.replace("Z", "+00:00").replace(" ", "T")
    d = dt.datetime.fromisoformat(s)
    return (d if d.tzinfo else d.replace(tzinfo=UTC)).astimezone(UTC)

def append(name, row):
    LOG.mkdir(exist_ok=True)
    with open(LOG / name, "a") as f:
        f.write(json.dumps(row, separators=(",", ":")) + "\n")
        f.flush(); os.fsync(f.fileno())

def read(name):
    p = LOG / name
    if not p.exists(): return []
    out = []
    for line in p.read_text().splitlines():
        try: out.append(json.loads(line))
        except json.JSONDecodeError: pass   # torn last line after a suspend
    return out

# ---------------- network ----------------
PROXY = os.environ.get("POLYCLAUDE_PROXY")
if not PROXY:
    sys.exit("POLYCLAUDE_PROXY unset: refusing to touch Polymarket without the NL route")
PM = httpx.Client(proxy=PROXY, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
DIRECT = httpx.Client(timeout=30, headers={"User-Agent": "Mozilla/5.0"})

def pm_get(url, params=None, tries=4):
    for k in range(tries):
        try:
            r = PM.get(url, params=params)
            if r.status_code == 200: return r.json()
            if r.status_code == 404: return None
        except Exception: pass
        time.sleep(2 * (k + 1))
    raise RuntimeError("PM fetch failed: " + url.split("?")[0])

def direct_get(url, params=None, tries=4):
    for k in range(tries):
        try:
            r = DIRECT.get(url, params=params)
            if r.status_code == 200: return r.json()
        except Exception: pass
        time.sleep(2 * (k + 1))
    raise RuntimeError("fetch failed: " + url.split("?")[0])

_KL = {}
def binance_1m(sym, start, end):
    """(open_ts[], high[], low[], close[]) for candles with open in [start, end)."""
    have = _KL.get(sym)
    if have is None or have["start"] > start:
        have = {"start": start, "t": [], "h": [], "l": [], "c": []}
    s = int((have["t"][-1] + 60 if have["t"] else start) * 1000)
    while s < end * 1000:
        k = direct_get("https://api.binance.com/api/v3/klines",
                       dict(symbol=sym, interval="1m", startTime=s, limit=1000))
        if not k: break
        for x in k:
            have["t"].append(x[0] // 1000); have["h"].append(float(x[2]))
            have["l"].append(float(x[3])); have["c"].append(float(x[4]))
        s = k[-1][0] + 60000
        if len(k) < 1000: break
    _KL[sym] = have
    idx = [i for i, t in enumerate(have["t"]) if start <= t < end]
    return ([have["t"][i] for i in idx], [have["h"][i] for i in idx],
            [have["l"][i] for i in idx], [have["c"][i] for i in idx])

_YH = {}
def yahoo_bars(sym, start, end):
    """Regular-hours bars covering [start, end): daily bars for days older than the
    1m window, 1m bars otherwise. Returns (ts[], high[], low[], close[], coarse_flag)."""
    if sym not in _YH:
        d1 = direct_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",
                        dict(interval="1m", range="7d"))
        dd = direct_get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",
                        dict(interval="1d", range="3mo"))
        def unpack(j):
            r = j["chart"]["result"][0]; q = r["indicators"]["quote"][0]
            return [(t, h, l, c) for t, h, l, c in zip(r.get("timestamp") or [], q["high"], q["low"], q["close"])
                    if h is not None and l is not None]
        _YH[sym] = (unpack(d1), unpack(dd))
    m1, d = _YH[sym]
    m1_start = m1[0][0] if m1 else end
    rows = [x for x in d if start - 86400 < x[0] and x[0] + 86400 <= m1_start and x[0] < end]
    rows += [x for x in m1 if start <= x[0] < end]
    coarse = any(x[0] < m1_start for x in rows)
    return [x[0] for x in rows], [x[1] for x in rows], [x[2] for x in rows], [x[3] for x in rows], coarse

# ---------------- market parsing ----------------
def strike_dir(m):
    g = (m.get("groupItemTitle") or "")
    q = (m.get("question") or "").lower()
    down = ("\u2193" in g) or ("dip" in q) or ("(low)" in q)
    num = re.search(r"([\d,]+(?:\.\d+)?)\s*(k)?", g.replace("$", ""))
    if not num: return None, down
    K = float(num.group(1).replace(",", "")) * (1000 if num.group(2) else 1)
    return K, down

def window_start(ev, m, kind, period):
    end = pts(ev["endDate"])
    if period == "weekly" and kind == "crypto":
        return end - dt.timedelta(days=7)
    if period == "monthly":
        e_et = (end - dt.timedelta(hours=12)).astimezone(ET)
        ws = dt.datetime(e_et.year, e_et.month, 1, tzinfo=ET).astimezone(UTC)
    else:  # equity weekly: Monday 00:00 ET of the end week
        e_et = end.astimezone(ET)
        mon = (e_et - dt.timedelta(days=e_et.weekday())).date()
        ws = dt.datetime(mon.year, mon.month, mon.day, tzinfo=ET).astimezone(UTC)
    if kind == "equity":   # equity ladders count touches only after market creation
        c = pts(m.get("createdAt") or m.get("startDate"))
        if c and c > ws: ws = c
    return ws

def is_calendar_monthly(ev):
    s = ev.get("slug", "")
    return "before" not in s and ("-in-" in s or "month" in s)

def fee_rate(m):
    fs = m.get("feeSchedule") or {}
    try: return float(fs.get("rate"))
    except (TypeError, ValueError): return 0.05   # conservative

def shaded_fair(p):
    r = 0.70 if p < 0.60 else 0.77
    return 0.5 * p + 0.5 * r * p

def walk_asks(asks, stake):
    """asks: [(price, size)] ascending. Spend stake dollars -> (shares, vwap, levels_used) or None."""
    spent = 0.0; sh = 0.0; used = 0
    for px, sz in asks:
        if spent >= stake - 1e-9: break
        take = min(sz, (stake - spent) / px)
        sh += take; spent += take * px; used += 1
    if spent < stake - 1e-6: return None
    return sh, spent / sh, used

def book(token):
    b = pm_get("https://clob.polymarket.com/book", dict(token_id=token))
    if not b: return None
    bids = sorted(((float(o["price"]), float(o["size"])) for o in b.get("bids", [])), key=lambda x: -x[0])
    asks = sorted(((float(o["price"]), float(o["size"])) for o in b.get("asks", [])), key=lambda x: x[0])
    return {"bids": bids[:15], "asks": asks[:15], "ts": b.get("timestamp"), "hash": b.get("hash")}

def last_print_before(cid, T, lookback=3 * 3600):
    """Last trade print with timestamp < T (YES price space). Pages newest-first."""
    cur = None
    for _ in range(40):
        params = dict(condition=cid, limit=500)
        if cur: params["cursor"] = cur
        d = pm_get("https://data-api.polymarket.com/v2/trades", params)
        if not d or not d.get("data"): return None
        for z in d["data"]:
            ts = int(z["timestamp"])
            if ts < T:
                if ts < T - lookback: return None
                y = float(z["price"]) if int(z["outcome_index"]) == 0 else 1 - float(z["price"])
                return ts, y
        cur = (d.get("pagination") or {}).get("next_cursor")
        if not cur: return None
    return None

# ---------------- events ----------------
_EV = {}
def events_for(series, T):
    """Events of a series whose period contains T (open or recently closed)."""
    if series not in _EV:
        evs = []
        for closed in ("false", "true"):
            got = pm_get("https://gamma-api.polymarket.com/events",
                         dict(series_slug=series, closed=closed, limit=6, order="endDate", ascending="false")) or []
            evs += got
        _EV[series] = list({e["id"]: e for e in evs}.values())
    return [e for e in _EV[series] if pts(e.get("endDate")) and pts(e["endDate"]) > T]

# ---------------- slot processing ----------------
def slot_times(upto):
    t = FIRST_SLOT
    while t <= upto:
        yield t
        t += dt.timedelta(hours=SLOT_H)

def scan_slot(T, mode):
    Tts = T.timestamp()
    run = now_utc()
    pairs_done = {(p["series_mode"], p["event"]) for p in read("pairs.jsonl")}
    cands, faults, new_pairs = [], [], []
    for series, arm, kind, sym, period in series_list():
        try:
            evs = events_for(series, T)
        except Exception as e:
            faults.append(dict(series=series, err=str(e)[:120])); continue
        for ev in evs:
            if period == "monthly" and not is_calendar_monthly(ev): continue
            if pts(ev["endDate"]) - T < dt.timedelta(hours=6): continue
            if (mode, ev["slug"]) in pairs_done: continue
            legs = []
            for m in ev.get("markets", []):
                K, down = strike_dir(m)
                if K is None: continue
                created = pts(m.get("createdAt") or m.get("startDate"))
                if created and created > T: continue
                if mode == "live" and not m.get("acceptingOrders", False): continue
                ws = window_start(ev, m, kind, period)
                try:
                    if kind == "crypto":
                        tt, hh, ll, cc = binance_1m(sym, int(ws.timestamp()), int(Tts) + 60)
                        coarse = False
                    else:
                        tt, hh, ll, cc, coarse = yahoo_bars(sym, ws.timestamp(), Tts)
                except Exception as e:
                    faults.append(dict(sym=sym, err=str(e)[:120])); break
                if not tt:
                    if kind == "crypto": faults.append(dict(sym=sym, err="no candles")); break
                    continue   # equity: no session yet in the window
                if kind == "crypto" and mode == "live" and Tts - tt[-1] > 660 and now_utc().timestamp() - tt[-1] > 660:
                    faults.append(dict(sym=sym, err="stale candles", last=tt[-1])); break
                touched = (min(ll) <= K) if down else (max(hh) >= K)
                if touched: continue
                spot = cc[-1]
                toks = json.loads(m["clobTokenIds"]); rate = fee_rate(m)
                row = dict(slot=iso(T), mode=mode, arm=arm, series=series, event=ev["slug"], market_id=m["id"],
                           cid=m["conditionId"], q=m["question"], K=K, down=down, spot=spot, coarse_touch=coarse,
                           fee_rate=rate, end=ev["endDate"], spec=SPEC_HASH, logged_at=iso(now_utc()))
                if mode == "live":
                    try:
                        by, bn = book(toks[0]), book(toks[1])
                    except Exception as e:
                        faults.append(dict(market=m["id"], err=str(e)[:120])); continue
                    if not by or not by["bids"] or not by["asks"] or not bn or not bn["asks"]: continue
                    p = (by["bids"][0][0] + by["asks"][0][0]) / 2
                    if not (0.40 <= p < 0.90): continue
                    row.update(yes_bid=by["bids"][0][0], yes_ask=by["asks"][0][0], p=p,
                               book_yes=by, book_no=bn)
                    w = walk_asks(bn["asks"], STAKE)
                    if w is None:
                        row.update(eligible=False, why="depth")
                    else:
                        sh, v, used = w
                        row.update(shares=sh, vwap_no=v, levels=used)
                else:
                    lp = last_print_before(m["conditionId"], int(Tts))
                    if not lp: continue
                    p = lp[1]
                    if not (0.40 <= p < 0.90): continue
                    v = min(0.999, (1 - p) + 0.01)
                    row.update(p=p, print_ts=lp[0], vwap_no=v, shares=STAKE / v)
                if "vwap_no" in row:
                    v = row["vwap_no"]; fee = rate * v * (1 - v)
                    fair = shaded_fair(p) if 0.5 <= p < 0.7 else None
                    edge = (1 - fair) - (v + fee) if fair is not None else None
                    elig = bool(fair is not None and edge >= EDGE_MIN and row["shares"] >= 5)
                    row.update(fee=fee, fair_yes=fair, edge=edge, eligible=elig,
                               why=None if elig else ("band" if fair is None else ("edge" if edge < EDGE_MIN else "min_shares")))
                cands.append(row); append("candidates.jsonl", row)
                if row.get("eligible"): legs.append(row)
            ups = [l for l in legs if not l["down"]]; dns = [l for l in legs if l["down"]]
            if ups and dns:
                u = max(ups, key=lambda l: l["edge"]); d = max(dns, key=lambda l: l["edge"])
                pair = dict(slot=iso(T), series_mode=mode, arm=arm, series=series, event=ev["slug"],
                            end=ev["endDate"], spec=SPEC_HASH, logged_at=iso(run),
                            legs=[{k: l[k] for k in ("market_id", "cid", "q", "K", "down", "spot", "p", "vwap_no",
                                                     "fee", "fair_yes", "edge", "shares", "fee_rate")} for l in (u, d)],
                            cost=sum(l["shares"] * (l["vwap_no"] + l["fee"]) for l in (u, d)))
                append("pairs.jsonl", pair); new_pairs.append(pair); pairs_done.add((mode, ev["slug"]))
    append("slots.jsonl", dict(slot=iso(T), mode=mode, run=iso(run), lag_s=int((run - T).total_seconds()),
                               candidates=len(cands), eligible=sum(bool(c.get("eligible")) for c in cands),
                               pairs=len(new_pairs), faults=faults[:20], spec=SPEC_HASH))
    return len(cands), len(new_pairs), len(faults)

_LAST_SETTLE_CHECK = {}
def settle():
    done = {(o["event"], o["market_id"], o["series_mode"]) for o in read("outcomes.jsonl")}
    n = 0
    for p in read("pairs.jsonl"):
        for l in p["legs"]:
            key = (p["event"], l["market_id"], p["series_mode"])
            if key in done: continue
            if time.time() - _LAST_SETTLE_CHECK.get(l["market_id"], 0) < 1800: continue
            _LAST_SETTLE_CHECK[l["market_id"]] = time.time()
            m = pm_get(f"https://gamma-api.polymarket.com/markets/{l['market_id']}")
            if not m or not m.get("closed"): continue
            try: op = [float(x) for x in json.loads(m["outcomePrices"])]
            except Exception: continue
            if max(op) < 0.99: continue   # not finalised
            yes = op[0] > 0.5
            append("outcomes.jsonl", dict(event=p["event"], market_id=l["market_id"], series_mode=p["series_mode"],
                                          arm=p["arm"], yes=yes, payout=0.0 if yes else l["shares"],
                                          cost=l["shares"] * (l["vwap_no"] + l["fee"]),
                                          closed_time=m.get("closedTime"), settled_at=iso(now_utc())))
            done.add(key); n += 1
    return n

def process(verbose=True):
    if REGISTERED != SPEC_HASH:
        sys.exit("SPEC.md hash differs from SPEC.sha256: refusing (spec must stay frozen)")
    if pm_net.require_nl(force=True) != "NL":
        raise RuntimeError("not NL")
    _EV.clear(); _KL.clear(); _YH.clear()
    done = {r["slot"] for r in read("slots.jsonl")}
    now = now_utc()
    for T in slot_times(now):
        if iso(T) in done: continue
        age = (now - T).total_seconds()
        if age > BACKFILL_MAX: continue
        mode = "live" if age <= LIVE_GRACE else "backfill"
        c, p, f = scan_slot(T, mode)
        if verbose: print(f"{iso(now_utc())} slot {iso(T)} {mode}: candidates {c} pairs {p} faults {f}", flush=True)
    s = settle()
    if s and verbose: print(f"{iso(now_utc())} settled {s} legs", flush=True)

def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "once"
    if cmd == "once":
        process(); return
    if cmd == "status":
        sl = read("slots.jsonl"); pr = read("pairs.jsonl"); oc = read("outcomes.jsonl")
        print(json.dumps(dict(slots=len(sl), last_slot=sl[-1]["slot"] if sl else None, pairs=len(pr),
                              settled_legs=len(oc), spec=SPEC_HASH[:12])))
        return
    if cmd == "start":
        print(f"{iso(now_utc())} paper_strangle start pid={os.getpid()} spec={SPEC_HASH[:12]}", flush=True)
        while True:
            try: process()
            except SystemExit: raise
            except Exception:
                print(f"{iso(now_utc())} error:\n{traceback.format_exc()[-1500:]}", flush=True)
            time.sleep(300)

if __name__ == "__main__":
    main()
