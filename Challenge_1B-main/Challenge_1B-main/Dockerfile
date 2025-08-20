FROM python:3.8-slim

WORKDIR /app

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all project files
COPY . .

# Ensure output directory exists
RUN mkdir -p /app/output

# Set entry point
ENTRYPOINT ["python", "main.py"]
