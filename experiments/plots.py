"""Headless, fixed-palette publication figures. No Pygame or display required."""

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter
import numpy as np

STYLES = {"random": ("#3E5AA9", "o", "Random walk"),
          "greedy": ("#C95824", "^", "Greedy"),
          "probabilistic": ("#00796C", "s", "Probabilistic")}
INK = "#172B43"
MUTED = "#49637B"


def canvas(title, note, panels=1):
    fig, axes = plt.subplots(1, panels, figsize=(9.8 if panels == 2 else 8.4, 5.1), squeeze=False)
    fig.subplots_adjust(left=.105, right=.96, top=.78, bottom=.23, wspace=.32)
    fig.text(.065, .923, title, weight="bold", size=16, color=INK)
    fig.text(.065, .852, note, color=MUTED, size=10)
    for ax in axes.flat:
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#ADBECD")
        ax.grid(axis="y", color="#DFE6ED", lw=.8)
        ax.set_axisbelow(True)
        ax.tick_params(colors=MUTED, length=3)
        ax.xaxis.label.set_color(INK)
        ax.yaxis.label.set_color(INK)
    return fig, axes[0]


def save(fig, folder, stem):
    handles, labels = fig.axes[0].get_legend_handles_labels()
    if handles:
        fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False,
                   fontsize=9, bbox_to_anchor=(.5, .025))
    fig.savefig(folder / f"{stem}.png", dpi=300, facecolor="white")
    plt.close(fig)


def render(frames, folder: Path):
    runs, stats, trend = frames
    out = folder / "figures"
    out.mkdir(exist_ok=True)
    mode = json.loads((folder / "manifest.json").read_text(encoding="utf8"))["mode"]
    prefix = "Preliminary" if mode == "quick" else "Full design"

    def note(data, detail):
        return (f"{prefix}   /   {data.seed.nunique()} seeds   /   "
                f"{data.steps.iloc[0]:,} steps   /   {detail}")

    primary = runs[runs.study == "comparison"]
    names = [name for name in STYLES if name in set(primary.strategy)]
    table = stats[(stats.study == "comparison") & (stats.metric == "delivered")]
    fig, (ax,) = canvas("Food deliveries by search strategy",
                        note(primary, "Dots show seeds. Diamonds show means with 95% t intervals."))
    for i, name in enumerate(names):
        c, _, _ = STYLES[name]
        vals = primary[primary.strategy == name].sort_values("seed").delivered
        row = table[table.strategy == name].iloc[0]
        ax.scatter(i + np.linspace(-.14, .14, len(vals)), vals, color=c, s=26, alpha=.55)
        if row.n > 1:
            ax.vlines(i, row.ci_low, row.ci_high, color=INK, lw=2)
            ax.hlines([row.ci_low, row.ci_high], i-.04, i+.04, color=INK)
        ax.scatter(i, row["mean"], marker="D", edgecolors="white", color=INK, s=66, zorder=4)
        ax.annotate(f"{row['mean']:.1f}", (i, row["mean"]), (32, 0), textcoords="offset points",
                    color=INK, va="center", weight="bold")
    ax.set_xticks(range(len(names)), [STYLES[n][2] for n in names])
    ax.set(xlim=(-.45, len(names)-.45), ylabel="Food delivered (units)")
    ax.set_ylim(bottom=min(0, ax.get_ylim()[0]))
    save(fig, out, "01_comparison")

    fig, (ax,) = canvas("Cumulative deliveries to the nest",
                        note(primary, "Lines show means. Bands show pointwise 95% t intervals."))
    for name in names:
        c, _, label = STYLES[name]
        df = trend[(trend.study == "comparison") & (trend.strategy == name)].sort_values("step")
        ax.plot(df.step, df["mean"], color=c, lw=2.3, label=label)
        ax.fill_between(df.step, df.ci_low, df.ci_high, color=c, alpha=.13)
    ax.set(xlabel="Simulation step", ylabel="Cumulative food (units)", xlim=(0, primary.steps.iloc[0]))
    save(fig, out, "02_cumulative")

    pop = runs[runs.study == "population"]
    for stem, title, metrics in (
        ("03_population", "Colony size, throughput and per-ant efficiency",
         [("per_1000_steps", "Food per 1,000 steps"), ("per_ant", "Food per ant")]),
        ("09_performance", "Computational cost by colony size",
         [("steps_per_second", "Colony steps per second"), ("engine_seconds", "Engine time (seconds)")]),
    ):
        fig, axes = canvas(title, note(pop, "Lines join means. Small points show individual runs."), 2)
        for ax, (measure, ylabel) in zip(axes, metrics):
            for name in names:
                df = pop[pop.strategy == name]
                c, symbol, label = STYLES[name]
                means = df.groupby("ants")[measure].mean()
                ax.plot(means.index, means, color=c, label=label, marker=symbol, lw=2)
                ax.scatter(df.ants, df[measure], s=15, color=c, alpha=.5)
            ax.set_xscale("log")
            ax.set_xticks(sorted(pop.ants.unique()))
            ax.xaxis.set_major_formatter(ScalarFormatter())
            ax.minorticks_off()
            ax.set(xlabel="Ants (log scale)", ylabel=ylabel, ylim=(0, None))
        save(fig, out, stem)

    for index, (factor, label) in enumerate((("alpha", "Pheromone sensitivity (alpha)"),
                                             ("evaporation", "Evaporation fraction per step"),
                                             ("diffusion", "Diffusion fraction per edge")), 4):
        df = runs[runs.study == factor]
        if df.empty:
            continue
        fig, (ax,) = canvas(f"Probabilistic search across {factor} settings",
                            note(df, "One factor varies. All other settings stay fixed."))
        means = df.groupby(factor).delivered.mean()
        x = np.arange(len(means))
        for i, (_, sample) in enumerate(df.groupby("seed")):
            ax.plot(x, sample.sort_values(factor).delivered, color="#889AB1", alpha=.60, marker="o",
                    lw=1.2, markersize=4, label="Individual seeds" if i == 0 else None)
        ax.plot(x, means, color=STYLES["probabilistic"][0], marker="D", lw=2.5, label="Mean")
        ax.set_xticks(x, [f"{v:g}" for v in means.index])
        ax.set(xlabel=label + " (tested levels)", ylabel="Food delivered (units)", ylim=(0, None))
        save(fig, out, f"{index:02d}_{factor}")

    df = runs[runs.study == "interaction"]
    if not df.empty:
        fig, (ax,) = canvas("Joint sensitivity to alpha and evaporation",
                            note(df, "Mean food delivered by probabilistic search"))
        grid = df.pivot_table(values="delivered", index="alpha", columns="evaporation", aggfunc="mean")
        ax.grid(False)
        im = ax.imshow(grid, aspect="auto", cmap="viridis", vmin=0, vmax=max(1, grid.max().max()))
        ax.set_xticks(range(len(grid.columns)), grid.columns)
        ax.set_yticks(range(len(grid.index)), grid.index)
        for idx, value in np.ndenumerate(grid.to_numpy()):
            ax.text(idx[1], idx[0], f"{value:.1f}", ha="center", va="center", weight="bold",
                    color="white" if im.norm(value) < .52 else "#102535", fontsize=13)
        ax.set(xlabel="Evaporation fraction per step", ylabel="Alpha")
        fig.colorbar(im, ax=ax, label="Food delivered (units)", pad=.035)
        save(fig, out, "07_interaction")

    df = runs[runs.study == "environment"]
    fig, (ax,) = canvas("Delivery variation across environments",
                        note(df, "Large markers show means. Vertical lines span observed runs."))
    maps = sorted(df.environment.unique())
    for i, name in enumerate(names):
        color, symbol, label = STYLES[name]
        for j, env in enumerate(maps):
            values = df[(df.strategy == name) & (df.environment == env)].delivered
            x = j + (i - (len(names)-1)/2)*.20
            ax.vlines(x, min(values), max(values), color=color, lw=1.5)
            ax.scatter([x]*len(values), values, s=18, color=color, alpha=.65)
            ax.scatter(x, values.mean(), color=color, marker=symbol, s=65, zorder=3,
                       label=label if j == 0 else None)
    ax.set_xticks(range(len(maps)), [m.title() for m in maps])
    ax.set(ylabel="Food delivered (units)", xlim=(-.5, len(maps)-.5))
    save(fig, out, "08_environment")

    fig, axes = canvas("Path repetition and spatial concentration",
                       note(primary, "Each marker is one run at the final step."), 2)
    for name in names:
        df = primary[primary.strategy == name]
        c, symbol, label = STYLES[name]
        for ax, x, y in ((axes[0], "path_revisit_percent", "delivered"),
                         (axes[1], "occupied_cells", "reversals")):
            ax.scatter(df[x], df[y], marker=symbol, label=label, s=54, color=c, alpha=.85,
                       edgecolors="white", linewidths=.6)
    axes[0].set(xlabel="Repeated current-path entries (%)", ylabel="Food delivered (units)")
    axes[1].set(xlabel="Distinct occupied cells", ylabel="Paths ending in A–B–A (ants)")
    save(fig, out, "10_stagnation")
