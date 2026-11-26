# emerald2

A Python 3.11+ framework for separate HTTP and Playwright test projects.

## Create a test project

Create and activate a Python 3.11+ virtual environment in your test repository:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

On PowerShell, use `py -3 -m venv .venv` and `.\.venv\Scripts\Activate.ps1`.
To try `--setup` from this branch, first build a wheel from this checkout.
From the test project, install that wheel in the active environment and put
its absolute path in the project's `requirements.txt`. The released
`v0.1.0` wheel supports plain `start` but does not contain `--setup`.

```bash
python -m pip install /path/to/dist/emerald2-0.1.0-py3-none-any.whl
printf '%s\n' /path/to/dist/emerald2-0.1.0-py3-none-any.whl > requirements.txt
emerald2 start -a http --setup  # or: emerald2 start -a ui --setup
```

For ordinary use with a released version supporting `--setup`, install the
public release wheel, then run the same `emerald2 start` command. When no
`requirements.txt` exists, the template supplies one.

`start` copies missing scaffold files. With `--setup`, it then installs the
project's `requirements.txt` using the Python that runs `emerald2` and applies
Ruff formatting and safe fixes to newly copied Python files. It uses the
project's `ruff.toml`, preserving an existing one. An existing
`requirements.txt` is kept and used as-is, including its wheel pin.
For a development checkout, update that pin before using setup if you need
to keep the development build installed. No Git hooks are installed.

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
