PROJECT_NAME=d42_refine
VERSION ?= $(shell cat $(PROJECT_NAME)/version)
PYTHON ?= python3
PIP ?= $(PYTHON) -m pip
COV_FAIL_UNDER ?= 95

.PHONY: install
install:
	$(PIP) install --quiet --upgrade pip
	$(PIP) install --quiet -e ".[dev]"

.PHONY: build
build:
	$(PIP) install --quiet --upgrade pip
	$(PIP) install --quiet --upgrade build setuptools wheel twine
	$(PYTHON) -m build

.PHONY: publish
publish:
	$(PYTHON) -m twine upload dist/*

.PHONY: test
test:
	$(PYTHON) -m pytest

.PHONY: coverage
coverage:
	$(PYTHON) -m pytest --cov --cov-report=term --cov-report=xml:$(or $(COV_REPORT_DEST),coverage.xml) --cov-fail-under=$(COV_FAIL_UNDER)

.PHONY: check-coverage
check-coverage: coverage

.PHONY: check-types
check-types:
	$(PYTHON) -m mypy ${PROJECT_NAME} --strict

.PHONY: check-imports
check-imports:
	$(PYTHON) -m isort ${PROJECT_NAME} tests --check-only

.PHONY: sort-imports
sort-imports:
	$(PYTHON) -m isort ${PROJECT_NAME} tests

.PHONY: check-style
check-style:
	$(PYTHON) -m flake8 ${PROJECT_NAME} tests

.PHONY: lint
lint: check-types check-style check-imports

.PHONY: all
all: install lint test

.PHONY: lint-in-docker
lint-in-docker:
	docker run -v `pwd`:/tmp/app -w /tmp/app python:$(or $(PYTHON_VERSION),3.12) make install lint

.PHONY: test-in-docker
test-in-docker:
	docker run -v `pwd`:/tmp/app -w /tmp/app python:$(or $(PYTHON_VERSION),3.12) make install test

.PHONY: coverage-in-docker
coverage-in-docker:
	docker run -v `pwd`:/tmp/app -w /tmp/app python:$(or $(PYTHON_VERSION),3.12) make install check-coverage

.PHONY: all-in-docker
all-in-docker:
	docker run -v `pwd`:/tmp/app -w /tmp/app python:$(or $(PYTHON_VERSION),3.12) make all

.PHONY: tag
tag:
	git tag v${VERSION}

.PHONY: tag-alpha
tag-alpha:
	@echo "Creating next alpha tag for version ${VERSION}"
	@LAST=$$(git tag -l "v${VERSION}a*" | grep -E "v${VERSION}a[0-9]+$$" | sort -V | tail -n 1); \
	if [ -z "$$LAST" ]; then NEXT="v${VERSION}a1"; \
	else N=$$(echo $$LAST | sed -E 's/.*a([0-9]+)/\1/'); NEXT="v${VERSION}a$$((N + 1))"; fi; \
	git tag $$NEXT && echo "✓ Tag $$NEXT created (PyPI version: $${NEXT#v})"

.PHONY: tag-beta
tag-beta:
	@echo "Creating next beta tag for version ${VERSION}"
	@LAST=$$(git tag -l "v${VERSION}b*" | grep -E "v${VERSION}b[0-9]+$$" | sort -V | tail -n 1); \
	if [ -z "$$LAST" ]; then NEXT="v${VERSION}b1"; \
	else N=$$(echo $$LAST | sed -E 's/.*b([0-9]+)/\1/'); NEXT="v${VERSION}b$$((N + 1))"; fi; \
	git tag $$NEXT && echo "✓ Tag $$NEXT created (PyPI version: $${NEXT#v})"

.PHONY: tag-rc
tag-rc:
	@echo "Creating next RC tag for version ${VERSION}"
	@LAST=$$(git tag -l "v${VERSION}rc*" | grep -E "v${VERSION}rc[0-9]+$$" | sort -V | tail -n 1); \
	if [ -z "$$LAST" ]; then NEXT="v${VERSION}rc1"; \
	else N=$$(echo $$LAST | sed -E 's/.*rc([0-9]+)/\1/'); NEXT="v${VERSION}rc$$((N + 1))"; fi; \
	git tag $$NEXT && echo "✓ Tag $$NEXT created (PyPI version: $${NEXT#v})"

.PHONY: push-tags
push-tags:
	git push origin --tags

.PHONY: show-tags
show-tags:
	@echo "Tags for version ${VERSION}:"
	@git tag -l "v${VERSION}*" | sort -V
