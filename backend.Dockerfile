FROM python:3.14-slim
WORKDIR /app

# Install dependencies for python and general tools
RUN apt-get update && apt-get install -y \
    gcc \
    procps \
    curl \
    && rm -rf /var/lib/apt/lists/*

RUN groupadd -r appuser && useradd -r -g appuser -d /home/appuser -s /sbin/nologin appuser

# Copy python requirements and install
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend source
COPY backend/ /app/backend/

# Change ownership
RUN chown -R appuser:appuser /app

# Set python path
ENV PYTHONPATH=/app/backend

# Switch to non-root user
USER appuser

# Expose port 8000
EXPOSE 8000

# Command to run the backend server
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
