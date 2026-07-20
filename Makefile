.PHONY: install backend frontend run test cli-sample

install:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

backend:
	cd backend && python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

frontend:
	cd frontend && npm run dev

run:
	@echo "Start backend: make backend"
	@echo "Start frontend: make frontend"
	@echo "Or use: ./run.ps1"

test:
	pytest backend/tests -v

cli-sample:
	python backend/run_pipeline.py --sample --mock
