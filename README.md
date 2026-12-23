# AvtoPark Prognoz: evaluation scripts for bus-fleet failure risk and reserve sizing

Supplementary code of the paper **"From Paper Repair Cards to Daily Decisions: A Decision-Support System for Failure-Risk Forecasting and Reserve Sizing of Urban Bus Fleets"** by Shavkat Khakimov, Navruz Negmatov and Shonazar Abdirakhmonov, submitted to ICAIIT 15(2).

All results of the paper are computed by these scripts from the transcribed repair cards. They are not the source code of the AvtoPark Prognoz web application.

**The repair cards themselves are not in this repository.** `results/cards/` holds the result tables computed from them. `data/synthetic_cards.csv` and `results/synthetic_test/` are artificial and only show that the scripts run; their numbers say nothing about any real fleet.

## Scripts

| Script | Computes | Paper |
|---|---|---|
| `parse_cards.py`, `classify.py`, `prepare_cards.py` | workbook of transcribed cards -> anonymous input table; text rules for service type and part | Sect. 2.1, Table 1 |
| `fleet.py` | shared functions, among them the cleaning of odometer readings | Eqs. (2)-(6) |
| `waiting_sensitivity.py` | waiting share and *q* over a grid of the three thresholds | Sect. 2.2 |
| `failure_rate.py` | fleet failure rate *w*(*L*) | Sect. 3.2 |
| `backtest.py` | rolling-origin evaluation, bootstrap by bus and origin, results per origin, reliability, action levels | Tables 2 and 3, Fig. 4 |
| `figure4.py` | Figure 4 from the output of `backtest.py` | Fig. 4 |
| `reserve_cards.py`, `reserve.py` | blocked buses per route and quarter; reserve under correlation and long outages | Sect. 4.2 |
| `weibull_cards.py` | complete-only and censored Weibull fits with standard errors | Table 4 |
| `censoring.py` | the same estimators on simulated fleets with known parameters | Sect. 4.3 |
| `make_synthetic_cards.py` | artificial cards in the input format | - |

## Results (Supplementary Material S1)

`results/cards/`: `table2.csv`, `auc_differences.csv`, `by_origin.csv` (every forecast origin, both makes), `action_levels.csv`, `reliability.csv`, `weibull_by_origin.csv`, `weibull_parameters.csv`, `waiting_sensitivity.csv`, `reserve_by_quarter.csv`, `failure_rate.txt`, `figure4.png`.
`results/simulation/`: `censoring.csv`, `reserve_sensitivity.csv`.

Column names: `complete` = Weibull fit to complete distances (deployed), `censored` = with right-censored lives, `raw` / `calibrated` = without / with the factor kappa, `AUC_within` = pairs of buses at the same origin.

## Run

```bash
pip install -r requirements.txt
python scripts/backtest.py CARDS.csv OUTPUT_FOLDER first=2023-07
python scripts/weibull_cards.py CARDS.csv weibull.csv
python scripts/waiting_sensitivity.py CARDS.csv waiting.csv
python scripts/reserve_cards.py CARDS.csv reserve.csv
python scripts/failure_rate.py CARDS.csv
python scripts/censoring.py censoring.csv
python scripts/reserve.py reserve_sensitivity.csv
```

Use `data/synthetic_cards.csv` as `CARDS.csv` for a test without real data. Everything runs in about two minutes. Tested with Python 3.13, numpy 2.5, scipy 1.18 and pandas 3.0; random seed 2026. The input format is described in [data/README.md](data/README.md).

## License

Scripts: MIT. Synthetic data and result tables: CC BY 4.0. See [LICENSE](LICENSE).
