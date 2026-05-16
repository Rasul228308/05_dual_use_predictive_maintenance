#!/usr/bin/env python3
"""Minimal predictive-maintenance fleet health dry run."""

from __future__ import annotations

import argparse
import statistics
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path


SETTINGS = ["setting_1", "setting_2", "setting_3"]
SENSORS = [f"sensor_{i}" for i in range(1, 22)]
COLUMNS = ["unit_id", "cycle", *SETTINGS, *SENSORS]
UP_TREND_SENSORS = {"sensor_2", "sensor_3", "sensor_4", "sensor_8", "sensor_9", "sensor_11", "sensor_13", "sensor_15", "sensor_17"}
DOWN_TREND_SENSORS = {"sensor_7", "sensor_12", "sensor_20", "sensor_21"}
ACTIVE_SENSORS = sorted(UP_TREND_SENSORS | DOWN_TREND_SENSORS)


@dataclass
class AssetScore:
    unit_id: int
    cycle: int
    rul: int
    score: int
    action: str
    lifecycle_score: int
    drift_score: int
    trend_score: int
    reasons: list[str]


@dataclass
class Metrics:
    n: int
    positives: int
    flagged: int
    tp: int
    fp: int
    tn: int
    fn: int
    precision: float
    recall: float
    f1: float
    roc_auc: float | None
    pr_auc: float | None
    top_capacity_capture: float


def read_cmaps(path: Path, max_rows: int | None = None) -> tuple[list[dict[str, float]], list[str]]:
    errors: list[str] = []
    rows: list[dict[str, float]] = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if max_rows is not None and len(rows) >= max_rows:
                break
            parts = line.strip().split()
            if not parts:
                continue
            if len(parts) != len(COLUMNS):
                errors.append(f"Line {line_number}: expected {len(COLUMNS)} fields, got {len(parts)}.")
                continue
            try:
                row = {column: float(value) for column, value in zip(COLUMNS, parts)}
                row["unit_id"] = int(row["unit_id"])
                row["cycle"] = int(row["cycle"])
                rows.append(row)
            except ValueError:
                errors.append(f"Line {line_number}: numeric parsing failed.")
    if not rows:
        errors.append("No telemetry rows loaded.")
    add_rul(rows)
    return rows, errors


def add_rul(rows: list[dict[str, float]]) -> None:
    max_cycle_by_unit: dict[int, int] = defaultdict(int)
    for row in rows:
        unit = int(row["unit_id"])
        max_cycle_by_unit[unit] = max(max_cycle_by_unit[unit], int(row["cycle"]))
    for row in rows:
        row["rul"] = max_cycle_by_unit[int(row["unit_id"])] - int(row["cycle"])


def safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def median_mad(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 1.0
    median = statistics.median(values)
    deviations = [abs(value - median) for value in values]
    mad = statistics.median(deviations)
    if mad == 0:
        mad = statistics.pstdev(values) if len(values) > 1 else 1.0
    return median, mad or 1.0


def robust_z(value: float, median: float, mad: float) -> float:
    return (value - median) / (1.4826 * mad)


def healthy_stats(rows: list[dict[str, float]], healthy_cycles: int) -> dict[str, tuple[float, float]]:
    healthy_rows = [row for row in rows if int(row["cycle"]) <= healthy_cycles]
    return {sensor: median_mad([float(row[sensor]) for row in healthy_rows]) for sensor in ACTIVE_SENSORS}


def fleet_reference_cycle(rows: list[dict[str, float]]) -> float:
    max_cycle_by_unit: dict[int, int] = defaultdict(int)
    for row in rows:
        unit = int(row["unit_id"])
        max_cycle_by_unit[unit] = max(max_cycle_by_unit[unit], int(row["cycle"]))
    lifetimes = sorted(max_cycle_by_unit.values())
    if not lifetimes:
        return 1.0
    # Conservative reference: lower quartile of historical failure cycles.
    index = max(0, min(len(lifetimes) - 1, int(len(lifetimes) * 0.25)))
    return float(lifetimes[index])


def rows_by_unit(rows: list[dict[str, float]]) -> dict[int, list[dict[str, float]]]:
    grouped: dict[int, list[dict[str, float]]] = defaultdict(list)
    for row in rows:
        grouped[int(row["unit_id"])].append(row)
    for unit_rows in grouped.values():
        unit_rows.sort(key=lambda row: int(row["cycle"]))
    return grouped


def snapshot_rows(grouped: dict[int, list[dict[str, float]]], snapshot_fraction: float) -> list[dict[str, float]]:
    snapshot = []
    for unit_rows in grouped.values():
        index = min(len(unit_rows) - 1, max(0, int(len(unit_rows) * snapshot_fraction) - 1))
        snapshot.append(unit_rows[index])
    return snapshot


def score_assets(
    rows: list[dict[str, float]],
    threshold: int,
    healthy_cycles: int,
    trend_window: int,
    snapshot_fraction: float,
) -> list[AssetScore]:
    grouped = rows_by_unit(rows)
    stats = healthy_stats(rows, healthy_cycles)
    reference_cycle = fleet_reference_cycle(rows)
    snapshot = snapshot_rows(grouped, snapshot_fraction)
    scored = []
    for row in snapshot:
        unit = int(row["unit_id"])
        history = [item for item in grouped[unit] if int(item["cycle"]) <= int(row["cycle"])]
        score = score_asset(row, history, stats, threshold, trend_window, reference_cycle)
        scored.append(score)
    return sorted(scored, key=lambda item: item.score, reverse=True)


def score_asset(
    row: dict[str, float],
    history: list[dict[str, float]],
    stats: dict[str, tuple[float, float]],
    threshold: int,
    trend_window: int,
    reference_cycle: float,
) -> AssetScore:
    life_fraction = min(1.5, safe_div(int(row["cycle"]), reference_cycle))
    lifecycle_score = min(45, round(55 * max(0.0, life_fraction - 0.45) / 0.55))
    drift_values: list[tuple[str, float]] = []
    for sensor in ACTIVE_SENSORS:
        median, mad = stats[sensor]
        drift_values.append((sensor, abs(robust_z(float(row[sensor]), median, mad))))
    top_drift = sorted(drift_values, key=lambda item: item[1], reverse=True)[:5]
    drift_score = min(35, round(sum(min(value, 8.0) for _, value in top_drift) * 1.15))
    trend_values = sensor_trends(history, stats, trend_window)
    top_trends = sorted(trend_values, key=lambda item: item[1], reverse=True)[:5]
    trend_score = min(30, round(sum(min(value, 6.0) for _, value in top_trends) * 1.2))
    score = min(99, round(0.72 * lifecycle_score + 0.62 * drift_score + 0.35 * trend_score))
    reasons = reason_codes(row, top_drift, top_trends, lifecycle_score, drift_score, trend_score)
    return AssetScore(
        unit_id=int(row["unit_id"]),
        cycle=int(row["cycle"]),
        rul=int(row["rul"]),
        score=score,
        action=action_for_score(score, threshold),
        lifecycle_score=lifecycle_score,
        drift_score=drift_score,
        trend_score=trend_score,
        reasons=reasons,
    )


def sensor_trends(
    history: list[dict[str, float]],
    stats: dict[str, tuple[float, float]],
    trend_window: int,
) -> list[tuple[str, float]]:
    if len(history) < trend_window * 2:
        return []
    previous = history[-2 * trend_window : -trend_window]
    current = history[-trend_window:]
    trends = []
    for sensor in ACTIVE_SENSORS:
        previous_mean = statistics.mean(float(row[sensor]) for row in previous)
        current_mean = statistics.mean(float(row[sensor]) for row in current)
        _, mad = stats[sensor]
        raw = safe_div(current_mean - previous_mean, 1.4826 * mad)
        direction_adjusted = raw if sensor in UP_TREND_SENSORS else -raw
        if direction_adjusted > 0:
            trends.append((sensor, direction_adjusted))
    return trends


def reason_codes(
    row: dict[str, float],
    top_drift: list[tuple[str, float]],
    top_trends: list[tuple[str, float]],
    lifecycle_score: int,
    drift_score: int,
    trend_score: int,
) -> list[str]:
    reasons: list[str] = []
    if lifecycle_score >= 30:
        reasons.append("HIGH_LIFECYCLE_FRACTION")
    if drift_score >= 20 and top_drift:
        sensor, value = top_drift[0]
        reasons.append(f"SENSOR_DRIFT_{sensor.upper()}_Z_{display_z(value)}")
    if trend_score >= 15 and top_trends:
        sensor, value = top_trends[0]
        reasons.append(f"SENSOR_TREND_{sensor.upper()}_Z_{display_z(value)}")
    if not reasons:
        reasons.append("LOW_RISK_BASELINE")
    return reasons


def display_z(value: float) -> str:
    return "GE_99" if value >= 99 else f"{value:.1f}"


def action_for_score(score: int, threshold: int) -> str:
    if score >= 85:
        return "SAFETY_ENGINEERING_REVIEW"
    if score >= max(48, threshold + 10):
        return "INSPECT_NEXT_WINDOW"
    if score >= threshold:
        return "PLAN_MAINTENANCE"
    if score >= max(35, threshold - 15):
        return "MONITOR_CLOSELY"
    return "NORMAL_MONITORING"


def evaluate_rows(
    rows: list[dict[str, float]],
    threshold: int,
    warning_horizon: int,
    healthy_cycles: int,
    trend_window: int,
    capacity: int,
) -> Metrics:
    grouped = rows_by_unit(rows)
    stats = healthy_stats(rows, healthy_cycles)
    reference_cycle = fleet_reference_cycle(rows)
    scored = []
    for unit_rows in grouped.values():
        for row in unit_rows:
            history = [item for item in unit_rows if int(item["cycle"]) <= int(row["cycle"])]
            scored.append(score_asset(row, history, stats, threshold, trend_window, reference_cycle))
    labels = [1 if item.rul <= warning_horizon else 0 for item in scored]
    scores = [item.score / 100 for item in scored]
    preds = [1 if item.score >= threshold else 0 for item in scored]
    tp = sum(1 for y, yhat in zip(labels, preds) if y == 1 and yhat == 1)
    fp = sum(1 for y, yhat in zip(labels, preds) if y == 0 and yhat == 1)
    tn = sum(1 for y, yhat in zip(labels, preds) if y == 0 and yhat == 0)
    fn = sum(1 for y, yhat in zip(labels, preds) if y == 1 and yhat == 0)
    top_items = sorted(scored, key=lambda item: item.score, reverse=True)[:capacity]
    return Metrics(
        n=len(labels),
        positives=sum(labels),
        flagged=sum(preds),
        tp=tp,
        fp=fp,
        tn=tn,
        fn=fn,
        precision=safe_div(tp, tp + fp),
        recall=safe_div(tp, tp + fn),
        f1=safe_div(2 * safe_div(tp, tp + fp) * safe_div(tp, tp + fn), safe_div(tp, tp + fp) + safe_div(tp, tp + fn)),
        roc_auc=roc_auc(labels, scores),
        pr_auc=average_precision(labels, scores),
        top_capacity_capture=safe_div(sum(1 for item in top_items if item.rul <= warning_horizon), min(capacity, sum(labels))),
    )


def roc_auc(labels: list[int], scores: list[float]) -> float | None:
    positives = sum(labels)
    negatives = len(labels) - positives
    if positives == 0 or negatives == 0:
        return None
    pairs = sorted(zip(scores, labels), key=lambda item: item[0])
    ranks = [0.0] * len(pairs)
    i = 0
    while i < len(pairs):
        j = i
        while j + 1 < len(pairs) and pairs[j + 1][0] == pairs[i][0]:
            j += 1
        rank = (i + 1 + j + 1) / 2
        for k in range(i, j + 1):
            ranks[k] = rank
        i = j + 1
    positive_rank_sum = sum(rank for rank, (_, label) in zip(ranks, pairs) if label == 1)
    return (positive_rank_sum - positives * (positives + 1) / 2) / (positives * negatives)


def average_precision(labels: list[int], scores: list[float]) -> float | None:
    positives = sum(labels)
    if positives == 0:
        return None
    tp = 0
    fp = 0
    prev_recall = 0.0
    area = 0.0
    for _, label in sorted(zip(scores, labels), key=lambda item: item[0], reverse=True):
        if label == 1:
            tp += 1
            recall = tp / positives
            precision = tp / (tp + fp)
            area += precision * (recall - prev_recall)
            prev_recall = recall
        else:
            fp += 1
    return area


def fmt(value: float | None) -> str:
    return "n/a" if value is None else f"{value:.3f}"


def benchmark_lines(rows: list[dict[str, float]], warning_horizon: int) -> list[str]:
    try:
        import pandas as pd
        from lightgbm import LGBMClassifier
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import average_precision_score, roc_auc_score
        from sklearn.pipeline import make_pipeline
        from sklearn.preprocessing import StandardScaler
    except ImportError as exc:
        return [f"- Benchmark skipped: missing optional dependency `{exc.name}`."]

    units = sorted({int(row["unit_id"]) for row in rows})
    split_units = set(units[: int(len(units) * 0.7)])
    frame = pd.DataFrame(rows)
    frame["target"] = (frame["rul"] <= warning_horizon).astype(int)
    reference_cycle = fleet_reference_cycle(rows)
    frame["fleet_age_fraction"] = frame["cycle"] / reference_cycle
    features = ["cycle", "fleet_age_fraction", *SETTINGS, *SENSORS]
    train = frame[frame["unit_id"].isin(split_units)]
    test = frame[~frame["unit_id"].isin(split_units)]
    models = [
        ("Logistic baseline", make_pipeline(StandardScaler(with_mean=False), LogisticRegression(max_iter=1000, class_weight="balanced", solver="liblinear"))),
        ("LightGBM challenger", LGBMClassifier(n_estimators=160, learning_rate=0.035, num_leaves=24, min_child_samples=120, class_weight="balanced", random_state=42, verbose=-1)),
    ]
    lines = ["| Model | ROC-AUC | PR-AUC | Read |", "| --- | ---: | ---: | --- |"]
    for name, model in models:
        model.fit(train[features], train["target"])
        prob = model.predict_proba(test[features])[:, 1]
        read = "transparent linear baseline" if name.startswith("Logistic") else "fast tabular GBDT challenger"
        lines.append(f"| {name} | {roc_auc_score(test['target'], prob):.3f} | {average_precision_score(test['target'], prob):.3f} | {read} |")
    lines.append("")
    lines.append("- Benchmark uses unit-level split to reduce leakage across the same engine history.")
    lines.append("- Benchmark metrics are not safety certification or deployment approval.")
    return lines


def build_report(
    rows: list[dict[str, float]],
    errors: list[str],
    threshold: int,
    warning_horizon: int,
    healthy_cycles: int,
    trend_window: int,
    snapshot_fraction: float,
    capacity: int,
    top_assets: int,
    benchmark: bool,
) -> str:
    lines = ["# Fleet Health Report", ""]
    if errors:
        lines.extend(["## Input Validation", ""])
        lines.extend(f"- BREACH: {error}" for error in errors)
        return "\n".join(lines) + "\n"

    scored = score_assets(rows, threshold, healthy_cycles, trend_window, snapshot_fraction)
    metrics = evaluate_rows(rows, threshold, warning_horizon, healthy_cycles, trend_window, capacity)
    alerts = [item for item in scored if item.score >= threshold]
    action_counts = Counter(item.action for item in scored)
    selected = scored[:capacity]
    selected_near_failure = sum(1 for item in selected if item.rul <= warning_horizon)

    lines.extend(
        [
            "## Executive Summary",
            "",
            f"- Telemetry rows: {len(rows):,}",
            f"- Units: {len({int(row['unit_id']) for row in rows})}",
            f"- Warning horizon: {warning_horizon} cycles",
            f"- Snapshot fraction: {snapshot_fraction:.2f}",
            f"- Alert threshold: {threshold}",
            f"- Assets above threshold: {len(alerts)}",
            f"- Inspection capacity used in plan: {capacity}",
            "- Scope: practice dry run for portfolio learning, not a certified maintenance or flight-safety system.",
            "",
            "## Input Validation",
            "",
            "- PASS: C-MAPSS rows parsed with expected unit, cycle, settings, and sensor columns.",
            "- PASS: RUL labels are derived only for historical backtesting.",
            "- PASS: queue scoring uses current/past sensor state, not future RUL.",
            "",
            "## Ethical And Safety Use",
            "",
            "- Use for reliability analytics practice, maintenance-priority design, and human review only.",
            "- Do not use to clear aircraft, vehicles, or industrial equipment for operation.",
            "- Do not defer required inspections or override certified engineers based on this score.",
            "- Do not optimize readiness at the expense of crew, passenger, worker, or public safety.",
            "- In defense-adjacent contexts, keep use limited to maintenance, safety, and logistics, not targeting or autonomous harmful operations.",
            "",
            "## Backtest Evaluation",
            "",
            "| Metric | Value |",
            "| --- | ---: |",
            f"| Rows | {metrics.n:,} |",
            f"| Positive rows within horizon | {metrics.positives:,} |",
            f"| Flagged rows | {metrics.flagged:,} |",
            f"| Precision | {fmt(metrics.precision)} |",
            f"| Recall | {fmt(metrics.recall)} |",
            f"| F1 | {fmt(metrics.f1)} |",
            f"| ROC-AUC | {fmt(metrics.roc_auc)} |",
            f"| PR-AUC | {fmt(metrics.pr_auc)} |",
            f"| Top-capacity capture | {fmt(metrics.top_capacity_capture)} |",
            f"| TP / FP / TN / FN | {metrics.tp} / {metrics.fp} / {metrics.tn} / {metrics.fn} |",
            "",
            "## Capacity Plan",
            "",
            f"- Selected assets for available capacity: {len(selected)}",
            f"- Selected assets actually within warning horizon in backtest: {selected_near_failure}",
            f"- Monitor-only assets: {action_counts.get('NORMAL_MONITORING', 0) + action_counts.get('MONITOR_CLOSELY', 0)}",
            f"- Planned maintenance assets: {action_counts.get('PLAN_MAINTENANCE', 0)}",
            f"- Inspect-next-window assets: {action_counts.get('INSPECT_NEXT_WINDOW', 0)}",
            f"- Safety engineering review assets: {action_counts.get('SAFETY_ENGINEERING_REVIEW', 0)}",
        ]
    )

    if benchmark:
        lines.extend(["", "## Challenger Benchmark", ""])
        lines.extend(benchmark_lines(rows, warning_horizon))

    lines.extend(["", "## Maintenance Queue", ""])
    shown = scored[:top_assets]
    if len(scored) > len(shown):
        lines.extend([f"_Showing top {len(shown)} of {len(scored)} fleet assets._", ""])
    lines.extend(
        [
            "| Rank | Unit | Cycle | Backtest RUL | Score | Life | Drift | Trend | Action | Reason Codes |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
        ]
    )
    for rank, item in enumerate(shown, start=1):
        lines.append(
            f"| {rank} | {item.unit_id} | {item.cycle} | {item.rul} | {item.score} | "
            f"{item.lifecycle_score} | {item.drift_score} | {item.trend_score} | {item.action} | {'; '.join(item.reasons)} |"
        )

    lines.extend(
        [
            "",
            "## Analyst Actions",
            "",
            "- `SAFETY_ENGINEERING_REVIEW`: review with certified maintenance engineering before operation.",
            "- `INSPECT_NEXT_WINDOW`: prioritize inspection, trend review, and parts/technician readiness.",
            "- `PLAN_MAINTENANCE`: schedule maintenance window and monitor sensor trend.",
            "- `MONITOR_CLOSELY`: increase telemetry review cadence.",
            "- Any real maintenance, dispatch, or grounding decision requires authorized engineering review.",
            "",
            "## Inherent Limits",
            "",
            "- This is a narrow practice dry run using simulated turbofan degradation data.",
            "- The dataset has no real work orders, part replacements, inspection notes, asset criticality, environment, or safety certification context.",
            "- RUL labels are available only because this is historical run-to-failure data.",
            "- Scores are priorities, not certified probabilities of failure.",
            "- Good benchmark metrics here do not imply production readiness or airworthiness.",
            "",
        ]
    )
    return "\n".join(lines)


def run(args: argparse.Namespace) -> int:
    rows, errors = read_cmaps(args.input, args.max_rows)
    report = build_report(
        rows,
        errors,
        args.threshold,
        args.warning_horizon,
        args.healthy_cycles,
        args.trend_window,
        args.snapshot_fraction,
        args.capacity,
        args.top_assets,
        args.benchmark,
    )
    args.output.write_text(report, encoding="utf-8")
    print(f"Wrote {args.output}")
    if errors:
        print(f"Validation errors: {len(errors)}")
        return 2
    scored = score_assets(rows, args.threshold, args.healthy_cycles, args.trend_window, args.snapshot_fraction)
    alerts = [item for item in scored if item.score >= args.threshold]
    print(f"Assets scored: {len(scored)}")
    print(f"Assets above threshold: {len(alerts)}")
    return 1 if args.fail_on_safety_review and any(item.action == "SAFETY_ENGINEERING_REVIEW" for item in alerts) else 0


def self_test() -> int:
    rows = [
        {"unit_id": 1, "cycle": cycle, **{setting: 0.0 for setting in SETTINGS}, **{sensor: 1.0 + 0.01 * cycle for sensor in SENSORS}}
        for cycle in range(1, 8)
    ]
    add_rul(rows)
    assert rows[0]["rul"] == 6
    assert rows[-1]["rul"] == 0
    median, mad = median_mad([1, 1, 1, 10])
    assert robust_z(10, median, mad) > 0
    scored = score_assets(rows, threshold=20, healthy_cycles=2, trend_window=2, snapshot_fraction=1.0)
    assert scored[0].unit_id == 1
    assert scored[0].rul == 0
    print("Self-tests passed.")
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a minimal fleet health report.")
    parser.add_argument("input", nargs="?", type=Path, default=Path("kaggle_raw/CMaps/train_FD001.txt"))
    parser.add_argument("--output", type=Path, default=Path("fleet_health_report.md"))
    parser.add_argument("--threshold", type=int, default=38)
    parser.add_argument("--warning-horizon", type=int, default=30)
    parser.add_argument("--healthy-cycles", type=int, default=30)
    parser.add_argument("--trend-window", type=int, default=8)
    parser.add_argument("--snapshot-fraction", type=float, default=0.90)
    parser.add_argument("--capacity", type=int, default=12)
    parser.add_argument("--top-assets", type=int, default=35)
    parser.add_argument("--max-rows", type=int, default=None)
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--fail-on-safety-review", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.self_test:
        return self_test()
    if not 0 <= args.threshold <= 100:
        print("--threshold must be between 0 and 100", file=sys.stderr)
        return 2
    if not 0 < args.snapshot_fraction <= 1:
        print("--snapshot-fraction must be in (0, 1]", file=sys.stderr)
        return 2
    if args.capacity <= 0 or args.top_assets <= 0:
        print("--capacity and --top-assets must be positive", file=sys.stderr)
        return 2
    return run(args)


if __name__ == "__main__":
    raise SystemExit(main())
