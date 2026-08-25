from __future__ import annotations

import argparse
import json
import sys
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_stream_output_is_enabled_by_default():
    from scripts.run_utils import add_stream_output_argument

    parser = argparse.ArgumentParser()
    add_stream_output_argument(parser)
    assert parser.parse_args([]).stream_output is True
    assert parser.parse_args(["--no-stream-output"]).stream_output is False


def test_streaming_runner_forwards_and_records_output(tmp_path, capsys):
    from scripts.run_utils import run_command

    result = run_command(
        [sys.executable, "-c", "print('SPONGE live output')"],
        cwd=tmp_path,
        stream_output=True,
    )
    assert "SPONGE live output" in capsys.readouterr().out
    assert result.returncode == 0
    assert result.stdout_tail == ["SPONGE live output"]


def test_required_tutorial_files_exist():
    required = [
        "README.md",
        "pixi.toml",
        "LECTURE_NOTES.md",
        "results/figures/ala12_production_thermodynamics.png",
        "results/figures/alad_production_sampling_comparison.png",
        "results/figures/alad_teaching_sampling_comparison.png",
        "results/figures/alad_production_free_energy_comparison.png",
        "scripts/analyze_ala12.py",
        "scripts/analyze_alad.py",
        "scripts/analyze_umbrella.py",
        "scripts/compare_alad.py",
        "inputs/alad/cv-normal.toml",
        "inputs/alad/cv-meta.toml",
        "inputs/ala12/teaching/02_npt.spg.toml",
        "inputs/ala12/production/02_npt.spg.toml",
        "inputs/alad/teaching/01_normal.spg.toml",
        "inputs/alad/teaching/02_metad.spg.toml",
        "inputs/alad/teaching/03_umbrella.spg.toml",
        "extensions/si_edip/inputs/minimization.mdin",
        "extensions/si_edip/inputs/nvt.mdin",
        "extensions/si_edip/scripts/run_si_0k_energy.py",
        "extensions/si_edip/scripts/analyze_si_0k_energy.py",
        "extensions/si_edip/scripts/run_si_nvt_structure.py",
        "extensions/si_edip/scripts/analyze_si_nvt_structure.py",
        "extensions/si_edip/scripts/run_si_vacancy_diffusion.py",
        "extensions/si_edip/scripts/analyze_si_vacancy_diffusion.py",
    ]
    missing = [name for name in required if not (ROOT / name).is_file()]
    assert not missing, f"missing tutorial files: {missing}"


def test_si_extension_keeps_three_main_figures():
    figure_dir = ROOT / "extensions/si_edip/results/figures"
    assert {path.name for path in figure_dir.glob("*.png")} == {
        "si_0k_energy_analysis.png",
        "si_nvt_local_structure.png",
        "si_vacancy_diffusion.png",
    }


def test_si_extension_exposes_three_run_analysis_pairs():
    pixi = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))
    assert {name for name in pixi["tasks"] if name.startswith("si-")} == {
        "si-0k-run",
        "si-0k-analysis",
        "si-nvt-structure-run",
        "si-nvt-structure-analysis",
        "si-vacancy-diffusion-run",
        "si-vacancy-diffusion-analysis",
    }
    script_dir = ROOT / "extensions/si_edip/scripts"
    assert not (script_dir / "run_si_nvt_study.py").exists()
    assert not (script_dir / "analyze_si_nvt_study.py").exists()
    assert not (script_dir / "analyze_si_vacancy_mobility.py").exists()


def test_generated_system_summary_when_present():
    path = ROOT / "data" / "generated" / "system-summary.json"
    if not path.exists():
        return
    summary = json.loads(path.read_text(encoding="utf-8"))
    assert summary["alad"]["atom_count"] == 22
    assert summary["ala12"]["residue_count"] > 12


def test_production_reports_when_present():
    protocol = ROOT / "runs/ala12-production/report.json"
    if protocol.exists():
        report = json.loads(protocol.read_text())
        assert report["all_passed"] is True
        assert len(report["stages"]) == 3
    umbrella = ROOT / "runs/umbrella-production/report.json"
    if umbrella.exists():
        report = json.loads(umbrella.read_text())
        assert report["execution_passed"] is True
        assert "analysis" not in report


def test_all_committed_toml_files_parse():
    for path in ROOT.rglob("*.toml"):
        if ".pixi" not in path.parts:
            tomllib.loads(path.read_text(encoding="utf-8"))


def test_only_teaching_and_production_profiles_are_exposed():
    pixi = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))
    task_names = set(pixi["tasks"])
    profile_tasks = {
        name for name in task_names
        if name.startswith(("build-", "ala12-", "alad-", "umbrella-"))
    }
    assert profile_tasks == {
        "build-systems",
        "ala12-teaching",
        "ala12-production",
        "alad-teaching",
        "alad-production",
        "umbrella-teaching",
        "umbrella-production",
    }
    analysis_tasks = {
        name for name in task_names
        if name.startswith(("analyze-", "compare-"))
    }
    assert analysis_tasks == {
        "analyze-ala12-teaching",
        "analyze-ala12-production",
        "analyze-alad-teaching",
        "analyze-alad-production",
        "analyze-umbrella-teaching",
        "analyze-umbrella-production",
        "compare-alad-teaching",
        "compare-alad-production",
    }
    assert not (ROOT / "configs").exists()
    profile_dirs = {
        path.name for path in (ROOT / "inputs/ala12").iterdir() if path.is_dir()
    }
    assert profile_dirs == {"teaching", "production"}


def test_simulation_runners_do_not_perform_analysis():
    alad_runner = (ROOT / "scripts/run_alad_sampling.py").read_text()
    umbrella_runner = (ROOT / "scripts/run_umbrella_windows.py").read_text()
    assert "dihedral_series" not in alad_runner
    assert "phi-psi-from-trajectory" not in alad_runner
    assert "Xponge.analysis.wham" not in umbrella_runner
    assert "wham.dat" not in umbrella_runner


def test_binary_conda_install_is_the_documented_default():
    learner_docs = [
        ROOT / "README.md",
        ROOT / "LECTURE_NOTES.md",
    ]
    for path in learner_docs:
        text = path.read_text(encoding="utf-8")
        assert "pixi global install" in text
        assert "sponge-cuda13" in text
        assert "sponge-cuda12" in text
        assert "sponge-cpu" in text
        assert "SPONGE -v" in text


def test_mdin_constraints_use_grouped_toml_layout():
    mdin_paths = sorted((ROOT / "inputs").rglob("*.spg.toml"))
    constrained = []
    for path in mdin_paths:
        text = path.read_text(encoding="utf-8")
        assert "constrain_mode" not in text
        document = tomllib.loads(text)
        if "constrain" in document:
            constrained.append(path)
            assert document["constrain"] == {"mode": "SHAKE"}
    assert constrained


def test_teaching_ala12_matches_lecture_protocol():
    config_dir = ROOT / "inputs" / "ala12" / "teaching"
    assert {path.name for path in config_dir.glob("*.spg.toml")} == {
        "00_minimize.spg.toml",
        "01_nvt_heat.spg.toml",
        "02_npt.spg.toml",
    }
    minimize = tomllib.loads((config_dir / "00_minimize.spg.toml").read_text())
    nvt = tomllib.loads((config_dir / "01_nvt_heat.spg.toml").read_text())
    npt = tomllib.loads((config_dir / "02_npt.spg.toml").read_text())

    assert minimize["write"]["interval"]["restart"] == 1000
    assert nvt["target_temperature"] == 300.0
    assert npt["step_limit"] == 50000
    for dynamics in (nvt, npt):
        intervals = dynamics["write"]["interval"]
        assert intervals["information"] == 500
        assert intervals["mdout"] == 500
        assert intervals["trajectory"] == 1000
        assert intervals["restart"] == 1000
        assert "cutoff" not in dynamics
        assert dynamics["thermostat"]["mode"] == "middle_langevin"
    assert npt["barostat"]["mode"] == "andersen_barostat"
    assert "print_pressure" not in npt


def test_ala12_profile_config_materialization(tmp_path):
    from scripts.run_ala12_protocol import write_stage_config

    teaching = tmp_path / "teaching.toml"
    production = tmp_path / "production.toml"
    write_stage_config("teaching", "02_npt", teaching)
    write_stage_config("production", "02_npt", production)

    assert tomllib.loads(teaching.read_text())["step_limit"] == 50000
    assert tomllib.loads(production.read_text())["step_limit"] == 250000


def test_teaching_umbrella_uses_short_24_window_profile():
    teaching = tomllib.loads(
        (ROOT / "inputs/alad/teaching/03_umbrella.spg.toml").read_text()
    )
    production = tomllib.loads(
        (ROOT / "inputs/alad/production/03_umbrella.spg.toml").read_text()
    )
    assert teaching["step_limit"] == 50000
    assert teaching["write"]["interval"]["trajectory"] == 100
    assert production["step_limit"] == 500000
    for document in (teaching, production):
        assert "cv_in_file" not in document
        assert "dont_check_input" not in document


def test_umbrella_window_only_changes_the_seed(tmp_path):
    from scripts.run_umbrella_windows import write_window_mdin

    source = ROOT / "inputs/alad/teaching/03_umbrella.spg.toml"
    destination = tmp_path / "mdin.spg.toml"
    write_window_mdin(source, destination, 7)
    rendered = tomllib.loads(destination.read_text())
    assert rendered["thermostat"]["seed"] == 2033
    assert rendered["step_limit"] == 50000


def test_umbrella_runner_does_not_copy_a_cv_input():
    runner = (ROOT / "scripts/run_umbrella_windows.py").read_text()
    assert 'case_dir / "cv.toml"' not in runner


def test_alad_cv_files_use_current_toml_layout():
    config_dir = ROOT / "inputs" / "alad"
    normal = tomllib.loads((config_dir / "cv-normal.toml").read_text())
    meta = tomllib.loads((config_dir / "cv-meta.toml").read_text())

    for document in (normal, meta):
        assert document["print"]["CV"] == ["phi_cv", "psi_cv"]
        assert document["phi_cv"] == {
            "CV_type": "dihedral",
            "atom": [4, 6, 8, 14],
        }
        assert document["psi_cv"] == {
            "CV_type": "dihedral",
            "atom": [6, 8, 14, 16],
        }
    assert meta["meta"]["CV_grid"] == [80, 80]
    assert meta["meta"]["CV_period"] == [6.2831853, 6.2831853]
    assert meta["meta"]["sink"] == 0


def test_si_mdin_templates_render_as_toml():
    from extensions.si_edip.scripts.si_simulation_common import (
        minimization_mdin,
        nvt_mdin,
    )

    minimize = tomllib.loads(minimization_mdin("bulk", 1000))
    nvt = tomllib.loads(
        nvt_mdin("vacancy", "production", 1200, 200000, 0.0005, 200, 2026)
    )
    assert minimize["default_in_file_prefix"] == "bulk"
    assert nvt["default_in_file_prefix"] == "vacancy"
    assert nvt["target_temperature"] == 1200.0
    assert nvt["step_limit"] == 200000
