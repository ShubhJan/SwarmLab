"""Run-level summaries and paired, seed-blocked contrasts."""

from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, t

KEY = ["study", "strategy", "environment", "ants", "steps", "alpha", "evaporation", "diffusion"]
MEASURES = [
    "delivered", "remaining", "in_transit", "per_1000_steps", "per_ant",
    "first_discovery", "first_delivery", "completed_trips", "average_trip",
    "total_trip_length", "discovery_success", "delivery_success", "exhausted",
    "total_pheromone", "max_pheromone", "steps_per_second", "engine_seconds",
    "occupied_cells", "path_revisit_percent", "reversals",
]
BOOT_SEED = 75319
DRAWS = 10_000


def summaries(frame, keys, measures):
    """Student intervals across independent runs, excluding absent events per metric."""
    values = frame.melt(id_vars=keys, value_vars=measures, var_name="metric")
    values["value"] = pd.to_numeric(values["value"])
    result = (values.groupby(keys + ["metric"])["value"]
              .agg(n="count", runs="size", mean="mean", median="median", sd="std").reset_index())
    n = result["n"].where(result["n"] >= 2)
    margin = t.ppf(0.975, n - 1) * result["sd"] / np.sqrt(n)
    result["ci_low"] = result["mean"] - margin
    result["ci_high"] = result["mean"] + margin
    return result


def contrast(baseline, treatment):
    """Compute treatment minus random on aligned observations, resampling whole pairs."""
    base = np.asarray(baseline, dtype=float)
    other = np.asarray(treatment, dtype=float)
    if base.ndim != 1 or base.shape != other.shape or not base.size:
        raise ValueError("Expected nonempty paired observations")
    delta = other - base
    n = len(delta)
    mean = delta.mean()
    sd = delta.std(ddof=1) if n >= 2 else np.nan
    low = high = np.nan
    if n >= 2:
        rng = np.random.default_rng(BOOT_SEED)
        samples = rng.choice(delta, size=(DRAWS, n), replace=True)
        low, high = np.quantile(samples.mean(axis=1), [0.025, 0.975])
    wins, losses = int((delta > 0).sum()), int((delta < 0).sum())
    sign_p = binomtest(wins, wins + losses).pvalue if wins + losses else np.nan
    return dict(n_pairs=n, random_mean=base.mean(), strategy_mean=other.mean(),
                mean_difference=mean, median_difference=np.median(delta), difference_sd=sd,
                improvement_percent=100*mean/base.mean() if base.mean() else np.nan,
                bootstrap_low=low, bootstrap_high=high, cohen_dz=mean/sd if sd > 0 else np.nan,
                wins=wins, ties=n-wins-losses, losses=losses, sign_p_two_sided=sign_p)


def paired(frame):
    keys = [k for k in KEY if k != "strategy"]
    rows = []
    for group, data in frame.groupby(keys):
        if "random" not in set(data.strategy):
            continue
        matched = data.pivot(index="seed", columns="strategy", values="delivered").sort_index()
        if matched.isna().any().any():
            raise ValueError("Missing seed in paired comparison")
        for name in matched.columns.drop("random"):
            rows.append(dict(zip(keys, group), strategy=name,
                             **contrast(matched["random"], matched[name])))
    return pd.DataFrame(rows, columns=keys + ["strategy"] + list(contrast([0], [0])))


def validate(rows):
    seen = set()
    for row in rows:
        case = row["case_id"]
        food = [row[k] for k in ("delivered", "remaining", "in_transit")]
        if case in seen or min(food) < 0 or sum(food) != row["initial_food"]:
            raise ValueError(f"Duplicate case or invalid food balance in {case}")
        seen.add(case)
        curve = np.asarray(row["curve"])
        if (tuple(curve[0]) != (0, 0) or tuple(curve[-1]) != (row["steps"], row["delivered"])
                or np.any(np.diff(curve[:, 0]) <= 0) or np.any(np.diff(curve[:, 1]) < 0)):
            raise ValueError(f"Invalid cumulative observations in {case}")
        if (row["completed_trips"] != row["delivered"]
                or bool(row["delivered"]) != (row["first_delivery"] is not None)
                or bool(row["delivered"]) != (row["average_trip"] is not None)):
            raise ValueError(f"Inconsistent delivery events in {case}")


def export(rows: list[dict], folder: Path):
    validate(rows)
    raw, summary = folder / "raw", folder / "summary"
    for directory in (raw, summary):
        directory.mkdir(parents=True, exist_ok=True)
    runs = pd.DataFrame(rows).drop(columns="curve")
    runs = runs[["case_id", "studies", "seed", *KEY[1:], "initial_food", *MEASURES]]
    runs.to_csv(raw / "runs.csv", index=False)
    curves = pd.DataFrame([(r["case_id"], step, food) for r in rows for step, food in r["curve"]],
                          columns=["case_id", "step", "delivered"])
    curves.to_csv(raw / "cumulative.csv", index=False)
    # Expand memberships only for analysis. A shared control occurs once per study.
    expanded = runs.assign(study=runs.studies.str.split("|")).explode("study")
    if expanded.duplicated(KEY + ["seed"]).any():
        raise ValueError("A seed appears twice in the same condition")
    stats = summaries(expanded, KEY, MEASURES)
    stats.to_csv(summary / "statistics.csv", index=False)
    paired(expanded).to_csv(summary / "paired.csv", index=False)
    time_data = curves.merge(expanded[["case_id"] + KEY], on="case_id")
    trend = summaries(time_data, KEY + ["step"], ["delivered"])
    trend.to_csv(summary / "curves.csv", index=False)
    return expanded, stats, trend
