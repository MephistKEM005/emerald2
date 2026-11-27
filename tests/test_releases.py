from unittest.mock import Mock

import pytest

from emerald2 import common_actions, releases


@pytest.mark.parametrize("archetype", ["http", "ui"])
def test_start_pins_latest_release_and_preserves_existing_pin(
    tmp_path, monkeypatch, mock_scaffold_release_lookup, archetype
):
    monkeypatch.chdir(tmp_path)
    common_actions.start_project(archetype)
    requirements = tmp_path / "requirements.txt"
    workflow = tmp_path / ".github/workflows/tests.yml"
    url = mock_scaffold_release_lookup
    assert requirements.read_text() == f"emerald2 @ {url}\n"
    assert workflow.read_text().count(url) == 2

    def unexpected_lookup():
        pytest.fail("An existing project should keep its wheel pin")

    monkeypatch.setattr(common_actions, "latest_wheel_url", unexpected_lookup)
    common_actions.start_project(archetype)
    assert requirements.read_text() == f"emerald2 @ {url}\n"


def test_latest_release_uses_matching_versioned_asset(
    monkeypatch, mock_scaffold_release_lookup
):
    response = Mock()
    url = mock_scaffold_release_lookup
    response.json.return_value = {
        "tag_name": "v0.9.0",
        "assets": [{"name": url.rsplit("/", 1)[-1], "browser_download_url": url}],
    }
    request = Mock(return_value=response)
    monkeypatch.setattr(releases.requests, "get", request)
    assert releases.latest_wheel_url() == url
    request.assert_called_once_with(releases.LATEST_RELEASE_API, timeout=10)

    response.json.return_value["assets"] = []
    with pytest.raises(ValueError, match="has no compatible wheel"):
        releases.latest_wheel_url()


def test_failed_lookup_does_not_copy_partial_scaffold(tmp_path, monkeypatch):
    def fail():
        raise ValueError("GitHub unavailable")

    monkeypatch.setattr(common_actions, "latest_wheel_url", fail)
    with pytest.raises(ValueError, match="GitHub unavailable"):
        common_actions.copy_archetype_files("http", tmp_path)
    assert list(tmp_path.iterdir()) == []
