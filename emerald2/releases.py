import re

import requests

REPOSITORY = "MephistKEM005/emerald2"
LATEST_RELEASE_API = f"https://api.github.com/repos/{REPOSITORY}/releases/latest"
WHEEL_URL_PATTERN = re.compile(
    rf"https://github\.com/{re.escape(REPOSITORY)}/releases/download/"
    r"v(?P<version>\d+(?:\.\d+)+)/emerald2-(?P=version)-py3-none-any\.whl"
)


def pinned_wheel_url(requirements):
    for line in requirements.splitlines():
        if match := re.fullmatch(r"\s*emerald2\s*@\s*(\S+)\s*", line):
            url = match.group(1)
            if WHEEL_URL_PATTERN.fullmatch(url):
                return url
    return None


def latest_wheel_url():
    try:
        response = requests.get(LATEST_RELEASE_API, timeout=10)
        response.raise_for_status()
        release = response.json()
    except (requests.RequestException, ValueError) as error:
        raise ValueError(
            "Could not look up the latest emerald2 release. "
            "Check GitHub connectivity or provide requirements.txt with a pinned release wheel."
        ) from error

    tag = release.get("tag_name") if isinstance(release, dict) else None
    if isinstance(tag, str) and re.fullmatch(r"v\d+(?:\.\d+)+", tag):
        filename = f"emerald2-{tag[1:]}-py3-none-any.whl"
        expected = f"https://github.com/{REPOSITORY}/releases/download/{tag}/{filename}"
        for asset in release.get("assets", []):
            if (
                asset.get("name") == filename
                and asset.get("browser_download_url") == expected
            ):
                return expected
    raise ValueError(
        f"The latest emerald2 release ({tag or 'unknown'}) has no compatible wheel."
    )
