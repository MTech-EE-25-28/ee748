#!/usr/bin/env python3
"""Plot per-benchmark speedups and comparisons of cache metrics."""

import csv
import math
from pathlib import Path

import matplotlib.pyplot as plt


RESULTS = Path(__file__).resolve().parent / "results"

FILES = {
    "LRU": "lru_metrics.csv",
    "LRU1": "lru1_metrics.csv",
    "LRUSLOW": "lru_slow_metrics.csv",
    "LRU1SLOW": "lru1slow_metrics.csv",
}
METRICS = {
    "ipc": "O3 core IPC",
    "mpki": "L3 misses per 1,000 committed instructions",
    "mpka": "L3 misses per 1,000 O3 L3 accesses",
    "l1i_hit_rate": "L1I overall hit rate for O3 requests (%)",
    "l1d_hit_rate": "L1D overall hit rate for O3 requests (%)",
    "l2_hit_rate": "L2 overall hit rate for O3 requests (%)",
    "l3_hit_rate": "L3 overall hit rate for O3 requests (%)",
}


def read_metrics(path):
    results = {}
    with path.open(newline="") as file:
        for row in csv.DictReader(file):
            benchmark = row["benchmark"]
            if not benchmark or benchmark in results:
                raise ValueError(f"{path}: empty or duplicate benchmark: {benchmark!r}")
            values = {}
            for metric in METRICS:
                try:
                    value = float(row[metric])
                except (KeyError, TypeError, ValueError) as exc:
                    raise ValueError(
                        f"{path}: missing or invalid {metric} for {benchmark}"
                    ) from exc
                if (
                    not math.isfinite(value)
                    or value < 0
                    or (metric == "ipc" and value == 0)
                    or (metric.endswith("_hit_rate") and value > 100)
                ):
                    raise ValueError(
                        f"{path}: invalid {metric} for {benchmark}: {value}"
                    )
                values[metric] = value
            results[benchmark] = values
    if not results:
        raise ValueError(f"{path}: no benchmark results")
    return results


def plot_comparison(data, benchmarks, metric, ylabel):
    fig, ax = plt.subplots(figsize=(16, 7))
    width = 0.2
    for index, name in enumerate(FILES):
        positions = [
            i + (index - (len(FILES) - 1) / 2) * width
            for i in range(len(benchmarks) + 1)
        ]
        values = [data[name][benchmark][metric] for benchmark in benchmarks]
        geomean = (
            0.0
            if 0 in values
            else math.exp(math.fsum(math.log(value) for value in values) / len(values))
        )
        values.append(geomean)
        bars = ax.bar(positions, values, width, label=name)
        ax.bar_label(
            bars,
            labels=[f"{value:.6g}" for value in values],
            padding=3,
            rotation=90,
            fontsize=7,
        )
    max_value = max(
        data[name][benchmark][metric] for name in FILES for benchmark in benchmarks
    )
    ax.set_ylim(0, max_value * 1.2 if max_value else 1)
    ax.set_xticks(
        range(len(benchmarks) + 1),
        [*benchmarks, "Geomean"],
        rotation=45,
        ha="right",
    )
    ax.set_ylabel(ylabel)
    ax.set_title(f"{ylabel} by benchmark")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=4)
    fig.tight_layout()
    fig.savefig(RESULTS / f"consolidated/comparison_{metric}.png", dpi=150)
    plt.close(fig)


def main():
    data = {
        name: read_metrics(RESULTS / filename) for name, filename in FILES.items()
    }
    baseline = data["LRU"]
    variants = [name for name in FILES if name != "LRU"]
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
            (
                data[name][benchmark]["ipc"] / baseline[benchmark]["ipc"] - 1
            ) * 100
            for benchmark in benchmarks
        ]
        for name in variants
    }

    with (RESULTS / "consolidated/speedup.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["benchmark", *variants])
        for index, benchmark in enumerate(benchmarks):
            writer.writerow(
                [benchmark, *(speedups[name][index] for name in variants)]
            )

    fig, ax = plt.subplots(figsize=(16, 7))
    width = 0.25
    for index, name in enumerate(variants):
        positions = [i + (index - 1) * width for i in range(len(benchmarks))]
        ax.bar(positions, speedups[name], width, label=name)
        for position, value in zip(positions, speedups[name]):
            if value >= 1.2:
                y, offset, alignment = min(value, 1.5), -3, "top"
            elif value <= -2.7:
                y, offset, alignment = max(value, -3), 3, "bottom"
            else:
                y = value
                offset, alignment = (3, "bottom") if value >= 0 else (-3, "top")
            ax.annotate(
                f"{value:.3f}%",
                (position, y),
                xytext=(0, offset),
                textcoords="offset points",
                ha="center",
                va=alignment,
                rotation=90,
                fontsize=7,
            )
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_ylim(-3, 1.5)
    ax.set_xticks(range(len(benchmarks)), benchmarks, rotation=45, ha="right")
    ax.set_ylabel("Speedup vs LRU (%)")
    ax.set_title("IPC speedup relative to LRU (bars clipped at axis limits)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3)
    fig.tight_layout()
    fig.savefig(RESULTS / "consolidated/speedup.png", dpi=150)
    plt.close(fig)

    for metric, ylabel in METRICS.items():
        plot_comparison(data, benchmarks, metric, ylabel)


if __name__ == "__main__":
    main()

