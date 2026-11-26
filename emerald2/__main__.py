from importlib.metadata import version

import click
import requests

from .client_generator.generators import (
    generate_clients,
    generate_models,
    generate_smokes,
)
from .common_actions import start_project
from .reporting.service import notify, publish


def _run(command, *args):
    try:
        return command(*args)
    except (ValueError, OSError, requests.RequestException) as error:
        raise click.ClickException(str(error)) from None


@click.group()
@click.version_option(version=version("emerald2"), prog_name="emerald2")
def main():
    """Create and run HTTP and Web UI test projects."""


@main.command()
@click.option("-a", "--archetype", type=click.Choice(["http", "ui"]), required=True)
@click.option(
    "--setup", is_flag=True, help="Install requirements and run Ruff on new files."
)
def start(archetype, setup):
    """Copy a test project scaffold into the current directory."""
    _run(start_project, archetype, setup)


@main.command("api-clients")
@click.option("-s", "--service_name", "--service-name")
@click.option("-su", "--service_url", "--service-url")
def api_clients(service_name, service_url):
    _run(generate_clients, service_name, service_url)


@main.command()
@click.option("-s", "--service_name", "--service-name")
def models(service_name):
    _run(generate_models, service_name)


@main.command()
@click.option("-ws", "--with_subfolders", "--with-subfolders", is_flag=True)
def smokes(with_subfolders):
    _run(generate_smokes, with_subfolders)


@main.group()
def report():
    """Publish results and send notifications."""


@report.command("publish")
@click.option("--results-dir", type=click.Path(), default="allure-results")
def publish_command(results_dir):
    url = _run(publish, results_dir)
    if url:
        click.echo(url)


@report.command("notify")
@click.option("--results-dir", type=click.Path(), default="allure-results")
@click.option("--pytest-exit-code", type=int, required=True)
@click.option("--environment", type=click.Choice(["test", "preprod"]), default="test")
@click.option("--run-url")
@click.option("--report-url")
def notify_command(results_dir, pytest_exit_code, environment, run_url, report_url):
    _run(notify, results_dir, pytest_exit_code, environment, run_url, report_url)


if __name__ == "__main__":
    main()
