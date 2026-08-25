from __future__ import annotations

from pathlib import Path

import numpy as np

from scripts.analyze_alad import normal_md_free_energy
from scripts.analysis import (
    dihedral_series,
    free_energy_from_probability,
    histogram_overlap,
    periodic_difference,
    load_sponge_universe,
    read_metad_bias_grid,
    read_mdout,
)


ROOT = Path(__file__).resolve().parents[1]


def test_periodic_difference_wraps_pi_boundary():
    values = np.array([-np.pi + 0.1, np.pi - 0.1])
    refs = np.array([np.pi - 0.1, -np.pi + 0.1])
    delta = periodic_difference(values, refs, 2 * np.pi)
    np.testing.assert_allclose(delta, [0.2, -0.2], atol=1e-12)


def test_xponge_mdanalysis_reader_and_dihedral_when_teaching_output_exists():
    case = ROOT / "runs/alad-teaching/normal-md"
    if not (case / "mdcrd.dat").exists():
        return
    universe = load_sponge_universe(
        case / "ALAD_mass.txt", case / "mdcrd.dat", case / "mdbox.txt"
    )
    values = dihedral_series(universe, (4, 6, 8, 14))
    assert values.shape == (len(universe.trajectory),)
    assert np.isfinite(values).all()


def test_histogram_overlap_and_free_energy():
    edges = np.linspace(-1, 1, 11)
    assert histogram_overlap(np.array([-0.2, 0.0]), np.array([-0.2, 0.0]), edges) == 1.0
    free_energy = free_energy_from_probability(np.array([0.5, 0.5, 0.0]))
    np.testing.assert_allclose(free_energy[:2], 0.0)
    assert np.isnan(free_energy[2])


def test_real_mdout_parser_tolerates_unavailable_cv(tmp_path):
    mdout = tmp_path / "mdout.txt"
    mdout.write_text("step time PHI PSI\n0 0.0 **** ****\n1 0.1 -1.0 2.0\n")
    frame = read_mdout(mdout)
    assert np.isnan(frame.loc[0, "PHI"])
    assert frame.loc[1, "PSI"] == 2.0


def test_metad_grid_uses_psi_rows_and_phi_columns(tmp_path):
    table = tmp_path / "Meta_Potential.txt"
    table.write_text(
        "# phi psi bias\n"
        "1 20 120\n0 10 10\n1 10 110\n0 20 20\n"
    )
    phi, psi, bias = read_metad_bias_grid(table)
    np.testing.assert_allclose(phi, [0, 1])
    np.testing.assert_allclose(psi, [10, 20])
    np.testing.assert_allclose(bias, [[10, 110], [20, 120]])


def test_normal_md_free_energy_uses_psi_rows_and_periodic_smoothing():
    grid = np.linspace(-np.pi, np.pi, 8, endpoint=False)
    angles = np.array([
        [-np.pi + 0.01, 0.0],
        [np.pi - 0.01, 0.0],
        [-np.pi + 0.02, 0.0],
    ])
    surface = normal_md_free_energy(angles, grid, grid)
    assert surface.shape == (8, 8)
    assert np.nanmin(surface) == 0.0
    assert np.isfinite(surface[:, 0]).any()
    assert np.isfinite(surface[:, -1]).any()
