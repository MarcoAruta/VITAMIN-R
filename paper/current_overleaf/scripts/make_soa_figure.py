#!/usr/bin/env python3
"""Reproduce two explicitly non-comparable evidence panels from shipped data.
Left panel: S4H code-path audit; right: VITAMIN-R internal ablation.
No S4H-vs-VITAMIN wall-time measurement is claimed.
"""
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
figs=ROOT/'figures'; figs.mkdir(exist_ok=True)
source=figs/'strategy_lab_screenshot_original.png'
if not source.exists(): source=figs/'strategy_lab_screenshot.png'
im=Image.open(source).convert('RGB')
w,h=im.size
# Close crop: actual interactive graph; supplied full screenshot also retained.
if w>=1600 and h>=700:
    im=im.crop((int(.267*w), int(.205*h), int(.69*w), int(.86*h)))
im.save(figs/'strategy_lab_model_excerpt.png',optimize=True)

plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9.8,'axes.titlesize':11,'axes.labelsize':9.3,'xtick.labelsize':9,'ytick.labelsize':9})
fig, (left,right)=plt.subplots(1,2,figsize=(9.0,3.2),gridspec_kw={'width_ratios':[0.92,1.08],'wspace':.48})
fig.patch.set_facecolor('white')
counts=[2304,56644,101124]
xs=np.arange(3)
b=left.bar(xs,counts,color='#475569',width=.63)
for rect,num in zip(b,counts):
    left.annotate(f'{num:,}',(rect.get_x()+rect.get_width()/2,rect.get_height()),xytext=(0,3),textcoords='offset points',ha='center',va='bottom',fontsize=9,fontweight='bold')
left.set_xticks(xs, [r'$k=2$',r'$k=3$',r'$k=4$'])
left.set_ylim(0,119000)
left.set_yticks([0,50000,100000],['0','50k','100k'])
left.set_title('S4H: eager generation',loc='left',fontweight='bold')
left.set_ylabel('Two-rule pairs before cost test')
left.grid(axis='y',color='#d3d9df',alpha=.65)
left.set_axisbelow(True)

names=['Candidate profiles','Wall time','Built products']
ratios=[156409/132283,49.940186/17.836813,156409/18]
y=np.array([2,1,0])
right.barh(y,np.log10(ratios),color=['#7c93a9','#1d9480','#1d9480'],height=.46)
right.set_yticks(y,names)
right.set_xlim(0,4.35)
right.set_xticks([0,1,2,3,4],[r'$1\times$',r'$10\times$',r'$100\times$',r'$1k\times$',r'$10k\times$'])
right.set_xlabel('Baseline / Full (log scale)')
right.set_title('VITAMIN-R: measured Recall case',loc='left',fontweight='bold')
right.grid(axis='x',color='#d3d9df',alpha=.65)
right.set_axisbelow(True)
for yi,v in zip(y,ratios):
    text=(f'{v:,.2f}x' if v<100 else f'{v:,.0f}x')
    right.annotate(text,(np.log10(v),yi),xytext=(4,0),textcoords='offset points',va='center',fontsize=9.3,fontweight='bold')
for ax in (left,right):
    for side in ('top','right'): ax.spines[side].set_visible(False)
    ax.spines['left'].set_color('#a5adb6');ax.spines['bottom'].set_color('#a5adb6')
fig.subplots_adjust(left=.11,right=.97,bottom=.21,top=.86)
fig.savefig(figs/'soa_audit_and_ablation.pdf',bbox_inches='tight',pad_inches=.06)
fig.savefig(figs/'soa_audit_and_ablation.png',dpi=240,bbox_inches='tight',pad_inches=.06)
plt.close(fig)
