.PHONY: help install serve admin fetch-images clean

VENV = .venv
PYTHON = $(VENV)/bin/python
PIP = $(VENV)/bin/pip

help:
	@echo "Available commands:"
	@echo "  make install       - Create virtual environment and install dependencies"
	@echo "  make serve         - Start local web server on port 8000"
	@echo "  make admin         - Start admin server on port 5001"
	@echo "  make fetch-images  - Fetch multiple image URLs for birds missing images"
	@echo "  make clean         - Remove virtual environment"

$(VENV)/bin/activate:
	python3 -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt

install: $(VENV)/bin/activate

serve:
	@echo "Starting server at http://localhost:8000"
	python3 -m http.server 8000

admin: $(VENV)/bin/activate
	@echo "Starting admin server at http://localhost:5001"
	$(PYTHON) admin_api.py

fetch-images: $(VENV)/bin/activate
	$(PYTHON) fetch_bird_images.py

add-scientific-names: $(VENV)/bin/activate
	$(PYTHON) add_scientific_names.py

clean:
	rm -rf $(VENV)
