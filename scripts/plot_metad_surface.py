#!/usr/bin/env python3
"""Plot the final 2D MetaD bias and its diagnostic free-energy estimate."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analysis import read_metad_bias_grid


ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT / "runs/alad-production/meta"
OUTPUT = ROOT / "results/figures/alad_metad_potential_surface.png"


def main() -> None:
    phi, psi, bias = read_metad_bias_grid(RUN / "Meta_Potential.txt")
    phi = np.degrees(phi)
    psi = np.degrees(psi)
    trajectory = np.loadtxt(RUN / "phi-psi-from-trajectory.txt", comments="#")
    trajectory_deg = np.degrees(trajectory)

    # For conventional (non-well-tempered) MetaD, -Vbias is an asymptotic
    # free-energy estimator.  This short run is not converged, so we retain it
    # only as a clearly labelled diagnostic surface.
    free_energy_diagnostic = -bias
    free_energy_diagnostic -= np.nanmin(free_energy_diagnostic)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.titleweight": "semibold",
        "axes.edgecolor": "#374151",
        "axes.labelcolor": "#1f2937",
        "xtick.color": "#374151",
        "ytick.color": "#374151",
    })
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.6), constrained_layout=True)

    panels = (
        (bias, "SPONGE final accumulated bias", r"$V_{bias}$ (kcal mol$^{-1}$)", "viridis"),
        (
            free_energy_diagnostic,
            r"Diagnostic $-V_{bias}$ surface (not converged)",
            r"relative $-V_{bias}$ (kcal mol$^{-1}$)",
            "magma",
        ),
    )
    levels = np.linspace(0.0, float(np.nanmax(bias)), 16)
    for axis, (surface, title, colorbar_label, cmap) in zip(axes, panels):
        filled = axis.contourf(phi, psi, surface, levels=levels, cmap=cmap, extend="max")
        axis.contour(
            phi, psi, surface, levels=levels[::2], colors="#263238",
            linewidths=0.45, alpha=0.55,
        )
        axis.scatter(
            trajectory_deg[::4, 0], trajectory_deg[::4, 1],
            s=4, c="white", edgecolors="#111827", linewidths=0.15,
            alpha=0.30, label="sampled frames (every 4th)",
        )
        axis.set(
            title=title,
            xlabel=r"$\phi$ (degree)",
            ylabel=r"$\psi$ (degree)",
            xlim=(-180, 180),
            ylim=(-180, 180),
            xticks=(-180, -90, 0, 90, 180),
            yticks=(-180, -90, 0, 90, 180),
        )
        axis.set_aspect("equal")
        axis.grid(color="white", linewidth=0.6, alpha=0.25)
        axis.legend(loc="lower right", frameon=True, fontsize=8)
        fig.colorbar(filled, ax=axis, shrink=0.88, label=colorbar_label)

    fig.suptitle(
        "Vacuum alanine dipeptide — 2 ns standard MetaD\n"
        "80×80 periodic CV grid; 4000 frames; hill height 0.25 kcal/mol; "
        "right panel is diagnostic, not reweighted free energy",
        fontsize=14,
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT, dpi=240, bbox_inches="tight")
    plt.close(fig)
    print(OUTPUT)


if __name__ == "__main__":
    main()
