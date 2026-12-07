# O11 Avengers: Doomsday opening weekend (3-day Fri-Sun 18-20 Dec, studio Sunday est.). Blind fair BEFORE any book.
# Inputs (tracking, not market prices): BoxOfficeTheory 4 Dec $390-452M pin $404M; presales reports $400-425M; WorldOfReel $470M+;
# Deadline "$300M+" (conservative). Capacity cap: Dune 3 holds all IMAX. Mega-opening history: Endgame tracked 260-300 -> 357; NWH 150-200 -> 260 (beats);
# but tracking is now presale-driven and ran hot for some (e.g. The Marvels, Flash misses). Median $395M, log-sd .13. Dune 3: median $95M, log-sd .15, rho .4.
import numpy as np, json
rng=np.random.default_rng(1); n=400000
z1=rng.standard_normal(n); z2=.4*z1+np.sqrt(1-.16)*rng.standard_normal(n)
A=395*np.exp(.13*z1-.13**2/2*0); D=95*np.exp(.15*z2)
def b(x,edges):
    out={}; e=[-1]+edges+[1e9]
    for lo,hi in zip(e[:-1],e[1:]): out[f"{lo}-{hi}"]=round(float(((x>=lo)&(x<hi)).mean()),3)
    return out
r={"main":b(A,[260,300,340,360,400]),"higher":b(A,[400,415,430,445,460,475,490,505]),"combined":b(A+D,[400,450,500,550,600,650]),"dune_gt_avengers":round(float((D>A).mean()),4)}
print(json.dumps(r,indent=1)); json.dump(r,open("blind_fairs.json","w"),indent=1)
# --- Book read after fair (books.txt): 400m+ .83/.85 (liq $127k, vol24 $31k) vs blind .46 -> 38-pt gap on a liquid book = Sánchez rule.
# Higher brackets imply market median ~$450M (505m+ .15/.20). Tracking range is $300M (Deadline) .. $470M+ (WoR); market sits at the top of the range.
# Possible info I lack: newest presale comps (e.g. vs Endgame same-day-out), Thursday preview expectations. VERDICT: KILL (no trade). Not shorting a 38-pt gap.
