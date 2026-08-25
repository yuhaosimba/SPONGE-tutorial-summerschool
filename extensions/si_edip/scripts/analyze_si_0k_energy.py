#!/usr/bin/env python3
"""Analyze EDIP Si cohesive energy and neutral vacancy formation energy."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from si_analysis_common import ROOT


EXTENSION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from analysis import read_mdout


KCAL_PER_MOL_PER_EV = 23.06054783
COLORS = {"bulk": "#2878B5", "vacancy": "#D95F02"}


def plot_energy(output: Path, result: dict) -> None:
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, axes = plt.subplots(1, 3, figsize=(13.5, 4.4), constrained_layout=True)

    values = [result["bulk_cohesive_energy_eV_atom"], -4.650]
    axes[0].scatter(values, [0, 1], s=80, color=[COLORS["bulk"], "0.45"])
    axes[0].set_yticks([0, 1], ["SPONGE", "Published EDIP"])
    for y, value in enumerate(values):
        axes[0].text(value + 0.0005, y, f"{value:.5f}", va="center", fontsize=9)
    axes[0].set(
        title="Bulk cohesive energy",
        xlabel="Energy (eV atom$^{-1}$)",
        xlim=(-4.652, -4.647),
        ylim=(-0.6, 1.6),
    )

    x = np.arange(2)
    bars = axes[1].bar(
        x,
        [
            result["vacancy_formation_unrelaxed_eV"],
            result["vacancy_formation_relaxed_eV"],
        ],
        width=0.55,
        color=[COLORS["vacancy"], COLORS["bulk"]],
    )
    axes[1].scatter(x, [3.47, 3.22], marker="D", color="0.2", s=42, zorder=3)
    axes[1].bar_label(bars, fmt="%.3f", padding=3, fontsize=9)
    axes[1].set_xticks(x, ["Unrelaxed", "Relaxed"])
    axes[1].set(
        title="Neutral vacancy formation energy",
        ylabel="Formation energy (eV)",
        ylim=(0, 4.0),
    )
    axes[1].text(
        0.98, 0.97, "bars: SPONGE; diamonds: published EDIP",
        transform=axes[1].transAxes, ha="right", va="top", fontsize=7.5,
    )

    bars = axes[2].bar(
        ["SPONGE", "Published\nEDIP"],
        [result["vacancy_relaxation_eV"], 0.25],
        color=[COLORS["vacancy"], "0.45"],
    )
    axes[2].bar_label(bars, fmt="%.3f", padding=3, fontsize=9)
    axes[2].set(
        title="Vacancy relaxation energy",
        ylabel="Relaxation energy (eV)",
        ylim=(0, 0.30),
    )
    fig.suptitle(
        "EDIP silicon: 0 K potential energy and vacancy formation\n"
        "Classical potential energy; quantum zero-point energy not included",
        fontsize=13,
    )
    fig.savefig(output, dpi=180)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, default=ROOT / "runs/si-0k-energy")
    parser.add_argument("--output", type=Path, default=EXTENSION_ROOT / "results")
    args = parser.parse_args()
    run_root = args.run_root.resolve()
    output = args.output.resolve()
    figure_dir = output / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    bulk = read_mdout(run_root / "minimized/bulk/mdout.txt")
    vacancy = read_mdout(run_root / "minimized/vacancy/mdout.txt")
    bulk_initial = float(bulk.potential.iloc[0])
    bulk_minimum = float(bulk.potential.iloc[-1])
    vacancy_initial = float(vacancy.potential.iloc[0])
    vacancy_minimum = float(vacancy.potential.iloc[-1])
    unrelaxed = (
        vacancy_initial - 215 / 216 * bulk_initial
    ) / KCAL_PER_MOL_PER_EV
    relaxed = (
        vacancy_minimum - 215 / 216 * bulk_minimum
    ) / KCAL_PER_MOL_PER_EV
    cohesive = bulk_minimum / 216 / KCAL_PER_MOL_PER_EV
    result = {
        "energy_type": "0 K classical potential energy; quantum zero-point vibrational energy is not included",
        "bulk_cohesive_energy_eV_atom": cohesive,
        "published_EDIP_bulk_cohesive_energy_eV_atom": -4.650,
        "vacancy_formation_unrelaxed_eV": unrelaxed,
        "published_EDIP_vacancy_formation_unrelaxed_eV": 3.47,
        "vacancy_relaxation_eV": unrelaxed - relaxed,
        "published_EDIP_vacancy_relaxation_eV": 0.25,
        "vacancy_formation_relaxed_eV": relaxed,
        "published_EDIP_vacancy_formation_relaxed_eV": 3.22,
    }
    plot_energy(figure_dir / "si_0k_energy_analysis.png", result)
    (output / "si-0k-energy.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
