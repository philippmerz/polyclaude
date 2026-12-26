#!/usr/bin/env python3
"""Trade-level repricing audit (Data API v2) & SCOTUS deterministic PDF parsing test."""
from __future__ import annotations
import datetime as dt, json, pathlib, re, statistics, subprocess, time
from collections import Counter, defaultdict
import httpx

DATA_V2 = "https://data-api.polymarket.com/v2"
SCOTUS_BASE = "https://www.supremecourt.gov"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
CACHE = pathlib.Path("/tmp/scotus_macro_preflight_cache")
PDF_DIR = CACHE / "pdfs"
PDF_DIR.mkdir(parents=True, exist_ok=True)
C = httpx.Client(timeout=20.0, follow_redirects=True, headers={"User-Agent": UA})

def fee_per_share(price: float, fs: dict | None, fe: bool) -> float:
    if not fe or not fs:
        return 0.0
    rate = float(fs.get("rate") or 0.0)
    exp = float(fs.get("exponent") or 1.0)
    return rate * ((price * (1.0 - price)) ** exp)

def fetch_trades(cid: str, t_start: int, t_end: int, max_pages: int = 30) -> list[dict]:
    out = []
    cursor = None
    for _ in range(max_pages):
        params = {"condition": cid, "limit": 500}
        if cursor:
            params["cursor"] = cursor
        r = C.get(f"{DATA_V2}/trades", params=params)
        if r.status_code != 200:
            break
        j = r.json()
        rows = j.get("data") or []
        if not rows:
            break
        min_ts = min(int(x["timestamp"]) for x in rows)
        for x in rows:
            ts = int(x["timestamp"])
            if t_start <= ts <= t_end:
                out.append(x)
        if min_ts < t_start:
            break
        nxt = (j.get("pagination") or {}).get("next_cursor") or j.get("next_cursor")
        if not nxt or len(rows) < 500:
            break
        cursor = nxt
    out.sort(key=lambda x: int(x["timestamp"]))
    return out

def analyze_market_repricing(m: dict, t0_iso: str, window_pre: int = 3600, window_post: int = 1800) -> dict:
    cid = m["conditionId"]
    t0 = int(dt.datetime.fromisoformat(t0_iso.replace("Z", "+00:00")).timestamp())
    op = json.loads(m.get("outcomePrices") or "[]")
    if len(op) != 2:
        return {"skip": "non_binary"}
    yes_won = float(op[0]) >= 0.99
    no_won = float(op[1]) >= 0.99
    if not (yes_won or no_won):
        return {"skip": "unresolved"}
    win_idx = 0 if yes_won else 1
    fe = bool(m.get("feesEnabled"))
    fs = m.get("feeSchedule")
    trades = fetch_trades(cid, t0 - window_pre, t0 + window_post, max_pages=25)
    pre_trades = [t for t in trades if int(t["timestamp"]) < t0]
    post_trades = [t for t in trades if int(t["timestamp"]) >= t0]
    if not post_trades:
        return {"q": m["question"][:60], "n_pre": len(pre_trades), "n_post": 0, "stale_net": 0.0, "win_idx": win_idx}
    # Pre-event implied prob of YES
    def yes_px(t):
        idx = int(t.get("outcome_index", 0))
        p = float(t["price"])
        return p if idx == 0 else (1.0 - p)
    pre_yes = statistics.median([yes_px(t) for t in pre_trades[-10:]]) if pre_trades else None
    # Evaluate stale winning-direction prints (buying winner < 0.97 or selling loser > 0.03)
    stale = []
    for t in post_trades:
        ts_rel = int(t["timestamp"]) - t0
        side = (t.get("side") or "").upper()
        idx = int(t.get("outcome_index", 0))
        px = float(t["price"])
        sz = float(t["size"])
        # Convert to effective winning-share buy price & cost
        is_buy_win = (side == "BUY" and idx == win_idx) or (side == "SELL" and idx != win_idx)
        if not is_buy_win:
            continue
        win_px = px if (idx == win_idx) else (1.0 - px)
        if win_px >= 0.97:
            continue
        f = fee_per_share(px, fs, fe)
        net_edge = (1.0 - win_px - f) * sz
        cost = win_px * sz
        if net_edge > 0:
            stale.append({"dt": ts_rel, "win_px": win_px, "sz": sz, "cost": cost, "net": net_edge, "w": t.get("proxy_wallet", "")[:10]})
    tot_net = sum(x["net"] for x in stale)
    tot_cost = sum(x["cost"] for x in stale)
    first_dt = stale[0]["dt"] if stale else None
    # t50, t90 of cumulative stale net profit
    cum = 0.0; t50 = None; t90 = None
    for x in stale:
        cum += x["net"]
        if t50 is None and tot_net > 0 and cum >= 0.5 * tot_net:
            t50 = x["dt"]
        if t90 is None and tot_net > 0 and cum >= 0.9 * tot_net:
            t90 = x["dt"]
    w_pnl = Counter()
    for x in stale:
        w_pnl[x["w"]] += x["net"]
    top_w_share = (w_pnl.most_common(1)[0][1] / tot_net) if (w_pnl and tot_net > 0) else 0.0
    left_by_d = {}
    for d in (0, 2, 5, 10, 30, 60, 120, 300):
        left_by_d[str(d)] = round(sum(x["net"] for x in stale if x["dt"] >= d), 2)
    return {
        "q": m["question"][:60],
        "win_idx": win_idx,
        "pre_yes": round(pre_yes, 3) if pre_yes is not None else None,
        "fee_rate": float(fs.get("rate") or 0) if (fe and fs) else 0.0,
        "n_pre": len(pre_trades),
        "n_post": len(post_trades),
        "n_stale": len(stale),
        "first_dt": first_dt,
        "t50": t50,
        "t90": t90,
        "stale_net": round(tot_net, 2),
        "stale_cost": round(tot_cost, 2),
        "n_wallets": len(w_pnl),
        "top1_share": round(top_w_share, 3),
        "left_by_d": left_by_d,
        "first_ts_utc": dt.datetime.fromtimestamp(t0 + first_dt, dt.timezone.utc).strftime("%H:%M:%S") if first_dt is not None else None,
    }

def audit_scotus():
    print("=== 1. SCOTUS 2026 REPRICING AUDIT (ALL ACTUAL RULING EVENTS) ===")
    scotus = json.loads((CACHE / "scotus_2526.json").read_text())
    by_slug = {e["slug"]: e for e in scotus}
    # Known 2026 SCOTUS opinion release days (10:00 ET = 15:00Z in EST, 14:00Z in EDT)
    targets = [
        ("will-the-supreme-court-rule-on-trumps-tarriffs-by", "2026-02-20T15:00:00Z"),
        ("will-the-supreme-court-rule-in-favor-of-trumps-tariffs", "2026-02-20T15:00:00Z"),
        ("how-many-scotus-justices-rule-in-favor-of-trumps-tarriffs", "2026-02-20T15:00:00Z"),
        ("will-scotus-let-drug-users-own-guns-20260615190653355", "2026-06-18T14:00:00Z"),
        ("scotus-rules-in-favor-of-monsanto", "2026-06-25T14:00:00Z"),
        ("scotus-bars-counting-mail-ballots-after-election-day", "2026-06-29T14:00:00Z"),
        ("scotus-strikes-down-trumps-birthright-citizenship-eo", "2026-06-30T14:00:00Z"),
        ("scotus-lets-trump-fire-ftc-commissioners-in-trump-v-slaughter", "2026-06-30T14:00:00Z"),
        ("scotus-upholds-trans-sports-bans-20260615184841389", "2026-07-02T14:00:00Z"),
    ]
    results = []
    for slug, t0 in targets:
        ev = by_slug.get(slug)
        if not ev:
            print(f"MISSING slug={slug}")
            continue
        # Check all closed markets in event; for multi-mkt, sum stale_net & report informative ones
        mkt_res = []
        for m in ev.get("markets") or []:
            r = analyze_market_repricing(m, t0, window_pre=7200, window_post=1800)
            if r.get("skip"):
                continue
            mkt_res.append(r)
        tot_net = sum(r.get("stale_net", 0) for r in mkt_res)
        tot_cost = sum(r.get("stale_cost", 0) for r in mkt_res)
        inf = [r for r in mkt_res if r.get("stale_net", 0) > 1.0]
        f_dt = min((r["first_dt"] for r in inf if r.get("first_dt") is not None), default=None)
        print(f"EVENT {slug[:50]:50s} | t0={t0[11:16]}Z | vol=${float(ev.get("volume") or 0):9,.0f} | inf={len(inf)}/{len(mkt_res)} | stale_net=${tot_net:8,.1f} | first={f_dt}s | rules_len={len((ev["markets"][0].get("description") or ""))}")
        for r in sorted(inf, key=lambda x: -x["stale_net"])[:3]:
            print(f"    mkt: pre={r["pre_yes"]} fee={r["fee_rate"]} first={r["first_dt"]}s({r["first_ts_utc"]}) t50={r["t50"]}s t90={r["t90"]}s net=${r["stale_net"]:,.1f} cost=${r["stale_cost"]:,.1f} w={r["n_wallets"]} top1={r["top1_share"]} | {r["q"]}")
        # Print short excerpt of resolution rule
        desc = (ev["markets"][0].get("description") or "").replace("\n", " ")
        print(f"    rule: {desc[:220]}...")
        results.append({"slug": slug, "t0": t0, "vol": round(float(ev.get("volume") or 0), 0), "tot_stale_net": round(tot_net, 2), "tot_stale_cost": round(tot_cost, 2), "inf": inf[:3], "rule_snippet": desc[:300]})
    return results

def audit_macro_h2():
    print("\n=== 2. US MACRO H2 2026 REPRICING AUDIT (DATA API v2, NET OF ECONOMICS_FEES) ===")
    macro = json.loads((CACHE / "macro_2526.json").read_text())
    by_slug = {e["slug"]: e for e in macro}
    # Find recent closed H2 2026 events with exact release dates
    # BLS CPI/Jobs: 08:30 ET (12:30Z EDT / 13:30Z EST); FOMC: 14:00 ET (18:00Z EDT / 19:00Z EST); PCE: 08:30 ET or 10:00 ET
    targets = [
        ("cpi", "core-cpi-yoy-october-2026", "2026-11-10T13:30:00Z"),
        ("cpi", "core-cpi-mom-october-2026", "2026-11-10T13:30:00Z"),
        ("cpi", "core-cpi-yoy-november-2026", "2026-12-10T13:30:00Z"),
        ("cpi", "core-cpi-mom-november-2026", "2026-12-10T13:30:00Z"),
        ("cpi", "november-inflation-us-annual", "2026-12-10T13:30:00Z"),
        ("jobs", "how-many-jobs-added-in-september-522", "2026-10-02T12:30:00Z"),
        ("pce", "core-pce-yoy-august-2026-20260826182127", "2026-09-25T12:30:00Z"),
        ("pce", "pce-mom-november-2026", "2026-12-23T13:30:00Z"),
    ]
    # Also dynamically grab latest closed jobs/pce/fomc slugs from macro_2526.json
    for e in sorted(macro, key=lambda x: x.get("endDate") or "", reverse=True):
        sl = e["slug"]
        ed = (e.get("endDate") or "")[:10]
        if e.get("closed") and e["_kind"] == "fomc" and ed >= "2026-09-01" and "dissent" not in sl:
            if "december" in sl: targets.append(("fomc", sl, "2026-12-09T19:00:00Z"))
            elif "october" in sl: targets.append(("fomc", sl, "2026-10-28T18:00:00Z"))
            elif "september" in sl: targets.append(("fomc", sl, "2026-09-16T18:00:00Z"))
        if e.get("closed") and e["_kind"] == "jobs" and ed >= "2026-10-01" and ("november" in sl or "october" in sl):
            if "november" in sl: targets.append(("jobs", sl, "2026-12-04T13:30:00Z"))
            elif "october" in sl: targets.append(("jobs", sl, "2026-11-06T13:30:00Z"))
        if e.get("closed") and e["_kind"] == "pce" and ed >= "2026-10-01" and ("october" in sl or "september" in sl):
            if "october" in sl and "mom" in sl: targets.append(("pce", sl, "2026-11-25T13:30:00Z"))
    seen = set()
    out = []
    for kind, slug, t0 in targets:
        if slug in seen or slug not in by_slug:
            continue
        seen.add(slug)
        ev = by_slug[slug]
        mkt_res = []
        for m in ev.get("markets") or []:
            r = analyze_market_repricing(m, t0, window_pre=1800, window_post=300)
            if r.get("skip"):
                continue
            mkt_res.append(r)
        tot_net = sum(r.get("stale_net", 0) for r in mkt_res)
        left5 = sum(r.get("left_by_d", {}).get("5", 0) for r in mkt_res)
        left10 = sum(r.get("left_by_d", {}).get("10", 0) for r in mkt_res)
        left30 = sum(r.get("left_by_d", {}).get("30", 0) for r in mkt_res)
        f_dts = [r["first_dt"] for r in mkt_res if r.get("first_dt") is not None and r.get("stale_net", 0) > 1]
        f_dt = min(f_dts) if f_dts else None
        t50s = [r["t50"] for r in mkt_res if r.get("t50") is not None and r.get("stale_net", 0) > 10]
        top1s = [r["top1_share"] for r in mkt_res if r.get("stale_net", 0) > 10]
        print(f"[{kind:4s}] {slug[:42]:42s} | t0={t0[11:16]}Z | vol=${float(ev.get("volume") or 0):10,.0f} | fee={mkt_res[0].get("fee_rate", 0.0) if mkt_res else 0:.2f} | first={f_dt}s | net=${tot_net:8,.1f} | @5s=${left5:7,.1f} | @10s=${left10:6,.1f} | @30s=${left30:5,.1f} | top1={max(top1s) if top1s else 0:.2f}")
        out.append({"kind": kind, "slug": slug, "t0": t0, "vol": round(float(ev.get("volume") or 0), 0), "first_dt": f_dt, "tot_net": round(tot_net, 2), "left_5s": round(left5, 2), "left_10s": round(left10, 2), "left_30s": round(left30, 2), "top1_max": round(max(top1s) if top1s else 0, 3)})
    return out

def audit_scotus_pdfs():
    print("\n=== 3. SCOTUS SLIP OPINION PDF DETERMINISTIC PARSER & LAST-MODIFIED AUDIT ===")
    html = C.get(f"{SCOTUS_BASE}/opinions/slipopinion/25").text
    pat = re.compile(r'''href=["'](/opinions/25pdf/[^"']+\.pdf)["'][^>]*>([^<]+)</a>''')
    links = pat.findall(html)
    print(f"OT 2025 slip opinions listed: {len(links)}")
    target_kws = ["learning resources", "hemani", "monsanto", "watson", "barbara", "slaughter", "hecox", "little v.", "chiles", "callais", "bost", "west virginia v. b"]
    matched = []
    for pdf, title in links:
        tl = title.lower()
        if any(k in tl for k in target_kws):
            matched.append((pdf, title.strip()))
    print(f"Matched OT 2025 PDFs for Polymarket cases: {len(matched)}")
    pdf_rows = []
    for pdf_path, title in matched:
        url = f"{SCOTUS_BASE}{pdf_path}"
        local = PDF_DIR / pathlib.Path(pdf_path).name
        lm = None
        t0 = time.perf_counter()
        r = C.get(url)
        ms = (time.perf_counter() - t0) * 1000
        lm = r.headers.get("last-modified")
        local.write_bytes(r.content)
        # Extract first 3 pages via pdftotext
        txt = subprocess.check_output(["pdftotext", "-f", "1", "-l", "3", str(local), "-"], text=True, errors="replace")
        # Deterministic regex tests
        held_m = re.search(r"Held:\s*(.{0,220})", txt.replace("\n", " "))
        disp_m = re.findall(r"\b(Affirmed|Reversed|Vacated and remanded|Reversed and remanded|Affirmed in part|Reversed in part|Vacated in part|Dismissed as improvidently granted|Dismissed for lack of jurisdiction)\b", txt[:4500], re.I)
        vote_m = re.search(r"([A-Z][A-Z]+,\s*(?:C\.\s*)?J\.,\s*delivered the opinion of the Court[^.]{0,180}\.)", txt.replace("\n", " "))
        in_part = bool(re.search(r"concurring in part|dissenting in part|judgment", txt[:5000], re.I))
        print(f"PDF: {title[:42]:42s} | {len(r.content)//1024:4d}KB | {ms:5.0f}ms | LM={lm}")
        print(f"     disp={disp_m[:4]} | in_part_or_judgment={in_part}")
        if vote_m: print(f"     auth={vote_m.group(1)[:150]}")
        if held_m: print(f"     held={held_m.group(1)[:150]}")
        pdf_rows.append({"title": title, "pdf": pdf_path, "kb": len(r.content)//1024, "last_modified": lm, "disp": disp_m[:5], "in_part_or_judgment": in_part, "held": held_m.group(1)[:200] if held_m else None})
    return pdf_rows

def main():
    s_res = audit_scotus()
    m_res = audit_macro_h2()
    p_res = audit_scotus_pdfs()
    out = pathlib.Path(__file__).resolve().parent / "repricing_and_parsing.json"
    out.write_text(json.dumps({"scotus_repricing": s_res, "macro_h2": m_res, "scotus_pdfs": p_res}, indent=2))
    print(f"\nWrote {out}")

if __name__ == "__main__":
    main()