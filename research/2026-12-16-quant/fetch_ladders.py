"""Complete (no volume filter) universe of closed 'what price will X hit' ladder events + their full trade tapes.
Polymarket traffic only via POLYCLAUDE_PROXY (Mullvad NL). Output (gitignored): data/ladder_events.json, data/tapes/<cid>.json
Usage: .venv/bin/python fetch_ladders.py events|tapes"""
import json, os, sys, asyncio, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import _paths  # noqa  (loads env)
import httpx
PROXY = os.environ["POLYCLAUDE_PROXY"]
OUT = Path(__file__).resolve().parent / "data"; (OUT / "tapes").mkdir(parents=True, exist_ok=True)
CRYPTO = ["bitcoin", "ethereum", "solana", "xrp"]
EQ = ["nvidia", "tesla", "spy", "meta", "google", "amazon", "microsoft", "apple", "palantir", "netflix"]
SERIES = [f"{c}-hit-price-{p}" for c in CRYPTO for p in ("weekly", "monthly")] +          [f"{e}-hit-price-{p}" for e in EQ for p in ("weekly", "monthly")] + ["spy-hit-month", "spy-hit-price-weekly"]
KEEP = ["id", "question", "conditionId", "groupItemTitle", "startDate", "createdAt", "endDate", "closedTime", "outcomes",
        "outcomePrices", "clobTokenIds", "volumeNum", "feeSchedule", "description"]
def events():
    c = httpx.Client(proxy=PROXY, timeout=60); allev = []
    for s in SERIES:
        off = 0; n = 0
        while True:
            for k in range(4):
                try: ev = c.get("https://gamma-api.polymarket.com/events", params=dict(series_slug=s, closed="true", limit=100, offset=off)).json(); break
                except Exception: time.sleep(3); ev = None
            if not ev: break
            for e in ev:
                allev.append(dict(series=s, slug=e["slug"], title=e.get("title"), startDate=e.get("startDate"), endDate=e.get("endDate"),
                                  markets=[{k: m.get(k) for k in KEEP} for m in e.get("markets", [])]))
                n += 1
            off += 100
            if len(ev) < 100: break
        print(s, n, flush=True)
    json.dump(allev, open(OUT / "ladder_events.json", "w"))
async def tapes():
    ev = json.load(open(OUT / "ladder_events.json"))
    pri = {m["conditionId"]: (0 if any(c in e["series"] for c in CRYPTO) else 1) for e in ev for m in e["markets"] if m.get("conditionId")}
    cids = sorted(pri, key=lambda c: (pri[c], c))
    todo = [c for c in cids if not (OUT / "tapes" / f"{c}.json").exists()]
    print("markets", len(cids), "todo", len(todo), flush=True)
    sem = asyncio.Semaphore(12); done = [0]
    async with httpx.AsyncClient(proxy=PROXY, timeout=60) as c:
        async def one(cid):
            rows = []; cur = None; ok = True
            async with sem:
                for page in range(40):
                    p = dict(condition=cid, limit=500)
                    if cur: p["cursor"] = cur
                    b = None
                    for t in range(4):
                        try:
                            r = await c.get("https://data-api.polymarket.com/v2/trades", params=p); b = r.json(); break
                        except Exception: await asyncio.sleep(2 * (t + 1))
                    if b is None or "data" not in b: ok = False; break
                    rows += [[x["timestamp"], x["price"], x["outcome_index"], x["size"]] for x in b["data"]]
                    cur = (b.get("pagination") or {}).get("next_cursor")
                    if not cur: break
            if ok:
                (OUT / "tapes" / f"{cid}.json").write_text(json.dumps(dict(t=rows, capped=bool(cur))))
            done[0] += 1
            if done[0] % 250 == 0: print("tapes", done[0], flush=True)
        await asyncio.gather(*[one(x) for x in todo])
if __name__ == "__main__":
    events() if sys.argv[1] == "events" else asyncio.run(tapes())
