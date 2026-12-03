# Data, attribution and acquisition

Source: Andreea Enache, Richard Friberg and Magnus Wiklander (2023), *Demand for in-app purchases in mobile apps – A difference-in-difference approach*, ICPSR Study 186201, DOI [10.3886/E186201V1](https://doi.org/10.3886/E186201V1). Original provider: MAG Interactive. The public archive states [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project is an independent reuse of the public release; it is not affiliated with or commissioned by MAG or the authors.

`processed/panel.csv` is a derived, attributed CC BY 4.0 subset of the public `.dta`. It contains the four panel keys, the three normalized outcomes, and the three supplied treatment indicators. No observations are removed. Dates are serialized as ISO strings, Stata floats are promoted to Python float64 without recovering unavailable precision, unused labels and the supplied smoothed plotting variables are omitted, and rows are sorted by key. Missing values remain blank. This small derived file is included so reproduction does not depend on an authenticated download service. It is not synthetic data and is not covered by the code's MIT license.

To independently verify against the original release:

1. Visit the [official distribution page](https://www.icpsr.umich.edu/sites/icpsr/view/studies/186201/versions/V1/data-documentation).
2. Authenticate with your ICPSR account and review the applicable download terms.
3. Download `ijio_replication_didapps.dta`, `ijio_replication_didapps.do` and `README.pdf`. The originals used here were downloaded and supplied by the user.
4. Check the SHA-256 identifiers in `source_manifest.json`; keep originals in ignored `data/raw/`.
5. Run `python run_all.py --data data/raw/ijio_replication_didapps.dta`.

The `.do` is read as documentation; it is not executed or re-licensed. The original PDF, original `.do` and source `.dta` are not redistributed in this repository. Published article figures and tables are not copied as images. Rounded reference coefficients and counts in `run_all.py` are used solely for attributed numeric comparison.

The archive's metadata lists a V1.1 metadata migration in August 2026; the user obtained the files via V1. File hashes, rather than an assumption that a metadata update changed the data, identify the exact bytes used. `source_manifest.json` records those local source bytes. All estimates derive from the supplied release.

| Column | Definition |
|---|---|
| game | Anonymized W1–W5 |
| country | DE, FR, GB, IT, NL, SE |
| platform | ios or android |
| dt | Observation date |
| norm_users | Normalized daily active users |
| norm_purch_users | Normalized daily purchase count / active users; not payer fraction |
| norm_videos | Normalized completed rewarded-video count / active users |
| apple | 1 for iOS |
| post | 1 from the released country-specific intervention date |
| postxapple | apple × post |

Audit outputs include the series calendar envelope, missingness by cell/platform/period, normalized ranges, and preperiod normalization checks. Prices, revenue shares, acquisition/retention microdata, costs and unnormalized counts are not present.
