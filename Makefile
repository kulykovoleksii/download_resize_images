.PHONY: help install test run lint clean

PYTHON := python3

help:
	@printf '%s\n' \
		"install  - install project dependencies" \
		"test     - run the unittest suite" \
		"run      - process import.csv" \
		"lint     - compile Python source and tests" \
		"clean    - remove generated Python/cache and output files"

install:
	$(PYTHON) -m pip install Pillow requests

test:
	$(PYTHON) -m unittest discover -s tests -v

run:
	$(PYTHON) download_resize_images.py

lint:
	$(PYTHON) -m py_compile download_resize_images.py tests/test_download_resize_images.py

clean:
	find . -name '*.pyc' -delete
	find . -type d -name '__pycache__' -empty -delete
