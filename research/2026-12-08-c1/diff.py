import httpx, statistics, math, random
c=httpx.Client(timeout=30)
tip=int(c.get("https://mempool.space/api/blocks/tip/height").text)
ts={}
h=tip
while h>tip-700:
    bl=c.get(f"https://mempool.space/api/v1/blocks/{h}").json()
    for b in bl: ts[b['height']]=b['timestamp']
    h=min(ts)-1
start=979776-2016
st=c.get(f"https://mempool.space/api/v1/blocks/{start}").json()[0]['timestamp']
print("tip",tip,"elapsed blocks",tip-start,"elapsed s",ts[tip]-st,"avg",(ts[tip]-st)/(tip-start))
for n in [144,288,432,576]:
    print(n,"blk avg",(ts[tip]-ts[tip-n])/n)
