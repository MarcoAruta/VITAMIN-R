#!/usr/bin/env python3
"""Render two AAMAS figures from the recorded NatATL k-sweep results."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent.parent
D=pd.read_csv(ROOT/'data'/'results.csv')
assert len(D)==360 and D.problem_id.nunique()==90
assert set(D['semantics'])=={'memoryless','recall'}
assert set(D['mode'])=={'baseline','full'}
assert D.groupby(['problem_id','semantics','mode']).size().eq(1).all()

# 1. Performance profile: fraction of each backend's 90 tasks solved by time t.
fig,ax=plt.subplots(figsize=(3.38,1.93))
xs=np.geomspace(0.25,60,320)
for sem,series_color in [('memoryless','C0'),('recall','C1')]:
    for mode,style in [('baseline','--'),('full','-')]:
        sub=D[(D.semantics==sem)&(D['mode']==mode)]
        finished=sub.loc[sub.status.isin(['VERIFIED_TRUE','VERIFIED_FALSE']),'wall_seconds'].to_numpy()
        solved=np.array([(finished<=t).sum() for t in xs])
        ax.plot(xs,solved,label=f'{sem.capitalize()} {mode}',color=series_color,ls=style,lw=1.4)
ax.set_xscale('log');ax.set_xlim(0.25,60);ax.set_ylim(0,94)
ax.set_yticks([0,20,40,60,80,90]);ax.set_xlabel('Elapsed time (s; log scale)',fontsize=8)
ax.set_ylabel('Solved instances (of 90)',fontsize=8)
ax.tick_params(axis='both',labelsize=7)
ax.grid(True,axis='y',alpha=.22)
ax.legend(loc='upper left',fontsize=6.5,ncol=2,columnspacing=.6,frameon=False,labelspacing=.2,handlelength=2)
fig.tight_layout(pad=.35)
fig.savefig(ROOT/'figures'/'completion_profile.pdf',bbox_inches='tight',pad_inches=.015)
fig.savefig(ROOT/'figures'/'completion_profile.png',dpi=220,bbox_inches='tight',pad_inches=.015)
plt.close(fig)

# 2. Paired recall cases only. Per-family median products built for both solved.
P=D.pivot(index=['problem_id','family','semantics','k'],columns='mode',values=['status','products_built']).reset_index()
P.columns=[a if b=='' else f'{a}_{b}' for a,b in P.columns]
P['products_built_baseline']=pd.to_numeric(P['products_built_baseline'])
P['products_built_full']=pd.to_numeric(P['products_built_full'])
R=P[(P.semantics=='recall')&P.status_baseline.str.startswith('VERIFIED')&P.status_full.str.startswith('VERIFIED')]
families=['constant_control','forced_switch','alias_control']
vals=R.groupby('family')[['products_built_baseline','products_built_full']].median().reindex(families)
assert R.groupby('family').size().reindex(families).tolist()==[30,30,25]
fig,ax=plt.subplots(figsize=(3.38,1.95))
places=np.arange(len(families));w=.31
ax.bar(places-w/2,vals.products_built_baseline,width=w,label='Baseline',color='C0')
ax.bar(places+w/2,vals.products_built_full,width=w,label='Full',color='C1')
ax.set_yscale('log');ax.set_ylim(1,250000)
ax.set_ylabel('Products built (median; log)',fontsize=8)
ax.set_xticks(places,['Constant','Forced switch','Alias'])
ax.tick_params(axis='both',labelsize=7)
ax.grid(True,axis='y',alpha=.20);ax.set_axisbelow(True)
ax.legend(loc='upper left',fontsize=7,frameon=False,ncol=2)
for i,(b,f) in enumerate(zip(vals.products_built_baseline,vals.products_built_full)):
    ax.text(i-w/2,b*1.14,f'{int(b):,}',fontsize=6,ha='center',va='bottom')
    ax.text(i+w/2,f*1.14,f'{int(f):,}',fontsize=6,ha='center',va='bottom')
fig.tight_layout(pad=.35)
fig.savefig(ROOT/'figures'/'recall_products.pdf',bbox_inches='tight',pad_inches=.015)
fig.savefig(ROOT/'figures'/'recall_products.png',dpi=220,bbox_inches='tight',pad_inches=.015)
plt.close(fig)
print(vals)
