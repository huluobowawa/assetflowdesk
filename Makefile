.PHONY: install start stop status run-backend run-frontend lint test compile check

PYTHON ?= python

install:
	$(PYTHON) manage.py install

start:
	$(PYTHON) manage.py start

stop:
	$(PYTHON) manage.py stop

status:
	$(PYTHON) manage.py status

run-backend:
	$(PYTHON) manage.py run-backend

run-frontend:
	$(PYTHON) manage.py run-frontend

lint:
	$(PYTHON) manage.py lint

test:
	$(PYTHON) manage.py test

compile:
	$(PYTHON) manage.py compile

check:
	$(PYTHON) manage.py check
