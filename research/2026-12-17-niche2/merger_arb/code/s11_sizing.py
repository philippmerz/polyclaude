# Sizing math for the only surviving rule (negotiated cash-only SC TO-T, spread>=2% at the pre-commencement close):
# Kelly vs break-probability uncertainty, Monte Carlo of yearly P&L at 130 / 1.3k / 13k / 100k USD with IBKR costs.
import json,os,numpy as np
from scipy import stats as st
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
N=json.load(open(os.path.join(BASE,"data","tender_neg_prepped.json")))
W=[d for d in N if d["offer"]/d["entry"]-1>=0.02]
gross=np.array([d["exit"]/d["entry"]-1 for d in W]); days=np.array([d["days"] for d in W])
fails=sum(d["status"]=="failed" for d in W); n=len(W)
L=[]
L.append(f"rule sample n={n}, breaks={fails}, gross mean={gross.mean()*100:.2f}% median={np.median(gross)*100:.2f}% median days={np.median(days):.0f}")
win=gross[gross>0]; loss=gross[gross<=0]
g=float(np.median(win)); l=float(-loss.mean()) if len(loss) else 0.25
lo,hi=st.beta.ppf([0.05,0.95],fails+0.5,n-fails+0.5)
L.append(f"break prob Jeffreys mean={(fails+0.5)/(n+1)*100:.1f}% CI90[{lo*100:.1f},{hi*100:.1f}]; typical win g={g*100:.2f}%, mean loss on break l={l*100:.1f}%")
L.append("Kelly f* for a single deal (excess over 4% cash on the median hold, cost 0.5%):")
rf=0.04*np.median(days)/365
for q in (0.01,0.02,0.037,0.05,0.07,0.10):
    G=g-0.005-rf; Lo=l+0.005+rf
    f=((1-q)*G-q*Lo)/(G*Lo)
    L.append(f"  p_break={q*100:4.1f}%  edge/deal={((1-q)*G-q*Lo)*100:+.2f}%  Kelly f*={max(f,0):.2f}  half-Kelly={max(f,0)/2:.2f}")
qbe=(g-0.005-rf)/((g-0.005-rf)+(l+0.005+rf)); L.append(f"  break-even p_break = {qbe*100:.1f}%  (edge is zero above this)")
rng=np.random.default_rng(1)
def commission(pos):
    sh=max(pos/10,0.0001); c=min(max(0.35,0.0035*sh),0.01*pos)
    return c+0.005*pos
lam=n/16.5
for B0 in (130,1300,13000,100000):
    for f in (0.15,0.5):
        res=[]
        for _ in range(20000):
            k=rng.poisson(lam); B=B0; pnl=0
            for i in rng.integers(0,n,k):
                pos=f*B; pnl+=pos*gross[i]-commission(pos)-pos*0.04*days[i]/365
            res.append(pnl)
        res=np.array(res)
        L.append(f"  bankroll USD {B0:>7,} alloc/deal {int(f*100)}%: E[excess USD/yr]={res.mean():9.2f} median={np.median(res):9.2f} P(yr<0)={np.mean(res<0)*100:4.1f}% 5%-ile={np.percentile(res,5):9.2f} mean as % of bankroll={res.mean()/B0*100:+.2f}%")
open(os.path.join(BASE,"results","sizing.txt"),"w").write("\n".join(L)); print("\n".join(L))
