import json, numpy as np, pandas as pd, collections
L=pd.DataFrame(json.load(open("data/liq_latency.json")))
br=json.load(open("data/liq_oracle_baserate.json"))
for (ch,pr),g in L.groupby(["chain","proto"]):
    print(ch,pr,"n",len(g))
    if g.sameBlockOracle.notna().any():
        s=g.sameBlockOracle.dropna().astype(bool)
        print("  same-block oracle update before liq: %.1f%% (base rate random blocks %s)"%(100*s.mean(),br.get(ch)))
        pb=g.prevBlocksWithOracle.apply(lambda x: min(x) if x else None)
        within=[ (s|(pb<=k)).mean() for k in (1,4,10,40)]
        print("  oracle update within 0/1/4/10/40 blocks before:",[round(100*s.mean(),1)]+[round(100*w,1) for w in within])
    eth=1440
    gc=(g.gasUsed*g.effGas+g.l1Fee)/1e18*eth
    prio=(g.prio.clip(lower=0)*g.gasUsed)/1e18*eth
    print("  gas cost $ median %.4f p90 %.4f; priority-fee $ median %.4f p90 %.4f"%(gc.median(),gc.quantile(.9),prio.median(),prio.quantile(.9)))
    if g.bonusUsd.notna().any():
        b=g.bonusUsd; m=b>1
        print("  priority/bonus share (bonus>$1): median %.3f, mean %.3f"%((prio[m]/b[m]).median(),(prio[m]/b[m]).mean()))
    print("  tx index median",g.idx.median(),"distinct EOAs",g.from_.nunique(),"top3 EOA share",round(g.from_.value_counts().head(3).sum()/len(g),2))
