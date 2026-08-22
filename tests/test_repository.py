from __future__ import annotations

import json
import tomllib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_required_tutorial_files_exist():
    required = [
        "README.md",
        "OUTLINE.md",
        "pixi.toml",
        "notebooks/00_environment.ipynb",
        "notebooks/01_ala12_explicit_solvent.ipynb",
        "notebooks/02_alad_sampling.ipynb",
        "notebooks/03_umbrella_wham.ipynb",
        "notebooks/04_analysis_and_comparison.ipynb",
        "notebooks/05_observational_results.ipynb",
        "LECTURE_NOTES.md",
        "results/figures/ala12_extended_thermodynamics.png",
        "results/figures/alad_extended_sampling_comparison.png",
        "results/figures/alad_metad_potential_surface.png",
        "configs/alad/cv-normal.toml",
        "configs/alad/cv-umbrella.toml",
        "configs/alad/cv-meta.toml",
    ]
    missing = [name for name in required if not (ROOT / name).is_file()]
    assert not missing, f"missing tutorial files: {missing}"


def test_notebooks_are_clean_and_have_tutorial_sections():
    for path in sorted((ROOT / "notebooks").glob("*.ipynb")):
        notebook = json.loads(path.read_text(encoding="utf-8"))
        assert notebook["nbformat"] == 4
        assert notebook["cells"]
        text = "\n".join(
            "".join(cell.get("source", [])) for cell in notebook["cells"]
        )
        assert "学习目标" in text
        assert "练习" in text
        assert all(not cell.get("outputs") for cell in notebook["cells"] if cell["cell_type"] == "code")


def test_generated_system_summary_when_present():
    path = ROOT / "data" / "generated" / "system-summary.json"
    if not path.exists():
        return
    summary = json.loads(path.read_text(encoding="utf-8"))
    assert summary["alad"]["atom_count"] == 22
    assert summary["ala12"]["residue_count"] > 12


def test_extended_cpu_reports_when_present():
    protocol = ROOT / "runs/ala12-smoke/report.json"
    if protocol.exists():
        report = json.loads(protocol.read_text())
        assert report["all_passed"] is True
        assert len(report["stages"]) == 4
    umbrella = ROOT / "runs/umbrella-smoke/report.json"
    if umbrella.exists():
        report = json.loads(umbrella.read_text())
        assert report["execution_passed"] is True
        assert report["analysis"]["scientifically_converged"] is False


def test_runtime_report_when_present():
    path = ROOT / "runs" / "runtime-smoke" / "report.json"
    if not path.exists():
        return
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["binary_check"]["backend"] in {
        "accelerator",
        "cpu-or-static-accelerator",
        "not-determined",
    }
    assert report["all_passed"] is True
    assert {case["case"] for case in report["cases"]} == {
        "ala12-nvt",
        "alad-normal",
        "alad-umbrella",
        "alad-meta",
    }


def test_all_committed_toml_files_parse():
    for path in ROOT.rglob("*.toml"):
        if ".pixi" not in path.parts:
            tomllib.loads(path.read_text(encoding="utf-8"))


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


def test_extended_ala12_matches_lecture_protocol():
    config_dir = ROOT / "configs" / "ala12" / "extended"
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
    assert npt["step_limit"] == 250000
    for dynamics in (nvt, npt):
        intervals = dynamics["write"]["interval"]
        assert intervals["information"] == 500
        assert intervals["mdout"] == 500
        assert intervals["trajectory"] == 1000
        assert intervals["restart"] == 1000
        assert "cutoff" not in dynamics
        assert dynamics["thermostat"]["mode"] == "middle_langevin"
    assert npt["barostat"]["mode"] == "andersen_barostat"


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
