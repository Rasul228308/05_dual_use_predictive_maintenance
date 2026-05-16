# Appendix: Predictive Maintenance Decisions

This project is a compact fleet-health dry run. It is intentionally narrow: one NASA C-MAPSS dataset, one script, one generated report.

## Scope Decision

The goal is to show predictive-maintenance and readiness analytics thinking, not to build a certified maintenance system.

This project demonstrates:

- remaining useful life label creation for historical backtesting
- leakage-aware scoring from current and past telemetry
- sensor drift using robust z-scores
- recent trend features from rolling windows
- limited-capacity maintenance queue
- logistic vs LightGBM benchmark
- explicit safety and ethical constraints

It does not demonstrate real maintenance certification, airworthiness assessment, work-order integration, spare-parts planning, or safety-case approval.

## Methodology

The risk score combines three independent signal groups:

1. Lifecycle score: how far the asset is into a fleet-reference age fraction based on historical failure-cycle distribution.
2. Drift score: how far current active sensors are from early healthy-operation baselines using median/MAD robust z-scores.
3. Trend score: whether recent rolling-window sensor movement follows known degradation directions.

The score is a priority score, not a calibrated failure probability.

The historical RUL label is used only for backtest evaluation and for the report column. It is not used in the scoring heuristic. The score also does not use each engine's final lifetime as an input; it uses a fleet-level reference cycle instead, because a live asset's final lifetime is not known.

## Benchmarking

`--benchmark` compares:

- Logistic baseline: transparent linear classifier for whether RUL is within the warning horizon.
- LightGBM challenger: fast tabular gradient boosting for mixed telemetry features.

LightGBM is a better default challenger here than XGBoost for this dry run because it trains quickly on tabular telemetry, handles the dense numeric feature matrix well, and is easy to rerun inside a small report workflow. XGBoost is still valid, but not automatically better for this small specialist demonstration.

The benchmark uses unit-level split so rows from the same engine history do not appear in both train and test sets.

## Ethical And Safety Considerations

Recommended use:

- predictive-maintenance learning
- reliability analytics practice
- inspection queue design
- maintenance KPI discussion
- safety-review workflow design

Not recommended:

- clearing aircraft, vehicles, or industrial equipment for operation
- deferring required inspections
- overriding certified engineers
- optimizing fleet readiness at the expense of safety
- using the model for targeting, surveillance, or harmful autonomous operations
- replacing legally required maintenance procedures

Even if the score helps prioritize inspections, it is ethically wrong to use it as the only basis for dispatch, grounding, flight, or safety decisions. The safe pattern is decision support for qualified humans.

## Inherent Limits

- C-MAPSS is simulated turbofan degradation data.
- There are no real work orders, inspection findings, part replacements, asset criticality values, environmental conditions, or mission constraints.
- The historical RUL label is available only because the dataset contains run-to-failure trajectories.
- A real deployment would need censored data handling, survival analysis, calibration, engineering sign-off, and safety-case documentation.
- This is a portfolio practice dry run, not an end product.

## Skills Reflected

| Skill Area | Where It Appears |
| --- | --- |
| Time-series features | rolling recent-vs-previous sensor trends |
| Predictive maintenance | RUL labels and warning horizon |
| Robust statistics | median/MAD robust z-score |
| Classification metrics | ROC-AUC, PR-AUC, precision, recall, F1 |
| LightGBM | optional challenger benchmark |
| Logistic regression | transparent baseline benchmark |
| Leakage prevention | unit-level split and no future RUL in scoring |
| Business translation | inspection capacity and maintenance queue |
| Ethical review | safety limits and human-engineering review |

## Next Extensions

1. Add confidence intervals and bootstrap uncertainty.
2. Add survival modeling for censored assets.
3. Add part-level work-order and replacement history.
4. Add spare-parts and technician constraints.
5. Add calibrated probabilities and lead-time curves.
6. Add a small API only after the batch report logic is stable.
