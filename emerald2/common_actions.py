import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .releases import latest_wheel_url, pinned_wheel_url

WHEEL_PLACEHOLDER = "@EMERALD2_WHEEL_URL@"
WHEEL_TEMPLATES = (Path("requirements.txt"), Path(".github/workflows/tests.yml"))


def find_and_import_config():
    path = Path.cwd() / "config.py"
    if not path.is_file():
        raise ValueError("Run this command from a project containing config.py")
    spec = importlib.util.spec_from_file_location("config", path)
    config = importlib.util.module_from_spec(spec)
    previous = sys.modules.get("config")
    sys.modules["config"] = config
    try:
        spec.loader.exec_module(config)
    except Exception:
        if previous is None:
            sys.modules.pop("config", None)
        else:
            sys.modules["config"] = previous
        raise
    return config


def copy_archetype_files(archetype, destination=None):
    if archetype not in {"http", "ui"}:
        raise ValueError("Select http or ui")
    source = Path(__file__).parent / "archetypes" / archetype
    destination = Path(destination or Path.cwd())
    wheel_url = None
    if any(
        not (destination / path).exists() and not (destination / path).is_symlink()
        for path in WHEEL_TEMPLATES
    ):
        requirements = destination / "requirements.txt"
        if requirements.is_file():
            wheel_url = pinned_wheel_url(requirements.read_text(encoding="utf-8"))
        wheel_url = wheel_url or latest_wheel_url()

    copied = []
    for template in sorted(source.rglob("*")):
        if not template.is_file():
            continue
        relative = template.relative_to(source)
        if "__pycache__" in relative.parts or template.suffix == ".pyc":
            continue
        target = destination / relative
        if target.exists() or target.is_symlink():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if relative in WHEEL_TEMPLATES:
            content = template.read_text(encoding="utf-8").replace(
                WHEEL_PLACEHOLDER, wheel_url
            )
            with target.open("x", encoding="utf-8") as output:
                output.write(content)
        else:
            with template.open("rb") as original, target.open("xb") as output:
                shutil.copyfileobj(original, output)
        copied.append(relative)
    return copied


def start_project(archetype, setup=False):
    project = Path.cwd()
    copied = copy_archetype_files(archetype, project)
    if not setup:
        return

    _run_project_tool(project, "pip", "install", "-r", "requirements.txt")
    python_files = [str(path) for path in copied if path.suffix == ".py"]
    if python_files:
        _run_project_tool(
            project, "ruff", "format", "--force-exclude", "--", *python_files
        )
        _run_project_tool(
            project, "ruff", "check", "--fix", "--force-exclude", "--", *python_files
        )


def _run_project_tool(project, *args):
    try:
        subprocess.run([sys.executable, "-m", *args], cwd=project, check=True)
    except subprocess.CalledProcessError as error:
        operation = " ".join(args[:2])
        raise ValueError(f"{operation} failed (exit {error.returncode})") from error


def camel_to_snake_case(name):
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()
