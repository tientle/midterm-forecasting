"""Historical EDA only. Fixed bins and descriptive intervals do not train a model."""
import json
from analysis_common import *

def main():
    style();d=historical_data();out=ROOT/'outputs/eda';out.mkdir(parents=True,exist_ok=True)
    summary=d.groupby('split')[[*CORE,'democratic_win']].describe()
    summary.columns=['_'.join(c) for c in summary.columns]
    summary.to_csv(out/'descriptive_statistics.csv')
    cycle=grouped_rates(d,['election_year','split']);cycle.to_csv(out/'cycle_class_balance.csv',index=False)
    d['incumbency']=np.select([d.democratic_incumbent_running.eq(1),d.republican_incumbent_running.eq(1)],['Democratic incumbent','Republican incumbent'],default='Neither major-party incumbent')
    inc=grouped_rates(d,['incumbency']);inc.to_csv(out/'incumbency_outcomes.csv',index=False)
    d['lean_bin']=pd.cut(d.previous_presidential_margin,[-60,-20,-10,0,10,20,60],right=True)
    lean=grouped_rates(d,['lean_bin']);lean.to_csv(out/'partisan_lean_outcomes.csv',index=False)
    context=grouped_rates(d,['president_democrat','is_midterm'])
    context['national_cycles']=[d[(d.president_democrat==r.president_democrat)&(d.is_midterm==r.is_midterm)].election_year.nunique() for r in context.itertuples()]
    context.to_csv(out/'national_context_outcomes.csv',index=False)
    corr=d[CORE].corr();corr.index.name='feature';corr.to_csv(out/'predictor_correlations.csv')
    continuous=d.groupby('democratic_win')[['previous_presidential_margin','unemployment_rate_change']].agg(['size','mean','median','min','max'])
    continuous.columns=['_'.join(c) for c in continuous.columns]
    continuous.to_csv(out/'continuous_features_by_outcome.csv')

    fig,axes=plt.subplots(1,2,figsize=(11.2,4.4),layout='constrained')
    bins=np.arange(-60,61,10)
    for y,label,color in [(0,'Other candidate wins',OTHER),(1,'Democrat wins',DEM)]:
        axes[0].hist(d.loc[d.democratic_win==y,'previous_presidential_margin'],bins=bins,alpha=.65,color=color,label=label)
    axes[0].axvline(0,color=MUTED,lw=1);axes[0].set(xlabel='Previous presidential Democratic two-party margin (pp)',ylabel='Historical Senate races',title='Partisan lean separates many outcomes')
    axes[0].legend(frameon=False,fontsize=9)
    x=np.arange(len(lean));rate=lean.democratic_win_rate.to_numpy()
    axes[1].errorbar(x,rate,yerr=[rate-lean.wilson_lower,lean.wilson_upper-rate],fmt='o',color=DEM,capsize=4)
    for i,r in enumerate(lean.itertuples()):axes[1].text(i,min(1.10,r.wilson_upper+.055),f'n={r.n}',ha='center',fontsize=9)
    axes[1].set(xticks=x,xticklabels=['≤−20','−20 to −10','−10 to 0','0 to 10','10 to 20','>20'],ylim=(-.04,1.15),xlabel='Previous presidential Democratic margin bin (pp)',ylabel='Democratic Senate win rate',title='Lean is informative, but not deterministic')
    axes[1].tick_params(axis='x',labelrotation=24);axes[1].axhline(.5,color=MUTED,lw=.8,ls=':')
    fig.suptitle('Historical partisan lean and Senate outcomes · 2010–2024 · n=241',fontsize=13)
    fig.supxlabel('Descriptive training + validation data only. Intervals are binomial Wilson 95%; shared cycle/state dependence is not modeled.',fontsize=8,color=MUTED)
    save_figure(fig,'01_historical_partisan_lean')

    fig,axes=plt.subplots(1,2,figsize=(11.2,4.4),layout='constrained')
    order=['Democratic incumbent','Neither major-party incumbent','Republican incumbent']
    tab=inc.set_index('incumbency').loc[order];p=tab.democratic_win_rate.to_numpy()
    axes[0].bar(np.arange(3),p,color=[DEM,'#7b8792',OTHER],width=.6,alpha=.88)
    axes[0].errorbar(np.arange(3),p,yerr=[p-tab.wilson_lower,tab.wilson_upper-p],fmt='none',ecolor=INK,capsize=4)
    for i,r in enumerate(tab.itertuples()):axes[0].text(i,r.wilson_upper+.04,f'{r.democratic_wins}/{r.n}',ha='center')
    axes[0].set(xticks=np.arange(3),xticklabels=['Democratic\nincumbent','Neither major-party\nincumbent','Republican\nincumbent'],ylim=(0,1.12),ylabel='Democratic Senate win rate',title='Incumbency also reflects who holds the seat')
    rng=np.random.default_rng(598)
    for y,color in [(0,OTHER),(1,DEM)]:
        values=d.loc[d.democratic_win==y,'unemployment_rate_change'].to_numpy()
        axes[1].scatter(y+rng.uniform(-.16,.16,len(values)),values,s=18,color=color,alpha=.5,edgecolors='none')
        axes[1].plot([y-.21,y+.21],[np.median(values)]*2,color=INK,lw=2)
    axes[1].axhline(0,color=MUTED,lw=.8,ls=':');axes[1].set(xticks=[0,1],xticklabels=['Other candidate wins','Democrat wins'],ylabel='Year-over-year unemployment rate change (pp)',title='Unemployment overlaps heavily across outcomes')
    fig.suptitle('Political and economic fundamentals · historical data only',fontsize=13)
    fig.supxlabel('Incumbency rates are unadjusted associations (Wilson intervals), not causal effects. Unemployment lines show medians; 2020 is retained.',fontsize=8,color=MUTED)
    save_figure(fig,'02_historical_fundamentals')

    fig,axes=plt.subplots(1,2,figsize=(11.2,4.6),layout='constrained')
    x=np.arange(len(cycle));wins=cycle.democratic_wins.to_numpy();n=cycle.n.to_numpy()
    axes[0].bar(x,wins,color=DEM,label='Democratic win');axes[0].bar(x,n-wins,bottom=wins,color=OTHER,label='Other win')
    axes[0].axvline(5.5,color=MUTED,ls='--',lw=1)
    for i,total in enumerate(n):axes[0].text(i,total+.5,str(total),ha='center',fontsize=9)
    axes[0].set(xticks=x,xticklabels=cycle.election_year,ylim=(0,38),ylabel='Eligible Senate races',title='Seat maps and class balance change by cycle')
    axes[0].tick_params(axis='x',labelrotation=35);axes[0].legend(frameon=False,fontsize=8,loc='upper left');axes[0].text(6.5,36.3,'Validation',ha='center',fontsize=9,color=MUTED)
    labels=[]
    for r in context.itertuples():labels.append(('D' if r.president_democrat else 'R')+' president\n'+('Midterm' if r.is_midterm else 'Presidential'))
    p=context.democratic_win_rate.to_numpy()
    axes[1].bar(np.arange(4),p,color=['#879aaa','#365f7b','#9e8b72','#665541'],alpha=.9)
    axes[1].errorbar(np.arange(4),p,yerr=[p-context.wilson_lower,context.wilson_upper-p],fmt='none',ecolor=INK,capsize=4)
    for i,r in enumerate(context.itertuples()):axes[1].text(i,r.wilson_upper+.035,f'n={r.n}\n{r.national_cycles} cycle'+('s' if r.national_cycles!=1 else ''),ha='center',fontsize=9)
    axes[1].set(xticks=np.arange(4),xticklabels=labels,ylim=(0,1.08),ylabel='Democratic Senate win rate',title='National context has few independent cycles')
    fig.suptitle('Election timing is part of the analytical framework · 2010–2024',fontsize=13)
    fig.supxlabel('Presidential versus midterm comparisons are descriptive, with different states and incumbents in each group. No 2026 data.',fontsize=8,color=MUTED)
    save_figure(fig,'03_historical_cycles')

    labels=['Prior presidential\nD margin','D incumbent\nrunning','R incumbent\nrunning','Democratic\npresident','Midterm','Unemployment\nchange']
    fig,ax=plt.subplots(figsize=(8.7,6.7),layout='constrained')
    im=ax.imshow(corr,cmap='BrBG',vmin=-1,vmax=1)
    for i in range(6):
        for j in range(6):ax.text(j,i,f'{corr.iloc[i,j]:.2f}',ha='center',va='center',color='white' if abs(corr.iloc[i,j])>.65 else INK)
    ax.set(xticks=np.arange(6),yticks=np.arange(6),xticklabels=labels,yticklabels=labels,title='Predictors share information · historical Pearson correlations')
    ax.tick_params(axis='x',labelrotation=30);fig.colorbar(im,ax=ax,shrink=.75,label='Pearson correlation')
    fig.supxlabel('2010–2024 only · n=241. Negative incumbent-indicator correlation partly follows from mutual exclusivity; it is not a reason to merge them.',fontsize=8,color=MUTED)
    save_figure(fig,'04_historical_correlations')
    result={'n':len(d),'n_training':int((d.split=='train').sum()),'n_validation':int((d.split=='validation').sum()),
       'democratic_wins':int(d.democratic_win.sum()),'by_cycle':cycle.to_dict(orient='records'),
       'incumbency':inc.to_dict(orient='records'),'context':context.to_dict(orient='records'),
       'previous_margin_quantiles':{str(k):float(v) for k,v in d.previous_presidential_margin.quantile([0,.25,.5,.75,1]).items()},
       'max_absolute_off_diagonal_correlation':float(np.max(np.abs(corr.to_numpy()-np.eye(6)))),'test_data_used':False}
    (out/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
