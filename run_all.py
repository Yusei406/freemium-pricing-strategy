"""Rebuild audit, replication, extensions, revenue scenarios and reports."""
from pathlib import Path
import argparse
import json
import platform
import sys
import importlib.metadata
import numpy as np
import pandas as pd
from scipy import stats
from src.preprocess import load_panel, paired_panel, audit, sha256, CANONICAL
from src.estimation import fe_ols, paired_fit
from src.revenue import revenue_curve, revenue_ratio, break_even, joint_draws
from src.diagnostics import replication_audit, purchase_requirements

ROOT = Path(__file__).resolve().parent
Y = ['ln_users','ln_purchases','ln_videos']
GAMES = ['ALL','W1','W2','W3','W4','W5']


def run(data_path, output, config_path):
    cfg = json.loads(config_path.read_text())
    output.mkdir(parents=True,exist_ok=True)
    tables=output/'tables'; tables.mkdir(exist_ok=True)
    d=load_panel(data_path,cfg)
    quality=audit(d,tables)
    canonical=ROOT/'data/processed/panel.csv'
    canonical.parent.mkdir(parents=True,exist_ok=True)
    if Path(data_path).resolve()!=canonical.resolve():
        d[CANONICAL].to_csv(canonical,index=False,float_format='%.17g')
    (output/'audit.json').write_text(json.dumps(quality,indent=2))
    missing=(d.assign(missing=d.norm_purch_users.isna().astype(float)))
    miss=fe_ols(missing,'missing',['apple','postxapple'],['pair','dt'],'cluster','pair')
    miss.to_csv(tables/'missingness_did.csv',index=False)
    # Published rounded numbers are reference targets, never estimation inputs.
    refs={
        'ln_purchases':([.158,.169,.161,-.073,.381,.104],[.067,.034,.046,.048,.026,.028],[12655,2771,2067,2060,2877,2860]),
        'ln_users':([-.015,-.013,-.040,-.006,.030,-.046],[.012,.019,.026,.016,.025,.023],[14400]+[2880]*5),
        'ln_videos':([-.050,-.093,.080,-.014,-.184,-.037],[.029,.005,.019,.004,.016,.004],[14400]+[2880]*5)}
    replicas=[]
    for outcome in Y:
        for j,game in enumerate(GAMES):
            sub=d if game=='ALL' else d[d.game==game]
            for covariance in (['cluster'] if game=='ALL' else ['iid','HC1']):
                t=fe_ols(sub,outcome,['apple','postxapple'],['pair','dt'],covariance,'pair')
                r=t[t.term=='postxapple'].copy();r['outcome']=outcome;r['game']=game
                r['paper_beta']=refs[outcome][0][j];r['paper_se']=refs[outcome][1][j];r['paper_n']=refs[outcome][2][j]
                r['beta_minus_paper']=r.beta-r.paper_beta
                r['code_specification']=covariance!='HC1'
                replicas.append(r)
    replication=pd.concat(replicas,ignore_index=True)
    replication.to_csv(tables/'replication.csv',index=False)
    replication_audit(replication).to_csv(tables/'replication_audit.csv',index=False)
    elasticities=replication[replication.code_specification].copy()
    elasticities['price_ratio']=elasticities.game.map(cfg['price_ratios'])
    elasticities['paper_style_beta_over_price_change']=elasticities.beta/(elasticities.price_ratio-1)
    elasticities['log_arc_beta_over_log_price']=elasticities.beta/np.log(elasticities.price_ratio)
    elasticities.to_csv(tables/'elasticity_sensitivity.csv',index=False)
    p=paired_panel(d)
    joint=p.dropna(subset=Y).copy()
    quality['common_pair_days']=len(joint);quality['common_cells']=joint.pair.nunique()
    quality['absent_common_cells']=sorted(set(p.pair)-set(joint.pair))
    (output/'audit.json').write_text(json.dumps(quality,indent=2))
    main=[]; curves=[]; breaks=[]; models={}; rng=np.random.default_rng(cfg['seed'])
    for game in GAMES:
        z=joint if game=='ALL' else joint[joint.game==game]
        t,b,cov=paired_fit(z,Y,lag=cfg['hac_lag']);t['game']=game;main.append(t)
        models[game]=(b[0],cov)
        s,r,lo,hi,draws,be=revenue_curve(b[0],cov,cfg['price_ratios'][game],cfg['simulation_draws'],rng)
        curves.append(pd.DataFrame(dict(game=game,ad_share=s,ratio=r,lower=lo,upper=hi,
                                       classification=np.where(lo>1,'gain',np.where(hi<1,'loss','uncertain')))))
        # Do not report a conditional quantile as a reliable threshold interval.
        factors=np.exp(joint_draws(b[0],cov,cfg['simulation_draws'],rng))
        draw_be=[break_even(u=x[0],q=x[1],v=x[2],p=cfg['price_ratios'][game]) for x in factors]
        valid=[x['share'] for x in draw_be if x['share'] is not None]
        counts=pd.Series([x['classification'] for x in draw_be]).value_counts(normalize=True)
        breaks.append(dict(game=game,price_ratio=cfg['price_ratios'][game],**be,
            root_draw_fraction=len(valid)/len(draw_be),
            conditional_root_p025=float(np.quantile(valid,.025)) if valid else None,
            conditional_root_p975=float(np.quantile(valid,.975)) if valid else None,
            gain_all_fraction=counts.get('gain_all',0.),loss_all_fraction=counts.get('loss_all',0.)))
    main=pd.concat(main,ignore_index=True);main.to_csv(tables/'paired_effects.csv',index=False)
    curves=pd.concat(curves,ignore_index=True);curves.to_csv(tables/'revenue_curves.csv',index=False)
    pd.DataFrame(breaks).to_csv(tables/'break_even.csv',index=False)
    purchase_requirements(models,cfg['price_ratios']).to_csv(tables/'purchase_requirements.csv',index=False)
    # Event study: nonoverlapping 30-day bins, last pre-month omitted.
    event=[]; pretests=[]; period_revenue=[]; cumulative=[]
    for cohort in ['ALL','August','Sweden']:
        for game in GAMES:
            z=joint.copy()
            if cohort!='ALL': z=z[z.cohort==cohort].copy()
            if game!='ALL': z=z[z.game==game].copy()
            bins=list(range(-4,4)); terms=[]
            for b in bins:
                if b==-1:continue
                term=f'bin_{b}';z[term]=((z.event_time//30)==b).astype(float);terms.append(term)
            t,b,cov=paired_fit(z,Y,terms,lag=cfg['hac_lag']);t['cohort']=cohort;t['game']=game
            t['bin']=t.term.str.replace('bin_','').astype(int);event.append(t)
            for j,y in enumerate(Y):
                idx=np.array([r*3+j for r in range(3)])
                vec=b[:3,j];v=cov[np.ix_(idx,idx)];rank=np.linalg.matrix_rank(v)
                w=float(vec@np.linalg.pinv(v)@vec)
                pretests.append(dict(cohort=cohort,game=game,outcome=y,wald=w,df=rank,pvalue=stats.chi2.sf(w,rank)))
            if cohort=='ALL':
                draw_b=joint_draws(b.ravel(),cov,cfg['simulation_draws'],rng).reshape(-1,len(terms),3)
                for share in [0,.25,.5,.75,1]:
                    point=[];sim=[]
                    for month in range(4):
                        j=terms.index(f'bin_{month}');u,q,v=np.exp(b[j]);f=np.exp(draw_b[:,j,:])
                        point.append(float(revenue_ratio(share,u,cfg['price_ratios'][game],q,1,v)))
                        sim.append(revenue_ratio(share,f[:,0],cfg['price_ratios'][game],f[:,1],1,f[:,2]))
                    lo,hi=np.quantile(np.mean(sim,axis=0),[.025,.975])
                    cumulative.append(dict(game=game,ad_share=share,ratio=np.mean(point),lower=lo,upper=hi,
                        assumption='equal counterfactual daily revenue and constant ad share across 120 days'))
                for month in range(4):
                    j=terms.index(f'bin_{month}');idx=np.arange(3*j,3*j+3)
                    s,r,lo,hi,_,be=revenue_curve(b[j],cov[np.ix_(idx,idx)],cfg['price_ratios'][game],cfg['simulation_draws'],rng)
                    for share in [0,.25,.5,.75,1]:
                        pos=int(share*100)
                        period_revenue.append(dict(game=game,days_start=month*30,days_end=month*30+29,
                            reference='days -30 to -1',ad_share=share,ratio=r[pos],lower=lo[pos],upper=hi[pos]))
    event=pd.concat(event,ignore_index=True);event.to_csv(tables/'event_study.csv',index=False)
    pd.DataFrame(pretests).to_csv(tables/'pretrend_tests.csv',index=False)
    pd.DataFrame(period_revenue).to_csv(tables/'period_revenue.csv',index=False)
    pd.DataFrame(cumulative).to_csv(tables/'cumulative_revenue_scenario.csv',index=False)
    country=[]
    for name in sorted(joint.country.unique()):
        t,_,_=paired_fit(joint[joint.country==name],Y,lag=cfg['hac_lag']);t['country']=name;country.append(t)
    pd.concat(country,ignore_index=True).to_csv(tables/'country_effects.csv',index=False)
    # Substantive sensitivities on common samples unless explicitly indicated.
    robust=[];robust_revenue=[]
    def add(z,label,lag=14,covariance='calendar_hac',regressors=('post',)):
        t,b,cov=paired_fit(z,Y,regressors,lag=lag,covariance=covariance)
        t=t[t.term=='post'].copy();t['specification']=label;robust.append(t)
        if label in ['window_30','window_60','window_90','window_120','linear_gap_trend','cohort_August','cohort_Sweden','omit_game_W4']:
            j=list(regressors).index('post');idx=np.arange(j*3,j*3+3)
            s,r,lo,hi,_,_=revenue_curve(b[j],cov[np.ix_(idx,idx)],cfg['price_ratios']['ALL'],cfg['simulation_draws'],rng)
            robust_revenue.append(pd.DataFrame(dict(specification=label,ad_share=s,ratio=r,lower=lo,upper=hi)))
    for window in cfg['windows']:
        add(joint[joint.event_time.between(-window,window-1)],f'window_{window}')
    for lag in [7,28,56]:add(joint,f'HAC_{lag}',lag=lag)
    add(joint,'country_cluster_t',covariance='country_cluster')
    for country in sorted(joint.country.unique()): add(joint[joint.country!=country],f'omit_country_{country}')
    for game in GAMES[1:]: add(joint[joint.game!=game],f'omit_game_{game}')
    for cohort in ['August','Sweden']:add(joint[joint.cohort==cohort],f'cohort_{cohort}')
    z=joint[joint.event_time<0].copy();z['post']=(z.event_time>=-60).astype(float);add(z,'placebo_day_minus60')
    z=joint.copy();z['event_trend']=z.event_time.astype(float);add(z,'linear_gap_trend',regressors=('post','event_trend'))
    # Common treatment timing in August: a +/-60 day sample starts after ATT launch.
    add(joint[(joint.cohort=='August')&joint.event_time.between(-60,59)],'August_60_after_ATT_launch')
    z=joint.copy()
    for y in Y:z[y]=z.groupby('pair')[y].transform(lambda a:a.clip(a.quantile(.01),a.quantile(.99)))
    add(z,'winsorized_gaps_1pct')
    for y in Y:
        t,_,_=paired_fit(p.dropna(subset=[y]),[y],lag=cfg['hac_lag']);t['specification']='outcome_specific_sample';robust.append(t)
    robust=pd.concat(robust,ignore_index=True);robust.to_csv(tables/'robustness.csv',index=False)
    pd.concat(robust_revenue,ignore_index=True).to_csv(tables/'revenue_robustness.csv',index=False)
    # Arithmetic ratios of ratios of total-flow proxies; constants cancel within cells.
    # Not observed sales, and not weighted by actual revenue.
    flows=d.copy(); flows['purchases_flow']=flows.norm_users*flows.norm_purch_users
    flows['videos_flow']=flows.norm_users*flows.norm_videos
    flows=flows.merge(joint[['pair','dt']],on=['pair','dt'],how='inner',validate='many_to_one')
    means=flows.groupby(['pair','game','country','platform','post'])[['purchases_flow','videos_flow']].mean().unstack(['platform','post'])
    ar=[]
    for key,row in means.iterrows():
        values={y:(row[(y,'ios',1.)]/row[(y,'ios',0.)])/(row[(y,'android',1.)]/row[(y,'android',0.)]) for y in ['purchases_flow','videos_flow']}
        ar.append(dict(pair=key[0],game=key[1],country=key[2],**values))
    ar=pd.DataFrame(ar); ar.to_csv(tables/'arithmetic_flow_cell_effects.csv',index=False)
    ari=[]
    for game in GAMES:
        z=ar if game=='ALL' else ar[ar.game==game]
        q=z.purchases_flow.mean();v=z.videos_flow.mean()
        for s in [0,.25,.5,.75,1]:ari.append(dict(game=game,ad_share=s,ratio=(1-s)*cfg['price_ratios'][game]*q+s*v))
    pd.DataFrame(ari).to_csv(tables/'arithmetic_revenue_sensitivity.csv',index=False)
    scenarios=[]
    for game,(b,cov) in models.items():
        for p_mult in [.85,.90,.95]:
            for a in [.8,1.,1.2]:
                for s in [0,.25,.5,.75,1]:
                    scenarios.append(dict(game=game,p=p_mult,a=a,s=s,users_fixed=False,
                        ratio=float(revenue_ratio(s,np.exp(b[0]),p_mult,np.exp(b[1]),a,np.exp(b[2])))))
        for s in [0,.25,.5,.75,1]:
            scenarios.append(dict(game=game,p=cfg['price_ratios'][game],a=1.,s=s,users_fixed=True,
                ratio=float(revenue_ratio(s,1,cfg['price_ratios'][game],np.exp(b[1]),1,np.exp(b[2])))))
    pd.DataFrame(scenarios).to_csv(tables/'revenue_sensitivity.csv',index=False)
    # Fee sensitivity: s is pre-policy NET rewarded-ad share; preserve basis.
    fees=[]
    b,_=models['ALL']
    for fee_before,fee_after in [(.30,.30),(.15,.15),(.30,.15),(.15,.30)]:
        effective_p=cfg['price_ratios']['ALL']*(1-fee_after)/(1-fee_before)
        for s in [0,.25,.5,.75,1]:
            fees.append(dict(fee_before=fee_before,fee_after=fee_after,net_ad_share=s,
                effective_p=effective_p,ratio=float(revenue_ratio(s,np.exp(b[0]),effective_p,np.exp(b[1]),1,np.exp(b[2])))))
    pd.DataFrame(fees).to_csv(tables/'fee_sensitivity.csv',index=False)
    meta={'python':platform.python_version(),'packages':{p:importlib.metadata.version(p) for p in ['numpy','pandas','scipy','matplotlib']},
        'seed':cfg['seed'],'input_sha256':sha256(data_path),'canonical_sha256':sha256(canonical),
        'config_sha256':sha256(config_path),'data_doi':'10.3886/E186201V1',
        'analysis_code_sha256':{str(p.relative_to(ROOT)):sha256(p)
            for p in sorted([ROOT/'run_all.py',*(ROOT/'src').glob('*.py')])}}
    (output/'run_manifest.json').write_text(json.dumps(meta,indent=2))
    from src.visualization import make_figures
    make_figures(d,p,joint,replication,main,curves,event,robust,models,cfg,output)
    from src.reporting import make_reports
    if output.resolve()==(ROOT/'results').resolve():
        make_reports(ROOT,output)
    print(json.dumps({'quality':quality,'replication_max_abs_diff':replication.beta_minus_paper.abs().max(),
        'break_even':breaks},indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=ROOT/'data/processed/panel.csv')
    parser.add_argument('--output',type=Path,default=ROOT/'results')
    parser.add_argument('--config',type=Path,default=ROOT/'configs/analysis.json')
    args=parser.parse_args()
    if not args.data.is_file():
        sys.exit('Data missing. See data/README.md; no synthetic fallback is used.')
    run(args.data,args.output,args.config)
