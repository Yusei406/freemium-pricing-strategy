# Methods and estimands

## Research question

When can a price cut raise the combined revenue from in-app purchases and rewarded videos? The public panel supports a replication and a conditional decision analysis. It does **not** identify a company's optimal price or establish a reliable universal discount rule.

## Source audit

The supplied release is ICPSR E186201V1 (Enache, Friberg and Wiklander, 2023). It has 14,400 rows, 60 country–game–platform series and 240 consecutive observations per series. Country/game/platform/date keys are unique. Every series spans event days −120 through +119: 120 pre days and 120 post days including day zero. The calendar envelope is 2021-01-06 to 2021-12-05; it is not a common 334-day balanced panel.

The `post` transition is 2021-05-06 in SE, 2021-08-07 in GB, and 2021-08-08 in DE/FR/IT/NL, for all games and both platforms. Reconstructed indicators must exactly equal the released `apple`, `post`, and `postxapple` columns. The author plotting code draws 8 August for all non-Swedish countries; this project's event time follows the data's GB transition, not that plot shortcut.

`norm_purch_users` is purchases per user, not the proportion of paying users. It has 1,745 missing entries (12.12%). All observed values of the three outcomes are positive; there are no observed zeros. Missing values are not assumed to mean zero purchases. Their provenance cannot be established from the provided README or do-file. A whole W2/NL Android purchase series is unavailable for the paired analysis. Reported data quality is not a claim that missingness is ignorable.

The three outcomes are normalized, not counts, probabilities or sales. The paper describes a 30-day pre-event normalization; the code explicitly describes it for users. Empirically, Euro-market pre-30-day means are one to floating-point precision. GB means are exactly one over 9 July–7 August (the window ending just before 8 August, one day after the released GB event). SE means differ slightly from one using the documented pre-30-day window. The upstream normalization script and raw denominators are not public. We preserve the supplied values, export `normalization_check.csv`, and make no claim to have reconstructed the unavailable denominators. Unit fixed effects in the paired extension remove any time-invariant multiplicative normalization constants.

W4 has video indices as high as 30.82. This is a normalized within-series value, not 30.82 videos per user. Large movements are retained; a 1% within-pair winsorization of log gaps is reported only as a sensitivity.

## Replication

The Python replication fits the released Stata specification:

$$\log y_{gcst}=\alpha_{gc}+\lambda_t+\delta Apple_s+\beta(Apple_s\,Post_{ct})+\epsilon_{gcst}.$$

For a single game the country–game fixed effect reduces to a country effect. Date is calendar date. Alternating projections remove the fixed effects, and ordinary least squares fits the two remaining regressors. Iterative singleton removal reproduces `reghdfe` sample construction. Missing purchases explain most of the sample reduction; singleton calendar dates explain the further 1, 2 and 17 observations removed from W1, W2 and W3 individual regressions.

All 18 treatment coefficients and sample counts match Tables 4A, 5 and 6 at the printed precision. Pooled standard errors also match after the nested-fixed-effect small-sample correction. We report transformed changes as `100 * expm1(beta)`, and transform confidence endpoints rather than multiplying standard errors by 100.

There is a real code/text discrepancy: the do-file specifies `vce(cluster cgn)` for pooled regressions but no `vce()` option for game regressions. `reghdfe` defaults to unadjusted standard errors, whereas the paper table notes say robust. We implement the literal code and also HC1. All five game-level purchase HC1 standard errors match the paper at printed precision. Game-level user and four video standard errors remain unresolved. The [source audit](replication_audit.md) classifies every comparison and explains why normalization constants can change restricted-model standard errors without changing a balanced-design coefficient. The do-file says Tables 5/6 use normalized public data while the publication used unnormalized data; it anticipates standard-error/R-squared differences. The withheld levels and full original estimation workflow are unavailable, so we do not claim an exact replication of all uncertainty estimates or attribute every discrepancy to normalization alone. No Stata executable was used; numerical checks compare the Python projection estimator with explicit-dummy statsmodels OLS.

The coefficients are quasi-experimental estimates conditional on assumptions, not randomized experimental effects. The 30 country–game clusters used in the paper do not represent 30 independent price interventions.

## Paired extension

For each country–game–calendar day, define

$$d^k_{gct}=\log y^k_{gc,ios,t}-\log y^k_{gc,android,t}.$$

Use only days for which **both platforms and all three outcomes are observed**: 5,933 paired days across 29 country–game cells (11,866 original rows). Fit

$$d^k_{gct}=\alpha^k_{gc}+\beta_k Post_{ct}+e^k_{gct}.$$

This is a paired version of country×game×platform and country×game×date fixed effects. Same-market same-day shocks common to platforms cancel. It does not remove shocks that affect iOS and Android differently. Each country–game cell receives total WLS weight one (`1 / number of included days` per row). The coefficient remains an overlap-weighted average of within-cell contrasts because cells have different pre/post missingness. It is not weighted by players or revenue and is not an aggregate company effect. Fixed-effects regression conditions on observed paired days; missingness selection can invalidate a population interpretation.

Date-level score vectors aggregate all markets, games and outcomes. A Bartlett/Newey–West covariance with 14 calendar-day lags accounts for same-date common shocks and short-run serial dependence, including covariance across the three outcomes. Gaps in actual calendar dates receive zero scores. Lags 7, 28 and 56 are sensitivities. A six-country cluster estimate with a t(5) reference distribution is also reported, with much wider intervals. Neither procedure produces design-based inference for two major policy episodes; persistent platform shocks and few interventions remain identification problems. HAC intervals are conditional time-series approximations.

## Dynamics, placebo and alternatives

Event indicators use eight nonoverlapping 30-day bins, with days −30 to −1 omitted. Report full pooled, August-cohort and Swedish-cohort estimates, separately by game where feasible. Thirty-day bins stabilize the sparse purchase data and cover the entire released window without unequal weekly endpoint bins. Lead tests jointly test the three pre-reference bins. These tests are exploratory, model-dependent and unadjusted for multiple comparisons. A non-rejection is not validation of parallel trends; rejections warrant caution.

The placebo uses only event days −120 through −1 and puts a fake intervention at −60. Window checks use symmetric −h through h−1 for h=30/60/90/120. A common linear trend in the platform gap is an alternative identifying restriction, not a cure for confounding. Leave-one-game/country-out, cohort, outcome-specific samples, inference changes and winsorization are exported. No value is changed solely to match a published estimate.

Apple's ATT requirement began 26 April 2021, just ten days before the Swedish event. This is a plausible confounder, not proof of its cause. The August ±60-day check starts after that launch, but cannot rule out evolving adoption or advertising changes. No device OS adoption, ad-auction prices, campaigns or acquisition sources are available to identify ATT separately. Apple also announced a change in Italian developer proceeds linked to the digital services tax; consumer prices and net proceeds must not be conflated.

## Revenue scenarios

Let s be the counterfactual baseline share of **rewarded-video** revenue in IAP plus rewarded-video revenue, on a consistent gross or net basis. Then

$$r(s)=u\{(1-s)pq+sav\}.$$

u, q and v come from the same paired model, period and observed sample. p is an assumed realized average IAP price ratio, and a an assumed realized ad yield ratio. The baseline price proxies are the rounded fixed-preperiod-basket median changes in Table 4A: pooled .895, W1 .886, W2 .898, W3 .874, W4 .908, W5 .903. Those are **not measured changes in average transaction prices**. Holding baskets, taxes and fees fixed is an assumption. Applying the pooled proxy to a cohort is a standardized scenario, not a reconstructed cohort-specific price change. Do not extrapolate behavioral responses when p changes in the sensitivity grid: p sensitivity holds behavior fixed and asks about realization/basket uncertainty, not an estimated demand curve.

Exponentiated log coefficients describe geometric/proportional responses. Substituting them into arithmetic revenue assumes stable proportional effects and an appropriate counterfactual mix. It is not a general equality between exponentiated mean logs and mean revenues. The arithmetic sensitivity instead constructs normalized total-flow proxies `norm_users * norm_purch_users` and `norm_users * norm_videos`, computes each cell's post/pre ratio of arithmetic means on the identical paired-day sample, divides iOS's ratio by Android's, and averages these ratios equally across cells. Fixed normalization constants cancel. This changes both functional form and aggregation; equal-cell revenue weighting is hypothetical. Differences between the two methods are retained as decision-relevant model risk.

For s < 1, the purchase multiplier required to break even is

$$q_{min}=\frac{1/u-sav}{(1-s)p}.$$

If users and advertising yield are unchanged, no ads are present, and p < 1, purchases must rise by at least `1/p - 1`. Under a constant-elasticity approximation this requires an absolute purchase elasticity greater than one for a strict revenue gain. If rewarded-video revenue falls, its loss raises the required purchase response. At s=1 the outcome is determined by uav, regardless of purchases. These are accounting conditions, not estimates of an optimal price. `purchase_requirements.csv` reports them by game and ad share, including cases where purchases cannot close the gap. Its log-bias tipping value is `log(q_estimated/q_min)`, holding users/videos/price/ad yield fixed. A positive value is the assumed overstatement of the purchase log effect that erases a point gain; a negative value means a point loss already requires a larger purchase response to break even. This is not estimated bias or a confidence interval, and the placebo estimate is not mechanically subtracted.

For p q unequal to a v, the break-even share is

$$s^*=\frac{1/u-pq}{av-pq}.$$

Only roots in [0,1] are reported. The endpoints classify gain-all, loss-all, gain-below, gain-above and flat-break-even cases. A root is not clipped from outside the interval to invent a threshold. The implementation handles u=0 through endpoint arithmetic without dividing by u.

20,000 joint normal draws of coefficients use the full estimated covariance, seed 186201. The bands are pointwise 2.5/97.5 percentiles of the transformed conditional draws. Frequencies of no-root cases are reported; conditional root quantiles given existence are **not** an unconditional 95% confidence interval. These draws are not Bayesian posterior probabilities of a policy succeeding and do not incorporate identification bias, missing-data uncertainty or uncertainty in s/p/a. The model-based labels gain/loss/uncertain in CSVs refer only to these conditional intervals.

For net revenue, use net baseline s and replace p by `p * (1-fee_after)/(1-fee_before)` with corresponding consistent tax adjustments. Constant proportional fees cancel from the ratio conditional on fixed net s; they still affect the conversion from a gross to a net revenue mix. Fee changes in the grid are hypothetical, not documented firm changes.

Month-specific revenue uses the event-study reference month, unlike the 120-day average-effect model. Cumulative 120-day scenarios average four 30-day revenue ratios assuming equal counterfactual daily revenue and constant baseline s in all months. Joint draws preserve cross-month covariance. They are explicitly not measured cumulative sales or LTV. No raw revenue weights are available.

## Sources

- [Enache, Friberg & Wiklander (2023), IJIO 88, 102945](https://doi.org/10.1016/j.ijindorg.2023.102945), especially Sections 3–6, Tables 4–6.
- [Data DOI E186201V1](https://doi.org/10.3886/E186201V1), accompanying do-file and README supplied by the user.
- [reghdfe official documentation](https://scorreia.com/help/reghdfe.html), default covariance and singleton removal.
- [Apple price announcement, 3 August 2021](https://developer.apple.com/news/?id=o0uodgu7).
- [Apple ATT announcement](https://developer.apple.com/news/?id=ecvrtzt2).

The main paper explicitly discusses pre-treatment indicators in its online appendix. We have not independently obtained/read the full appendix PDF; attempted publisher retrieval did not return it. Therefore dynamic/pretrend analysis is not claimed as a new idea, and originality is described conservatively as this repository's implementation, joint revenue accounting and sensitivity audit. The public package is not a reproduction of the paper's private individual-level cohorts, 2018/2019 events or underlying price files.
