import os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
import matplotlib as mpl
from matplotlib import font_manager as fm
if os.environ.get('ARIAL_DIR'):
 for f in Path(os.environ['ARIAL_DIR']).glob('*.[tT][tT][fF]'):fm.fontManager.addfont(str(f))
mpl.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from src.si_figures import render_s01, render_s02, render_s03, render_s04, render_s05
from src.main_figures import render_figure_01, render_figure_02, render_figure_03, render_figure_04
from src.style import RESOLVED_FONT,TARGET_LABEL
assert RESOLVED_FONT=='Arial'
for plot in [render_figure_01, render_figure_02, render_figure_03, render_figure_04, render_s01, render_s02, render_s03, render_s04, render_s05]:
 print(plot.__name__, flush=True)
 plot()
plt.rcParams.update({'font.family':'Arial','font.size':8,'pdf.fonttype':42,'text.color':'#193047','axes.edgecolor':'#5E7080','mathtext.fontset':'custom','mathtext.rm':'Arial','mathtext.it':'Arial:italic','mathtext.bf':'Arial:bold'})
out=Path('outputs');base=Path('data')
ink='#162E48'; col=['#275E98','#148074','#B85415']
df=pd.read_csv(base/'matching_sensitivity.csv')
df=df[df.effect_measure=='absolute_log_difference']
fig,aa=plt.subplots(1,2,figsize=(7.3,7.6),sharey=True)
fig.subplots_adjust(left=.322,bottom=.107,top=.90,right=.986,wspace=.14)
for j,ax in enumerate(aa):
 arm=['linker_family_change','metal_substitution'][j]
 for k,tier in enumerate(['primary','tight','very_tight']):
  d=df[(df.intervention==arm)&(df.tier==tier)].sort_values(['target','T/K','p/bar'])
  y=np.arange(18)+(k-1)*.246
  v=d.median_chemistry_minus_control
  ax.errorbar(v,y,xerr=[v-d.bootstrap_95_low,d.bootstrap_95_high-v],fmt=['o','s','^'][k],ms=3.25,lw=.95,color=col[k],label=['Primary','Tight','Very tight'][k],capsize=1.2,mew=.55)
 for i in range(0,18,4):ax.axhspan(i-.5,i+1.5,color='#eff4f8',zorder=-2)
 ax.axvline(0,c=ink,lw=.75,zorder=-1)
 ax.set_title(['A   Linker changes','B   Metal substitutions'][j],loc='left',fontsize=10.5,pad=8)
 ax.set_ylim(17.53,-.53);ax.spines[['top','left','right']].set_visible(False);ax.tick_params(axis='y',length=0)
 ax.tick_params(axis='x',labelsize=8.25)
 ax.xaxis.set_major_locator(mpl.ticker.MaxNLocator(4))
aa[0].set_yticks(range(18),[TARGET_LABEL[t]+f'   {p:g} bar' for t,p in zip(d.target,d['p/bar'])],fontsize=8.7)
fig.legend(*aa[0].get_legend_handles_labels(),loc='upper center',ncol=3,fontsize=9,frameon=False)
fig.text(.654,.034,'Median excess absolute log uptake gap',ha='center',fontsize=9.4,fontweight='bold')
fig.savefig(out/'Figure_S07.pdf')
plt.close(fig)
f=plt.figure(figsize=(110/25.4,20/25.4))
ax=f.add_axes([0,0,1,1]);ax.axis('off');ax.set_xlim(0,110);ax.set_ylim(0,20)
def t(x,y,s,size=6.4,b=False,c=ink):
 ax.text(x,y,s,fontsize=size,va='center',color=c,fontweight='bold' if b else 'normal')
t(.35,16.3,'13,072 matched pairs',7.6,True)
t(.35,10.5,'Same topology and dimensionality',6.15)
t(.35,5.3,'Seven pore descriptors constrained',6.15)
ax.plot([36.8,36.8],[2.2,18.1],lw=.65,color='#8DA2B4')
t(39,16.3,'Excess gap with 95% interval above zero',7.4,True)
for j,(name,n,c) in enumerate([('Linker',17,col[0]),('Metal',8,col[2])]):
 y=10.8-j*5.4
 t(39,y,name,6.6,True,c)
 for k in range(18):ax.add_patch(plt.Rectangle((49.8+2.6*k,y-1.45),2.12,2.9,color=c if k<n else '#DFE6EE',lw=0))
 t(98,y,f'{n}/18',7.4,True,c)
f.savefig(out/'Graphical_Abstract_TOC.pdf')
plt.close(f)
from src.simulations import draw
draw()
