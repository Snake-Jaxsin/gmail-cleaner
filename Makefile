.PHONY: test run build clean lint format

# Run tests
test:
	docker-compose run --rm gmail-cleaner pytest

# Run linting
lint:
	docker-compose run --rm gmail-cleaner flake8 scripts/

# Format code
format:
	docker-compose run --rm gmail-cleaner black scripts/

# Run all quality checks
check: lint test

# Run the application
run:
	docker-compose run --rm gmail-cleaner

# Run with debug logging
debug:
	docker-compose run --rm -e LOG_LEVEL=DEBUG gmail-cleaner

# Build the container
build:
	docker-compose build

# Clean up containers and images
clean:
	docker-compose down --rmi all --volumes --remove-orphans