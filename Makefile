ROOT_DIR := $(patsubst %/,%,$(dir $(abspath $(lastword $(MAKEFILE_LIST)))))
PROJECT_PYTHON := $(if $(wildcard $(ROOT_DIR)/.venv/bin/python),$(ROOT_DIR)/.venv/bin/python,$(if $(wildcard $(ROOT_DIR)/bin/python3),$(ROOT_DIR)/bin/python3,python3))
PROJECT_PIP := $(PROJECT_PYTHON) -m pip

.PHONY: help venv install smoke-live smoke-live-verbose test-smoke test-unit test ci-local run-live run-compare clean-python

help:
	@printf '%s\n' \
		'Available targets:' \
		'  venv          Create a local .venv using python3.13' \
		'  install       Install project and dev dependencies into .venv' \
		'  test-smoke    Run live smoke tests' \
		'  test-unit     Run linter unit tests' \
		'  test          Run smoke and unit tests' \
		'  ci-local      Run local compile + smoke checks' \
		'  run-live      Start the v_asist Streamlit app' \
		'  run-compare   Start the v_compare Streamlit app' \
		'  clean-python  Remove Python cache artifacts'

venv:
	python3.13 -m venv "$(ROOT_DIR)/.venv"

install:
	$(PROJECT_PIP) install --upgrade pip
	$(PROJECT_PIP) install -e '.[dev]'

smoke-live:
	"$(ROOT_DIR)/scripts/smoke_live.sh"

smoke-live-verbose:
	PYTHONPATH="$(ROOT_DIR)" "$(PROJECT_PYTHON)" -m unittest "$(ROOT_DIR)/tests/test_vasist_live_smoke.py"

test-smoke: smoke-live

test-unit:
	PYTHONPATH="$(ROOT_DIR)" "$(PROJECT_PYTHON)" -m unittest -q "$(ROOT_DIR)/tests/test_vsm_linter.py"

test: test-smoke test-unit

ci-local:
	"$(ROOT_DIR)/scripts/ci_local.sh"

run-live:
	PYTHONPATH="$(ROOT_DIR)" "$(PROJECT_PYTHON)" -m streamlit run "$(ROOT_DIR)/v_asist.py"

run-compare:
	PYTHONPATH="$(ROOT_DIR)" "$(PROJECT_PYTHON)" -m streamlit run "$(ROOT_DIR)/v_compare.py"

clean-python:
	find "$(ROOT_DIR)" -name '__pycache__' -type d -prune -exec rm -rf {} +
	find "$(ROOT_DIR)" -name '*.pyc' -delete
	rm -rf "$(ROOT_DIR)/.pytest_cache"
