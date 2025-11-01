# Makefile for Thermal MCMC project

.PHONY: install test clean run example batch monitor help

help:
	@echo "Thermal MCMC - Available Commands:"
	@echo "  make install    - Install package and dependencies"
	@echo "  make test       - Run all tests"
	@echo "  make clean      - Clean output files and cache"
	@echo "  make run        - Run with example config"
	@echo "  make example    - Generate example data and run"
	@echo "  make batch      - Run batch processing"
	@echo "  make monitor    - Start real-time monitoring"

install:
	pip install -e .
	pip install pytest tabulate

test:
	pytest tests/ -v

test-coverage:
	pytest tests/ --cov=src --cov-report=html

clean:
	rm -rf outputs/
	rm -rf __pycache__ src/__pycache__ tests/__pycache__
	rm -rf .pytest_cache
	rm -rf *.log
	rm -rf build/ dist/ *.egg-info
	find . -name "*.pyc" -delete

run:
	python main.py --config config/example_config.yaml

example:
	python scripts/generate_example_data.py
	python main.py --config config/example_config.yaml

batch:
	python scripts/batch_process.py --config-dir configs/ --output-dir batch_results/

monitor:
	python scripts/realtime_monitor.py --csv data/raw/example_thermal_test.csv

format:
	black src/ tests/ scripts/
	isort src/ tests/ scripts/

lint:
	flake8 src/ tests/ scripts/
	pylint src/
