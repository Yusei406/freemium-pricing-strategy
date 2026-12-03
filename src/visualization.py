"""Publication-size plots; observed, estimated and scenario outputs separated."""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.revenue import revenue_ratio

LABELS={'ln_users':'Daily users','ln_purchases':'Purchases per user','ln_videos':'Rewarded videos per user'}
COLORS=['#167d9a','#e29935','#6853a0']


def make_figures(d,p,joint,replication,main,curves,event,robust,models,cfg,output):
    out=output/'figures';out.mkdir(exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
        'axes.spines.right':False,'axes.titleweight':'bold','savefig.dpi':180})
    def save(fig,name,note):
        fig.text(.015,.012,note,fontsize=8,color='#444444',va='bottom')
        fig.tight_layout(rect=[0,.075,1,.96]);fig.savefig(out/f'{name}.png');fig.savefig(out/f'{name}.pdf');plt.close(fig)
    fig,axs=plt.subplots(1,3,figsize=(13,4))
    for ax,(col,label) in zip(axs,[('norm_users','Users'),('norm_purch_users','Purchases / user'),('norm_videos','Videos / user')]):
        for platform,color in [('ios',COLORS[0]),('android',COLORS[1])]:
            z=d[d.platform==platform].groupby('event_time')[col].mean().rolling(7,center=True,min_periods=7).mean()
            ax.plot(z.index,z,color=color,label=platform)
        ax.axvline(0,color='grey',ls='--',lw=1);ax.set(title=label,xlabel='Days from price change',ylabel='Mean normalized index')
    axs[0].legend();fig.suptitle('Observed behavior: 7-day moving averages',fontsize=15)
    save(fig,'01_observed_behavior','Source: ICPSR E186201V1. Equal observed-cell means; changing purchase coverage. Smoothing is for display only.\nNormalization removes scale. W4 drives large early video indices; these are not absolute counts.')
    fig,ax=plt.subplots(figsize=(8,4))
    z=replication[(replication.game=='ALL')&replication.code_specification]
    for i,y in enumerate(LABELS):
        r=z[z.outcome==y].iloc[0];ax.errorbar(r.pct,i,xerr=[[r.pct-r.pct_low],[r.pct_high-r.pct]],fmt='o',color=COLORS[i],capsize=4)
    ax.set_yticks(range(3),LABELS.values());ax.axvline(0,color='grey',lw=1);ax.set_xlabel('Change, 100 × (exp(coefficient) − 1), %')
    fig.suptitle('Replication of the published pooled specification',fontsize=14)
    save(fig,'02_replication','Source: own Python replication of author Stata specification. 95% intervals: country × game clusters (30), t(29).\nOutcome-specific samples; causal interpretation requires parallel trends and no platform-specific confounding.')
    fig,axs=plt.subplots(1,3,figsize=(13,4))
    for ax,y in zip(axs,LABELS):
        for j,cohort in enumerate(['August','Sweden']):
            z=event[(event.game=='ALL')&(event.outcome==y)&(event.cohort==cohort)].sort_values('bin')
            ax.errorbar(z.bin*30+14.5+j*2,z.pct,yerr=[z.pct-z.pct_low,z.pct_high-z.pct],fmt='o-',ms=3,capsize=2,color=COLORS[j],label=cohort)
        ax.axhline(0,color='grey',lw=1);ax.axvline(0,color='grey',ls='--',lw=1)
        ax.set(title=LABELS[y],xlabel='Event day (30-day bins)',ylabel='Change vs last pre-month, %')
    axs[0].legend();fig.suptitle('Timing matters: cohort-specific event studies',fontsize=15)
    save(fig,'03_event_study','Common observed iOS/Android pairs across all three outcomes. Reference: days −30 to −1.\n95% calendar-score HAC intervals, lag 14; conditional model uncertainty, not proof of causal identification.')
    fig,axs=plt.subplots(1,3,figsize=(13,4))
    for ax,y,color in zip(axs,LABELS,COLORS):
        z=main[(main.game!='ALL')&(main.outcome==y)].sort_values('game')
        ax.errorbar(z.pct,np.arange(5),xerr=[z.pct-z.pct_low,z.pct_high-z.pct],fmt='o',capsize=3,color=color)
        ax.set_yticks(range(5),z.game);ax.axvline(0,color='grey',lw=1);ax.set(title=LABELS[y],xlabel='Estimated change, %')
    fig.suptitle('Responses differ across five games',fontsize=15)
    save(fig,'04_game_effects','Paired log-gap model; equal total weight per country × game. Same sample for users, purchases and videos.\n95% calendar-score HAC intervals (lag 14); missing purchases restrict the estimand to observed paired days.')
    fig,axs=plt.subplots(1,2,figsize=(12,5))
    for ax,game in zip(axs,['ALL','W4']):
        z=curves[curves.game==game];ax.fill_between(z.ad_share*100,(z.lower-1)*100,(z.upper-1)*100,color=COLORS[0],alpha=.18)
        ax.plot(z.ad_share*100,(z.ratio-1)*100,color=COLORS[0],lw=2)
        ax.axhline(0,color='black',lw=1);ax.set(title='Pooled standardized scenario' if game=='ALL' else 'Game W4 scenario',xlabel='Baseline rewarded-ad revenue share, %',ylabel='Two-stream revenue change, %')
        ax.set_xlim(0,100)
    fig.suptitle('More purchases do not guarantee more revenue',fontsize=16)
    save(fig,'05_revenue_frontier','Conditional scenarios: observed-window log-response estimates, fixed-basket price proxy, constant ad yield.\nBands retain cross-outcome covariance (20,000 draws); do not cover confounding, missing-data bias or unknown prices.\nNot company revenue or profit. Mapping log responses to arithmetic revenue requires constant proportional effects.')
    fig,axs=plt.subplots(1,2,figsize=(12,4.8))
    for ax,game in zip(axs,['ALL','W4']):
        b,_=models[game];ss,aa=np.meshgrid(np.linspace(0,1,101),np.linspace(.7,1.3,101))
        rr=100*(revenue_ratio(ss,np.exp(b[0]),cfg['price_ratios'][game],np.exp(b[1]),aa,np.exp(b[2]))-1)
        vmax=max(abs(rr.min()),abs(rr.max()));im=ax.pcolormesh(ss*100,aa,rr,cmap='RdBu',vmin=-vmax,vmax=vmax,shading='auto')
        ax.contour(ss*100,aa,rr,levels=[0],colors='black',linewidths=1)
        fig.colorbar(im,ax=ax,label='Point scenario revenue change, %')
        ax.set(title=game,xlabel='Baseline rewarded-ad share, %',ylabel='Ad revenue per view multiplier')
    fig.suptitle('Price strategy depends on both revenue mix and ad yield',fontsize=14)
    save(fig,'06_strategy_map','Scenario inputs, not measured advertising prices. Black contour: zero revenue change.\nPoint estimates only; consult uncertainty bands and pretrend diagnostics before interpreting the map.')
    fig,axs=plt.subplots(2,3,figsize=(13,8))
    for ax,game in zip(axs.flat,['ALL','W1','W2','W3','W4','W5']):
        z=curves[curves.game==game];ax.fill_between(z.ad_share*100,(z.lower-1)*100,(z.upper-1)*100,color=COLORS[0],alpha=.2)
        ax.plot(z.ad_share*100,(z.ratio-1)*100,color=COLORS[0]);ax.axhline(0,color='black',lw=.8)
        ax.set(title=game,xlabel='Rewarded-ad share, %',ylabel='Revenue change, %',xlim=(0,100))
    fig.suptitle('Conditional revenue effects by game',fontsize=16)
    save(fig,'07_game_revenue','Same assumptions as Figure 05. Bands are pointwise model-based 95% ranges, not simultaneous guarantees.\nGame W2 lacks NL paired purchase observations. No cross-game scale or revenue weights are known.')
    specs=['window_30','window_60','window_90','window_120','cohort_August','cohort_Sweden','linear_gap_trend','placebo_day_minus60','omit_game_W4']
    fig,axs=plt.subplots(1,3,figsize=(14,5))
    for ax,y,color in zip(axs,LABELS,COLORS):
        z=robust[(robust.outcome==y)&robust.specification.isin(specs)].set_index('specification').loc[specs]
        ax.errorbar(z.pct,np.arange(len(specs)),xerr=[z.pct-z.pct_low,z.pct_high-z.pct],fmt='o',capsize=3,color=color)
        ax.set_yticks(range(len(specs)),specs);ax.axvline(0,color='grey');ax.set(title=LABELS[y],xlabel='Estimated change, %')
    fig.suptitle('Robustness and a pre-period placebo',fontsize=15)
    save(fig,'08_robustness','Calendar-score HAC intervals, lag 14. Window estimates change both horizon and available observations.\nThe placebo splits the untreated window at day −60. It is a diagnostic, not a second price intervention.')
    rr=pd.read_csv(output/'tables/revenue_robustness.csv')
    ar=pd.read_csv(output/'tables/arithmetic_revenue_sensitivity.csv')
    fig,ax=plt.subplots(figsize=(10,5))
    names={'window_120':'120-day log model','window_60':'60-day log model','window_30':'30-day log model','linear_gap_trend':'With linear gap trend'}
    for label,name in names.items():
        z=rr[rr.specification==label]
        ax.plot(z.ad_share*100,(z.ratio-1)*100,label=name,lw=2)
    z=ar[ar.game=='ALL'];ax.plot(z.ad_share*100,(z.ratio-1)*100,'--',color='#555555',label='Arithmetic total-flow sensitivity')
    ax.axhline(0,color='black',lw=1);ax.set(xlim=(0,100),xlabel='Baseline rewarded-ad revenue share, %',ylabel='Conditional two-stream revenue change, %')
    ax.legend(fontsize=9);fig.suptitle('The break-even share is sensitive to the identifying assumptions',fontsize=14)
    save(fig,'09_revenue_model_risk','All curves use the same assumed price ratio 0.895 and ad yield 1.0. Point scenarios, not causal guarantees.\nArithmetic method uses normalized total-flow products and different aggregation; horizon and trend choices change the estimand.\nPre-period differences and missing purchases prevent an unconditional pricing recommendation.')
