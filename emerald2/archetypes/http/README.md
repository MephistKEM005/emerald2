# emerald2 http test project

Install with `python -m pip install -r requirements.txt`.
Run the local examples with `python -m pytest -n 2 --alluredir allure-results`.
Configure the URLs in `config.py` before writing tests using the environment
fixtures. Select the stand with `--environment test` or `--environment preprod`.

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
