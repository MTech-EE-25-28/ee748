#!/usr/bin/env python3
"""Plot per-benchmark IPC speedups against the InO baseline."""

import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt


RESULTS = Path(__file__).resolve().parent / "results"
FILES = {
    "InO": "InO_metrics.csv",
    "Freeflow": "freeflow_metrics.csv",
    "O3": "O3_metrics.csv",
}


def read_ipc(path):
    results = {}
    with path.open(newline="") as file:
        for row in csv.DictReader(file):
            benchmark = row["benchmark"]
            if not benchmark or benchmark in results:
                raise ValueError(f"{path}: empty or duplicate benchmark: {benchmark!r}")
            try:
                ipc = float(row["ipc"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ValueError(
                    f"{path}: missing or invalid IPC for {benchmark}"
                ) from exc
            if not math.isfinite(ipc) or ipc <= 0:
                raise ValueError(f"{path}: invalid IPC for {benchmark}: {ipc}")
            results[benchmark] = ipc
    if not results:
        raise ValueError(f"{path}: no benchmark results")
    return results


def main():
    data = {
        name: read_ipc(RESULTS / filename) for name, filename in FILES.items()
    }
    baseline = data["InO"]
    variants = [name for name in FILES if name != "InO"]
    for name in variants:
        missing = baseline.keys() - data[name].keys()
        extra = data[name].keys() - baseline.keys()
        if missing or extra:
            raise ValueError(
                f"{name}: mismatched benchmarks (missing: {sorted(missing)}, "
                f"extra: {sorted(extra)})"
            )

    benchmarks = list(baseline)
    speedups = {
        name: [
            data[name][benchmark] / baseline[benchmark]
            for benchmark in benchmarks
        ]
        for name in FILES
    }

    output_dir = RESULTS / "consolidated"
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "speedup.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["benchmark", *FILES])
        for index, benchmark in enumerate(benchmarks):
            writer.writerow(
                [benchmark, *(speedups[name][index] for name in FILES)]
            )

    fig, ax = plt.subplots(figsize=(16, 7))
    width = 0.25
    for index, name in enumerate(FILES):
        values = speedups[name]
        geomean = math.exp(math.fsum(math.log(value) for value in values) / len(values))
        plot_values = [*values, geomean]
        positions = [
            i + (index - (len(FILES) - 1) / 2) * width
            for i in range(len(plot_values))
        ]
        ax.bar(positions, plot_values, width, label=name)
        for position, value in zip(positions, plot_values):
            ax.annotate(
                f"{value:.3f}×",
                (position, value),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                rotation=90,
                fontsize=7,
            )

    max_value = max(value for values in speedups.values() for value in values)
    ax.set_ylim(0, max_value * 1.15)
    ax.axhline(1, color="black", linewidth=0.8, linestyle="--")
    ax.set_xticks(
        range(len(benchmarks) + 1), [*benchmarks, "Geomean"], rotation=45, ha="right"
    )
    ax.set_ylabel("IPC speedup vs InO (×)")
    ax.set_title("IPC speedup relative to InO (InO baseline = 1×)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
    fig.tight_layout()
    fig.savefig(output_dir / "speedup.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    main()
