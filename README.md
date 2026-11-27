# emerald2

A Python 3.11+ framework for separate HTTP and Playwright test projects.

## Create a test project

Create and activate a Python 3.11+ virtual environment in your test repository:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On PowerShell, use `py -3 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`.
Install the public release wheel, then generate an HTTP or UI project:

```bash
python -m pip install https://github.com/MephistKEM005/emerald2/releases/download/v0.2.0/emerald2-0.2.0-py3-none-any.whl
emerald2 start -a http --setup  # or: emerald2 start -a ui --setup
```

When creating a new project, `start` resolves the latest stable GitHub Release
and pins its exact wheel URL in `requirements.txt` and the reporting jobs.
A later release does not change an existing project's pin. An existing official
wheel pin is reused when generating a missing workflow. For an offline scaffold,
supply a previously pinned official wheel URL in `requirements.txt` first.

`start` copies missing scaffold files. With `--setup`, it then installs the
project's `requirements.txt` using the Python that runs `emerald2` and applies
Ruff formatting and safe fixes to newly copied Python files. It uses the
project's `ruff.toml`, preserving an existing one. An existing
`requirements.txt` is kept and used as-is, including its wheel pin.
To test a local development wheel, supply your own `requirements.txt`
with the local wheel path before running setup. No Git hooks are installed.

## Run tests and view reports

For UI projects, install Chromium first:

```bash
python -m playwright install chromium
```

Then run the tests and generate fresh Allure results:

```bash
python -m pytest --environment test -n 2 --alluredir allure-results --clean-alluredir
allure serve allure-results
```

`allure serve` requires the separate Allure CLI. The GitHub Actions scaffold
saves the same results as a downloadable artifact and can publish them to a
configured Allure Docker Service.

From a configured HTTP project, run `emerald2 api-clients`,
`emerald2 models`, and `emerald2 smokes` to generate code from OpenAPI.
Generated smoke tests start skipped and require scenario data before use.

For development, install with `python -m pip install -e .` and run
`python -m pytest`. Build with `python -m build --wheel`.
