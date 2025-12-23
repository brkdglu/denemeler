FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
# build-essential is often needed for compiling Python packages
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Run the prediction script
CMD ["python", "src/prediction.py"]
