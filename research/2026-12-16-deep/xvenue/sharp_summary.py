import json, numpy as np, pandas as pd, sys
R=pd.DataFrame([json.loads(l) for l in open('/workspace/polyclaude-live/research/2026-12-16-deep/data/sharp_snaps.jsonl')])
R=R.dropna(subset=['ask','bid'])
R['mid']=(R.ask+R.bid)/2; R['fee_c']=0.05*R.ask*(1-R.ask)
R['edge']=R.fair-R.ask-R.fee_c          # buy edge per share at best ask, net of sports fee
R['dev']=R.fair-R.mid
print('snapshots',R.t.nunique(),'rows',len(R),'events',R.ev.nunique(),'leagues',R.league.nunique())
print('|fair-mid| quantiles (c):',np.round(100*np.percentile(R.dev.abs(),[50,75,90,95,99]),2))
print('buy edge net fee quantiles (c):',np.round(100*np.percentile(R.edge,[50,90,95,99,100]),2))
for th in (0.0,0.02,0.04,0.06):
    x=R[R.edge>=th]; print(f'edge>={th}: rows {len(x)} ({len(x)/len(R):.2%}), events {x.ev.nunique()}, median ask depth {x.asz.median() if len(x) else 0}, $ at ask median {(x.asz*x.ask).median() if len(x) else 0:.1f}')
x=R[R.edge>=0.02].sort_values('edge',ascending=False)
print(x[['ev','out','league','tts','fair','bid','ask','asz','edge','vig']].head(25).round(3).to_string())
print(R.groupby('sport').dev.agg(lambda s: np.round(100*s.abs().median(),2)))
