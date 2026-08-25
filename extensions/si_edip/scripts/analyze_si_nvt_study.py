#!/usr/bin/env python3
"""Analyze the EDIP silicon NVT study and generate reference figures."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

ROOT = Path(__file__).resolve().parents[3]
EXTENSION_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from analysis import load_sponge_universe, read_mdout
K_B_EV = 8.617333262e-5
COLORS = {"bulk": "#2878B5", "vacancy": "#D95F02"}
EXPERIMENTAL_LATTICE_A = {300: 5.431092, 900: 5.443130, 1200: 5.450121}


def minimum_image(delta: np.ndarray, box: float) -> np.ndarray:
    return delta - box * np.rint(delta / box)


def load_positions(case: Path, system: str) -> tuple[np.ndarray, float]:
    universe = load_sponge_universe(
        case / f"{system}_mass.txt", case / "mdcrd.dat", case / "mdbox.txt"
    )
    positions = np.asarray([ts.positions.copy() for ts in universe.trajectory], dtype=float)
    return positions, float(universe.dimensions[0])


def unwrap_positions(positions: np.ndarray, box: float) -> np.ndarray:
    result = np.empty_like(positions)
    result[0] = positions[0]
    increments = minimum_image(np.diff(positions, axis=0), box)
    result[1:] = positions[0] + np.cumsum(increments, axis=0)
    result -= (result.mean(axis=1) - result[0].mean(axis=0))[:, None, :]
    return result


def time_origin_msd(unwrapped: np.ndarray, frame_ps: float) -> tuple[np.ndarray, np.ndarray]:
    maximum = max(1, len(unwrapped) // 3)
    lags = np.unique(np.geomspace(1, maximum, min(80, maximum)).astype(int))
    values = []
    for lag in lags:
        displacement = unwrapped[lag:] - unwrapped[:-lag]
        values.append(np.mean(np.sum(displacement * displacement, axis=-1)))
    return lags * frame_ps, np.asarray(values)


def rdf_and_angles(
    positions: np.ndarray,
    box: float,
    first_shell_cutoff: float = 2.8,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, float]:
    frame_indices = np.linspace(0, len(positions) - 1, min(120, len(positions)), dtype=int)
    rdf_distances: list[np.ndarray] = []
    angles: list[float] = []
    first_shell_distances: list[np.ndarray] = []
    for frame_index in frame_indices:
        xyz = positions[frame_index]
        delta = minimum_image(xyz[:, None, :] - xyz[None, :, :], box)
        distance = np.linalg.norm(delta, axis=-1)
        upper = np.triu_indices(len(xyz), 1)
        rdf_distances.append(distance[upper])
        neighbors = (distance < first_shell_cutoff) & (distance > 1e-8)
        first_shell_distances.append(distance[upper][distance[upper] < first_shell_cutoff])
        for center in range(len(xyz)):
            vectors = -delta[center, neighbors[center]]
            norms = np.linalg.norm(vectors, axis=1)
            for first in range(len(vectors) - 1):
                cosines = (vectors[first + 1:] @ vectors[first]) / (norms[first + 1:] * norms[first])
                angles.extend(np.degrees(np.arccos(np.clip(cosines, -1, 1))))

    edges = np.linspace(0.0, box / 2, 641)
    counts, _ = np.histogram(np.concatenate(rdf_distances), bins=edges)
    centers = 0.5 * (edges[:-1] + edges[1:])
    shell_volume = 4 * np.pi / 3 * (edges[1:] ** 3 - edges[:-1] ** 3)
    number_density = positions.shape[1] / box**3
    expected_pairs = len(frame_indices) * positions.shape[1] * number_density * shell_volume / 2
    rdf = counts / expected_pairs
    angle_edges = np.linspace(60, 160, 101)
    angle_density, _ = np.histogram(angles, bins=angle_edges, density=True)
    angle_centers = 0.5 * (angle_edges[:-1] + angle_edges[1:])
    return (
        centers, rdf, angle_centers, angle_density,
        float(np.mean(np.concatenate(first_shell_distances))),
    )


def rdf_first_peak(r: np.ndarray, g: np.ndarray) -> float:
    mask = (r >= 2.0) & (r <= 2.7)
    return float(r[mask][np.argmax(g[mask])])


def smooth_discrete_sites(sites: np.ndarray, radius: int = 2) -> np.ndarray:
    result = sites.copy()
    for index in range(len(sites)):
        low = max(0, index - radius)
        high = min(len(sites), index + radius + 1)
        values, counts = np.unique(sites[low:high], return_counts=True)
        result[index] = values[np.argmax(counts)]
    return result


def vacancy_track(
    positions: np.ndarray,
    ideal_sites: np.ndarray,
    box: float,
    frame_ps: float,
    temperature: int,
    reference_positions: np.ndarray | None = None,
) -> dict:
    # Determine the lattice translation once, then propagate it continuously
    # from the atom-identity-preserving trajectory. Re-fitting a translation
    # independently in every frame can switch between equivalent diamond
    # lattice branches and create long, false vacancy jumps.
    if reference_positions is not None:
        translation = np.median(minimum_image(positions[0] - reference_positions, box), axis=0)
    else:
        translation = np.zeros(3)
        for _ in range(4):
            aligned = (positions[0] - translation) % box
            delta = minimum_image(aligned[:, None, :] - ideal_sites[None, :, :], box)
            atom_rows, occupied = linear_sum_assignment(np.sum(delta * delta, axis=-1))
            residual = minimum_image(positions[0, atom_rows] - ideal_sites[occupied], box)
            translation = np.median(residual, axis=0)
    raw_unwrapped = np.empty_like(positions)
    raw_unwrapped[0] = positions[0]
    raw_unwrapped[1:] = positions[0] + np.cumsum(minimum_image(np.diff(positions, axis=0), box), axis=0)
    com_shift = raw_unwrapped.mean(axis=1) - raw_unwrapped[0].mean(axis=0)

    missing = []
    for frame_index, xyz in enumerate(positions):
        aligned = (xyz - translation - com_shift[frame_index]) % box
        delta = minimum_image(aligned[:, None, :] - ideal_sites[None, :, :], box)
        _, occupied = linear_sum_assignment(np.sum(delta * delta, axis=-1))
        missing.append(next(iter(set(range(len(ideal_sites))) - set(occupied))))
    sites = smooth_discrete_sites(np.asarray(missing, dtype=int), radius=1)
    wrapped = ideal_sites[sites]
    unwrapped = np.empty_like(wrapped)
    unwrapped[0] = wrapped[0]
    unwrapped[1:] = wrapped[0] + np.cumsum(minimum_image(np.diff(wrapped, axis=0), box), axis=0)
    changes = np.flatnonzero(sites[1:] != sites[:-1]) + 1
    lag_time, msd = time_origin_msd(unwrapped[:, None, :], frame_ps)
    diffusion = None
    mobility = None
    if len(changes) >= 10 and len(lag_time) >= 12:
        fit_mask = (lag_time >= 0.1 * lag_time.max()) & (lag_time <= 0.5 * lag_time.max())
        slope = np.polyfit(lag_time[fit_mask], msd[fit_mask], 1)[0]
        if slope > 0:
            diffusion = float(slope / 6 * 1e-4)  # A^2/ps to cm^2/s
            mobility = float(diffusion / (K_B_EV * temperature))
    return {
        "site_indices": sites,
        "unwrapped_positions_A": unwrapped,
        "jump_frame_indices": changes,
        "jump_count": int(len(changes)),
        "residence_time_ps": float(len(sites) * frame_ps / max(1, len(changes))),
        "lag_time_ps": lag_time,
        "msd_A2": msd,
        "diffusion_cm2_s": diffusion,
        "mobility_D_over_kBT_cm2_per_eV_s": mobility,
        "fit_status": "fit" if diffusion is not None else "insufficient vacancy hops",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, default=ROOT / "runs/si-nvt")
    parser.add_argument("--output", type=Path, default=EXTENSION_ROOT / "results")
    args = parser.parse_args()
    run_root = args.run_root.resolve()
    output = args.output.resolve()
    figure_dir = output / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)
    report = json.loads((run_root / "run-report.json").read_text())
    temperatures = report["protocol"]["temperatures_K"]
    frame_ps = report["protocol"]["frame_interval_ps"]
    ideal_sites = np.loadtxt(run_root / "topology/ideal_sites.txt")
    vacancy_reference = np.loadtxt(
        run_root / "topology/vacancy/vacancy_coordinate.txt", skiprows=1, max_rows=215
    )

    records = []
    trajectories = {}
    structures = {}
    vacancy_results = {}
    for temperature in temperatures:
        for system in ("bulk", "vacancy"):
            case = run_root / f"{temperature}K" / system / "production"
            data = read_mdout(case / "mdout.txt")
            positions, box = load_positions(case, system)
            unwrapped = unwrap_positions(positions, box)
            lag_time, atom_msd = time_origin_msd(unwrapped, frame_ps)
            r, rdf, angle, angle_density, first_shell_mean = rdf_and_angles(positions, box)
            trajectories[(temperature, system)] = (data, positions, lag_time, atom_msd)
            structures[(temperature, system)] = (r, rdf, angle, angle_density)
            record = {
                "temperature_target_K": temperature,
                "system": system,
                "frames": len(positions),
                "temperature_mean_K": float(data.temperature.mean()),
                "temperature_sd_K": float(data.temperature.std()),
                "pressure_mean_bar": float(data.pressure.mean()),
                "pressure_sd_bar": float(data.pressure.std()),
                "potential_mean_kcal_mol_cell": float(data.potential.mean()),
                "potential_sd_kcal_mol_cell": float(data.potential.std()),
                "potential_mean_kcal_mol_atom": float(data.potential.mean() / positions.shape[1]),
                "rdf_first_peak_A": rdf_first_peak(r, rdf),
                "first_shell_mean_A": first_shell_mean,
                "atomic_msd_last_A2": float(atom_msd[-1]),
            }
            if system == "vacancy":
                vacancy_results[temperature] = vacancy_track(
                    positions, ideal_sites, box, frame_ps, temperature, vacancy_reference
                )
                record.update({
                    key: vacancy_results[temperature][key]
                    for key in ("jump_count", "residence_time_ps", "diffusion_cm2_s", "fit_status")
                })
            records.append(record)

    table = pd.DataFrame(records)
    rdf_rows = []
    angle_rows = []
    for temperature in temperatures:
        for system in ("bulk", "vacancy"):
            r, rdf, angle, angle_density = structures[(temperature, system)]
            rdf_rows.extend(
                {"temperature_K": temperature, "system": system, "r_A": radius, "g_r": value}
                for radius, value in zip(r, rdf)
            )
            angle_rows.extend(
                {
                    "temperature_K": temperature,
                    "system": system,
                    "angle_deg": angle_value,
                    "probability_density": density,
                }
                for angle_value, density in zip(angle, angle_density)
            )
    bulk_min_data = read_mdout(run_root / "minimized/bulk/mdout.txt")
    vacancy_min_data = read_mdout(run_root / "minimized/vacancy/mdout.txt")
    bulk_initial = float(bulk_min_data.potential.iloc[0])
    bulk_min = float(bulk_min_data.potential.iloc[-1])
    vacancy_initial = float(vacancy_min_data.potential.iloc[0])
    vacancy_min = float(vacancy_min_data.potential.iloc[-1])
    static_unrelaxed_ev = (vacancy_initial - 215 / 216 * bulk_initial) / 23.06054783
    static_formation = float(vacancy_min - 215 / 216 * bulk_min)
    static_formation_kcal = static_formation
    static_formation_ev = static_formation_kcal / 23.06054783
    static_relaxation_ev = static_unrelaxed_ev - static_formation_ev
    cohesive_energy_ev_atom = bulk_min / 216 / 23.06054783
    raw_vacancy_difference_ev = (vacancy_min - bulk_min) / 23.06054783
    bulk_chemical_potential_ev = cohesive_energy_ev_atom

    finite_temperature_energy = []
    for temperature in temperatures:
        bulk_energy = table.query("temperature_target_K == @temperature and system == 'bulk'").iloc[0]
        vacancy_energy = table.query("temperature_target_K == @temperature and system == 'vacancy'").iloc[0]
        delta = vacancy_energy.potential_mean_kcal_mol_cell - 215 / 216 * bulk_energy.potential_mean_kcal_mol_cell
        finite_temperature_energy.append(delta / 23.06054783)

    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, axes = plt.subplots(1, 3, figsize=(14.5, 4.8))
    axes[0].plot(
        bulk_min_data.step,
        bulk_min_data.potential - bulk_initial,
        color=COLORS["bulk"], linestyle="--", linewidth=1.8,
        label="bulk (216 atoms)",
    )
    axes[0].plot(
        vacancy_min_data.step,
        vacancy_min_data.potential - vacancy_initial,
        color=COLORS["vacancy"], linewidth=1.8,
        label="vacancy (215 atoms)",
    )
    axes[0].set(title="Energy-minimization convergence", xlabel="Minimization step",
                ylabel="Potential change from step 0 (kcal mol$^{-1}$)")
    axes[0].legend(frameon=False, fontsize=8)

    axes[1].scatter(
        [cohesive_energy_ev_atom, -4.650], [0, 1],
        s=70, color=[COLORS["bulk"], "0.35"], zorder=3,
    )
    axes[1].set_yticks([0, 1], ["SPONGE", "Published EDIP"])
    axes[1].set_xlim(-4.656, -4.644)
    axes[1].set_xticks([-4.655, -4.650, -4.645])
    axes[1].set(title="Bulk cohesive energy", xlabel="Energy (eV atom$^{-1}$)")
    for y, value in enumerate([cohesive_energy_ev_atom, -4.650]):
        axes[1].text(value + 0.002, y, f"{value:.3f}", va="center", fontsize=9)

    x = np.arange(2)
    values = [static_unrelaxed_ev, static_formation_ev]
    bars = axes[2].bar(
        x, values, width=0.55,
        color=["#D95F02", "#2878B5"], edgecolor="0.25",
    )
    axes[2].scatter(x, [3.47, 3.22], marker="D", color="0.2", s=42, zorder=3)
    axes[2].axhspan(3.4, 3.8, color="0.85", alpha=0.55)
    axes[2].bar_label(bars, fmt="%.3f", padding=3, fontsize=9)
    axes[2].set_xticks(x, ["Unrelaxed", "Relaxed"])
    axes[2].set_ylim(0, 4.15)
    axes[2].set(title="Neutral vacancy formation energy", ylabel="Formation energy (eV)")
    axes[2].text(
        0.98, 0.97,
        "bars: SPONGE; ◆: published EDIP\ngray band: experiment 3.6 ± 0.2 eV",
        transform=axes[2].transAxes, ha="right", va="top", fontsize=7.2,
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.82, "pad": 2},
    )
    fig.suptitle(
        "EDIP silicon 0 K static-energy checks — classical potential, no quantum ZPE",
        fontsize=14, y=0.97,
    )
    fig.subplots_adjust(left=0.06, right=0.99, bottom=0.16, top=0.80, wspace=0.34)
    fig.savefig(figure_dir / "si_static_0k_validation.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    for temperature in temperatures:
        for system in ("bulk", "vacancy"):
            data = trajectories[(temperature, system)][0]
            time = data.time - data.time.iloc[0]
            axes[0, 0].plot(
                time, data.temperature,
                color=COLORS[system], alpha=0.27, linewidth=0.8,
                label=system if temperature == temperatures[0] else None,
            )
        axes[0, 0].axhline(temperature, color="0.45", linewidth=0.7, linestyle=":")
    axes[0, 0].set(title="Production temperature traces", xlabel="Production time (ps)", ylabel="Temperature (K)")
    axes[0, 0].legend(frameon=False)

    for system in ("bulk", "vacancy"):
        selected = table.query("system == @system")
        axes[0, 1].errorbar(
            selected.temperature_target_K, selected.pressure_mean_bar / 1e4,
            yerr=selected.pressure_sd_bar / 1e4,
            marker="o", capsize=3, color=COLORS[system], label=system,
        )
        axes[1, 0].plot(
            selected.temperature_target_K, selected.potential_mean_kcal_mol_atom,
            marker="o", color=COLORS[system], label=system,
        )
    axes[0, 1].axhline(0, color="0.3", linewidth=0.8)
    axes[0, 1].set(title="Mean pressure at fixed a = 5.43 Å", xlabel="Target temperature (K)", ylabel="Pressure (GPa)")
    axes[0, 1].legend(frameon=False)
    axes[1, 0].set(title="Mean potential energy", xlabel="Target temperature (K)", ylabel="Potential energy (kcal mol$^{-1}$ atom$^{-1}$)")

    axes[1, 1].plot(temperatures, finite_temperature_energy, marker="o", color=COLORS["vacancy"], label="NVT potential-energy difference")
    axes[1, 1].axhline(3.22, color="0.25", linestyle="--", label="Published EDIP 0 K: 3.22 eV")
    axes[1, 1].scatter([temperatures[0]], [static_formation_ev], color="black", marker="x", s=60, label=f"This run, 0 K: {static_formation_ev:.2f} eV")
    axes[1, 1].set(title="Single-vacancy energy difference (not free energy)", xlabel="Temperature (K)", ylabel="Energy (eV)")
    axes[1, 1].legend(frameon=False, fontsize=8)
    fig.suptitle("EDIP silicon NVT: 50 ps equilibration + 100 ps production", fontsize=15)
    fig.savefig(figure_dir / "si_nvt_thermodynamics.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(12, 8), constrained_layout=True)
    temperature_colors = plt.cm.viridis(np.linspace(0.15, 0.85, len(temperatures)))
    for color, temperature in zip(temperature_colors, temperatures):
        for system, linestyle in (("bulk", "-"), ("vacancy", "--")):
            r, rdf, angle, angle_density = structures[(temperature, system)]
            axes[0, 0].plot(r, rdf, color=color, linestyle=linestyle, linewidth=1.5,
                            label=f"{temperature} K {system}")
            axes[0, 1].plot(angle, angle_density, color=color, linestyle=linestyle, linewidth=1.5)
            lag_time, atom_msd = trajectories[(temperature, system)][2:]
            axes[1, 0].loglog(lag_time, atom_msd, color=color, linestyle=linestyle, linewidth=1.5)
        vacancy = vacancy_results[temperature]
        axes[1, 1].plot(vacancy["lag_time_ps"], vacancy["msd_A2"], color=color,
                        label=f"{temperature} K ({vacancy['jump_count']} jumps)")
    axes[0, 0].set(xlim=(1.8, 5.0), title="Radial distribution function", xlabel="r (Å)", ylabel="g(r)")
    axes[0, 0].legend(frameon=False, fontsize=7, ncol=2)
    axes[0, 1].axvline(109.47, color="0.4", linestyle=":", label="Ideal tetrahedron: 109.47°")
    axes[0, 1].set(title="First-shell bond-angle distribution", xlabel="Si–Si–Si angle (deg)", ylabel="Probability density")
    axes[0, 1].legend(frameon=False, fontsize=8)
    axes[1, 0].set(title="Atomic time-origin-averaged MSD", xlabel="Lag time (ps)", ylabel="MSD (Å²)")
    axes[1, 1].set(title="Wigner–Seitz vacancy MSD", xlabel="Lag time (ps)", ylabel="MSD (Å²)")
    axes[1, 1].legend(frameon=False, fontsize=8)
    fig.suptitle("EDIP silicon structure and dynamics; solid: bulk, dashed: vacancy", fontsize=15)
    fig.savefig(figure_dir / "si_nvt_structure_dynamics.png", dpi=180)
    plt.close(fig)

    # Standalone local-structure figure for the teaching notes. Temperature is
    # encoded by color; solid/dashed lines retain the bulk/vacancy distinction
    # when printed in grayscale.
    local_colors = {300: "#2878B5", 900: "#D95F02", 1200: "#7A9A01"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), constrained_layout=True)
    for temperature in temperatures:
        color = local_colors.get(temperature, "0.4")
        for system, linestyle in (("bulk", "-"), ("vacancy", "--")):
            r, rdf, angle, angle_density = structures[(temperature, system)]
            label = f"{temperature} K {system}"
            axes[0].plot(r, rdf, color=color, linestyle=linestyle, linewidth=1.6, label=label)
            axes[1].plot(angle, angle_density, color=color, linestyle=linestyle, linewidth=1.6)
    axes[0].set(xlim=(1.8, 5.1), title="Radial distribution function",
                xlabel="r (Å)", ylabel="g(r)")
    axes[0].legend(frameon=False, fontsize=7, ncol=2)
    axes[1].axvline(109.47, color="0.25", linestyle=":", linewidth=1.2,
                    label="Ideal tetrahedron: 109.47°")
    axes[1].set(xlim=(85, 135), title="First-shell bond-angle distribution",
                xlabel="Si–Si–Si angle (deg)", ylabel="Probability density")
    axes[1].legend(frameon=False, fontsize=8)

    fig.suptitle(
        "EDIP silicon local structure — 100 ps NVT production at fixed volume",
        fontsize=14,
    )
    fig.savefig(figure_dir / "si_nvt_local_structure.png", dpi=180)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2), constrained_layout=True)
    for system in ("bulk", "vacancy"):
        selected = table.query("system == @system")
        axes[0].plot(selected.temperature_target_K, selected.first_shell_mean_A, marker="o",
                     color=COLORS[system], label=f"SPONGE {system}")
    experiment_nn = [EXPERIMENTAL_LATTICE_A[t] * np.sqrt(3) / 4 for t in temperatures]
    axes[0].plot(temperatures, experiment_nn, marker="s", color="0.2", linestyle="--",
                 label="XRD-derived nearest neighbor")
    axes[0].set(title="First-neighbor distance", xlabel="Temperature (K)", ylabel="Distance (Å)")
    axes[0].legend(frameon=False, fontsize=8)
    axes[1].bar(["This run, 0 K", "Published EDIP"], [static_formation_ev, 3.22],
                color=[COLORS["vacancy"], "0.45"])
    axes[1].set(title="Neutral single-vacancy formation energy", ylabel="Formation energy (eV)", ylim=(0, 4))
    for index, value in enumerate([static_formation_ev, 3.22]):
        axes[1].text(index, value + 0.08, f"{value:.2f}", ha="center")
    fig.suptitle("SPONGE/EDIP compared with crystallography and published EDIP", fontsize=14)
    fig.savefig(figure_dir / "si_nvt_reference_comparison.png", dpi=180)
    plt.close(fig)

    serializable_vacancy = {}
    for temperature, vacancy in vacancy_results.items():
        serializable_vacancy[str(temperature)] = {
            key: value for key, value in vacancy.items()
            if key not in {"site_indices", "unwrapped_positions_A", "jump_frame_indices", "lag_time_ps", "msd_A2"}
        }
    summary = {
        "method": {
            "ensemble": "NVT",
            "temperature_schedule": "none",
            "first_shell_cutoff_A": 2.8,
            "vacancy_assignment": "one-to-one Wigner-Seitz assignment using linear_sum_assignment",
            "diffusion_fit_rule": "reported only with at least 10 detected vacancy hops",
        },
        "static_vacancy_formation_eV": static_formation_ev,
        "static_unrelaxed_vacancy_formation_eV": static_unrelaxed_ev,
        "static_vacancy_relaxation_eV": static_relaxation_ev,
        "bulk_cohesive_energy_eV_atom": cohesive_energy_ev_atom,
        "raw_vacancy_minus_bulk_eV": raw_vacancy_difference_ev,
        "bulk_chemical_potential_eV": bulk_chemical_potential_ev,
        "published_EDIP_vacancy_formation_eV": 3.22,
        "vacancy_dynamics": serializable_vacancy,
        "experimental_lattice_parameter_A": {str(k): v for k, v in EXPERIMENTAL_LATTICE_A.items()},
    }
    table.to_csv(output / "si-nvt-summary.csv", index=False)
    pd.DataFrame(rdf_rows).to_csv(output / "si-nvt-rdf.csv", index=False)
    pd.DataFrame(angle_rows).to_csv(output / "si-nvt-bond-angle.csv", index=False)
    (output / "si-nvt-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    static_summary = {
        "energy_type": "0 K classical static potential energy; quantum zero-point vibrational energy is not included",
        "bulk_cohesive_energy_eV_atom": cohesive_energy_ev_atom,
        "published_EDIP_bulk_cohesive_energy_eV_atom": -4.650,
        "vacancy_formation_unrelaxed_eV": static_unrelaxed_ev,
        "published_EDIP_vacancy_formation_unrelaxed_eV": 3.47,
        "vacancy_relaxation_eV": static_relaxation_ev,
        "published_EDIP_vacancy_relaxation_eV": 0.25,
        "vacancy_formation_relaxed_eV": static_formation_ev,
        "published_EDIP_vacancy_formation_relaxed_eV": 3.22,
        "raw_vacancy_minus_bulk_eV": raw_vacancy_difference_ev,
        "bulk_chemical_potential_eV": bulk_chemical_potential_ev,
    }
    (output / "si-static-0k.json").write_text(json.dumps(static_summary, indent=2) + "\n")
    print(table.to_string(index=False))
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
