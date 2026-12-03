# Generated results

All empirical files use the public ICPSR panel. Rebuild with `python run_all.py` from the project root.

| File | Purpose |
|---|---|
| audit.json; tables/panel_counts.csv | Release layout and data quality |
| tables/missingness.csv; missingness_did.csv | Missing purchase patterns, no zero imputation |
| tables/normalization_check.csv; ranges.csv | Relative scale and extreme values |
| tables/replication.csv | Published targets vs Python coefficients, SEs, intervals and sample sizes |
| tables/replication_audit.csv | Literal do-file versus paper-note covariance, explicit match flags |
| tables/elasticity_sensitivity.csv | Paper-style and log-arc elasticities using rounded price proxies |
| tables/paired_effects.csv | Joint-sample game and pooled estimates |
| tables/country_effects.csv | Exploratory country estimates |
| tables/event_study.csv; pretrend_tests.csv | 30-day bins; cohort/game leads and lags |
| tables/revenue_curves.csv; break_even.csv | Conditional revenue frontier and root/non-root cases |
| tables/purchase_requirements.csv | Purchase response needed for break-even; conditional log-bias tipping value |
| tables/robustness.csv; revenue_robustness.csv | Inference and identifying-assumption sensitivities |
| tables/arithmetic_flow_cell_effects.csv; arithmetic_revenue_sensitivity.csv | Alternative arithmetic flow aggregation |
| tables/period_revenue.csv; cumulative_revenue_scenario.csv | Reference-month scenarios; flat-baseline cumulative scenario |
| tables/revenue_sensitivity.csv; fee_sensitivity.csv | Unknown prices/yields/users/fees as scenario inputs |
| figures/01–09 (PNG and PDF) | Display and export figures |
| run_manifest.json | Inputs/config hash, package versions and seed |

`gain`, `loss`, `uncertain` in revenue CSVs classify conditional pointwise intervals. They do not establish causality or incorporate selection/confounding/model uncertainty. `conditional_root_p025/p975` condition on a root existing and are not an unconditional confidence interval. No root is a legitimate result.
