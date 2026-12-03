"""Synthetic cases test numerical logic; empirical outputs always use public data."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import statsmodels.formula.api as smf
from src.preprocess import load_panel, paired_panel
from src.estimation import residualize, fe_ols, paired_fit
from src.revenue import revenue_ratio, break_even, joint_draws, required_purchases
from src.diagnostics import replication_audit

ROOT=Path(__file__).resolve().parents[1]


@pytest.mark.parametrize('s',[0,.1,.5,1])
def test_identity_and_direct_accounting(s):
    assert revenue_ratio(s)==1
    u,p,q,a,v=1.03,.9,1.2,.97,.95
    # Starting revenue 200: IAP 200*(1-s), reward ads 200*s.
    direct=(u*p*q*200*(1-s)+u*a*v*200*s)/200
    assert revenue_ratio(s,u,p,q,a,v)==pytest.approx(direct)


@pytest.mark.parametrize('args,kind,root',[
    ({'p':.9,'q':1.3,'v':.9},'gain_below',.17/.27),
    ({'p':.9,'q':1.,'v':1.1},'gain_above',.5),
    ({'u':1.1},'gain_all',None),({'u':.9},'loss_all',None),
    ({},'flat_break_even',None),({'q':1.2,'v':1},'gain_below',1.),
    ({'q':1.,'v':.8},'gain_below',0.)])
def test_break_even_branches(args,kind,root):
    out=break_even(**args);assert out['classification']==kind
    if root is None:assert out['share'] is None
    else:
        assert out['share']==pytest.approx(root)
        assert revenue_ratio(out['share'],**args)==pytest.approx(1.)


@pytest.mark.parametrize('bad',[{'s':1.1},{'s':-.1},{'s':.5,'p':-1},{'s':.5,'q':np.nan}])
def test_invalid_revenue(bad):
    with pytest.raises(ValueError):revenue_ratio(**bad)


def test_covariance_is_preserved():
    # Perfectly correlated shocks must remain identical, not independent.
    x=joint_draws([0,0],np.ones((2,2)),1000,np.random.default_rng(7))
    np.testing.assert_allclose(x[:,0],x[:,1],atol=1e-12)
    with pytest.raises(ValueError):joint_draws([0,0],[[1,2],[2,1]],10,np.random.default_rng(7))


def test_fwl_against_explicit_dummy_ols():
    rng=np.random.default_rng(42)
    d=pd.DataFrame({'g':np.repeat(np.arange(8),30),'time':np.tile(np.arange(30),8)})
    d['x']=rng.normal(size=len(d));d['y']=.3*d.x+d.g/4+np.sin(d.time)+rng.normal(size=len(d))
    d=d.drop(index=[1,5,31,97,101])
    explicit=smf.ols('y~x+C(g)+C(time)',data=d).fit()
    for cov in ['iid','HC1']:
        r=fe_ols(d,'y',['x'],['g','time'],cov).iloc[0]
        oracle=explicit if cov=='iid' else smf.ols('y~x+C(g)+C(time)',data=d).fit(cov_type='HC1')
        assert r.beta==pytest.approx(oracle.params['x'],abs=1e-10)
        assert r.se==pytest.approx(oracle.bse['x'],abs=1e-10)


def test_singleton_removal():
    d=pd.DataFrame({'g':['a','a','a','b','b','b','c'],'t':[1,2,3,1,2,3,4],
                    'x':[0.,1.,2.,0.,2.,1.,1.],'y':[1.,3.,4.,2.,5.,3.,9.]})
    r=fe_ols(d,'y',['x'],['g','t'])
    assert r.n.iloc[0]==6
    assert np.isfinite(r.se.iloc[0])


def test_event_dates_and_common_sample_real_release():
    cfg=json.loads((ROOT/'configs/analysis.json').read_text())
    d=load_panel(ROOT/'data/processed/panel.csv',cfg)
    for country,date in cfg['event_dates'].items():
        z=d[d.country==country]
        assert z.loc[z.post==1,'dt'].min()==pd.Timestamp(date)
        assert set(z.event_time)==set(range(-120,120))
    assert d.norm_purch_users.isna().sum()==1745
    assert len(paired_panel(d).dropna())==5933
    wrong=cfg.copy();wrong['event_dates']=dict(cfg['event_dates'],GB='2021-08-08')
    with pytest.raises(ValueError):load_panel(ROOT/'data/processed/panel.csv',wrong)


def test_pair_effect_and_normalization_invariance():
    rng=np.random.default_rng(3)
    rows=[]
    for j in range(4):
        for t in range(40):
            rows.append({'pair':str(j),'country':str(j),'dt':pd.Timestamp('2021-01-01')+pd.Timedelta(t,'D'),
                         'post':int(t>=20),'y':j+.2*(t>=20)+rng.normal(scale=.01)})
    d=pd.DataFrame(rows); table,b,cov=paired_fit(d,['y'])
    oracle=smf.ols('y~post+C(pair)',d).fit()
    assert b[0,0]==pytest.approx(oracle.params['post'],abs=1e-10)
    changed=d.copy();changed.y+=changed.pair.astype(float)*100
    _,new,_=paired_fit(changed,['y'])
    np.testing.assert_allclose(b,new,atol=1e-12)
    assert np.linalg.eigvalsh(cov).min()>=-1e-12


def test_exp_conversion_and_replicated_targets():
    assert np.expm1(np.log(1.1))==pytest.approx(.1)
    r=pd.read_csv(ROOT/'results/tables/replication.csv')
    r=r[r.code_specification]
    assert len(r)==18
    assert (r.n==r.paper_n).all()
    assert (abs(r.beta-r.paper_beta)<.0005).all()


@pytest.mark.parametrize('args,expected',[
    ({'s':0.,'p':.8},1.25),
    ({'s':.5,'p':.9,'v':.8},4/3),
    ({'s':1.,'v':.8},np.inf),
    ({'s':1.},0.),
    ({'s':.8,'v':1.5},0.),
    ({'s':.5,'u':0.},np.inf),
    ({'s':.1,'p':0.,'v':5.},np.inf),
    ({'s':.8,'p':0.,'v':2.},0.)])
def test_purchase_requirement_endpoints(args,expected):
    assert required_purchases(**args)==pytest.approx(expected)


def test_purchase_requirement_closes_actual_accounting_gap():
    shares=np.array([0.,.25,.5,.75])
    q=required_purchases(shares,u=.98,p=.9,a=.95,v=.94)
    np.testing.assert_allclose(revenue_ratio(shares,.98,.9,q,.95,.94),1.)
    assert (revenue_ratio(shares,.98,.9,q-.01,.95,.94)<1).all()
    with pytest.raises(ValueError):required_purchases(1.1)


def test_paper_note_purchase_standard_errors_match():
    r=replication_audit(pd.read_csv(ROOT/'results/tables/replication.csv'))
    assert len(r)==18
    assert r.coefficient_matches_printed.all() and r.sample_matches.all()
    assert r.loc[r.outcome=='ln_purchases','paper_note_se_matches_printed'].all()
    # Report remaining differences rather than silently relabeling them matches.
    assert not r.loc[(r.game!='ALL')&(r.outcome=='ln_users'),
                     'paper_note_se_matches_printed'].any()


def test_unit_normalization_can_change_restricted_model_standard_errors():
    # Synthetic mechanism check, NOT reconstructed company levels.
    rng=np.random.default_rng(2026)
    d=pd.MultiIndex.from_product([range(6),range(80),[0,1]],
        names=['country','date','apple']).to_frame(index=False)
    d['unit']=d.country.astype(str)+'_'+d.apple.astype(str)
    d['treat']=d.apple*(d.date>=40)
    d['y']=.15*d.treat+np.sin(d.date/10)+rng.normal(0,.05,len(d))
    shifted=d.copy();shifted.y+=.6*shifted.country*shifted.apple
    for cov in ['iid','HC1']:
        a=fe_ols(d,'y',['apple','treat'],['country','date'],cov).iloc[1]
        b=fe_ols(shifted,'y',['apple','treat'],['country','date'],cov).iloc[1]
        assert b.beta==pytest.approx(a.beta,abs=1e-10)
        assert b.se>3*a.se
        a=fe_ols(d,'y',['treat'],['unit','date'],cov).iloc[0]
        b=fe_ols(shifted,'y',['treat'],['unit','date'],cov).iloc[0]
        assert b.beta==pytest.approx(a.beta,abs=1e-10)
        assert b.se==pytest.approx(a.se,abs=1e-10)
