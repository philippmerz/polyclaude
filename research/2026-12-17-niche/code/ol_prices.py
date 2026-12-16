
import json,yfinance as yf,pandas as pd,os,time,sys
R=json.load(open("data/oddlot_docs.json"))
ticks=sorted({(r.get("tickers") or [None])[0] for r in R if r.get("tickers")})
os.makedirs("data/px",exist_ok=True)
ok=0
for t in ticks:
  fn=f"data/px/{t}.csv"
  if os.path.exists(fn): ok+=1; continue
  try:
    tk=yf.Ticker(t.replace(".","-"))
    h=tk.history(start="2007-06-01",auto_adjust=False,actions=True)
    if len(h): h.to_csv(fn); ok+=1
  except Exception as e: print("ERR",t,e,file=sys.stderr)
  time.sleep(0.3)
print(len(ticks),"tickers;",ok,"with prices")
