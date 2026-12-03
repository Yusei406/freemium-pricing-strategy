"""Fixed-effect OLS and calendar-score HAC; no imputation or smoothing."""
import numpy as np
import pandas as pd
from scipy import stats


def residualize(values, groups, tol=1e-11, max_iter=10000):
    a = np.asarray(values, dtype=float).copy()
    if a.ndim == 1:
        a = a[:, None]
    codes = [pd.factorize(g, sort=True)[0] for g in groups]
    for _ in range(max_iter):
        before = a.copy()
        for c in codes:
            sums = np.zeros((c.max()+1, a.shape[1]))
            np.add.at(sums, c, a)
            a -= (sums / np.bincount(c)[:, None])[c]
        if np.max(np.abs(a-before)) < tol:
            return a
    raise RuntimeError('Fixed-effect projection did not converge')


def fe_ols(df, outcome, regressors, effects, covariance='iid', cluster=None):
    d = df.dropna(subset=[outcome]+regressors+effects).copy()
    while True:
        singleton = np.zeros(len(d), dtype=bool)
        for c in effects:
            singleton |= (d.groupby(c, observed=True)[c].transform('size') == 1).to_numpy()
        if not singleton.any():
            break
        d = d.loc[~singleton].copy()
    a = residualize(d[[outcome]+regressors], [d[c] for c in effects])
    y, x = a[:, 0], a[:, 1:]
    if np.linalg.matrix_rank(x) < x.shape[1]:
        raise ValueError('Regressor absorbed or rank deficient')
    b = np.linalg.lstsq(x, y, rcond=None)[0]
    e = y-x@b
    bread = np.linalg.inv(x.T@x)
    # Connected two-way FE designs used by replication; validated separately.
    rank_fe = sum(d[c].nunique() for c in effects)-(len(effects)-1)
    k = x.shape[1]+rank_fe
    n = len(y)
    scores = x*e[:, None]
    dof = n-k
    if dof <= 0:
        raise ValueError('No residual degrees of freedom')
    if covariance == 'iid':
        cov = bread*(e@e)/dof
    elif covariance == 'HC1':
        cov = bread@(scores.T@scores)@bread*n/dof
    elif covariance == 'cluster':
        c = pd.factorize(d[cluster])[0]
        g = c.max()+1
        agg = np.zeros((g, x.shape[1])); np.add.at(agg, c, scores)
        # reghdfe does not count FE nested in the clustering variable twice.
        nested = sum(d[z].nunique() for z in effects
                     if d.groupby(z, observed=True)[cluster].nunique().max() == 1)
        adjusted_k = k-nested+(1 if nested else 0)
        cov = bread@(agg.T@agg)@bread*(g/(g-1))*((n-1)/(n-adjusted_k))
        dof = g-1
    else:
        raise ValueError(covariance)
    se = np.sqrt(np.maximum(np.diag(cov), 0))
    crit = stats.t.ppf(.975, dof)
    return pd.DataFrame({'term':regressors,'beta':b,'se':se,
        'ci_low':b-crit*se,'ci_high':b+crit*se,
        'pvalue':2*stats.t.sf(np.abs(b/se),dof),
        'n':n,'df_resid':dof,'covariance':covariance,
        'pct':100*np.expm1(b), 'pct_low':100*np.expm1(b-crit*se),
        'pct_high':100*np.expm1(b+crit*se)})


def paired_fit(df, outcomes, regressors=('post',), lag=14, covariance='calendar_hac'):
    """Within-pair WLS; each country/game receives equal total weight.

    Scores are summed on actual calendar dates before HAC, retaining common
    shocks across markets and all cross-outcome covariance. Intervals are
    conditional time-series approximations, not randomization inference.
    """
    d = df.dropna(subset=list(outcomes)+list(regressors)).copy()
    cols = list(regressors)+list(outcomes)
    a = residualize(d[cols], [d['pair']])
    k = len(regressors); x, y = a[:, :k], a[:, k:]
    w = 1/d.groupby('pair')['pair'].transform('size').to_numpy()
    if np.linalg.matrix_rank(x) != k:
        raise ValueError('Rank deficient paired model')
    bread = np.linalg.inv(x.T@(w[:, None]*x))
    b = bread@(x.T@(w[:, None]*y))
    e = y-x@b
    # Order is regressor-major, then outcome; retain joint dependence.
    influence = np.einsum('nk,nj->nkj', (x@bread)*w[:, None], e).reshape(len(d), -1)
    if covariance == 'calendar_hac':
        dates = pd.date_range(d.dt.min(), d.dt.max())
        scores = pd.DataFrame(influence, index=d.dt).groupby(level=0).sum().reindex(dates, fill_value=0).to_numpy()
        cov = scores.T@scores
        for h in range(1, min(lag, len(scores)-1)+1):
            cross = scores[h:].T@scores[:-h]
            cov += (1-h/(lag+1))*(cross+cross.T)
        cov *= len(d)/(len(d)-d.pair.nunique()-k)
        crit = stats.norm.ppf(.975)
        reference_dist = stats.norm
    elif covariance == 'country_cluster':
        scores = pd.DataFrame(influence, index=d.country).groupby(level=0).sum().to_numpy()
        g = len(scores)
        if g < 2:
            raise ValueError('Need at least two country clusters')
        cov = scores.T@scores*g/(g-1)
        crit = stats.t.ppf(.975, g-1)
        reference_dist = stats.t(df=g-1)
    else:
        raise ValueError(covariance)
    rows=[]
    for j, reg in enumerate(regressors):
        for l, outcome in enumerate(outcomes):
            idx=j*len(outcomes)+l; se=np.sqrt(max(0,cov[idx,idx])); beta=b[j,l]
            rows.append(dict(term=reg,outcome=outcome,beta=beta,se=se,
                ci_low=beta-crit*se,ci_high=beta+crit*se,
                pvalue=2*reference_dist.sf(abs(beta/se)),
                pct=100*np.expm1(beta),pct_low=100*np.expm1(beta-crit*se),
                pct_high=100*np.expm1(beta+crit*se),n_pairs_days=len(d),
                n_cells=d.pair.nunique(),covariance=covariance,lag=lag))
    return pd.DataFrame(rows), b, cov
