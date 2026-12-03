"""Source-specification audit and conditional purchase requirements."""
import numpy as np
import pandas as pd
from src.revenue import required_purchases, revenue_ratio


def replication_audit(replication):
    """Compare source code and paper-note covariances without selecting by fit."""
    key = ['game', 'outcome']
    literal = replication[replication.code_specification].set_index(key)
    paper = replication[(replication.game=='ALL') |
                        (replication.covariance=='HC1')].set_index(key)
    out = literal[['beta', 'n', 'paper_beta', 'paper_n', 'paper_se']].copy()
    out['code_covariance'] = literal.covariance
    out['code_se'] = literal.se
    out['paper_note_covariance'] = paper.covariance
    out['paper_note_se'] = paper.se
    out['coefficient_matches_printed'] = abs(out.beta-out.paper_beta)<.0005
    out['sample_matches'] = out.n==out.paper_n
    out['code_se_matches_printed'] = abs(out.code_se-out.paper_se)<.0005
    out['paper_note_se_matches_printed'] = abs(out.paper_note_se-out.paper_se)<.0005
    out['paper_note_se_minus_published'] = out.paper_note_se-out.paper_se
    out['status'] = np.where(out.paper_note_se_matches_printed,
                            'matches_paper_note_specification', 'unresolved_public_data_difference')
    return out.reset_index()


def purchase_requirements(models, price_ratios):
    """Point scenarios with other responses fixed, including endpoint cases."""
    rows = []
    for game, (beta, _) in models.items():
        u, q, v = np.exp(beta)
        p = price_ratios[game]
        for share in [0., .25, .5, .75, 1.]:
            minimum = float(required_purchases(share, u, p, 1., v))
            finite_positive = np.isfinite(minimum) and minimum>0
            # b > 0 means the estimated log purchase effect was overstated.
            # Its tipping value holds users/videos fixed; it is not estimated bias.
            headroom = float(np.log(q/minimum)) if finite_positive else None
            rows.append(dict(game=game, ad_share=share, u=u, p=p, a=1., v=v,
                estimated_q=q, estimated_purchase_change_pct=100*(q-1),
                required_q=minimum if np.isfinite(minimum) else None,
                required_purchase_change_pct=100*(minimum-1) if np.isfinite(minimum) else None,
                purchase_log_bias_at_break_even=headroom,
                status='finite_requirement' if finite_positive else (
                    'ads_alone_cover_baseline' if minimum==0 else 'purchases_cannot_close_gap'),
                baseline_revenue_ratio=float(revenue_ratio(share, u, p, q, 1., v))))
    return pd.DataFrame(rows)
