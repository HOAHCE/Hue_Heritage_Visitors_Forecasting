# Revised experiments (TAIMMA 2027)

These files support the revised paper. They replace the TFT and Random Forest results in `../results`, where the TFT had been fitted on the validation days.

| Folder | Content |
|---|---|
| `code/` | `make_data.py` (features and holidays), `rf_run.py` (Random Forest variants), `tft_run.py` (local and global TFT), `analyse.py` (metrics, tests, intervals), `extra.py`, `timing*.py` |
| `splits/` | block boundaries, forecast origins and holiday dates |
| `results/` | per-origin predictions, metrics, MCS, pairwise tests, intervals, SHAP and timing for the main block and the second backtest (`bt2`) |
| `results/tft_units/` | one file per TFT configuration (`*_tune_*`, with parameters, chosen epoch and validation loss) and per seed (`*_seed_*`, with all quantiles) |

## Run

```
cd code
python make_data.py ../../data/raw
mkdir -p work/units work/res
python rf_run.py main;  python rf_run.py bt2
python tft_run.py work/units main,bt2        # can be started in several processes
python analyse.py main PATH/multi_predictions.csv work/res
python analyse.py bt2  PATH/multi_predictions.csv work/res
```

`multi_predictions.csv` holds the ETS, SARIMAX, ARIMAX, DLM and LSTM forecasts of the notebook in `../code`.

Site codes: IC = Imperial City, MM = Minh Mang Tomb, KD = Khai Dinh Tomb. Days with zero visitors are flood closures.
Seeds: 42, 7, 123, 2024, 1, 99, 256, 512, 77, 2025. The search space and its ten sampled configurations are defined at the top of `rf_run.py` and `tft_run.py`.
