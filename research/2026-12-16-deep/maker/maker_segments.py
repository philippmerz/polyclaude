"""Maker-side P&L from the taker tape: every taker order has a maker counterparty.
Maker P&L/share to resolution = -edge (makers pay no fee). Markout at h = -clv_h.
Segments use only information known at quote time: category, token price band, time-to-scheduled-end,
recent order-flow imbalance (VPIN-like), hour-of-day, recent trade intensity.
Universe filter: scheduled end <= 2026-12-14 (no early-resolution survivorship)."""
import json, sys, numpy as np, pandas as pd, pyarrow.parquet as pq
CT='/workspace/polyclaude-live/research/2026-12-15-algo/copytrade/data/'
OUT='/workspace/polyclaude-live/research/2026-12-16-deep/data/'
M=json.load(open(CT+'markets.json'))
end=np.array([m['end'] or np.nan for m in M],float); win=np.array([m['win'] if m['win'] is not None else -1 for m in M])
negr=np.array([bool(m.get('neg_risk')) for m in M]); vol=np.array([m['vol'] for m in M],float)
cols=['mi','ts','d','p0','shares','cost','y0','fee_rate','cat','event','edge','clv_300','clv_3600','clv_21600','clv_86400','prior_n','first_seen']
o=pq.read_table(CT+'orders.parquet',columns=cols).to_pandas()
print('orders',len(o),file=sys.stderr)
# sanity: y0 vs markets.json
chk=o.sample(20000,random_state=1); bad=(chk.y0.values!=(1-win[chk.mi.values])).mean(); print('y0 mismatch share',bad)
o['end']=end[o.mi.values]; o['negrisk']=negr[o.mi.values]; o['mvol']=vol[o.mi.values]
END_CUT=pd.Timestamp('2026-12-14',tz='UTC').timestamp()
o=o[(o.end<=END_CUT)&(o.end>=pd.Timestamp('2026-08-01',tz='UTC').timestamp())]
o=o.sort_values(['mi','ts'],kind='stable').reset_index(drop=True)
o['tte_h']=(o.end-o.ts)/3600.
o['q']=np.where(o.d>0,o.p0,1-o.p0)          # price of token the taker bought
o['mk']=-o.edge                              # maker P&L/share to resolution
for h in (300,3600,21600,86400): o[f'mo_{h}']=-o[f'clv_{h}']
# flow features from preceding orders in same market (strictly before)
g=o.groupby('mi',sort=False)
sv=(o.d*o.cost).astype(float)
o['imb20']=g[[]].ngroup()  # placeholder
cs=sv.groupby(o.mi).cumsum()-sv; ca=o.cost.groupby(o.mi).cumsum()-o.cost
cs20=cs-cs.groupby(o.mi).shift(20).fillna(0); ca20=ca-ca.groupby(o.mi).shift(20).fillna(0)
o['imb20']=np.where(ca20>0,cs20/ca20.replace(0,np.nan),0)      # signed USD flow imbalance last 20 orders
o['align']=np.sign(o.d)*o['imb20']                               # >0: order goes with recent flow
o['gap_s']=o.ts-g.ts.shift(1)                                    # time since previous order (intensity)
o['n_before']=g.cumcount()
o['hour']=((o.ts%86400)//3600).astype(int)
o['fold']=np.where(o.ts<pd.Timestamp('2026-10-15',tz='UTC').timestamp(),1,2)
keep=['mi','ts','d','q','shares','cost','fee_rate','cat','event','negrisk','mvol','tte_h','mk','mo_300','mo_3600','mo_21600','mo_86400','align','imb20','gap_s','n_before','hour','fold','prior_n','first_seen']
o[keep].to_parquet(OUT+'maker_base.parquet')
print('saved',len(o),o.fold.value_counts().to_dict())
