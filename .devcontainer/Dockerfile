FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install uv for faster package installation
RUN pip install uv

# Copy requirements files
COPY requirements.txt requirements-dev.txt ./

# Install Python dependencies
RUN uv pip install --system --no-cache -r requirements.txt
RUN uv pip install --system --no-cache -r requirements-dev.txt

# Copy project files
COPY . .

# Set Python path
ENV PYTHONPATH=/app

# Default command
CMD ["bash"]