#!/usr/bin/env python3
"""Complete-universe adversarial pre-flight audit for SCOTUS & US Macro Polymarket sniping.

Read-only GETs only. NO final-volume filter.
Outputs summary tables to stdout and compact metrics JSON to universe_summary.json.
Raw API caches go to /tmp/scotus_macro_preflight_cache (NOT in repo).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import re
import statistics
import time
import urllib.parse
import httpx
from collections import Counter, defaultdict

GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
UA_BR = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

CACHE = pathlib.Path("/tmp/scotus_macro_preflight_cache")
CACHE.mkdir(parents=True, exist_ok=True)


_CLIENT = httpx.Client(timeout=20.0, follow_redirects=True)


def get_json(url: str, timeout: float = 20.0, retries: int = 3):
    last_err = None
    for i in range(retries):
        try:
            r = _CLIENT.get(url, timeout=timeout)
            r.raise_for_status()
            return r.json()
        except Exception as e:
            last_err = e
            time.sleep(0.5 * (i + 1))
    raise RuntimeError(f"GET failed {url}: {last_err}")


def fetch_tag_events(tag_slug: str, closed: bool, max_pages: int = 12) -> list[dict]:
    out = []
    limit = 100
    for page in range(max_pages):
        offset = page * limit
        url = (
            f"{GAMMA}/events?tag_slug={urllib.parse.quote(tag_slug)}"
            f"&closed={'true' if closed else 'false'}"
            f"&limit={limit}&offset={offset}" + ("&order=endDate&ascending=false" if closed else "")
        )
        rows = get_json(url)
        if not rows:
            break
        out.extend(rows)
        if closed:
            eds = [r.get("endDate") or "" for r in rows if r.get("endDate")]
            if eds and max(eds) < "2024-10-01":
                break
        if len(rows) < limit:
            break
    return out


def fetch_scotus_universe() -> list[dict]:
    seen: dict[str, dict] = {}
    for tg in ("scotus", "supreme-court"):
        for closed in (False, True):
            for ev in fetch_tag_events(tg, closed, max_pages=15):
                seen[str(ev["id"])] = ev
    for q in ("SCOTUS", "Supreme Court rule", "Supreme Court tariff", "Trump v."):
        try:
            res = get_json(f"{GAMMA}/public-search?q={urllib.parse.quote(q)}&limit_per_type=50")
            for ev in res.get("events", []):
                seen[str(ev["id"])] = ev
        except Exception:
            pass
    foreign_kw = ("brazil", "lula", "bolsonaro", "moraes", "india", "canada", "uk ", "israel", "pakistan",
                  "philippines", "mexico", "australia", "korea", "taiwan", "colombia", "poland", "venezuela")
    kept = []
    for ev in seen.values():
        text = ((ev.get("title") or "") + " " + (ev.get("slug") or "")).lower()
        tags = {t.get("slug", "").lower() for t in (ev.get("tags") or [])}
        if tags & {"brazil", "india", "canada", "israel", "mexico", "korea", "philippines", "uk", "poland", "colombia", "venezuela", "pakistan"}:
            continue
        if any(fk in text for fk in foreign_kw) and "scotus" not in tags:
            continue
        if any(k in text for k in (
            "scotus", "supreme court", "trump v.", "learning resources", "ieepa", "birthright",
            "humphrey", "slaughter", "mail ballot", "mail-in", "monsanto", "chiles", "barrett",
            "alito", "sotomayor", "roberts", "kagan", "kavanaugh", "gorsuch", "ketanji"
        )) or "scotus" in tags:
            kept.append(ev)
    return kept


def fetch_macro_universe() -> list[dict]:
    seen: dict[str, dict] = {}
    for tg in ("cpi", "core-cpi", "nfp", "jobs-report", "pce", "core-pce", "fomc", "fed"):
        for closed in (False, True):
            for ev in fetch_tag_events(tg, closed, max_pages=10):
                seen[str(ev["id"])] = ev
    return list(seen.values())


def is_us_macro_kind(ev: dict) -> str | None:
    slug = (ev.get("slug") or "").lower()
    title = (ev.get("title") or "").lower()
    s = slug + " " + title
    for fk in ("uk ", "-uk", "britain", "canada", "mexico", "japan", "china", "euro", "ecb", "boe", "boj", "rba",
               "snb", "brazil", "india", "turkey", "korea", "russia", "australia", "poland", "sweden", "norway",
               "france", "germany", "italy", "spain", "chile", "peru", "argentina", "colombia", "south africa",
               "taiwan", "indonesia", "philippines", "singapore", "new zealand", "switzerland", "hungary", "czech"):
        if fk in s:
            return None
    if re.search(r"core-cpi|cpi-mom|cpi-yoy|inflation-us|us-.*cpi|cpi.*(2025|2026|2027)", s) and "delay" not in s and "shutdown" not in s:
        if any(w in s for w in ("core", "mom", "yoy", "monthly", "annual", "inflation")):
            return "cpi"
    if re.search(r"how-many-jobs-added|nonfarm|payroll|unemployment-rate", s):
        if re.search(r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", s):
            return "jobs"
    if re.search(r"pce|pce-mom|pce-yoy|core-pce", s):
        return "pce"
    if re.search(r"fed-decision|fomc-decision|fed-rate-cut|fed-interest-rate|dissent.*fomc|fomc.*dissent|fed-decision-dissent", s):
        if any(w in s for w in ("mention", "say", "chair", "nominee", "how-many-fed-rate-cuts")):
            return None
        return "fomc"
    return None


def classify_scotus_question(q: str, ev_title: str) -> str:
    ql = (q + " " + ev_title).lower()
    if re.search(r"rule on .* by |ruling .* by |decision .* by |opinion .* by |before (jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|202)", ql):
        return "timing_by_date"
    if re.search(r"[5-9]-[0-4]|unanimous|vote split|9-0|6-3|5-4|7-2|8-1|dissents?", ql):
        return "vote_split"
    if re.search(r"grant cert|accept.*case|hear |review|stay|injunction|rehearing|emergency|shadow docket", ql):
        return "procedural_cert_stay"
    if re.search(r"retire|vacan|resign|die|confirm|nominate|impeach|term limit|expand|pack|attend|sotu", ql):
        return "meta_personnel"
    return "merits_holding"


def fetch_book(token_id: str) -> dict | None:
    try:
        return get_json(f"{CLOB}/book?token_id={token_id}", timeout=10.0, retries=2)
    except Exception:
        return None


def summarize_book(book: dict | None) -> dict | None:
    if not book:
        return None
    bids = sorted([(float(x["price"]), float(x["size"])) for x in (book.get("bids") or [])], reverse=True)
    asks = sorted([(float(x["price"]), float(x["size"])) for x in (book.get("asks") or [])])
    bb = bids[0][0] if bids else None
    ba = asks[0][0] if asks else None
    spr = (ba - bb) if (bb is not None and ba is not None) else None
    ask_usd_1c = sum(p * s for p, s in asks if ba is not None and p <= ba + 0.0101)
    ask_usd_3c = sum(p * s for p, s in asks if ba is not None and p <= ba + 0.0301)
    bid_usd_3c = sum(p * s for p, s in bids if bb is not None and p >= bb - 0.0301)
    return {
        "bb": bb, "ba": ba,
        "spr": round(spr, 4) if spr is not None else None,
        "ask_usd_1c": round(ask_usd_1c, 2),
        "ask_usd_3c": round(ask_usd_3c, 2),
        "bid_usd_3c": round(bid_usd_3c, 2),
    }


def main():
    print("Fetching complete SCOTUS universe from Gamma...")
    scotus_all = fetch_scotus_universe()
    print(f"SCOTUS raw matched events (all dates): {len(scotus_all)}")

    scotus_2526 = [
        ev for ev in scotus_all
        if not ev.get("closed") or (ev.get("endDate") or "") >= "2025-01-01" or (ev.get("startDate") or "") >= "2025-01-01"
    ]
    print(f"SCOTUS 2025-2026+active events: {len(scotus_2526)}")
    (CACHE / "scotus_2526.json").write_text(json.dumps(scotus_2526))

    scotus_types = Counter()
    scotus_fees = Counter()
    scotus_active = []
    scotus_closed_2526 = []
    scotus_vols = []
    scotus_rows = []
    for ev in scotus_2526:
        mkts = ev.get("markets") or []
        vol = float(ev.get("volume") or 0.0)
        scotus_vols.append(vol)
        is_closed = bool(ev.get("closed"))
        if is_closed:
            scotus_closed_2526.append(ev)
        else:
            scotus_active.append(ev)
        ev_types = Counter()
        for m in mkts:
            t = classify_scotus_question(m.get("question") or "", ev.get("title") or "")
            scotus_types[t] += 1
            ev_types[t] += 1
            scotus_fees[(bool(m.get("feesEnabled")), m.get("feeType"), json.dumps(m.get("feeSchedule"), sort_keys=True) if m.get("feeSchedule") else None)] += 1
        scotus_rows.append({
            "slug": ev.get("slug"),
            "title": ev.get("title"),
            "closed": is_closed,
            "endDate": (ev.get("endDate") or "")[:10],
            "closedTime": (ev.get("closedTime") or "")[:19] if ev.get("closedTime") else None,
            "vol": round(vol, 1),
            "n_mkts": len(mkts),
            "main_type": ev_types.most_common(1)[0][0] if ev_types else "unknown",
            "feesEnabled": bool(mkts[0].get("feesEnabled")) if mkts else False,
            "feeType": mkts[0].get("feeType") if mkts else None,
            "feeSchedule": mkts[0].get("feeSchedule") if mkts else None,
        })

    print("\n--- SCOTUS Summary (NO volume filter) ---")
    print(f"Active events: {len(scotus_active)} | Closed (2025-2026): {len(scotus_closed_2526)}")
    sv = sorted(scotus_vols)
    if sv:
        print(f"Event vol median=${statistics.median(sv):.0f} p25=${sv[len(sv)//4]:.0f} p75=${sv[3*len(sv)//4]:.0f} max=${sv[-1]:.0f}")
    print("Market types:", dict(scotus_types))
    print("Market fee schedules:", {str(k): v for k, v in scotus_fees.items()})
    # Count 2026 closed case-ruling events specifically (excluding meta_personnel)
    closed_26_cases = [r for r in scotus_rows if r["closed"] and r["endDate"] >= "2026-01-01" and r["main_type"] != "meta_personnel"]
    print(f"Closed 2026 non-meta SCOTUS events: {len(closed_26_cases)}")
    by_evtype_26 = Counter(r["main_type"] for r in closed_26_cases)
    print("Closed 2026 non-meta by type:", dict(by_evtype_26))
    scotus_rows.sort(key=lambda r: (r["closed"], -r["vol"]))
    print("\nTop 25 Closed 2025-2026 SCOTUS events:")
    for r in sorted([x for x in scotus_rows if x["closed"]], key=lambda x: -x["vol"])[:25]:
        print(f"  [C] {r['endDate']} vol={r['vol']:10.0f} mkts={r['n_mkts']:2d} {r['main_type']:20s} fee={str(r['feeType']):15s} | {r['title'][:60]}")
    print("\nActive SCOTUS events (up to 25):")
    for r in [x for x in scotus_rows if not x["closed"]][:25]:
        print(f"  [A] {r['endDate']} vol={r['vol']:9.0f} mkts={r['n_mkts']:2d} {r['main_type']:20s} fee={str(r['feeType']):15s} | {r['title'][:60]}")

    scotus_books = []
    for ev in sorted(scotus_active, key=lambda e: -float(e.get("volume") or 0))[:20]:
        mkts = [m for m in (ev.get("markets") or []) if m.get("active") and not m.get("closed")]
        if not mkts:
            continue
        m0 = mkts[0]
        tids = json.loads(m0.get("clobTokenIds") or "[]")
        if not tids:
            continue
        b = summarize_book(fetch_book(tids[0]))
        if b:
            b["slug"] = ev.get("slug")
            b["q"] = (m0.get("question") or "")[:55]
            b["vol"] = round(float(ev.get("volume") or 0))
            b["type"] = classify_scotus_question(m0.get("question") or "", ev.get("title") or "")
            scotus_books.append(b)
    print(f"\nLive SCOTUS books sampled: {len(scotus_books)}")
    for b in scotus_books[:12]:
        print(f"  vol={b['vol']:8d} bb={b['bb']} ba={b['ba']} spr={b['spr']} ask3c=${b['ask_usd_3c']:7.1f} | {b['type']:18s} | {b['q']}")

    print("\nFetching complete US Macro universe from Gamma...")
    macro_all = fetch_macro_universe()
    print(f"Macro raw tag-matched events: {len(macro_all)}")
    macro_2526 = []
    for ev in macro_all:
        kind = is_us_macro_kind(ev)
        if not kind:
            continue
        ed = ev.get("endDate") or ""
        if not ev.get("closed") or ed >= "2025-01-01":
            ev["_kind"] = kind
            macro_2526.append(ev)
    print(f"US Macro 2025-2026+active events: {len(macro_2526)}")
    (CACHE / "macro_2526.json").write_text(json.dumps(macro_2526))

    by_kind = defaultdict(list)
    macro_fees = defaultdict(Counter)
    for ev in macro_2526:
        k = ev["_kind"]
        by_kind[k].append(ev)
        for m in (ev.get("markets") or []):
            macro_fees[k][(bool(m.get("feesEnabled")), m.get("feeType"), json.dumps(m.get("feeSchedule"), sort_keys=True) if m.get("feeSchedule") else None)] += 1

    print("\n--- US Macro Summary (NO volume filter) ---")
    macro_stats = {}
    for k in ("cpi", "jobs", "pce", "fomc"):
        evs = by_kind[k]
        act = [e for e in evs if not e.get("closed")]
        cls = [e for e in evs if e.get("closed")]
        cls_2026 = [e for e in cls if (e.get("endDate") or "") >= "2026-01-01"]
        vols = sorted([float(e.get("volume") or 0) for e in cls_2026]) if cls_2026 else [0.0]
        rel_dates_2026 = sorted({(e.get("endDate") or "")[:10] for e in cls_2026 if e.get("endDate")})
        fees_26h2 = Counter()
        for e in cls_2026:
            if (e.get("endDate") or "") >= "2026-07-01":
                for m in (e.get("markets") or []):
                    fees_26h2[(bool(m.get("feesEnabled")), m.get("feeType"), json.dumps(m.get("feeSchedule"), sort_keys=True) if m.get("feeSchedule") else None)] += 1
        print(f"  {k:5s}: total={len(evs):3d} active={len(act):2d} closed_2526={len(cls):3d} closed_2026={len(cls_2026):3d} rel_dates_26={len(rel_dates_2026):2d} | 2026 vol med=${statistics.median(vols):,.0f} p25=${vols[len(vols)//4]:,.0f} max=${vols[-1]:,.0f}")
        print(f"         fees_26H2={ {str(a): b for a, b in fees_26h2.items()} }")
        macro_stats[k] = {
            "total": len(evs), "active": len(act), "closed_2526": len(cls),
            "closed_2026": len(cls_2026), "rel_dates_2026": len(rel_dates_2026),
            "vol_med_2026": round(statistics.median(vols), 0),
            "vol_max_2026": round(vols[-1], 0),
            "fees_26h2": {str(a): b for a, b in fees_26h2.items()},
        }

    macro_books = []
    for k in ("cpi", "jobs", "pce", "fomc"):
        act = sorted([e for e in by_kind[k] if not e.get("closed")], key=lambda e: -float(e.get("volume") or 0))
        for ev in act[:3]:
            mkts = [m for m in (ev.get("markets") or []) if m.get("active") and not m.get("closed")]
            if not mkts:
                continue
            best_m = mkts[0]
            best_d = 9.0
            for m in mkts:
                try:
                    op = json.loads(m.get("outcomePrices") or "[]")
                    if op:
                        d = abs(float(op[0]) - 0.5)
                        if d < best_d:
                            best_d = d
                            best_m = m
                except Exception:
                    pass
            tids = json.loads(best_m.get("clobTokenIds") or "[]")
            if not tids:
                continue
            b = summarize_book(fetch_book(tids[0]))
            if b:
                b["kind"] = k
                b["slug"] = ev.get("slug")
                b["q"] = (best_m.get("question") or "")[:50]
                b["vol"] = round(float(ev.get("volume") or 0))
                b["fee"] = best_m.get("feeType")
                macro_books.append(b)
    print(f"\nLive US Macro books sampled (closest to 0.50): {len(macro_books)}")
    for b in macro_books:
        print(f"  [{b['kind']:4s}] vol={b['vol']:9d} bb={b['bb']} ba={b['ba']} spr={b['spr']} ask3c=${b['ask_usd_3c']:8.1f} fee={b['fee']} | {b['q']}")

    out_dir = pathlib.Path(__file__).resolve().parent
    summary = {
        "ts_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "scotus": {
            "n_total_2526_active": len(scotus_2526),
            "n_active": len(scotus_active),
            "n_closed_2526": len(scotus_closed_2526),
            "n_closed_2026_non_meta": len(closed_26_cases),
            "closed_2026_non_meta_by_type": dict(by_evtype_26),
            "vol_median": round(statistics.median(sv), 0) if sv else 0,
            "market_types": dict(scotus_types),
            "fee_schedules": {str(k): v for k, v in scotus_fees.items()},
            "books_sample": scotus_books[:12],
        },
        "macro": {
            "stats": macro_stats,
            "books_sample": macro_books,
        },
    }
    (out_dir / "universe_summary.json").write_text(json.dumps(summary, indent=2))
    print("\nWrote", out_dir / "universe_summary.json")


if __name__ == "__main__":
    main()
