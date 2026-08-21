#!/usr/bin/env python3
"""Run short SPONGE cases with the selected SPONGE executable."""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import time
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
GENERATED = ROOT / "data" / "generated"
RUNS = ROOT / "runs" / "runtime-smoke"
CONFIGS = ROOT / "configs"


def resolve_sponge(value: str | None) -> Path:
    candidate = value or os.environ.get("SPONGE_BIN") or shutil.which("SPONGE")
    if not candidate:
        raise SystemExit("SPONGE not found; pass --sponge or set SPONGE_BIN")
    path = Path(candidate).expanduser().resolve()
    if not path.is_file():
        raise SystemExit(f"SPONGE executable does not exist: {path}")
    return path


def inspect_binary(binary: Path) -> dict:
    if platform.system() != "Linux":
        return {"method": "platform", "backend": "not-determined"}
    completed = subprocess.run(
        ["ldd", str(binary)], check=False, capture_output=True, text=True
    )
    accelerator = [
        line.strip()
        for line in completed.stdout.splitlines()
        if "libcuda" in line.lower() or "libcudart" in line.lower()
    ]
    return {
        "method": "ldd",
        "backend": "accelerator" if accelerator else "cpu-or-static-accelerator",
        "accelerator_links": accelerator,
    }


def copy_inputs(source: Path, destination: Path) -> None:
    if destination.exists():
        shutil.rmtree(destination)
    shutil.copytree(source, destination)


def run_case(binary: Path, name: str, topology: Path, files: list[Path]) -> dict:
    case_dir = RUNS / name
    copy_inputs(topology, case_dir)
    for source in files:
        shutil.copy2(source, case_dir / source.name)
    if name.startswith("alad-"):
        coordinate = case_dir / "ALAD_coordinate.txt"
        lines = coordinate.read_text().splitlines()
        lines[-1] = "60.000000 60.000000 60.000000 90.000000 90.000000 90.000000"
        coordinate.write_text("\n".join(lines) + "\n")
    mdin = next(case_dir.glob("*.spg.toml"))
    started = time.monotonic()
    completed = subprocess.run(
        [str(binary), "-mdin", mdin.name],
        cwd=case_dir,
        check=False,
        capture_output=True,
        text=True,
        timeout=120,
    )
    elapsed = time.monotonic() - started
    mdout = case_dir / "mdout.txt"
    passed = completed.returncode == 0 and mdout.is_file() and mdout.stat().st_size > 0
    meta_bias_max = None
    if name == "alad-meta" and passed:
        meta_path = case_dir / "Meta_Potential.txt"
        if meta_path.exists():
            meta_values = np.loadtxt(meta_path, comments="#", ndmin=2)
            meta_bias_max = float(np.nanmax(meta_values[:, 2]))
        passed = meta_bias_max is not None and meta_bias_max > 0
    result = {
        "case": name,
        "passed": passed,
        "returncode": completed.returncode,
        "wall_seconds": round(elapsed, 4),
        "mdout_bytes": mdout.stat().st_size if mdout.exists() else 0,
        "stdout_tail": completed.stdout.splitlines()[-8:],
        "stderr_tail": completed.stderr.splitlines()[-8:],
    }
    if meta_bias_max is not None:
        result["meta_bias_max"] = meta_bias_max
    (case_dir / "runner-result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sponge")
    parser.add_argument("--skip-meta", action="store_true")
    args = parser.parse_args()

    binary = resolve_sponge(args.sponge)
    binary_check = inspect_binary(binary)
    if not (GENERATED / "system-summary.json").exists():
        raise SystemExit("Run scripts/build_systems.py --profile smoke first")

    RUNS.mkdir(parents=True, exist_ok=True)
    results = [
        run_case(
            binary,
            "ala12-nvt",
            GENERATED / "ala12",
            [CONFIGS / "ala12" / "nvt-smoke.spg.toml"],
        ),
        run_case(
            binary,
            "alad-normal",
            GENERATED / "alad",
            [CONFIGS / "alad" / "normal-md.spg.toml", CONFIGS / "alad" / "cv-normal.toml"],
        ),
        run_case(
            binary,
            "alad-umbrella",
            GENERATED / "alad",
            [CONFIGS / "alad" / "umbrella.spg.toml", CONFIGS / "alad" / "cv-umbrella.toml"],
        ),
    ]
    if not args.skip_meta:
        results.append(
            run_case(
                binary,
                "alad-meta",
                GENERATED / "alad",
                [
                    CONFIGS / "alad" / "meta.spg.toml",
                    CONFIGS / "alad" / "cv-meta.toml",
                ],
            )
        )

    report = {
        "sponge": str(binary),
        "binary_check": binary_check,
        "cases": results,
        "all_passed": all(result["passed"] for result in results),
    }
    (RUNS / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
