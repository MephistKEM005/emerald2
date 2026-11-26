from urllib.parse import urlsplit

import pytest


def pytest_addoption(parser):
    parser.addoption("--environment", choices=("test", "preprod"), default="test")


def pytest_configure(config):
    config.option.disable_test_id_escaping_and_forfeit_all_rights_to_community_support = True


@pytest.fixture(scope="session")
def environment(pytestconfig):
    return pytestconfig.getoption("--environment")


@pytest.fixture
def launch_args(request):
    return vars(request.config.option)


@pytest.fixture
def get_test_path(request):
    return request.node.name


@pytest.hookimpl(hookwrapper=True, tryfirst=True)
def pytest_runtest_makereport(item):
    outcome = yield
    report = outcome.get_result()
    setattr(item, f"rep_{report.when}", report)


def environment_url(urls, environment):
    url = urls.get(environment, "")
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(
            f"Configure an absolute HTTP(S) URL in BASE_URLS[{environment!r}]"
        )
    return url
