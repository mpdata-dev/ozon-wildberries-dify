.PHONY: ci
ci:
	uv run --no-project --python 3.12 --with-requirements requirements-dev.txt sh -c 'ruff check . && ruff format --check . && pytest -q'
