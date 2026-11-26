import subprocess
import sys

import pytest
from click.testing import CliRunner

from emerald2 import common_actions
from emerald2.__main__ import main


@pytest.mark.parametrize("archetype", ["http", "ui"])
def test_start_setup_installs_and_formats_only_new_files(
    tmp_path, monkeypatch, archetype
):
    monkeypatch.chdir(tmp_path)
    requirements = tmp_path / "requirements.txt"
    requirements.write_text("# Existing project requirements\n")
    config = tmp_path / "config.py"
    config.write_text("# Existing code\n")
    calls = []

    def run(command, **options):
        calls.append(command)
        assert options == {"cwd": tmp_path, "check": True}

    monkeypatch.setattr(common_actions.subprocess, "run", run)
    result = CliRunner().invoke(main, ["start", "-a", archetype, "--setup"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "ruff.toml").is_file()
    assert requirements.read_text() == "# Existing project requirements\n"
    assert config.read_text() == "# Existing code\n"
    assert calls[0] == [
        sys.executable,
        "-m",
        "pip",
        "install",
        "-r",
        "requirements.txt",
    ]
    assert calls[1][:6] == [
        sys.executable,
        "-m",
        "ruff",
        "format",
        "--force-exclude",
        "--",
    ]
    assert calls[2][:7] == [
        sys.executable,
        "-m",
        "ruff",
        "check",
        "--fix",
        "--force-exclude",
        "--",
    ]
    assert "config.py" not in calls[1]
    assert calls[1][6:] == calls[2][7:]


def test_plain_start_does_not_run_install_or_ruff(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(
        common_actions.subprocess,
        "run",
        lambda *args, **kwargs: pytest.fail("Unexpected tool call"),
    )
    result = CliRunner().invoke(main, ["start", "-a", "http"])
    assert result.exit_code == 0, result.output
    assert (tmp_path / "requirements.txt").is_file()


def test_start_setup_stops_on_dependency_failure(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)

    def fail(command, **_):
        assert command[2:4] == ["pip", "install"]
        raise subprocess.CalledProcessError(7, command)

    monkeypatch.setattr(common_actions.subprocess, "run", fail)
    result = CliRunner().invoke(main, ["start", "-a", "ui", "--setup"])
    assert result.exit_code == 1
    assert "pip install failed (exit 7)" in result.output
    assert (tmp_path / "config.py").is_file()
