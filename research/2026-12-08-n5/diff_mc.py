# Price-blind fair for PM "bitcoin-difficulty-adjustment-at-block-979776" brackets (written before reading the book).
import json,random,math
ts={int(k):v for k,v in json.load(open('research/2026-12-08-n5/block_ts.json')).items()}
first=979776-2016; tip=max(ts)
el=ts[tip]-ts[first]; rem=979775-tip
print("elapsed",el,"remaining intervals",rem,"so-far avg",el/(tip-first))
br=[(-1e9,-7),(-7,-3),(-3,0),(0,3),(3,7),(7,1e9)]
names=['Down >7%','Down 3-7%','Down 0-3%','Up 0-3%','Up 3-7%','Up >7%']
def run(mu,sd_mu,n=200000):
    c=[0]*6
    for _ in range(n):
        r=random.gauss(mu,sd_mu)
        T=el+random.gammavariate(rem,r)   # sum of rem exponentials w/ mean r
        ch=(1209600/T-1)*100
        for i,(a,b) in enumerate(br):
            if a<=ch<b: c[i]+=1;break
    return [x/n for x in c]
for mu,sd in [(640,10),(645,10),(650,12)]:
    print(mu,sd,dict(zip(names,[round(x,3) for x in run(mu,sd)])))
