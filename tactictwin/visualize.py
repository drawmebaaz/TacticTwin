"""Matplotlib tactical pitch and annotated passing options."""
from __future__ import annotations
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Arc,Rectangle
from pathlib import Path
from .spatial import pass_options


def pitch_figure(f,options=None,title=None):
    L,W=f.pitch_length,f.pitch_width
    fig,ax=plt.subplots(figsize=(12,8))
    fig.patch.set_facecolor('#071a16');ax.set_facecolor('#143e30')
    color='#f2f1e8'
    ax.plot([-L/2,L/2,L/2,-L/2,-L/2],[-W/2,-W/2,W/2,W/2,-W/2],color=color,lw=1.6)
    ax.plot([0,0],[-W/2,W/2],color=color)
    ax.add_patch(Circle((0,0),9.15,fill=False,ec=color,lw=1.4))
    ax.add_patch(Circle((0,0),0.4,fc=color))
    for side in (-1,1):
        left=(L/2-16.5) if side==1 else -L/2
        small_left=(L/2-5.5) if side==1 else -L/2
        ax.add_patch(Rectangle((left,-20.15),16.5,40.3,fill=False,edgecolor=color))
        ax.add_patch(Rectangle((small_left,-9.15),5.5,18.3,fill=False,edgecolor=color))
        ax.add_patch(Circle((side*(L/2-11),0),0.4,fc=color))
    palette={'home':'#52cafa','away':'#ffa052','unknown':'#b2b2b2'}
    for p in f.players:
        c=palette.get(p.team,palette['unknown'])
        ax.scatter(p.x,p.y,s=200,facecolors=c if p.observed else 'none',edgecolors=c if not p.observed else '#102728',linewidths=2,zorder=3)
        ax.text(p.x,p.y,p.id[-3:],ha='center',va='center',fontsize=6,fontweight='bold',color='#091b19' if p.observed else c,zorder=4)
    if f.ball:
        ax.scatter(*f.ball,s=100,color='#fff48c',edgecolors='#111',zorder=10)
    if options is None:
        options=pass_options(f)[:4]
    passer=f.player(f.possession_id)
    if passer:
        for j,o in enumerate(options[:5]):
            target=f.player(o['receiver_id'])
            if not target:continue
            ax.annotate('',xy=(target.x,target.y),xytext=(passer.x,passer.y),
                        arrowprops=dict(arrowstyle='->',color='#e4e98d',lw=max(1.,3-j*0.4),alpha=0.82))
            mx=(target.x+passer.x)/2;my=(target.y+passer.y)/2
            ax.text(mx,my,f"{o['score']:.2f}",fontsize=8,color='#101813',ha='center',
                    bbox=dict(boxstyle='round,pad=0.2',fc='#effab6',ec='none',alpha=0.9))
    ax.set_aspect('equal');ax.set_xlim(-L/2-5,L/2+5);ax.set_ylim(-W/2-4,W/2+4)
    ax.axis('off');ax.set_title(title or f"{f.match_id}  frame={f.frame}  •  {f.source} (illustrative scores)",color='white',pad=10)
    fig.tight_layout()
    return fig


def save_pitch(f,path,options=None,title=None):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    fig=pitch_figure(f,options,title);fig.savefig(path,dpi=170,facecolor=fig.get_facecolor());plt.close(fig)
    return path
