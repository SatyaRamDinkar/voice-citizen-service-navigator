.PHONY: install test run

install:
	pip install -r requirements.txt

test:
	pytest -v

run:
	uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
