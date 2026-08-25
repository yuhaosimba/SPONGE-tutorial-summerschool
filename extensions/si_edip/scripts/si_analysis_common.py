"""Shared trajectory analysis functions for the EDIP Si tasks."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linear_sum_assignment


ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

from analysis import load_sponge_universe


K_B_EV = 8.617333262e-5


def minimum_image(delta: np.ndarray, box: float) -> np.ndarray:
    return delta - box * np.rint(delta / box)


def load_positions(case: Path, system: str) -> tuple[np.ndarray, float]:
    universe = load_sponge_universe(
        case / f"{system}_mass.txt", case / "mdcrd.dat", case / "mdbox.txt"
    )
    positions = np.asarray(
        [ts.positions.copy() for ts in universe.trajectory], dtype=float
    )
    return positions, float(universe.dimensions[0])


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
    frame_indices = np.linspace(
        0, len(positions) - 1, min(120, len(positions)), dtype=int
    )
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
                cosines = (
                    vectors[first + 1:] @ vectors[first]
                ) / (norms[first + 1:] * norms[first])
                angles.extend(np.degrees(np.arccos(np.clip(cosines, -1, 1))))

    edges = np.linspace(0.0, box / 2, 641)
    counts, _ = np.histogram(np.concatenate(rdf_distances), bins=edges)
    centers = 0.5 * (edges[:-1] + edges[1:])
    shell_volume = 4 * np.pi / 3 * (edges[1:] ** 3 - edges[:-1] ** 3)
    number_density = positions.shape[1] / box**3
    expected_pairs = (
        len(frame_indices) * positions.shape[1] * number_density * shell_volume / 2
    )
    rdf = counts / expected_pairs
    angle_edges = np.linspace(60, 160, 101)
    angle_density, _ = np.histogram(angles, bins=angle_edges, density=True)
    angle_centers = 0.5 * (angle_edges[:-1] + angle_edges[1:])
    return (
        centers,
        rdf,
        angle_centers,
        angle_density,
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
    reference_positions: np.ndarray | None = None,
) -> dict:
    if reference_positions is not None:
        translation = np.median(
            minimum_image(positions[0] - reference_positions, box), axis=0
        )
    else:
        translation = np.zeros(3)
        for _ in range(4):
            aligned = (positions[0] - translation) % box
            delta = minimum_image(
                aligned[:, None, :] - ideal_sites[None, :, :], box
            )
            atom_rows, occupied = linear_sum_assignment(np.sum(delta * delta, axis=-1))
            residual = minimum_image(
                positions[0, atom_rows] - ideal_sites[occupied], box
            )
            translation = np.median(residual, axis=0)

    raw_unwrapped = np.empty_like(positions)
    raw_unwrapped[0] = positions[0]
    raw_unwrapped[1:] = positions[0] + np.cumsum(
        minimum_image(np.diff(positions, axis=0), box), axis=0
    )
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
    unwrapped[1:] = wrapped[0] + np.cumsum(
        minimum_image(np.diff(wrapped, axis=0), box), axis=0
    )
    changes = np.flatnonzero(sites[1:] != sites[:-1]) + 1
    lag_time, msd = time_origin_msd(unwrapped[:, None, :], frame_ps)
    diffusion = None
    if len(changes) >= 10 and len(lag_time) >= 12:
        fit_mask = (
            (lag_time >= 0.1 * lag_time.max())
            & (lag_time <= 0.5 * lag_time.max())
        )
        slope = np.polyfit(lag_time[fit_mask], msd[fit_mask], 1)[0]
        if slope > 0:
            diffusion = float(slope / 6 * 1e-4)
    return {
        "site_indices": sites,
        "unwrapped_positions_A": unwrapped,
        "jump_frame_indices": changes,
        "jump_count": int(len(changes)),
        "residence_time_ps": float(len(sites) * frame_ps / max(1, len(changes))),
        "lag_time_ps": lag_time,
        "msd_A2": msd,
        "diffusion_cm2_s": diffusion,
        "fit_status": "fit" if diffusion is not None else "insufficient vacancy hops",
    }
