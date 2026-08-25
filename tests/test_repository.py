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
        timeout=10,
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
        "results/figures/ala12_reference_thermodynamics.png",
        "results/figures/alad_reference_sampling_comparison.png",
        "results/figures/alad_teaching_sampling_comparison.png",
        "results/figures/alad_metad_potential_surface.png",
        "configs/alad/cv-normal.toml",
        "configs/alad/cv-umbrella.toml",
        "configs/alad/cv-meta.toml",
    ]
    missing = [name for name in required if not (ROOT / name).is_file()]
    assert not missing, f"missing tutorial files: {missing}"


def test_generated_system_summary_when_present():
    path = ROOT / "data" / "generated" / "system-summary.json"
    if not path.exists():
        return
    summary = json.loads(path.read_text(encoding="utf-8"))
    assert summary["alad"]["atom_count"] == 22
    assert summary["ala12"]["residue_count"] > 12


def test_reference_reports_when_present():
    protocol = ROOT / "runs/ala12-reference/report.json"
    if protocol.exists():
        report = json.loads(protocol.read_text())
        assert report["all_passed"] is True
        assert len(report["stages"]) == 3
    umbrella = ROOT / "runs/umbrella-reference/report.json"
    if umbrella.exists():
        report = json.loads(umbrella.read_text())
        assert report["execution_passed"] is True
        assert report["analysis"]["scientifically_converged"] is False


def test_all_committed_toml_files_parse():
    for path in ROOT.rglob("*.toml"):
        if ".pixi" not in path.parts:
            tomllib.loads(path.read_text(encoding="utf-8"))


def test_only_teaching_and_reference_profiles_are_exposed():
    pixi = tomllib.loads((ROOT / "pixi.toml").read_text(encoding="utf-8"))
    task_names = set(pixi["tasks"])
    profile_tasks = {
        name for name in task_names
        if name.startswith(("build-", "ala12-", "alad-", "umbrella-"))
    }
    assert profile_tasks == {
        "build-systems",
        "ala12-teaching",
        "ala12-reference",
        "alad-teaching",
        "alad-reference",
        "umbrella-teaching",
        "umbrella-reference",
    }
    config_dirs = {
        path.name for path in (ROOT / "configs/ala12").iterdir() if path.is_dir()
    }
    assert config_dirs == {"teaching"}
    overrides = tomllib.loads(
        (ROOT / "configs/ala12/reference-overrides.toml").read_text()
    )
    assert overrides["02_npt"]["step_limit"] == 250000


def test_binary_conda_install_is_the_documented_default():
    learner_docs = [
        ROOT / "README.md",
        ROOT / "LECTURE_NOTES.md",
        ROOT / "docs/SPONGE_INSTALL.md",
    ]
    for path in learner_docs:
        text = path.read_text(encoding="utf-8")
        assert "pixi global install" in text
        assert "sponge-cuda13" in text
        assert "sponge-cuda12" in text
        assert "sponge-cpu" in text
    install_guide = learner_docs[-1].read_text(encoding="utf-8")
    assert "普通上机不需要克隆和编译 SPONGE 源码" in install_guide
    assert "SPONGE -v" in install_guide


def test_mdin_constraints_use_grouped_toml_layout():
    mdin_paths = sorted((ROOT / "configs").rglob("*.spg.toml"))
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
    config_dir = ROOT / "configs" / "ala12" / "teaching"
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
    reference = tmp_path / "reference.toml"
    write_stage_config("teaching", "02_npt", teaching)
    write_stage_config("reference", "02_npt", reference)

    assert tomllib.loads(teaching.read_text())["step_limit"] == 50000
    assert tomllib.loads(reference.read_text())["step_limit"] == 250000


def test_teaching_umbrella_uses_short_24_window_profile():
    from scripts.run_umbrella_windows import PROFILES

    assert PROFILES["teaching"] == {
        "window_count": 24,
        "step_limit": 50000,
        "interval": 100,
    }
    assert PROFILES["reference"]["window_count"] == 24
    assert PROFILES["reference"]["step_limit"] == 500000


def test_alad_cv_files_use_current_toml_layout():
    config_dir = ROOT / "configs" / "alad"
    normal = tomllib.loads((config_dir / "cv-normal.toml").read_text())
    umbrella = tomllib.loads((config_dir / "cv-umbrella.toml").read_text())
    meta = tomllib.loads((config_dir / "cv-meta.toml").read_text())

    for document in (normal, umbrella, meta):
        assert document["print"]["CV"] == ["phi_cv", "psi_cv"]
        assert document["phi_cv"] == {
            "CV_type": "dihedral",
            "atom": [4, 6, 8, 14],
        }
        assert document["psi_cv"] == {
            "CV_type": "dihedral",
            "atom": [6, 8, 14, 16],
        }
    assert umbrella["restrain"]["CV"] == ["psi_cv"]
    assert meta["meta"]["CV_grid"] == [80, 80]
    assert meta["meta"]["CV_period"] == [6.2831853, 6.2831853]
    assert meta["meta"]["sink"] == 0
