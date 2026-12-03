"""Validate the public panel. Preserve missing purchases as missing."""
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd

OUTCOMES = {'users':'norm_users','purchases':'norm_purch_users','videos':'norm_videos'}
KEYS = ['game','country','platform','dt']
CANONICAL = KEYS+list(OUTCOMES.values())+['apple','post','postxapple']


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_panel(path, config):
    path = Path(path)
    if path.suffix == '.dta':
        d = pd.read_stata(path, convert_categoricals=False)[CANONICAL].copy()
    else:
        d = pd.read_csv(path, parse_dates=['dt'], float_precision='round_trip')[CANONICAL].copy()
    for c in OUTCOMES.values():
        d[c] = d[c].astype(float)
    d['dt'] = pd.to_datetime(d.dt)
    if d[KEYS].isna().any().any() or d.duplicated(KEYS).any():
        raise ValueError('Missing or duplicate panel keys')
    if set(d.platform) != {'ios','android'}:
        raise ValueError('Unexpected platforms')
    if set(d.country) != set(config['event_dates']) or set(d.game) != {f'W{i}' for i in range(1,6)}:
        raise ValueError('Unexpected markets or games')
    d['event_date'] = pd.to_datetime(d.country.map(config['event_dates']))
    d['event_time'] = (d.dt-d.event_date).dt.days
    if not np.array_equal(d.apple, (d.platform=='ios').astype(int)):
        raise ValueError('Treatment platform mismatch')
    if not np.array_equal(d.post, (d.event_time>=0).astype(int)):
        raise ValueError('Event date differs from released post indicator')
    if not np.array_equal(d.postxapple, d.post*d.apple):
        raise ValueError('Treatment interaction mismatch')
    for c in OUTCOMES.values():
        if (d[c].dropna()<=0).any() or np.isinf(d[c]).any():
            raise ValueError('Nonpositive or infinite values require explicit review')
    d['pair']=d.country+'_'+d.game
    d['unit']=d.pair+'_'+d.platform
    for name, col in OUTCOMES.items():
        d['ln_'+name]=np.log(d[col])
    return d.sort_values(KEYS).reset_index(drop=True)


def paired_panel(d):
    cols=['ln_'+o for o in OUTCOMES]
    key=['game','country','pair','dt','event_time','post']
    z=d.pivot(index=key,columns='platform',values=cols)
    out=z.index.to_frame(index=False)
    for col in cols:
        out[col]=(z[(col,'ios')]-z[(col,'android')]).to_numpy()
    out['cohort']=np.where(out.country=='SE','Sweden','August')
    return out


def audit(d, directory):
    directory=Path(directory); directory.mkdir(parents=True,exist_ok=True)
    report={'rows':len(d),'series':d.unit.nunique(),'dates_min':str(d.dt.min().date()),
        'dates_max':str(d.dt.max().date()),'duplicate_keys':int(d.duplicated(KEYS).sum()),
        'missing':d[list(OUTCOMES.values())].isna().sum().to_dict(),
        'zeros':(d[list(OUTCOMES.values())]==0).sum().to_dict()}
    counts=d.groupby(['game','country','platform']).agg(n=('dt','size'),
        first=('dt','min'),last=('dt','max'),missing_purchases=('norm_purch_users',lambda x:x.isna().sum()))
    counts.to_csv(directory/'panel_counts.csv')
    d.assign(missing_purchase=d.norm_purch_users.isna()).groupby(['game','country','platform','post']).agg(
        n=('dt','size'),missing=('missing_purchase','sum'),missing_share=('missing_purchase','mean')).to_csv(directory/'missingness.csv')
    d[d.event_time.between(-30,-1)].groupby(['game','country','platform'])[list(OUTCOMES.values())].mean().to_csv(directory/'normalization_check.csv')
    d.groupby(['game','country','platform'])[list(OUTCOMES.values())].agg(['min','max','median']).to_csv(directory/'ranges.csv')
    # Full balanced 240-day panel is an observed release property, not imputation.
    if len(d)!=14400 or not (counts.n==240).all() or not d.event_time.between(-120,119).all():
        raise ValueError('Release layout changed; review before analysis')
    return report
