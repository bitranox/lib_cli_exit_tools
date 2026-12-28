"""A stop by a signal keeps its exit code when its message cannot be written, and an ignored signal stays ignored.

Each test runs a small program in its own process, so the signal and the closed pipe are real ones.
"""

from __future__ import annotations

import os
import signal
import subprocess
import sys
import time
from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from pathlib import Path

#: How long a child may take before the test counts it as hung.
PATIENCE_SECONDS = 60

CHILD = """
import os
import signal
import sys
import time
from pathlib import Path

import click

import lib_cli_exit_tools


@click.command()
def wait() -> None:
    Path("started").touch()
    time.sleep(120)


if os.environ.get("CHILD_IGNORES_SIGINT"):
    signal.signal(signal.SIGINT, signal.SIG_IGN)
sys.exit(lib_cli_exit_tools.run_cli(wait, []))
"""

pytestmark = pytest.mark.posix_only


def _wait_until_started(process: subprocess.Popen[bytes], directory: Path) -> None:
    deadline = time.monotonic() + PATIENCE_SECONDS
    while not (directory / "started").exists():
        assert process.poll() is None, "the child ended before the signal"
        assert time.monotonic() < deadline, "the child never started"
        time.sleep(0.02)


@pytest.mark.parametrize(("signum", "expected"), [(signal.SIGINT, 130), (signal.SIGTERM, 143)], ids=["int", "term"])
def test_a_stop_keeps_its_exit_code_when_nobody_reads_the_message(tmp_path: Path, signum: int, expected: int) -> None:
    """``command 2>&1 | head -1`` and Ctrl-C: the reader of stderr is gone when the message is written."""
    (tmp_path / "child.py").write_text(CHILD, encoding="utf-8")
    reading, writing = os.pipe()
    process = subprocess.Popen([sys.executable, "child.py"], cwd=tmp_path, stderr=writing)
    os.close(writing)
    os.close(reading)
    try:
        _wait_until_started(process, tmp_path)
        process.send_signal(signum)
        assert process.wait(timeout=PATIENCE_SECONDS) == expected
    finally:
        process.kill()


def test_a_signal_the_caller_ignores_stays_ignored(tmp_path: Path) -> None:
    """A shell starts ``command &`` in a script with SIGINT ignored: Ctrl-C there is not meant for it."""
    (tmp_path / "child.py").write_text(CHILD, encoding="utf-8")
    process = subprocess.Popen(
        [sys.executable, "child.py"],
        cwd=tmp_path,
        env={**os.environ, "CHILD_IGNORES_SIGINT": "1"},
        stderr=subprocess.DEVNULL,
    )
    try:
        _wait_until_started(process, tmp_path)
        process.send_signal(signal.SIGINT)
        with pytest.raises(subprocess.TimeoutExpired):
            process.wait(timeout=1)
        process.send_signal(signal.SIGTERM)
        assert process.wait(timeout=PATIENCE_SECONDS) == 143
    finally:
        process.kill()
