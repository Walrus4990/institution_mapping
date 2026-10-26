# Shortcuts for the commands in README.md. Override the folders: make run OUT=/tmp/run1
# IN and OUT hold what learners typed (personal data until stage 1): keep them outside the repository.
ROR ?= /tmp/institution_mapping/ror
IN  ?= /tmp/institution_mapping/in
OUT ?= /tmp/institution_mapping/out
PY  ?= python3

.PHONY: install ror input run test lint quality release

install:            ## the package and the development tools
	$(PY) -m pip install -e ".[dev]"

ror:                ## unzip the ROR snapshot
	mkdir -p $(ROR) && unzip -o -q data/external/ror/ror_small.zip -d $(ROR)

input: ror          ## build IN/raw.csv from data/raw/
	$(PY) -m institution_mapping build-input $(ROR) $(IN)/raw.csv data/raw/extra_rows_v23.csv

run: input          ## the whole mapping (about 30 minutes)
	$(PY) -m institution_mapping run $(IN) $(ROR) $(OUT)

test:               ## unit tests; with a run: also the regression and decision tests
	IM_RUN_DIR=$(OUT) IM_ROR_DIR=$(ROR) $(PY) -m pytest -q

lint:
	ruff check src tests tools

quality:            ## the code-quality measures of docs/qa/code_quality.md
	ruff check src --statistics || true
	radon cc src -a -s --total-average | tail -3
	radon mi src -s | sort -k3 | head -5
	interrogate src | tail -1

release:            ## copy the run's register, workbook and reference into the repository
	$(PY) -m institution_mapping release $(OUT)
