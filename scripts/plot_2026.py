from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/figures'
OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(ROOT / 'outputs/evaluation/race_comparison.csv')
m = pd.read_csv(ROOT / 'outputs/evaluation/metrics.csv').query("subset == 'all_races'")
assert len(d) == 27 and d.actual_outcome.isin([0,1]).all()
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False,'svg.fonttype':'none','xtick.major.size':0,'ytick.major.size':0,'axes.labelcolor':'#333333','text.color':'#222222'})
blue, green, gray = '#35689a', '#258276', '#9ca3af'

def finish(fig, ax, name, note):
    fig.text(.04,.025,note,fontsize=9,color='#555555',wrap=True)
    fig.tight_layout(rect=(0,.08,1,1))
    for ext in ['png','svg']:
        fig.savefig(OUT / f'{name}.{ext}',dpi=200,bbox_inches='tight',facecolor='white')
    plt.close(fig)

fig,ax=plt.subplots(figsize=(8,3.5))
vals=[d.model_A_probability.sum(),d.fundamentals_probability.sum(),d.market_probability.sum(),d.actual_outcome.sum()]
labels=['Partisan lean','Fundamentals','Polymarket','Observed labels']
ax.barh(labels,vals,color=[gray,blue,green,'#333333'],height=.55)
ax.invert_yaxis();ax.set_xlim(0,27);ax.set_xlabel('Democratic victories out of 27 races');ax.set_title('All three forecasts underestimated Democratic victories',loc='left',weight='bold',pad=15)
for i,v in enumerate(vals):ax.text(v+.35,i,f'{v:.1f}' if i<3 else str(int(v)),va='center')
finish(fig,ax,'06_expected_victories','Expected victories are sums of probabilities. Observed counts use repository labels; source verification pending.')

fig,ax=plt.subplots(figsize=(8,3.3))
vals=m.set_index('model').loc[['Model A','Model B','Polymarket'],'brier_score'].tolist()
ax.barh(labels[:3],vals,color=[gray,blue,green],height=.55);ax.invert_yaxis();ax.set_xlim(0,.25);ax.set_xlabel('Brier score (lower is better)');ax.set_title('Polymarket had the lowest probability error',loc='left',weight='bold',pad=15)
for i,v in enumerate(vals):ax.text(v+.005,i,f'{v:.4f}',va='center')
finish(fig,ax,'07_test_brier','27 eligible races. Scores are conditional on repository outcome labels.')

s=d.sort_values('brier_improvement').head(5).iloc[::-1]
fig,ax=plt.subplots(figsize=(8,4.5))
for i,(_,r) in enumerate(s.iterrows()):
    a,b=r.fundamentals_probability,r.market_probability
    ax.plot([a,b],[i,i],color='#cccccc',lw=2,zorder=1)
    ax.scatter(a,i,color=blue,s=70,zorder=2,label='Fundamentals' if i==0 else None)
    ax.scatter(b,i,color=green,s=70,zorder=2,label='Polymarket' if i==0 else None)
ax.set_yticks(range(len(s)),s.state_name.str.title());ax.set_xlim(0,1.03);ax.xaxis.set_major_formatter(PercentFormatter(1));ax.set_xlabel('Probability of Democratic victory');ax.set_title('The largest model errors relative to the market',loc='left',weight='bold',pad=15);ax.legend(loc='lower center',bbox_to_anchor=(.5,-.34),ncol=2,frameon=False);ax.grid(axis='x',alpha=.2)
finish(fig,ax,'08_forecast_gaps','Five races selected by largest relative Brier error. All five are labeled Democratic victories.')

s=d.sort_values('brier_improvement',ascending=False)
fig,ax=plt.subplots(figsize=(8,7.5));v=-s.brier_improvement
ax.barh(s.state,v,color=[green if x>0 else blue for x in v],height=.7);ax.axvline(0,color='#444444',lw=.8);ax.set_xlabel('Model B Brier error minus market Brier error');ax.set_title('A few races drove most of the market advantage',loc='left',weight='bold',pad=15);ax.grid(axis='x',alpha=.15)
finish(fig,ax,'09_race_error_contributions','Positive values favor Polymarket; negative values favor Model B. All 27 eligible races shown.')
