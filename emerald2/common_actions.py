import importlib.util
import re
import shutil
import sys
from pathlib import Path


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
        with template.open("rb") as original, target.open("xb") as output:
            shutil.copyfileobj(original, output)


def camel_to_snake_case(name):
    first = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", first).lower()
