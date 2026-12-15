"""Design, seed pairing, checkpoint recovery and end-to-end file verification."""

import json
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest
from PIL import Image

from experiments.analysis import contrast, export, paired, summaries, validate
from experiments.design import Case, MAPS, check_map, design
from experiments.runner import execute, simulate
from simulation.config import STRATEGIES
from simulation.engine import Simulation


def test_full_design_is_balanced_without_repeated_runs():
    plan = design("full")
    assert len(plan) == len({c.id for c in plan}) == 255
    for strategy in STRATEGIES:
        main = [c for c in plan if c.strategy == strategy and "comparison" in plan[c]]
        assert {c.seed for c in main} == set(range(1001, 1031))
        assert all(c.steps == 10000 and c.ants == 100 for c in main)
        assert {c.ants for c in plan if c.strategy == strategy} == {25, 50, 100, 200, 500}
    assert {c.seed for c in plan if "interaction" in plan[c]} == set(range(2001, 2006))
    assert all(c.diffusion == 0.1 and c.evaporation == 0.01 for c in plan if "alpha" in plan[c])
    assert not any("interaction" in tags for tags in design(interaction=False).values())
    with pytest.raises(ValueError, match="disjoint"):
        design(seeds=[1], sweep_seeds=[1])


@pytest.mark.parametrize("name", MAPS)
def test_default_layouts_are_navigable(name):
    check_map(name)
    assert Case("random", 9, 1, name).config().food_sources == {(25, 25): 100, (75, 75): 100}


@pytest.mark.parametrize("strategy", STRATEGIES)
def test_sampling_interval_does_not_affect_engine(strategy):
    case = Case(strategy, 42, 610)
    row = simulate(case, 128)
    other = simulate(case, 250)
    reference = Simulation(case.config()).run()
    assert row["delivered"] == reference.food_delivered > 0
    assert row["delivered"] + row["remaining"] + row["in_transit"] == 200
    assert [v[0] for v in row["curve"]] == [0, 128, 256, 384, 512, 610]
    for key in row.keys() - {"curve", "engine_seconds", "steps_per_second"}:
        assert row[key] == other[key]


def test_no_events_and_unfinished_trips():
    case = Case("random", 42, 1)
    before = simulate(case, 10)
    assert before["first_delivery"] is before["average_trip"] is before["first_discovery"] is None
    mid = simulate(replace(case, steps=276), 100)
    assert mid["in_transit"] > 0 and mid["delivered"] == 0
    assert mid["first_discovery"] == 276 and mid["first_delivery"] is None
    validate([before, mid])
    with pytest.raises(ValueError, match="balance"):
        validate([dict(mid, delivered=10)])
    with pytest.raises(ValueError, match="cumulative"):
        validate([dict(mid, curve=[[0, 0], [1, 3], [276, 0]])])


def test_student_intervals_and_missing_events():
    df = pd.DataFrame(dict(group=["a"]*3, food=[1, 2, 3], time=[None, None, 10]))
    s = summaries(df, ["group"], ["food", "time"]).set_index("metric")
    assert s.loc["food", ["mean", "median", "sd"]].tolist() == [2, 2, 1]
    assert s.loc["food", "ci_high"] == pytest.approx(2 + 4.30265273 / np.sqrt(3))
    assert s.loc["food", "ci_low"] == pytest.approx(2 - 4.30265273 / np.sqrt(3))
    assert s.loc["time", "n"] == 1 and s.loc["time", "runs"] == 3
    assert pd.isna(s.loc["time", "ci_high"])


def test_bootstrap_percent_effect_and_zero_denominators():
    result = contrast([1, 3], [2, 6])
    assert result["mean_difference"] == 2
    assert result["improvement_percent"] == 100
    assert (result["bootstrap_low"], result["bootstrap_high"]) == (1, 3)
    assert result["cohen_dz"] == pytest.approx(np.sqrt(2))
    assert contrast([2]*5, [4]*5)["sign_p_two_sided"] == pytest.approx(0.0625)
    constant = contrast([0, 0], [1, 1])
    assert np.isnan(constant["improvement_percent"]) and np.isnan(constant["cohen_dz"])
    assert np.isnan(contrast([1], [2])["bootstrap_low"])


def test_shared_seeds_paired_by_id_and_missing_partner_rejected():
    data = pd.DataFrame([
        dict(study="comparison", strategy=strategy, environment="open", steps=10,
             ants=1, alpha=1, evaporation=.01, diffusion=.1, seed=seed, delivered=value)
        for strategy, seed, value in [
            ("random", 7, 10), ("random", 8, 0), ("greedy", 8, 1), ("greedy", 7, 11)
        ]
    ])
    result = paired(data).iloc[0]
    assert result.bootstrap_low == result.bootstrap_high == 1
    assert result.improvement_percent == 20
    with pytest.raises(ValueError, match="Missing seed"):
        paired(data.iloc[:-1])


def test_checkpoint_resume_and_windows_spawn_equivalence(tmp_path):
    plan = {Case(s, 42, 30): {"comparison"} for s in STRATEGIES}
    folder = tmp_path / "first"
    serial = execute(plan, folder, "quick", 10, 1)
    assert execute(plan, folder, "quick", 10, 1) == serial
    parallel = execute(plan, tmp_path / "second", "quick", 10, 2)
    for first, second in zip(serial, parallel):
        for key in first.keys() - {"engine_seconds", "steps_per_second"}:
            assert first[key] == second[key]
    with pytest.raises(ValueError, match="Plan"):
        execute(plan, folder, "quick", 20, 1)


def test_csv_and_png_pipeline_including_missing_values(tmp_path, monkeypatch):
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "mpl"))
    from experiments.plots import render

    plan = design(seeds=[1, 2], sweep_seeds=[5, 6], steps=2, ants=2, populations=[2, 3])
    rows = execute(plan, tmp_path, "quick", 1, 1)
    frames = export(rows, tmp_path)
    raw = pd.read_csv(tmp_path / "raw/runs.csv")
    assert len(raw) == len(plan) and raw.case_id.is_unique
    assert raw.first_delivery.isna().all()
    assert len(pd.read_csv(tmp_path / "raw/cumulative.csv")) == 3*len(plan)
    assert pd.read_csv(tmp_path / "summary/paired.csv").improvement_percent.isna().all()
    assert json.loads((tmp_path / "manifest.json").read_text())["interval"] == 1
    render(frames, tmp_path)
    figures = list((tmp_path / "figures").glob("*.png"))
    assert len(figures) == 10
    for path in figures:
        with Image.open(path) as image:
            assert image.width >= 2400 and image.height >= 1500
            assert image.info["dpi"][0] == pytest.approx(300, abs=0.1)
            image.verify()
