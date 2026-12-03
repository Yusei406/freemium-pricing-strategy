"""Conditional two-stream revenue arithmetic, not observed company sales."""
import numpy as np


def revenue_ratio(s, u=1., p=1., q=1., a=1., v=1.):
    s,u,p,q,a,v=np.broadcast_arrays(*[np.asarray(z,dtype=float) for z in (s,u,p,q,a,v)])
    if not all(np.isfinite(z).all() for z in (s,u,p,q,a,v)):
        raise ValueError('Inputs must be finite')
    if ((s<0)|(s>1)).any() or any((z<0).any() for z in (u,p,q,a,v)):
        raise ValueError('Invalid share or negative multiplier')
    return u*((1-s)*p*q+s*a*v)


def required_purchases(s, u=1., p=1., a=1., v=1.):
    """Minimum nonnegative purchase multiplier for revenue >= baseline.

    Other multipliers and the counterfactual revenue mix are held fixed.
    Return infinity if purchases cannot close the revenue gap, and zero
    if advertising alone already covers baseline revenue. This is an
    accounting threshold, not a demand prediction or a confidence bound.
    """
    advertising = revenue_ratio(s, u, p, 0., a, v)
    s, u, p = np.broadcast_arrays(s, u, p)
    slope = u*(1-s)*p
    out = np.full(np.broadcast_shapes(advertising.shape, slope.shape), np.inf)
    np.divide(1-advertising, slope, out=out, where=slope>0)
    return np.where(advertising>=1, 0., np.maximum(out, 0.))


def break_even(u=1., p=1., q=1., a=1., v=1., tol=1e-10):
    lo=float(revenue_ratio(0,u,p,q,a,v)); hi=float(revenue_ratio(1,u,p,q,a,v))
    slope=hi-lo
    if abs(slope)<tol:
        return {'share':None,'classification':'flat_break_even' if abs(lo-1)<tol else ('gain_all' if lo>1 else 'loss_all')}
    root=(1-lo)/slope
    if -tol<=root<=1+tol:
        return {'share':float(np.clip(root,0,1)), 'classification':'gain_below' if slope<0 else 'gain_above'}
    return {'share':None,'classification':'gain_all' if min(lo,hi)>1 else 'loss_all'}


def joint_draws(beta, covariance, n, rng):
    beta=np.asarray(beta,float); cov=np.asarray(covariance,float)
    if cov.shape!=(len(beta),len(beta)) or not np.allclose(cov,cov.T,atol=1e-10):
        raise ValueError('Covariance must be symmetric and aligned with beta')
    values,vectors=np.linalg.eigh(cov)
    if values.min() < -1e-10:
        raise ValueError('Covariance is not positive semidefinite')
    return beta+rng.standard_normal((n,len(beta)))@(vectors*np.sqrt(np.maximum(values,0))).T


def revenue_curve(beta,covariance,p,n,rng,a=1.,fixed_users=False):
    """beta and covariance ordered: users, purchases, videos, same sample."""
    b=np.asarray(beta).copy(); cov=np.asarray(covariance).copy()
    if fixed_users:
        b[0]=0;cov[0,:]=0;cov[:,0]=0
    draws=joint_draws(b,cov,n,rng)
    u,q,v=np.exp(b); factors=np.exp(draws)
    shares=np.linspace(0,1,101)
    point=revenue_ratio(shares,u,p,q,a,v)
    simulations=revenue_ratio(shares[None,:],factors[:,0,None],p,factors[:,1,None],a,factors[:,2,None])
    lower,upper=np.quantile(simulations,[.025,.975],axis=0)
    return shares,point,lower,upper,simulations,break_even(u,p,q,a,v)
