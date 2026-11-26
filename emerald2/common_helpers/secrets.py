import os
from pathlib import Path

from dotenv import dotenv_values


def get_setting(name, root=None):
    if name in os.environ:
        return os.environ[name]
    return dotenv_values(Path(root or Path.cwd()) / ".env").get(name)


def get_secret(name):
    value = get_setting(name)
    if not value:
        raise ValueError(f"Missing required setting: {name}")
    return value
