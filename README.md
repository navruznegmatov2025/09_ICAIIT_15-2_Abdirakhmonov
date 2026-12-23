# AvtoPark Prognoz: evaluation scripts for bus-fleet failure risk and reserve sizing

Supplementary code of the paper **"From Paper Repair Cards to Daily Decisions: A Decision-Support System for Failure-Risk Forecasting and Reserve Sizing of Urban Bus Fleets"** by Shavkat Khakimov, Navruz Negmatov and Shonazar Abdirakhmonov, submitted to ICAIIT 15(2).

The scripts re-implement the evaluation protocol of the paper and add the analyses asked for in review. They are not the source code of the AvtoPark Prognoz web application.

**The real repair cards are not in this repository.** `data/synthetic_cards.csv` and everything in `results/synthetic_test/` are artificial; they only show that the scripts run and what the output looks like. Their numbers say nothing about any real fleet.

## Scripts

| Script | Computes | Paper |
|---|---|---|
| `scripts/censoring.py` | Weibull fits with and without censored lives on simulated fleets with known truth | Table 3 |
| `scripts/reserve.py` | reserve check, correlation between buses, outages of several days | Sect. 4.2, Eq. (6) |
| `scripts/backtest.py` | rolling-origin evaluation: deployed and censored Weibull models, raw and calibrated, logistic regression, recent count; AUC, top 5, Brier score, results per origin, reliability table, action levels, joint bus and origin bootstrap | protocol of Table 2 and Fig. 4 |
| `scripts/waiting_sensitivity.py` | waiting share and blocking ratio *q* over a grid of the three thresholds | Eqs. (2), (3) |
| `scripts/make_synthetic_cards.py` | artificial cards in the input format | – |
| `scripts/fleet.py` | shared functions | Eqs. (2)–(6) |

## Run

```bash
pip install -r requirements.txt
python scripts/censoring.py results/table3_censoring.csv
python scripts/reserve.py results/reserve_sensitivity.csv
python scripts/backtest.py CARDS.csv OUTPUT_FOLDER            # optional: first=2023-07 horizon=30
python scripts/waiting_sensitivity.py CARDS.csv OUTPUT.csv
```

Test without real data: use `data/synthetic_cards.csv` as `CARDS.csv`. The whole set runs in under a minute. Tested with Python 3.13, numpy 2.5, scipy 1.18 and pandas 3.0; random seed 2026.

The input format is described in [data/README.md](data/README.md).

## License

Scripts: MIT. Synthetic data and result tables: CC BY 4.0. See [LICENSE](LICENSE).
