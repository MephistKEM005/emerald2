import json
import os
from contextlib import ExitStack
from pathlib import Path
from urllib.parse import urlsplit

import requests

from emerald2.common_helpers.secrets import get_secret, get_setting

STATUSES = ("passed", "failed", "broken", "skipped", "unknown")


def collect_stats(results_dir):
    latest = {}
    for path in sorted(Path(results_dir).glob("*-result.json")):
        try:
            result = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(result, dict):
                continue
            key = (
                result.get("historyId")
                or result.get("fullName")
                or result.get("uuid")
                or str(path)
            )
            stop = float(result.get("stop") or 0)
            if key not in latest or stop >= latest[key][0]:
                latest[key] = (stop, result.get("status"))
        except (OSError, ValueError, TypeError):
            continue
    counts = dict.fromkeys(STATUSES, 0)
    for _, status in latest.values():
        counts[status if status in STATUSES else "unknown"] += 1
    return counts


def _call(session, method, base_url, endpoint, **kwargs):
    try:
        response = session.request(
            method, f"{base_url}/{endpoint}", timeout=(10, 60), **kwargs
        )
        response.raise_for_status()
        return response
    except requests.RequestException as error:
        status = (
            f" (HTTP {error.response.status_code})"
            if error.response is not None
            else ""
        )
        raise ValueError(f"Allure {endpoint} failed{status}") from None


def publish(results_dir):
    base_url = get_setting("ALLURE_SERVER_URL")
    files = sorted(
        path
        for path in Path(results_dir).glob("*")
        if path.is_file() and not path.is_symlink()
    )
    if not base_url or not files:
        return None
    base_url = base_url.rstrip("/")
    parsed = urlsplit(base_url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
    ):
        raise ValueError("ALLURE_SERVER_URL must be an HTTP(S) URL without credentials")
    params = {"project_id": get_secret("ALLURE_PROJECT_ID")}
    with requests.Session() as session:
        _call(
            session,
            "POST",
            base_url,
            "login",
            json={
                "username": get_secret("ALLURE_USERNAME"),
                "password": get_secret("ALLURE_PASSWORD"),
            },
        )
        csrf = session.cookies.get("csrf_access_token")
        if not csrf or not session.cookies.get("access_token_cookie"):
            raise ValueError("Allure login did not return authentication cookies")
        _call(session, "GET", base_url, "clean-results", params=params)
        with ExitStack() as stack:
            uploads = [
                ("files[]", (path.name, stack.enter_context(path.open("rb"))))
                for path in files
            ]
            _call(
                session,
                "POST",
                base_url,
                "send-results",
                params=params,
                headers={"X-CSRF-TOKEN": csrf},
                files=uploads,
            )
        response = _call(session, "GET", base_url, "generate-report", params=params)
        try:
            url = response.json().get("data", {}).get("report_url")
        except (ValueError, AttributeError):
            return None
        if (
            isinstance(url, str)
            and urlsplit(url).scheme in {"http", "https"}
            and "\n" not in url
            and "\r" not in url
        ):
            return url
    return None


def notify(results_dir, pytest_exit_code, environment, run_url=None, report_url=None):
    token = get_setting("TELEGRAM_BOT_TOKEN")
    chat = get_setting("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return
    stats = collect_stats(results_dir)
    status = {0: "passed", 5: "no tests collected"}.get(pytest_exit_code, "failed")
    repository = os.getenv("GITHUB_REPOSITORY", "Local run")
    pr = os.getenv("EMERALD2_PR_NUMBER")
    lines = [
        f"{repository}{f' PR #{pr}' if pr else ''}",
        f"Environment: {environment}",
        f"pytest: {status} (exit {pytest_exit_code})",
    ]
    lines.append(
        ", ".join(f"{key}: {count}" for key, count in stats.items())
        if sum(stats.values())
        else "No Allure results"
    )
    if run_url:
        lines.append(f"GitHub Actions: {run_url}")
    if report_url:
        lines.append(f"Allure: {report_url}")
    try:
        response = requests.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat, "text": "\n".join(lines)},
            timeout=(10, 20),
        )
        response.raise_for_status()
        if response.json().get("ok") is not True:
            raise ValueError("Telegram rejected the notification")
    except (requests.RequestException, ValueError, AttributeError):
        raise ValueError("Telegram notification failed") from None
