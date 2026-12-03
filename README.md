# When Does Cutting Prices Pay Off?

**Freemium pricing, causal diagnostics and conditional revenue trade-offs in five mobile games.**

[日本語](README_ja.md) · [Methods](docs/methodology.md) · [Limitations](docs/limitations.md) · [Research guide](docs/research_guide_ja.md)

More purchases need not mean more revenue: lower prices reduce revenue per purchase and may also displace rewarded ads. This project uses real public game data to reproduce a difference-in-differences study, then connects behavior estimates to revenue accounting.

**The substantive result is conditional.** All 18 published treatment coefficients and sample counts replicate at printed precision. The baseline revenue scenario crosses zero at about **28.2% rewarded-ad share**, but shorter windows, a trend adjustment and arithmetic aggregation change that conclusion. Pre-treatment movement, purchase missingness and few policy shocks prevent a reliable causal pricing recommendation. The threshold is a scenario output, not a deployment rule.

![Model risk in revenue thresholds](results/figures/09_revenue_model_risk.png)

## Data and identification

Enache, Friberg & Wiklander (2023) release normalized daily country×game×platform observations from MAG Interactive: 5 anonymized games, 6 countries, iOS and Android, 14,400 rows. Each series has 120 pre and 120 post days. Apple's 2021 price changes affect iOS; Android provides the within-market comparison. Sweden changes on 6 May, GB on 7 August, and four Euro markets on 8 August.

The release has 1,745 missing purchase observations, zero duplicate keys, and no observed nonpositive outcome values. The common paired sample is 5,933 days across 29 country–game cells. Normalized indices are not actual counts or cross-game revenue weights. See [data attribution, download instructions and exact source hashes](data/README.md).

## Replication

| Outcome | Log coefficient | Change | 95% interval | N |
|---|---:|---:|---:|---:|
| Purchases per user | 0.157531 | +17.06% | [+2.08%, +34.24%] | 12,655 |
| Rewarded videos per user | -0.049622 | -4.84% | [-10.33%, +0.98%] | 14,400 |
| Daily users | -0.014852 | -1.47% | [-3.77%, +0.87%] | 14,400 |


These are published-specification estimates, using outcome-specific samples and country×game clustered standard errors with t(29) intervals. Confidence intervals depend on that model and clustering choice. All 18 game/pooled coefficients and sample counts match; pooled standard errors also match. **All five game-level purchase standard errors also match when HC1 robust standard errors corresponding to the paper notes are used.** The supplied do-file instead uses default iid covariance for these games. Game-level users and four of five video standard errors remain unresolved with the public normalized data. Both specifications are retained in [the regression output](results/tables/replication.csv); [the explicit source audit](results/tables/replication_audit.csv) distinguishes matches and unresolved differences. See [why normalization can matter for standard errors](docs/replication_audit.md).

## What this repository adds

| Component | Relationship to the source |
|---|---|
| Tables 4A, 5 and 6 | Python replication, with code/table discrepancies disclosed |
| Game heterogeneity | Already in the paper; not claimed as novel |
| Pre-trends/dynamics | Source already mentions pre-treatment tests; new implementation and cohort/sample checks |
| Revenue frontier | Joint three-outcome accounting, break-even classifications and uncertainty propagation |
| Decision sensitivity | Connects windows, trends, arithmetic vs log aggregation and missingness to revenue decisions |

The original paper already contains a profit model and the idea of time–money substitution. Full online appendix retrieval was unsuccessful; no first-ever novelty claim is made. Private price files, user-level cohorts and 2018/2019 events cannot be reproduced from this release.

## From estimates to decisions

For baseline rewarded-ad revenue share s:

`revenue_ratio = u * ((1 - s) * p * q + s * a * v)`

u = user multiplier, q = purchases/user multiplier, v = rewarded videos/user multiplier, p = average transaction price multiplier, a = ad revenue per view multiplier. The behavior coefficients share the same paired observations. Prices are fixed-basket proxies from the paper; realized basket prices and advertising yield are unknown. Exponentiated log effects enter this arithmetic identity only under a proportional-response assumption. An arithmetic total-flow sensitivity is also reported.

![Revenue uncertainty](results/figures/05_revenue_frontier.png)

| Game | Assumed price change | Point break-even ad share | Qualification |
|---|---:|---:|---|
| W1 | -11.4% | 18.6% | Wide uncertainty; arithmetic alternative changes the sign |
| W2 | -10.2% | 57.1% | One market cell missing; root often absent in coefficient draws |
| W3 | -12.6% | No interior root | Point loss at every ad share |
| W4 | -9.2% | 70.6% | Large response, but purchase pre-trends reject |
| W5 | -9.7% | No interior root | Point loss at every ad share |


An alternative way to read the accounting model is to ask how much purchase frequency must rise to cover the lower price and displaced advertising:

| Baseline rewarded-ad share | Purchase increase needed to break even |
|---|---:|
| 0% | +13.7% |
| 25% | +17.1% |
| 50% | +23.8% |
| 75% | +44.0% |


These are **point-scenario requirements**, with p=0.895, a=1 and users/videos fixed at the paired-model estimates. The paired purchase estimate is +17.67% (a different sample/FE specification from the replication table). At 100% ad share purchases cannot offset an ad-revenue loss in this model. Even with no ads, reducing the estimated purchase log effect by 0.0343 would erase the point revenue gain. This tipping value is an assumed-bias sensitivity, not an estimated bias or a confidence bound. See [decision conditions](docs/decision_conditions_ja.md).

Pointwise bands use 20,000 correlated coefficient draws based on calendar-score HAC covariance. They do not include confounding, unknown prices or missing-not-at-random bias. Some draws have no threshold. Do not interpret conditional root quantiles as an unconditional confidence interval or draw frequencies as the probability of business success.

The pooled baseline has **no ad-share grid point with a model-based 95% interval entirely above zero revenue change**. W4 looks favorable under some baseline scenarios, but its purchase pre-trends are material. An untreated-period placebo produces a positive purchase contrast. Adding a common linear gap trend reduces the pooled purchase response substantially; country-cluster intervals are wide. The defensible business lesson is to evaluate purchases, users, basket value, rewarded-ad yield and revenue mix jointly, and to collect stronger experimental evidence before acting.

## Reproduce

Tested with Python 3.12.16. Create a fresh environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_all.py
python -m pytest -q
```

The included derived CC BY 4.0 panel makes the default run independent of login. To verify the original Stata release, download it as described in `data/README.md` and run:

```bash
python run_all.py --data data/raw/ijio_replication_didapps.dta
```

The pipeline regenerates audit tables, replication, 30-day-bin event studies, game/country contrasts, robustness checks, revenue scenarios, nine PNG/PDF figures and these headline summaries. Configuration and random seed are in `configs/analysis.json`; input and package fingerprints are in `results/run_manifest.json`. Synthetic data occur only in numerical tests, not in results. [Walkthrough notebook](notebooks/analysis_walkthrough.ipynb) reads the generated outputs without duplicating estimation code. Running it interactively additionally requires Jupyter (`python -m pip install jupyterlab`).

| Path | Contents |
|---|---|
| `src/` | Preprocessing, estimation, revenue arithmetic, plotting and reporting |
| `data/` | Attributed derived panel, data dictionary, source hashes |
| `results/` | Audit, estimates, scenarios, figures and execution metadata |
| `docs/` | Methods, limitations, source audit, Japanese research explanation |
| `tests/` | Accounting, event dates, singleton treatment, covariance and independent OLS checks |

## References and license

- Enache, A., Friberg, R., & Wiklander, M. (2023). *Demand for in-app purchases in mobile apps—A difference-in-difference approach*. IJIO 88, 102945. [Paper DOI](https://doi.org/10.1016/j.ijindorg.2023.102945).
- [Data DOI: 10.3886/E186201V1](https://doi.org/10.3886/E186201V1), CC BY 4.0, original data provider MAG Interactive.
- [Apple August 2021 pricing announcement](https://developer.apple.com/news/?id=o0uodgu7) and [ATT requirement announcement](https://developer.apple.com/news/?id=ecvrtzt2).

Original code: MIT. Derived public data: CC BY 4.0. Third-party materials keep their licenses. Independent public-data analysis; no affiliation, endorsement or direct corporate data partnership is implied. See [quality review](docs/quality_review.md).
