# emerald2

A Python 3.11+ framework for separate HTTP and Playwright test projects.

Install a release wheel with pip, create an empty test repository, then run
`emerald2 start -a http` or `emerald2 start -a ui` inside it. Each scaffold
includes a local example, setup directions, and a GitHub Actions workflow.

From a configured HTTP project, run `emerald2 api-clients`,
`emerald2 models`, and `emerald2 smokes` to generate code from OpenAPI.
Generated smoke tests start skipped and require scenario data before use.

For development, install with `python -m pip install -e .` and run
`python -m pytest`. Build with `python -m build --wheel`.
