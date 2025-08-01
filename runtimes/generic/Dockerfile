FROM python:3.11-slim

WORKDIR /agent

# Install dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy entrypoint
COPY entrypoint.py .

# Health check endpoint
EXPOSE 8080

# Run entrypoint
CMD ["python", "-u", "entrypoint.py"]