#!/usr/bin/env python3
"""Estimate EDIP vacancy diffusivity from long high-temperature NVT trajectories."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from analyze_si_nvt_study import K_B_EV, load_positions, minimum_image, time_origin_msd, vacancy_track


ROOT = Path(__file__).resolve().parents[3]
EXTENSION_ROOT = Path(__file__).resolve().parents[1]


def diffusion_from_unwrapped(unwrapped: np.ndarray, frame_ps: float) -> float | None:
    lag_time, msd = time_origin_msd(unwrapped[:, None, :], frame_ps)
    fit_mask = (lag_time >= 0.1 * lag_time.max()) & (lag_time <= 0.5 * lag_time.max())
    if fit_mask.sum() < 4:
        return None
    slope = np.polyfit(lag_time[fit_mask], msd[fit_mask], 1)[0]
    return float(slope / 6 * 1e-4) if slope > 0 else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-root", type=Path, default=ROOT / "runs/si-vacancy-mobility")
    parser.add_argument("--extra-run-root", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, default=EXTENSION_ROOT / "results")
    args = parser.parse_args()
    run_roots = [args.run_root.resolve()]
    default_extra = ROOT / "runs/si-vacancy-mobility-1350"
    run_roots.extend(path.resolve() for path in args.extra_run_root)
    if default_extra.exists() and default_extra.resolve() not in run_roots:
        run_roots.append(default_extra.resolve())
    output = args.output.resolve()
    figure_dir = output / "figures"
    figure_dir.mkdir(parents=True, exist_ok=True)

    run_reports = [json.loads((path / "run-report.json").read_text()) for path in run_roots]
    case_roots = {}
    for path, report in zip(run_roots, run_reports):
        for temperature in report["protocol"]["temperatures_K"]:
            case_roots[temperature] = path
    temperatures = sorted(case_roots)
    frame_ps = run_reports[0]["protocol"]["frame_interval_ps"]
    ideal_sites = np.loadtxt(run_roots[0] / "topology/ideal_sites.txt")
    vacancy_reference = np.loadtxt(
        run_roots[0] / "topology/vacancy/vacancy_coordinate.txt", skiprows=1, max_rows=215
    )
    results = {}
    for temperature in temperatures:
        case = case_roots[temperature] / f"{temperature}K/vacancy/production"
        positions, box = load_positions(case, "vacancy")
        finite = np.isfinite(positions).all(axis=(1, 2))
        if not finite.all():
            results[str(temperature)] = {
                "frames": len(positions),
                "finite_frames": int(finite.sum()),
                "duration_ps": len(positions) * frame_ps,
                "jump_count": None,
                "mean_jump_distance_A": None,
                "MSD_diffusion_cm2_s": None,
                "uncorrelated_jump_diffusion_cm2_s": None,
                "mobility_D_over_kBT_cm2_per_eV_s": None,
                "fit_status": "invalid: non-finite trajectory coordinates",
                "site_indices": np.array([], dtype=int),
                "lag_time_ps": np.array([]),
                "msd_A2": np.array([]),
            }
            continue
        track = vacancy_track(
            positions, ideal_sites, box, frame_ps, temperature, vacancy_reference
        )
        sites = track["site_indices"]
        change_frames = track["jump_frame_indices"]
        jump_vectors = minimum_image(np.diff(ideal_sites[sites], axis=0), box)
        jump_squared = np.sum(jump_vectors[jump_vectors.any(axis=1)] ** 2, axis=1)
        duration_ps = len(sites) * frame_ps
        block_values = []
        for block in np.array_split(track["unwrapped_positions_A"], 5):
            value = diffusion_from_unwrapped(block, frame_ps)
            if value is not None:
                block_values.append(value)
        jump_diffusion = None
        if len(jump_squared) >= 10:
            jump_diffusion = float(jump_squared.sum() / (6 * duration_ps) * 1e-4)
        results[str(temperature)] = {
            "frames": len(sites),
            "duration_ps": duration_ps,
            "jump_count": int(len(change_frames)),
            "mean_jump_distance_A": float(np.sqrt(jump_squared).mean()) if len(jump_squared) else None,
            "MSD_diffusion_cm2_s": track["diffusion_cm2_s"],
            "diffusion_block_mean_cm2_s": float(np.mean(block_values)) if block_values else None,
            "diffusion_block_se_cm2_s": float(np.std(block_values, ddof=1) / np.sqrt(len(block_values))) if len(block_values) > 1 else None,
            "uncorrelated_jump_diffusion_cm2_s": jump_diffusion,
            "mobility_D_over_kBT_cm2_per_eV_s": track["mobility_D_over_kBT_cm2_per_eV_s"],
            "fit_status": track["fit_status"],
            "site_indices": sites,
            "lag_time_ps": track["lag_time_ps"],
            "msd_A2": track["msd_A2"],
        }

    valid = [temperature for temperature in temperatures if results[str(temperature)]["MSD_diffusion_cm2_s"]]
    activation_eV = None
    prefactor_cm2_s = None
    if len(valid) >= 3:
        inverse_kbt = np.asarray([1 / (K_B_EV * temperature) for temperature in valid])
        log_diffusion = np.log([results[str(t)]["MSD_diffusion_cm2_s"] for t in valid])
        slope, intercept = np.polyfit(inverse_kbt, log_diffusion, 1)
        activation_eV = float(-slope)
        prefactor_cm2_s = float(np.exp(intercept))

    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["font.family"] = "DejaVu Sans"
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3), constrained_layout=True)
    colors = plt.cm.plasma(np.linspace(0.15, 0.8, len(temperatures)))
    for color, temperature in zip(colors, temperatures):
        item = results[str(temperature)]
        if len(item["lag_time_ps"]):
            axes[0].plot(item["lag_time_ps"], item["msd_A2"], color=color,
                         label=f"{temperature} K ({item['jump_count']} jumps)")
    axes[0].set(title="Vacancy time-origin-averaged MSD", xlabel="Lag time (ps)", ylabel="MSD (Å²)")
    axes[0].legend(frameon=False, fontsize=8)
    if valid:
        x = np.asarray([1000 / temperature for temperature in valid])
        y = np.asarray([results[str(t)]["MSD_diffusion_cm2_s"] for t in valid])
        yerr = np.asarray([results[str(t)]["diffusion_block_se_cm2_s"] for t in valid])
        axes[1].errorbar(x, y, yerr=yerr, fmt="o", capsize=3, color="#D95F02", label="SPONGE/EDIP")
        if activation_eV is not None:
            fit_x = np.linspace(x.min(), x.max(), 100)
            fit_t = 1000 / fit_x
            fit_y = prefactor_cm2_s * np.exp(-activation_eV / (K_B_EV * fit_t))
            axes[1].semilogy(fit_x, fit_y, "--", color="0.25",
                            label=f"Arrhenius fit: $E_m$ = {activation_eV:.2f} eV")
    axes[1].set(title="Vacancy diffusivity", xlabel="1000 / T (K$^{-1}$)", ylabel="$D_v$ (cm² s$^{-1}$)")
    axes[1].text(0.03, 0.04, "First-principles reference: $E_m$ = 0.40 eV",
                 transform=axes[1].transAxes, fontsize=8, color="0.25")
    axes[1].legend(frameon=False, fontsize=8)
    fig.suptitle("EDIP silicon vacancy dynamics at fixed volume", fontsize=14)
    fig.savefig(figure_dir / "si_vacancy_mobility.png", dpi=180)
    plt.close(fig)

    serializable = {}
    for temperature, item in results.items():
        serializable[temperature] = {
            key: value for key, value in item.items()
            if key not in {"site_indices", "lag_time_ps", "msd_A2"}
        }
    summary = {
        "method": {
            "ensemble": "NVT",
            "box_length_A": 16.29,
            "equilibration_ps": run_reports[0]["protocol"]["equilibration_ps"],
            "production_ps": run_reports[0]["protocol"]["production_ps"],
            "note": "D_v is a point-defect diffusivity, not the equilibrium silicon self-diffusion coefficient",
        },
        "temperatures": serializable,
        "arrhenius_migration_energy_eV": activation_eV,
        "arrhenius_prefactor_cm2_s": prefactor_cm2_s,
        "fit_caveat": "single trajectory per temperature; repeat independent seeds before quantitative use",
    }
    (output / "si-vacancy-mobility.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
