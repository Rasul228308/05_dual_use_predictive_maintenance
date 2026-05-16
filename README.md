# Dual-Use Predictive Maintenance

Minimal fleet health and maintenance-priority dry run using NASA C-MAPSS turbofan data.

It reads engine telemetry, derives remaining useful life labels for historical backtesting, scores asset health from lifecycle, sensor drift, and sensor trends, then writes a maintenance queue with safety limits and ethical-use notes.

This is a practice project, not a certified maintenance or flight-safety product.

## Files

| File | Purpose |
| --- | --- |
| `maintain.py` | Runnable predictive-maintenance dry run with self-tests. |
| `fleet_health_report.md` | Generated fleet maintenance queue and evaluation report. |
| `DATASET.md` | Kaggle dataset source and scope constraints. |
| `appendix.md` | Methodology, model choices, tests, ethics, and limitations. |

## Run

```powershell
python maintain.py kaggle_raw/CMaps/train_FD001.txt --benchmark --output fleet_health_report.md
```

Run self-tests:

```powershell
python maintain.py --self-test
```

Use a stricter inspection threshold:

```powershell
python maintain.py kaggle_raw/CMaps/train_FD001.txt --threshold 45 --capacity 10
```

## What It Shows

- time-aware RUL label creation
- leakage-aware unit split for benchmarking
- sensor drift using robust z-scores
- trend features from recent rolling windows
- risk queue under limited inspection capacity
- recall/precision at an operational warning horizon
- logistic vs LightGBM challenger benchmark

## Ethical Scope

Use this for learning, reliability analytics practice, and maintenance-prioritization design. Do not use it to clear aircraft or industrial equipment for operation, defer required inspections, override certified engineers, or optimize readiness at the expense of safety. For dual-use contexts, keep the work oriented toward maintenance, safety, and logistics, not targeting, surveillance, or autonomous harmful operations.
