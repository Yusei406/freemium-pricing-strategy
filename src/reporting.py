"""Build headline tables directly from the saved estimates."""
import json
import pandas as pd


def make_reports(root,output):
    tables=output/'tables'
    rep=pd.read_csv(tables/'replication.csv');rep=rep[rep.code_specification & (rep.game=='ALL')].set_index('outcome')
    be=pd.read_csv(tables/'break_even.csv').set_index('game')
    robust=pd.read_csv(tables/'robustness.csv')
    curves=pd.read_csv(tables/'revenue_curves.csv')
    pre=pd.read_csv(tables/'pretrend_tests.csv')
    requirements=pd.read_csv(tables/'purchase_requirements.csv')
    requirements=requirements[(requirements.game=='ALL')&(requirements.ad_share<1)]
    purchase_table='| Baseline rewarded-ad share | Purchase increase needed to break even |\n|---|---:|\n'
    purchase_table_ja='| 広告収益比率 | 収益維持に必要な課金回数の増加率 |\n|---|---:|\n'
    for r in requirements.itertuples():
        purchase_table+=f'| {r.ad_share*100:.0f}% | {r.required_purchase_change_pct:+.1f}% |\n'
        purchase_table_ja+=f'| {r.ad_share*100:.0f}％ | {r.required_purchase_change_pct:+.1f}％ |\n'
    paired_purchase_pct=requirements.estimated_purchase_change_pct.iloc[0]
    zero_ad_headroom=requirements.iloc[0].purchase_log_bias_at_break_even
    source_audit=pd.read_csv(tables/'replication_audit.csv')
    cov_table='| Game | Published SE | Literal do-file SE | Paper-note HC1 SE |\n|---|---:|---:|---:|\n'
    for r in source_audit[(source_audit.outcome=='ln_purchases')&(source_audit.game!='ALL')].itertuples():
        cov_table+=f'| {r.game} | {r.paper_se:.3f} | {r.code_se:.6f} | {r.paper_note_se:.6f} |\n'
    def pct(y):return rep.loc[y,'pct']
    labels={'ln_purchases':'Purchases per user','ln_videos':'Rewarded videos per user','ln_users':'Daily users'}
    replication_table='| Outcome | Log coefficient | Change | 95% interval | N |\n|---|---:|---:|---:|---:|\n'
    for y,label in labels.items():
        r=rep.loc[y]
        replication_table+=f'| {label} | {r.beta:.6f} | {r.pct:+.2f}% | [{r.pct_low:+.2f}%, {r.pct_high:+.2f}%] | {int(r.n):,} |\n'
    threshold=be.loc['ALL','share']*100
    game_table='| Game | Assumed price change | Point break-even ad share | Qualification |\n|---|---:|---:|---|\n'
    notes={'W1':'Wide uncertainty; arithmetic alternative changes the sign','W2':'One market cell missing; root often absent in coefficient draws','W3':'Point loss at every ad share','W4':'Large response, but purchase pre-trends reject','W5':'Point loss at every ad share'}
    for g in ['W1','W2','W3','W4','W5']:
        r=be.loc[g];share=f'{r.share*100:.1f}%' if pd.notna(r.share) else 'No interior root'
        game_table+=f'| {g} | {(r.price_ratio-1)*100:.1f}% | {share} | {notes[g]} |\n'
    en=f'''# When Does Cutting Prices Pay Off?

**Freemium pricing, causal diagnostics and conditional revenue trade-offs in five mobile games.**

[日本語](README_ja.md) · [Methods](docs/methodology.md) · [Limitations](docs/limitations.md) · [Research guide](docs/research_guide_ja.md)

More purchases need not mean more revenue: lower prices reduce revenue per purchase and may also displace rewarded ads. This project uses real public game data to reproduce a difference-in-differences study, then connects behavior estimates to revenue accounting.

**The substantive result is conditional.** All 18 published treatment coefficients and sample counts replicate at printed precision. The baseline revenue scenario crosses zero at about **{threshold:.1f}% rewarded-ad share**, but shorter windows, a trend adjustment and arithmetic aggregation change that conclusion. Pre-treatment movement, purchase missingness and few policy shocks prevent a reliable causal pricing recommendation. The threshold is a scenario output, not a deployment rule.

![Model risk in revenue thresholds](results/figures/09_revenue_model_risk.png)

## Data and identification

Enache, Friberg & Wiklander (2023) release normalized daily country×game×platform observations from MAG Interactive: 5 anonymized games, 6 countries, iOS and Android, 14,400 rows. Each series has 120 pre and 120 post days. Apple's 2021 price changes affect iOS; Android provides the within-market comparison. Sweden changes on 6 May, GB on 7 August, and four Euro markets on 8 August.

The release has 1,745 missing purchase observations, zero duplicate keys, and no observed nonpositive outcome values. The common paired sample is 5,933 days across 29 country–game cells. Normalized indices are not actual counts or cross-game revenue weights. See [data attribution, download instructions and exact source hashes](data/README.md).

## Replication

{replication_table}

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

{game_table}

An alternative way to read the accounting model is to ask how much purchase frequency must rise to cover the lower price and displaced advertising:

{purchase_table}

These are **point-scenario requirements**, with p=0.895, a=1 and users/videos fixed at the paired-model estimates. The paired purchase estimate is +{paired_purchase_pct:.2f}% (a different sample/FE specification from the replication table). At 100% ad share purchases cannot offset an ad-revenue loss in this model. Even with no ads, reducing the estimated purchase log effect by {zero_ad_headroom:.4f} would erase the point revenue gain. This tipping value is an assumed-bias sensitivity, not an estimated bias or a confidence bound. See [decision conditions](docs/decision_conditions_ja.md).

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
'''
    (root/'README.md').write_text(en)
    ja=f'''# 値下げは、どのような条件で収益を増やすのか？

モバイルゲームの実データを使い、課金と報酬付き広告を同時に考えた価格戦略を分析しました。[English](README.md)

**主要結果は「条件付き」です。** 元論文の18個の係数と観測数を再現できました。一方、価格変更前にも行動指標の差が動いており、追加検証から確かな因果効果・最適価格を断定することはできません。基本仕様では広告収益比率約{threshold:.1f}％が収益の分岐点ですが、分析期間やトレンドの扱いによって結論が変わります。

![推定仕様による収益判断の違い](results/figures/09_revenue_model_risk.png)

## 問いとデータ

課金価格を下げると、購入回数が増える一方、1回当たりの課金収益が下がり、報酬付き広告の視聴も減るかもしれません。購入回数だけを追うと、収益への影響を見誤る可能性があります。

Enache・Friberg・Wiklander（2023）の公開データを使っています。対象はMAG Interactiveの匿名化された5ゲーム、6か国、iOSとAndroid。日次14,400行で、各系列は価格変更前120日・変更後120日です。iOSの価格改定をAndroidと比較します。

課金回数の指標には1,745件の欠損があります。欠損をゼロと見なす根拠はないため補完しません。変数は正規化されており、実際のユーザー数・売上・広告依存度はわかりません。

## 再現結果

| 指標 | 推定変化率 | 使用観測数 |
|---|---:|---:|
| 利用者1人当たりの課金回数 | {pct('ln_purchases'):+.2f}％ | 12,655 |
| 利用者1人当たりの報酬付き広告視聴 | {pct('ln_videos'):+.2f}％ | 14,400 |
| 日次利用者数 | {pct('ln_users'):+.2f}％ | 14,400 |

変化率は `exp(係数) − 1` で計算。これは原論文の仕様による推定で、因果解釈には仮定が必要です。3指標×全体・5ゲームの18係数と観測数は論文の表示精度で一致しました。全体の標準誤差に加え、**ゲーム別の課金回数5件も、論文表注の「頑健な標準誤差」に対応するHC1を用いると標準誤差が一致**します。公開コードは既定の別の計算方法を使っているため両方を残しています。ゲーム別利用者数5件・広告視聴4件の標準誤差は未解決です。[照合結果](results/tables/replication_audit.csv)と[理由の切り分け](docs/replication_audit.md)を参照してください。

## 収益分析で追加したこと

3指標を同じ観測日にそろえた5,933組・29市場×ゲームの比較を使い、次の式で条件付き収益を計算します。

`収益倍率 = 利用者倍率 × [(1−広告比率) × 課金単価倍率 × 課金回数倍率 + 広告比率 × 広告単価倍率 × 広告視聴倍率]`

これは課金と報酬付き広告の合計で、企業全体の売上や利益ではありません。広告比率・単価・商品構成は観測できないため条件として置きます。異なる指標の推定誤差の相関を保って区間を計算し、全構成で増収・減収、分岐点なし、不確実なケースも保存しました。算術平均に基づく別の集計方法でも検証しています。

課金単価10.5％低下・広告単価一定とし、利用者数と広告視聴を追加仕様の点推定に固定すると、収益を維持するために必要な購入回数の増加幅は次のようになります。

{purchase_table_ja}

同じ追加仕様の課金回数の推定増加率は約{paired_purchase_pct:.1f}％です。前表の再現分析とは標本・固定効果が異なります。この表は条件付きの収益計算であり、達成できる購入増加率や安全な値下げ幅を予測したものではありません。[企業の判断に使う条件の説明](docs/decision_conditions_ja.md)も用意しています。

**「広告比率28％未満なら値下げすべき」とは言えません。** 基本仕様でも、全体の増収を95％のモデル区間で明確に示す広告比率はありません。30日・60日窓やトレンドを加えた仕様では点推定の収益判断が変わり、事前期間のプラセボにも課金の変化が出ます。W4の反応は大きい一方、値下げ前の差の動きも大きく、慎重な解釈が必要です。

## 企業への示唆

- 購入回数の増加だけで値下げを評価せず、平均購入単価、広告収益、利用者数を一緒に確認する。
- 広告依存度が高いほど不利になるかどうかは、広告視聴と広告単価の反応にも左右される。
- 実施判断には、自社の収益内訳・商品別価格・手数料をそろえた検証が必要。このデータだけで長期利益や最適価格は決められない。
- SaaSなどにも「複数の収益源を同時に考える」という発想は応用できるが、このゲームの係数を他業種に流用しない。

## 再実行・成果物

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python run_all.py
python -m pytest -q
```

公開データから必要列を抽出したCSVをCC BY 4.0の出典表示付きで同梱しています。分析に人工データは使っていません。テスト用の人工例は分離しています。図9点、回帰・イベントスタディ・ゲーム/国別分析、期間・欠損・推論・単価・手数料などの感度分析を機械的に再生成します。

詳しくは[方法](docs/methodology.md)、[限界](docs/limitations.md)、[品質検証](docs/quality_review.md)、[研究の解説](docs/research_guide_ja.md)をご覧ください。先行研究にも異質性や事前トレンドの検証・利潤モデルがあるため、これら自体を独自の発想とは主張しません。オンライン付録全文の取得・精読は未完了です。

出典：[論文](https://doi.org/10.1016/j.ijindorg.2023.102945)／[データ](https://doi.org/10.3886/E186201V1)。独自コードはMIT、元データ・派生CSVはCC BY 4.0。企業・著者との共同研究ではありません。
'''
    (root/'README_ja.md').write_text(ja)
    (root/'docs/replication_audit.md').write_text(f'''# Separating source-code reproduction from paper-note reproduction

The public Stata do-file specifies country×game clustering for pooled regressions and omits the covariance option for the five game regressions. The main article's Tables 4–6 instead describe the game-level standard errors as robust. We retain both the literal default iid calculation and HC1; the choice is determined by the source, not by searching for whichever estimator matches a number.

For purchases, Table 4 Panel A is fully matched at its displayed precision for the treatment coefficient, standard error and observation count when pooled clustering and game-level HC1 are used:

{cov_table}

This does not claim reproduction of the full original estimation environment, adjusted R-squared, or private price weights. The price ratios used elsewhere are transcribed published inputs.

Across the three outcomes, all 18 coefficients and observation counts match. Under the paper-note covariance specification, {int(source_audit.paper_note_se_matches_printed.sum())} of 18 standard errors match at three decimal places. Unresolved cases are all five game-level user estimates and four video estimates (W1–W4). W5 videos match. The complete, machine-readable audit is [replication_audit.csv](../results/tables/replication_audit.csv).

## Why matching coefficients need not imply matching standard errors

If a series is normalized by a positive constant m, its logged value changes by the constant −log(m). Country fixed effects plus one common Apple indicator do not absorb every country×platform constant. Such constants can remain in residuals and affect iid/HC1 standard errors, even when a balanced treatment contrast leaves the coefficient unchanged. The supplied do-file states that Tables 5 and 6 used unavailable unnormalized values in the paper.

A synthetic numerical test demonstrates this mechanism: adding country×platform constants to log outcomes leaves the balanced-design treatment coefficient unchanged but changes restricted-model iid/HC1 standard errors. With full unit fixed effects, both the coefficient and standard error remain unchanged. This test is deliberately separated from empirical outputs. It does **not** reconstruct the withheld denominators or prove that normalization explains the exact published discrepancies. No artificial scaling constants are fitted to the published standard errors.

The paired revenue extension already removes country×game×platform normalization constants through within-cell platform gaps and cell fixed effects. That invariance addresses scale; it does not address missingness or platform-specific confounding.

## Source boundary

- [Main article, Tables 4A, 5 and 6](https://doi.org/10.1016/j.ijindorg.2023.102945).
- [Public data package](https://doi.org/10.3886/E186201V1), supplied do-file and README.
- [Official reghdfe documentation](https://scorreia.com/help/reghdfe.html), default and robust covariance definitions.

The publisher lists a supplementary PDF, but attempts to retrieve it did not yield an inspectable file. The full online appendix remains unread; its content is not inferred from the download label. No stronger novelty claim is introduced by this audit.
''')
    (root/'docs/decision_conditions_ja.md').write_text(f'''# 値下げに必要な購入増加率を読む

値下げを判断するには、「購入回数が増えたか」に加え、「値下げと広告収益の減少を埋めるだけ増えたか」を確認する必要があります。

## 実データの推定値を使った条件付きの計算

以下は、課金単価が10.5％低下し、広告1回当たりの収益は変わらないというシナリオです。利用者数と広告視聴の倍率を共通観測日の追加仕様の点推定に固定し、収益維持に必要な利用者1人当たりの購入回数の増加率を逆算しました。

{purchase_table_ja}

同じ仕様の購入回数の推定増加率は **{paired_purchase_pct:.2f}％** です。広告比率が高くなると、このシナリオでは広告視聴の減少を課金で埋める必要も増えます。広告比率100％では、モデル上、課金収益の基準額がゼロなので購入倍率を変えても広告収益の損失は補えません。

この表は、単価・利用者数・広告視聴を固定した会計上の条件です。購入回数が実際にこの水準まで増えることを予測した表ではありません。前提と推定値を含む[CSV](../results/tables/purchase_requirements.csv)には全ゲームの結果も保存しています。

## 増収という判断には、どれくらい余裕があるか

広告比率ゼロの場合でも、必要な購入増加率は約{requirements.iloc[0].required_purchase_change_pct:.1f}％です。推定値の約{paired_purchase_pct:.1f}％との差は約{paired_purchase_pct-requirements.iloc[0].required_purchase_change_pct:.1f}ポイントにとどまります。仮に購入反応をその差だけ大きく推定していたら、他の反応を固定した点推定の増収は消えます。

対数係数で表すと、購入係数から{zero_ad_headroom:.4f}を差し引くと収益倍率が1になります。これは**仮定した過大推定に対する感度**で、実際のバイアスを測った値でも、信頼区間でもありません。変更前のプラセボ係数をそのまま差し引いて補正することもしていません。

価格変更前の動き、短い期間やトレンド調整による結論の変化、推定区間を合わせて考えると、約{threshold:.1f}％という広告比率の分岐点をそのまま実施基準にすることはできません。

## 企業が追加で確認すべきこと

1. 課金と報酬付き広告の売上を、同じ期間・同じ税／手数料の基準で集計する。他の広告や利益とは区別する。
2. 販売商品の構成が変わった後の平均課金単価、広告の実収益、利用者数を同時に確認する。
3. 可能なら同じプラットフォーム内で比較可能な価格実験を行い、日次収益と継続率も追う。今回のiOS対Android比較だけでは同時期の環境変化を除き切れない。

この考え方は他のフリーミアムサービスにも使えますが、ここで推定したゲームの反応率を別のサービスへ流用する根拠はありません。

## 計算式

広告比率sが1未満で、uとpが正の場合、収益維持に必要な購入倍率は

`q_min = max(0, (1/u - s*a*v) / ((1-s)*p))`

です。uは利用者倍率、pは課金単価倍率、aは広告単価倍率、vは広告視聴倍率です。課金収益が購入倍率に反応しない場合は、広告だけで基準収益を満たすか、購入回数では不足を埋められないかを分けています。
''')
    (output/'README.md').write_text('''# Generated results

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
''')
