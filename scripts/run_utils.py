"""Shared subprocess handling for tutorial simulation runners."""

from __future__ import annotations

import argparse
import subprocess
import threading
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Sequence


@dataclass(frozen=True)
class CommandResult:
    returncode: int
    stdout_tail: list[str]
    stderr_tail: list[str]


def add_stream_output_argument(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--stream-output",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="stream SPONGE output live (default); use --no-stream-output for quiet runs",
    )


def run_command(
    command: Sequence[str],
    *,
    cwd: Path,
    timeout: int,
    stream_output: bool,
    env: Mapping[str, str] | None = None,
    tail_lines: int = 8,
) -> CommandResult:
    if not stream_output:
        completed = subprocess.run(
            command,
            cwd=cwd,
            check=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )
        return CommandResult(
            completed.returncode,
            completed.stdout.splitlines()[-tail_lines:],
            completed.stderr.splitlines()[-tail_lines:],
        )

    output_tail: deque[str] = deque(maxlen=tail_lines)
    process = subprocess.Popen(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
        env=env,
    )
    assert process.stdout is not None

    def pump_output() -> None:
        for line in process.stdout:
            print(line, end="", flush=True)
            output_tail.append(line.rstrip("\r\n"))

    reader = threading.Thread(target=pump_output, daemon=True)
    reader.start()
    try:
        returncode = process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        reader.join()
        raise
    reader.join()
    return CommandResult(returncode, list(output_tail), [])
