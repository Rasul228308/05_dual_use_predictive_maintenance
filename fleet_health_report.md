# Fleet Health Report

## Executive Summary

- Telemetry rows: 20,631
- Units: 100
- Warning horizon: 30 cycles
- Snapshot fraction: 0.90
- Alert threshold: 38
- Assets above threshold: 87
- Inspection capacity used in plan: 12
- Scope: practice dry run for portfolio learning, not a certified maintenance or flight-safety system.

## Input Validation

- PASS: C-MAPSS rows parsed with expected unit, cycle, settings, and sensor columns.
- PASS: RUL labels are derived only for historical backtesting.
- PASS: queue scoring uses current/past sensor state, not future RUL.

## Ethical And Safety Use

- Use for reliability analytics practice, maintenance-priority design, and human review only.
- Do not use to clear aircraft, vehicles, or industrial equipment for operation.
- Do not defer required inspections or override certified engineers based on this score.
- Do not optimize readiness at the expense of crew, passenger, worker, or public safety.
- In defense-adjacent contexts, keep use limited to maintenance, safety, and logistics, not targeting or autonomous harmful operations.

## Backtest Evaluation

| Metric | Value |
| --- | ---: |
| Rows | 20,631 |
| Positive rows within horizon | 3,100 |
| Flagged rows | 5,381 |
| Precision | 0.510 |
| Recall | 0.885 |
| F1 | 0.647 |
| ROC-AUC | 0.963 |
| PR-AUC | 0.882 |
| Top-capacity capture | 1.000 |
| TP / FP / TN / FN | 2745 / 2636 / 14895 / 355 |

## Capacity Plan

- Selected assets for available capacity: 12
- Selected assets actually within warning horizon in backtest: 12
- Monitor-only assets: 13
- Planned maintenance assets: 78
- Inspect-next-window assets: 9
- Safety engineering review assets: 0

## Challenger Benchmark

| Model | ROC-AUC | PR-AUC | Read |
| --- | ---: | ---: | --- |
| Logistic baseline | 0.989 | 0.946 | transparent linear baseline |
| LightGBM challenger | 0.987 | 0.938 | fast tabular GBDT challenger |

- Benchmark uses unit-level split to reduce leakage across the same engine history.
- Benchmark metrics are not safety certification or deployment approval.

## Maintenance Queue

_Showing top 35 of 100 fleet assets._

| Rank | Unit | Cycle | Backtest RUL | Score | Life | Drift | Trend | Action | Reason Codes |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 38 | 174 | 20 | 49 | 45 | 25 | 4 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_6.4 |
| 2 | 55 | 173 | 20 | 49 | 45 | 24 | 5 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_8.8 |
| 3 | 68 | 179 | 20 | 49 | 45 | 24 | 5 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_6.9 |
| 4 | 80 | 166 | 19 | 49 | 45 | 24 | 5 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_7.5 |
| 5 | 3 | 161 | 18 | 48 | 45 | 21 | 6 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_9.9 |
| 6 | 4 | 170 | 19 | 48 | 45 | 22 | 6 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_9.0 |
| 7 | 5 | 242 | 27 | 48 | 45 | 22 | 5 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_6.5 |
| 8 | 63 | 156 | 18 | 48 | 43 | 24 | 5 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_7.6 |
| 9 | 82 | 192 | 22 | 48 | 45 | 22 | 6 | INSPECT_NEXT_WINDOW | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_9.9 |
| 10 | 6 | 169 | 19 | 47 | 45 | 21 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_2_Z_4.5 |
| 11 | 9 | 180 | 21 | 47 | 45 | 21 | 5 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_10.9 |
| 12 | 14 | 162 | 18 | 47 | 45 | 22 | 3 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_5.2 |
| 13 | 21 | 175 | 20 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_5.9 |
| 14 | 25 | 207 | 23 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_5.4 |
| 15 | 26 | 179 | 20 | 47 | 45 | 21 | 5 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_5.6 |
| 16 | 34 | 175 | 20 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_7.0 |
| 17 | 40 | 169 | 19 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_5.0 |
| 18 | 41 | 194 | 22 | 47 | 45 | 21 | 5 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_6.7 |
| 19 | 48 | 207 | 24 | 47 | 45 | 21 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_9.7 |
| 20 | 50 | 178 | 20 | 47 | 45 | 22 | 3 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_6.0 |
| 21 | 51 | 191 | 22 | 47 | 45 | 20 | 5 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_10.5 |
| 22 | 53 | 175 | 20 | 47 | 45 | 20 | 5 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_8.4 |
| 23 | 56 | 247 | 28 | 47 | 45 | 22 | 3 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_6.3 |
| 24 | 64 | 254 | 29 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_4.7 |
| 25 | 71 | 187 | 21 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_6.2 |
| 26 | 75 | 206 | 23 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_15_Z_4.4 |
| 27 | 88 | 191 | 22 | 47 | 45 | 22 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_7.2 |
| 28 | 7 | 233 | 26 | 46 | 45 | 19 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION |
| 29 | 16 | 188 | 21 | 46 | 45 | 21 | 3 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_21_Z_4.0 |
| 30 | 17 | 248 | 28 | 46 | 45 | 21 | 3 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_9_Z_8.1 |
| 31 | 18 | 175 | 20 | 46 | 45 | 19 | 5 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION |
| 32 | 22 | 181 | 21 | 46 | 45 | 21 | 3 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_7_Z_4.4 |
| 33 | 54 | 231 | 26 | 46 | 45 | 19 | 4 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION |
| 34 | 66 | 181 | 21 | 46 | 45 | 20 | 3 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_4_Z_4.0 |
| 35 | 73 | 191 | 22 | 46 | 45 | 21 | 2 | PLAN_MAINTENANCE | HIGH_LIFECYCLE_FRACTION; SENSOR_DRIFT_SENSOR_12_Z_4.1 |

## Analyst Actions

- `SAFETY_ENGINEERING_REVIEW`: review with certified maintenance engineering before operation.
- `INSPECT_NEXT_WINDOW`: prioritize inspection, trend review, and parts/technician readiness.
- `PLAN_MAINTENANCE`: schedule maintenance window and monitor sensor trend.
- `MONITOR_CLOSELY`: increase telemetry review cadence.
- Any real maintenance, dispatch, or grounding decision requires authorized engineering review.

## Inherent Limits

- This is a narrow practice dry run using simulated turbofan degradation data.
- The dataset has no real work orders, part replacements, inspection notes, asset criticality, environment, or safety certification context.
- RUL labels are available only because this is historical run-to-failure data.
- Scores are priorities, not certified probabilities of failure.
- Good benchmark metrics here do not imply production readiness or airworthiness.
