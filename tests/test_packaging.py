"""The project installs as a package with a `perry` command."""

import importlib
import os
import subprocess
import sys
import tomllib
from pathlib import Path

import main
from assistant import app

ROOT = Path(__file__).resolve().parents[1]


def read_pyproject() -> dict:
    with open(ROOT / "pyproject.toml", "rb") as file:
        return tomllib.load(file)


def test_project_metadata_allows_installation():
    config = read_pyproject()

    assert config["build-system"]["build-backend"] == "setuptools.build_meta"
    assert config["project"]["name"] == "perry-the-platypus"
    assert config["project"]["requires-python"] == ">=3.12"
    assert config["project"]["dependencies"] == []
    assert config["tool"]["setuptools"]["packages"] == ["assistant"]


def test_perry_command_points_to_the_app():
    target = read_pyproject()["project"]["scripts"]["perry"]
    module_name, function_name = target.split(":")

    function = getattr(importlib.import_module(module_name), function_name)

    assert function is app.main


def test_main_py_starts_the_same_app():
    assert main.main is app.main


def test_python_m_assistant_starts_the_command_loop(tmp_path):
    env = {
        **os.environ,
        "HOME": str(tmp_path),
        "USERPROFILE": str(tmp_path),
        "PYTHONIOENCODING": "utf-8",
        "PYTHONPATH": str(ROOT),
    }

    result = subprocess.run(
        [sys.executable, "-m", "assistant"],
        cwd=tmp_path,
        env=env,
        input="exit\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
        check=True,
    )

    assert result.stderr == ""
    assert result.stdout.startswith("Commands:\n")
    assert "  add-contact\n" in result.stdout
