#!/usr/bin/env python3
"""Analyze one Ala12 simulation profile."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

try:
    from .analysis import read_mdout
except ImportError:
    from analysis import read_mdout


ROOT = Path(__file__).resolve().parents[1]
PROFILES = ("teaching", "production")


def first_column(frame, name: str) -> np.ndarray:
    index = [i for i, column in enumerate(frame.columns) if column == name][0]
    return frame.iloc[:, index].to_numpy(float)


def moving_average(values: np.ndarray, window: int = 25) -> np.ndarray:
    width = min(window, len(values))
    return np.convolve(values, np.ones(width) / width, mode="same")


def five_blocks(values: np.ndarray) -> list[float]:
    return [float(np.nanmean(block)) for block in np.array_split(values, 5)]


def slope_per_ns(time_ps: np.ndarray, values: np.ndarray) -> float:
    finite = np.isfinite(time_ps) & np.isfinite(values)
    return float(np.polyfit(time_ps[finite] / 1000.0, values[finite], 1)[0])


def analyze(profile: str) -> dict:
    run = ROOT / f"runs/ala12-{profile}"
    heat = read_mdout(run / "01_nvt_heat/mdout.txt")
    npt = read_mdout(run / "02_npt/mdout.txt")
    heat_t = first_column(heat, "time")
    npt_t = first_column(npt, "time")
    npt_temp = first_column(npt, "temperature")
    npt_potential = first_column(npt, "potential")
    npt_density = first_column(npt, "density")
    pressure = first_column(npt, "pressure")

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    axes[0, 0].plot(heat_t, first_column(heat, "temperature"), color="#4c78a8", lw=1)
    axes[0, 0].axhline(300.0, color="k", ls="--", lw=0.7)
    axes[0, 0].set(title="NVT temperature", xlabel="time (ps)", ylabel="temperature (K)")
    axes[0, 1].plot(npt_t, npt_potential, lw=0.8)
    axes[0, 1].set(title="NPT potential energy", xlabel="time (ps)", ylabel="potential (kcal/mol)")
    axes[1, 0].plot(npt_t, npt_density, lw=0.9)
    axes[1, 0].set(title="NPT density", xlabel="time (ps)", ylabel="density (g/cm3)")
    finite = np.isfinite(pressure)
    axes[1, 1].plot(npt_t[finite], pressure[finite], lw=0.5, alpha=0.25, label="instantaneous")
    axes[1, 1].plot(npt_t[finite], moving_average(pressure[finite]), lw=1.2, label="moving mean")
    axes[1, 1].axhline(1.0, color="k", ls="--", lw=0.8)
    axes[1, 1].set(title="NPT pressure", xlabel="time (ps)", ylabel="pressure (bar)")
    axes[1, 1].legend(fontsize=8)
    fig.suptitle(f"Ala12 SPONGE {profile}: NVT and NPT thermodynamics")
    figure = ROOT / f"results/figures/ala12_{profile}_thermodynamics.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=220)
    plt.close(fig)

    summary = {
        "profile": profile,
        "figure": str(figure.relative_to(ROOT)),
        "npt_time_ps": float(npt_t[-1] - npt_t[0]),
        "temperature_mean_K": float(np.nanmean(npt_temp)),
        "temperature_blocks_K": five_blocks(npt_temp[1:]),
        "density_mean_g_cm3": float(np.nanmean(npt_density)),
        "density_blocks_g_cm3": five_blocks(npt_density[1:]),
        "density_slope_g_cm3_per_ns": slope_per_ns(npt_t[1:], npt_density[1:]),
        "potential_blocks_kcal_mol": five_blocks(npt_potential[1:]),
        "potential_slope_kcal_mol_per_ns": slope_per_ns(npt_t[1:], npt_potential[1:]),
        "pressure_mean_bar": float(np.nanmean(pressure)),
    }
    output = ROOT / f"results/ala12-{profile}-summary.json"
    output.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=PROFILES, default="teaching")
    args = parser.parse_args()
    analyze(args.profile)


if __name__ == "__main__":
    main()
