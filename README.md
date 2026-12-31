# Hue Heritage Visitors Forecasting

**Horizon-specific model selection for daily visitor demand at the Complex of Hue Monuments, Viet Nam**

Data, code and results supporting the manuscript

---

## Authors

**Quan Truong Tan** <sup>1</sup>, **Hoa Tran Thai** <sup>1</sup>, **Thi Ngoc Trang Tran** <sup>2</sup>, **Hieu T. Truong-Nguyen** <sup>1,\*</sup>

<sup>1</sup> University of Economics - Hue University, 99 Ho Dac Di Street, Hue City, Vietnam
<sup>2</sup> Institute of Software Engineering and Artificial Intelligence, Graz University of Technology, Graz, Austria

<sup>\*</sup> Corresponding author: Hieu T. Truong-Nguyen (tnthieu@hueuni.edu.vn)

| Author | Affiliation | ORCID | Email |
|---|---|---|---|
| Quan Truong Tan | University of Economics - Hue University, 99 Ho Dac Di Street, Hue City, Vietnam | [0009-0001-0241-5512](https://orcid.org/0009-0001-0241-5512) | ttquan@hueuni.edu.vn |
| Hoa Tran Thai | University of Economics - Hue University, 99 Ho Dac Di Street, Hue City, Vietnam | [0009-0006-2405-4697](https://orcid.org/0009-0006-2405-4697) | tranthaihoa@hueuni.edu.vn |
| Thi Ngoc Trang Tran | Institute of Software Engineering and Artificial Intelligence, Graz University of Technology, Graz, Austria | — | trang.tran@tugraz.at |
| Hieu T. Truong-Nguyen (corresponding author) | University of Economics - Hue University, 99 Ho Dac Di Street, Hue City, Vietnam | [0009-0005-4331-6026](https://orcid.org/0009-0005-4331-6026) | tnthieu@hueuni.edu.vn |

---

## Summary

Using 1,393 consecutive days of visitor counts (2022-11-01 to 2026-08-24) at three
UNESCO World Heritage sites of the Complex of Hue Monuments, we compare statistical,
machine-learning and deep-learning forecasters at **1-, 7- and 30-day** horizons, with
10 random seeds for every stochastic model and two chronological test blocks.

> **Current results are in [`revision_2027/`](revision_2027/README.md).** The files in
> `results/` and the notebook in `code/` belong to the first release (September 2026).
> There, the TFT had been fitted on the validation days and the models were scored on
> different sets of dates, so its conclusion that TFT is the best model at 7 and 30 days
> no longer holds. The first release is kept for transparency.

**Main findings**

- **1 day.** Random Forest has a lower error than TFT at every site in both test blocks.
  In the second block, a persistence forecast is as good or better.
- **30 days.** A ten-run ensemble of a global TFT has a 29–50% lower MAE than *recursive*
  Random Forest. Training Random Forest *directly* for 30 days closes 79–100% of this gap.
  In the second block the TFT advantage is 22–30%, and its intervals include zero.
- **7 days.** The TFT advantage appears in the main block only.
- The crossover between Random Forest and TFT therefore comes mainly from the recursive
  forecasting strategy, not from the TFT architecture.
- Single TFT runs vary widely; the reported TFT accuracy needs averaging over runs.

### Ensemble MAE (visitors), main test block, 181 common origins

| Site | Model | h = 1 | h = 7 | h = 30 |
|---|---|---|---|---|
| Imperial City | Random Forest, recursive | **577.2** | 1003.5 | 1485.7 |
| Imperial City | Random Forest, direct | **577.2** | 855.1 | **702.1** |
| Imperial City | TFT, one model per site | 961.2 | 936.3 | 858.9 |
| Imperial City | TFT, one global model | 888.5 | **839.2** | 796.2 |
| Minh Mang Tomb | Random Forest, recursive | **134.4** | 177.7 | 226.9 |
| Minh Mang Tomb | Random Forest, direct | **134.4** | 163.8 | 168.9 |
| Minh Mang Tomb | TFT, one model per site | 184.4 | 184.1 | 191.1 |
| Minh Mang Tomb | TFT, one global model | 169.7 | **163.0** | **161.0** |
| Khai Dinh Tomb | Random Forest, recursive | **243.8** | 395.1 | 500.4 |
| Khai Dinh Tomb | Random Forest, direct | **243.8** | 341.2 | 302.1 |
| Khai Dinh Tomb | TFT, one model per site | 349.2 | 325.0 | 312.1 |
| Khai Dinh Tomb | TFT, one global model | 295.6 | **275.8** | **247.9** |

Bold = lowest among these four models. All models, both test blocks, tests and intervals:
`revision_2027/results/`.

---

## Repository structure

```
.
├── data/
│   ├── raw/                                   # 3 site-level daily series (input to the notebook)
│   │   ├── hue_dai_noi_daily_visitors_clean.csv
│   │   ├── hue_lang_minh_mang_daily_visitors_clean.csv
│   │   └── hue_lang_khai_dinh_daily_visitors_clean.csv
│   └── README.md                              # data dictionary and provenance
├── code/
│   ├── Visitors_Forecasting_RF_TFT_perHorizon_v5.ipynb   # first release
│   └── README.md                              # how to run, runtime, configuration
├── results/
│   ├── tables/                                # 12 result tables (CSV)
│   ├── figures/                               # 22 figures (PNG)
│   ├── predictions/                           # per-origin forecasts
│   └── README.md                              # inventory and column definitions
├── revision_2027/                             # CURRENT code, splits and results
├── requirements.txt
├── CITATION.cff
├── AUTHORS.md
├── LICENSE                                    # MIT — code
└── LICENSE-DATA                               # CC BY 4.0 — data and results
```

---

## Data

Daily visitor counts at three heritage sites managed by the Hue Monuments Conservation
Centre, covering **2022-11-01 to 2026-08-24** (1,393 days per site, 4,179 site-days in
total, no missing days and no imputed values — every record carries
`data_quality_flag = observed_complete`).

| Site (Vietnamese) | Site (English) | `destination_id` | Days |
|---|---|---|---|
| Đại Nội | Imperial City (Dai Noi) | 5 | 1,393 |
| Lăng vua Minh Mạng | Minh Mang Tomb | — | 1,393 |
| Lăng vua Khải Định | Khai Dinh Tomb | — | 1,393 |

**Chronological splits** (identical across sites, no shuffling — the split column is
stored in the data so the partition is fixed and reproducible):

| Split | Dates | Days |
|---|---|---|
| train | 2022-11-01 → 2025-07-02 | 975 |
| validation | 2025-07-03 → 2026-01-26 | 208 |
| test | 2026-01-27 → 2026-08-24 | 210 |

See [`data/README.md`](data/README.md) for the full data dictionary.

---

## Methods

**Target.** `visitors = domestic_visitors + international_visitors`, modelled on the
`log1p` scale and evaluated back on the original count scale.

**Horizons.** 1, 7 and 30 days ahead, evaluated by rolling origin over the test block.

**Models.**

| Family | Models |
|---|---|
| Baseline | Persistence, SeasonalNaive-7 |
| Statistical | ETS, SARIMAX, ARIMAX (calendar + holiday exogenous variables) |
| Machine learning | Random Forest: recursive, direct, tuned direct, pooled direct |
| Deep learning | LSTM, DLM, Temporal Fusion Transformer (TFT): local and global |

**Features.** Lags {1,2,3,4,5,6,7,14,21,28} plus calendar variables (weekday, month,
day, day-of-year, weekend indicator) and Vietnamese public-holiday variables (holiday
indicator, days-to-holiday). No weather, event or search-interest covariates are used —
these are deliberately left to future work.

**Protocol.** TFT and tuned Random Forest settings are chosen on the validation block with
models fitted on the training block only, then refitted on train+validation. ETS and
ARIMAX are re-estimated at every origin; SARIMAX keeps its parameters and updates its
state; tree and neural weights stay fixed in the test block. Stochastic models use
**10 seeds** (42, 7, 123, 2024, 1, 99, 256, 512, 77, 2025). All models are scored on the
same 181 origins (27 January to 26 July 2026). A second backtest with 179 origins
(3 July to 28 December 2025) repeats the Random Forest and TFT experiments.

**Zero-visitor days** are closures caused by flooding. They are kept in the data.

**Evaluation.** MAE, RMSE, MAPE and MASE, for single runs and for the ten-run ensemble;
Diebold-Mariano tests with Holm adjustment; 90% Model Confidence Set (1,000 bootstrap
replications, block length `max(h, 10)`); block-bootstrap intervals for MAE differences;
coverage, width and interval score of the 80% and 96% TFT intervals before and after
conformal recalibration; SHAP for the one-day Random Forest; run time.

---

## Reproducing the analysis

The current experiments run from [`revision_2027/`](revision_2027/README.md), which lists
the commands and package versions:

```bash
git clone https://github.com/HOAHCE/Hue_Heritage_Visitors_Forecasting.git
cd Hue_Heritage_Visitors_Forecasting/revision_2027
pip install -r requirements_revision.txt
```

The ETS, SARIMAX, ARIMAX, DLM and LSTM forecasts come from the notebook of the first
release (`code/`, see [`code/README.md`](code/README.md)).

## Key result files

| Content | File in `revision_2027/results/` |
|---|---|
| Errors by model, site and horizon | `metrics_main.csv`, `metrics_bt2.csv` |
| Paired differences and Diebold-Mariano tests | `pairwise_main.csv`, `pairwise_bt2.csv` |
| Model Confidence Set | `mcs_main.csv`, `mcs_bt2.csv` |
| TFT intervals, raw and recalibrated | `intervals_main.csv`, `intervals_bt2.csv` |
| Per-origin forecasts | `predictions_main.csv.gz`, `predictions_bt2.csv.gz` |
| SHAP and run time | `shap_h1.csv`, `timing_cpu1.csv`, `timing_cpu2.csv` |

`main` is the main test block and `bt2` the second backtest.

---

## Management implications

| Horizon | Suggested default | Decision |
|---|---|---|
| 1 day | One-step Random Forest, or a simple benchmark such as persistence or ETS | Daily staffing, ticketing, queue control |
| 7 days | Random Forest trained directly for 7 days | Weekly rostering |
| 30 days | Random Forest trained directly for 30 days; a global TFT ensemble only where a local backtest shows a stable gain | Budgeting, maintenance planning |

Recursive forecasts should be avoided at long horizons. Holidays and flood closures need
manual rules.

---

## Limitations

- Three comparable sites only; transfer to smaller or structurally different sites is untested.
- No exogenous covariates (weather, festivals such as Festival Huế, Google Trends) — demand-shock forecasting is left to future work.
- TFT intervals are not reliably calibrated: raw 80% coverage is 75–87% in the main block but 61–74% in the second backtest.
- TFT results vary strongly between seeds, and the tuning budget was ten configurations.
- Probabilistic forecasts are produced for the TFT only, so the probabilistic comparison is not like-for-like across models.

---

## Licence

- **Code** (`code/`, `revision_2027/code/`): [MIT](LICENSE)
- **Data and results** (`data/`, `results/`, `revision_2027/results/`, `revision_2027/splits/`): [CC BY 4.0](LICENSE-DATA)

## Citation

Please cite both the article and this repository. Machine-readable metadata is in
[`CITATION.cff`](CITATION.cff).

```bibtex
@software{truongtan_hue_heritage_forecasting_2026,
  author  = {Truong Tan, Quan and Tran Thai, Hoa and Tran, Thi Ngoc Trang and Truong-Nguyen, Hieu T.},
  title   = {Hue Heritage Visitors Forecasting: horizon-specific model selection
             for daily visitor demand at Hue Imperial Citadel heritage sites},
  year    = {2026},
  version = {1.0.0},
  url     = {https://github.com/HOAHCE/Hue_Heritage_Visitors_Forecasting},
  license = {MIT}
}
```

## Acknowledgements

We thank the Hue Monuments Conservation Centre (Trung tâm Bảo tồn Di tích Cố đô Huế) for
the visitor-count records underlying this study.

## Contact

Hieu T. Truong-Nguyen — tnthieu@hueuni.edu.vn (corresponding author)
