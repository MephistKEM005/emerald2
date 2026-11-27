import pytest

from emerald2 import common_actions


@pytest.fixture(autouse=True)
def mock_scaffold_release_lookup(monkeypatch):
    url = (
        "https://github.com/MephistKEM005/emerald2/releases/download/"
        "v0.9.0/emerald2-0.9.0-py3-none-any.whl"
    )
    monkeypatch.setattr(common_actions, "latest_wheel_url", lambda: url)
    return url
