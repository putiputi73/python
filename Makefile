.PHONY: install test run docker-run clean

install:
	python -m pip install -r requirements.txt

test:
	python -m unittest discover -s tests -v

run:
	python -m src.pipeline --max-pages 3

docker-run:
	docker compose run --rm scraper

clean:
	rm -f data/books.csv data/books.sqlite
