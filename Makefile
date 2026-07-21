.PHONY: install backend frontend run test cli-sample

install:
	python -m pip install -r backend/requirements.txt
	cd frontend && npm install

backend:
	python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

frontend:
	cd frontend && npm run dev

run:
	@echo "Start backend: make backend"
	@echo "Start frontend: make frontend"
	@echo "Or use: ./run.ps1"

test:
	python -m pytest backend/tests -v

cli-sample:
	python backend/run_pipeline.py --sample --mock
