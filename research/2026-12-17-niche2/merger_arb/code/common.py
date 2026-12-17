import os,re,time,json,html,requests
UA=os.environ.get("SEC_USER_AGENT","QuantResearch research-bot@example.com")
S=requests.Session(); S.headers.update({"User-Agent":UA,"Accept-Encoding":"gzip, deflate"})
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW=os.path.join(BASE,"data","raw"); os.makedirs(RAW,exist_ok=True)
_last=[0.0]
def get(u,binary=False,cache=True):
    fn=os.path.join(RAW,re.sub(r"[^A-Za-z0-9]","_",u)[-200:])
    if cache and os.path.exists(fn):
        return open(fn,"rb").read() if binary else open(fn,encoding="utf8",errors="ignore").read()
    for t in range(5):
        try:
            dt=time.time()-_last[0]
            if dt<0.12: time.sleep(0.12-dt)
            _last[0]=time.time()
            r=S.get(u,timeout=60)
            if r.status_code==200:
                if cache: open(fn,"wb").write(r.content)
                return r.content if binary else r.content.decode("utf8","ignore")
            if r.status_code==404: return b"" if binary else ""
            time.sleep(2+3*t)
        except Exception:
            time.sleep(2+3*t)
    return b"" if binary else ""
def text(h):
    h=re.sub(r"(?is)<(script|style).*?</\1>"," ",h); h=re.sub(r"<[^>]+>"," ",h); h=html.unescape(h)
    return re.sub(r"\s+"," ",h)
