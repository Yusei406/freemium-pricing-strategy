# Separating source-code reproduction from paper-note reproduction

The public Stata do-file specifies country×game clustering for pooled regressions and omits the covariance option for the five game regressions. The main article's Tables 4–6 instead describe the game-level standard errors as robust. We retain both the literal default iid calculation and HC1; the choice is determined by the source, not by searching for whichever estimator matches a number.

For purchases, Table 4 Panel A is fully matched at its displayed precision for the treatment coefficient, standard error and observation count when pooled clustering and game-level HC1 are used:

| Game | Published SE | Literal do-file SE | Paper-note HC1 SE |
|---|---:|---:|---:|
| W1 | 0.034 | 0.034678 | 0.033790 |
| W2 | 0.046 | 0.045425 | 0.046421 |
| W3 | 0.048 | 0.048604 | 0.048301 |
| W4 | 0.026 | 0.025855 | 0.025877 |
| W5 | 0.028 | 0.028199 | 0.027921 |


This does not claim reproduction of the full original estimation environment, adjusted R-squared, or private price weights. The price ratios used elsewhere are transcribed published inputs.

Across the three outcomes, all 18 coefficients and observation counts match. Under the paper-note covariance specification, 9 of 18 standard errors match at three decimal places. Unresolved cases are all five game-level user estimates and four video estimates (W1–W4). W5 videos match. The complete, machine-readable audit is [replication_audit.csv](../results/tables/replication_audit.csv).

## Why matching coefficients need not imply matching standard errors

If a series is normalized by a positive constant m, its logged value changes by the constant −log(m). Country fixed effects plus one common Apple indicator do not absorb every country×platform constant. Such constants can remain in residuals and affect iid/HC1 standard errors, even when a balanced treatment contrast leaves the coefficient unchanged. The supplied do-file states that Tables 5 and 6 used unavailable unnormalized values in the paper.

A synthetic numerical test demonstrates this mechanism: adding country×platform constants to log outcomes leaves the balanced-design treatment coefficient unchanged but changes restricted-model iid/HC1 standard errors. With full unit fixed effects, both the coefficient and standard error remain unchanged. This test is deliberately separated from empirical outputs. It does **not** reconstruct the withheld denominators or prove that normalization explains the exact published discrepancies. No artificial scaling constants are fitted to the published standard errors.

The paired revenue extension already removes country×game×platform normalization constants through within-cell platform gaps and cell fixed effects. That invariance addresses scale; it does not address missingness or platform-specific confounding.

## Source boundary

- [Main article, Tables 4A, 5 and 6](https://doi.org/10.1016/j.ijindorg.2023.102945).
- [Public data package](https://doi.org/10.3886/E186201V1), supplied do-file and README.
- [Official reghdfe documentation](https://scorreia.com/help/reghdfe.html), default and robust covariance definitions.

The publisher lists a supplementary PDF, but attempts to retrieve it did not yield an inspectable file. The full online appendix remains unread; its content is not inferred from the download label. No stronger novelty claim is introduced by this audit.
