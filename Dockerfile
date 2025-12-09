FROM python:3.9-slim

WORKDIR /app

# Install uv for faster package installation
RUN pip install uv

# Copy requirements and install Python dependencies with uv
COPY requirements.txt requirements-dev.txt ./
RUN uv pip install --system --no-cache -r requirements.txt
RUN uv pip install --system --no-cache -r requirements-dev.txt

# Copy ALL files from current directory to /app in container
COPY . .

# Set Python path
ENV PYTHONPATH=/app

# Default command - run the API version
CMD ["python", "scripts/gmail_cleaner_api.py"]