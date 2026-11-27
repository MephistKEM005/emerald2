# emerald2 http test project

## Local setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On PowerShell, activate with `.\.venv\Scripts\Activate.ps1`.
If the scaffold was created with `start --setup` in the active virtual
environment, the requirements have already been installed. The scaffold pins
the public wheel resolved at creation time. Update the wheel URL in
`requirements.txt` and the reporting jobs together when upgrading.

## Run tests and view reports

```bash
python -m pytest --environment test -n 2 --alluredir allure-results --clean-alluredir
allure serve allure-results
```

`allure serve` requires the separate Allure CLI. Configure the URLs in
`config.py` before writing tests using the environment fixtures. Select a
stand with `--environment test` or `--environment preprod`.
Run `python -m ruff check .` to lint the project or `python -m ruff format .`
to format it using the included `ruff.toml`.

The GitHub Actions workflow runs internal pull requests against `test`.
Set repository variables `ALLURE_SERVER_URL` and `ALLURE_PROJECT_ID`
to publish to an existing Allure Docker Service project. Store
`ALLURE_USERNAME`, `ALLURE_PASSWORD`, `TELEGRAM_BOT_TOKEN`, and
`TELEGRAM_CHAT_ID` in GitHub Secrets as needed. Local secrets can go
in the ignored `.env`, using `.env.example` as a reference.
Open downloaded results with `allure serve allure-results`.

Set `SERVICES` and `TARGET_SERVICE` in `config.py` to generate clients,
models and smoke tests. The optional `authenticated_api_client` fixture
uses the login settings from `LOGIN_ENDPOINTS`. Adjust the two functions
in `framework/data/fixtures/auth.py` to your API's login contract.
