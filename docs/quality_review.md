# Release quality review

## Completed checks

- Real public release: 14,400 rows; source bytes fingerprinted; no simulated empirical results.
- Indicators and dates checked against the source, including the GB 7 August transition.
- All 18 published treatment coefficients and sample counts match at printed precision. Pooled clustered standard errors and all five game-level purchase HC1 standard errors match. Nine of 18 standard errors match the paper-note specification; remaining user/video differences are explicitly classified in `replication_audit.csv`.
- Fixed-effect coefficients and iid/HC1 standard errors checked against independent explicit-dummy statsmodels OLS.
- **32 tests pass**, including accounting identities, break-even cases, invalid inputs, covariance propagation, event dates, missingness, singleton removal and normalization invariance, required purchase responses and a synthetic check of normalization-sensitive standard errors.
- Python **3.12.16**, separately created virtual environment, dependencies installed from `requirements.txt`. The complete pipeline runs from the included derived CSV without authentication.
- Raw Stata run and fresh-environment CSV run compared for every exported CSV table at absolute/relative tolerance 1e-10. Audit JSON and all nine PNGs checked for equality. Exact comparison details are in [`results/validation.json`](../results/validation.json). Integer versus float serialization of treatment indicators is allowed; PDF timestamps are not compared.
- Three notebook code cells executed in order with host IPython. The notebook reads generated artifacts; it does not contain a second estimation implementation. A live Jupyter kernel/interface was not tested.
- Headline README numbers are generated from the exported estimates. Figures distinguish observed indices, model estimates and conditional scenarios.
- Derived data retain CC BY 4.0 attribution and a processing description. Original author code, PDFs and unused Stata labels are not redistributed. Original analysis code is MIT.

The separate environment is on the same host, not a second operating system. Core analysis/test packages are pinned; transitive dependencies are resolved by pip. This review does not promise bitwise reproducibility on every platform.

## Research assessment

The strong part is the auditable connection between replication, identifying assumptions and a business accounting question. A successful replication is not taken as proof that the identifying assumptions hold. Pre-trend tests, placebo effects, missing purchase data, inference sensitivity and alternative aggregation all materially qualify the pricing conclusion.

The project does **not** establish a reliable 28% decision rule, a company's actual revenue effect, or an optimal price. Confidence bands condition on the estimated model and cannot cover unknown confounding. The online appendix has not been fully retrieved/read. Unresolved source standard-error discrepancies are disclosed in the methods and comparison tables.

This is an independent exploratory replication/extension checked through numerical tests and source comparisons. It is not an external peer review or a preregistered study. The Japanese [research guide](research_guide_ja.md) explains the estimand, missingness choices, uncertainty assumptions and revenue identity.
