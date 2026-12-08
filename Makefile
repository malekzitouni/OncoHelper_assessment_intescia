.PHONY: install init api ui test check

install:
	pip install -r requirements.txt

init:
	python -m src.helpers.init_vectorstore

api:
	uvicorn src.server.app:app --reload

ui:
	python -m src.user_interface.app

test:
	python -m pytest -q

check:
	python -m compileall -q src tests
