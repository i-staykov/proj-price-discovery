# The analysis runs one process per core, so each should use a single thread.
export OMP_NUM_THREADS := "1"
export OPENBLAS_NUM_THREADS := "1"
export VECLIB_MAXIMUM_THREADS := "1"

default:
    @just --list

setup:
    uv sync --extra dev

lint:
    uv run ruff check .
    uv run ruff format --check .

fmt:
    uv run ruff format .

test:
    uv run pytest

check: lint test

# Rebuilds the committed release dates from their sources. Needs FRED_API_KEY.
calendar:
    uv run python -m pricediscovery.calendar

# Rebuilds every figure and number from raw prices. Downloads about 1.3 GB the first time.
results:
    uv run python -m pricediscovery.study

# Tests the model on 100 made-up studies where the answer is known.
simulate:
    uv run python -m pricediscovery.simulate

deck:
    cd docs && pdflatex -halt-on-error model-explained.tex && pdflatex -halt-on-error model-explained.tex
    mv docs/model-explained.pdf model-explained.pdf
