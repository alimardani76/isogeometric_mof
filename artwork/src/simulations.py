"""CO2 at 298 K. All signs follow the publication endpoints in Table S11."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

blue, teal, amber, ink = '#245996','#087D76','#BA5317','#193047'
modes = ['henry_full','gcmc_0p1bar','gcmc_1bar']
signed='signed_log2_A_over_B'
order = ['A1','A2','A3','A4','B1','B2','C1','C2']
labels = ['Strong linker','Near-null linker','Strong metal','Zn/Cu case','Strong linker','Near-null linker','Process reversal','Motif pair']
y=np.arange(8)
def frame(ax,title,which='x'):
    ax.spines[['right','top']].set_visible(False)
    ax.set_title(title,loc='left',size=10,weight='bold',pad=9)
    ax.grid(axis=which,color='#DCE5EC',lw=.5)
    ax.set_axisbelow(True)
    ax.tick_params(length=2.2,labelsize=8.3)
def charges(ax,h,off):
    frame(ax,'Henry response to charge removal')
    ax.axvline(0,color='#879CAB',lw=.8)
    for i,(a,b) in enumerate(zip(h,off)):
        ax.plot([a,b],[i,i],color=amber if i==3 else '#94ABBC',lw=1.75,zorder=2)
    ax.scatter(h,y,s=17,c=blue,label='Full',zorder=3)
    ax.scatter(off,y,s=18,marker='D',edgecolor=teal,facecolor='white',label='Charges off',zorder=4)
    ax.set_yticks(y,order)
    ax.set_ylim(7.46,-.58)
    ax.set_xlim(-.27,1.9)
    ax.set_xlabel(r'Signed $\log_2(A/B)$',fontsize=9)
    ax.legend(loc='lower right',frameon=False,fontsize=8,handletextpad=.3)
def draw():
    raw=pd.read_csv('data/final_pair_statistics_publication.csv')
    d={m:g.set_index('pair_id').loc[order] for m,g in raw.groupby("mode")}
    assert len(raw)==32 and all(len(f)==8 for f in d.values())
    h=d['henry_full'][signed]; off=d['henry_chargeoff'][signed]
    for m in modes:
        assert d[m][signed].abs().sort_values(ascending=False).index.tolist()==['A1','A3','B1','A4','C1','A2','C2','B2']
    fig=plt.figure(figsize=(7.85,5.75))
    a=fig.add_axes([.19,.114,.345,.789])
    b=fig.add_axes([.64,.594,.345,.31])
    c=fig.add_axes([.64,.114,.345,.31])
    frame(a,'Magnitude of the uptake gap')
    a.set_yticks(y,[f'{i}   {s}' for i,s in zip(order,labels)])
    a.set_ylim(7.5,-.58)
    a.set_xlim(-.026,1.86)
    for i,(m,col,mark,lab) in enumerate(zip(modes,[blue,teal,amber],'os^',['Henry','0.1 bar','1 bar'])):
        g=d[m]
        v=g.absolute_log2_contrast
        a.errorbar(v,y+(i-1)*.201,xerr=[v-g.absolute_log2_ci_low,g.absolute_log2_ci_high-v],color=col,fmt=mark,ms=4,capsize=1.9,lw=1,markeredgewidth=.75,label=lab)
        if i:
            r=h.corr(g[signed])
            b.scatter(h,g[signed],marker=mark,s=23,facecolors='none',edgecolors=col,lw=1,label=f'{lab}   r = {r:.3f}',zorder=3)
    a.set_xlabel(r'Absolute $\log_2(A/B)$',fontsize=9)
    a.legend(loc='lower right',frameon=False,fontsize=8)
    a.set_xticks([0,.5,1,1.5])
    frame(b,'Henry and finite-pressure uptake','both')
    b.plot([-.32,1.8],[-.32,1.8],ls='--',c='#8193A6',lw=.8)
    b.set(xlim=(-.32,1.8),ylim=(-.32,1.8),xticks=[0,.5,1,1.5],yticks=[0,.5,1,1.5])
    b.set_xlabel(r'Henry $\log_2(A/B)$',fontsize=9)
    b.set_ylabel(r'GCMC $\log_2(A/B)$',fontsize=9)
    b.legend(loc='upper left',frameon=False,fontsize=8,handletextpad=.2)
    charges(c,h,off)
    for lab,x,t in [('A',.011,.933),('B',.558,.933),('C',.558,.453)]:
        fig.text(x,t,lab,fontsize=12,weight='bold')
    fig.savefig('outputs/Figure_06.pdf')
    plt.close(fig)
    fig,aa=plt.subplots(2,2,figsize=(8.1,6.45))
    fig.subplots_adjust(left=.095,right=.986,bottom=.08,top=.909,wspace=.31,hspace=.49)
    a,b,c,e=aa.flat
    a.set_title('Signed adsorption contrast',loc='left',size=10,weight='bold',pad=9)
    z=np.stack([d[m][signed] for m in ['henry_full','henry_chargeoff',*modes[1:]]],axis=1)
    cmap=LinearSegmentedColormap.from_list('signed',[amber,'#FFFFFF',blue])
    a.invert_yaxis()
    a.pcolormesh(np.arange(5)-.5,np.arange(9)-.5,z,cmap=cmap,edgecolors='face',linewidth=.15,vmin=-1.85,vmax=1.85)
    for i in range(8):
        for j in range(4):
            a.text(j,i,f'{z[i,j]:.3f}',ha='center',va='center',fontsize=8.3,color='white' if abs(z[i,j])>1.17 else ink)
    a.set_yticks(y,order)
    a.set_xticks(range(4),['Henry\nfull','Henry\noff','0.1 bar','1 bar'])
    a.tick_params(length=0,pad=4)
    charges(b,h,off)
    for ax,m,title in [(c,modes[1],'0.1 bar'),(e,modes[2],'1 bar')]:
        frame(ax,'Interaction energy at '+title,'y')
        for k,(term,lab,col) in enumerate([('vdw','van der Waals',blue),('coulomb','Coulomb',amber),('total','Total',teal)]):
            ax.bar(y+(k-1)*.245,d[m]['delta_'+term+'_energy_B_minus_A_K_per_CO2'],width=.227,label=lab,color=col)
        ax.axhline(0,lw=.7,c=ink)
        ax.set_ylim(-215,885)
        ax.set_xticks(y,order)
        ax.set_ylabel(r'$B-A$  (K per $\mathrm{CO_2}$)',fontsize=9)
    for lab,x,t in [('A',.017,.932),('B',.536,.932),('C',.017,.438),('D',.536,.438)]:
        fig.text(x,t,lab,fontsize=12,weight='bold')
    fig.legend(*c.get_legend_handles_labels(),loc='lower center',ncol=3,fontsize=8.6,frameon=False)
    fig.savefig('outputs/Figure_S06.pdf')
    plt.close(fig)
