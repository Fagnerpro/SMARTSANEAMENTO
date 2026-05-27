FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY api/ ./api/
COPY analytics/ ./analytics/
COPY frontend/ ./frontend/

# Both api/ and analytics/ must be importable (modelos_lstm lives in analytics/)
ENV PYTHONPATH=/app/api:/app/analytics

WORKDIR /app/api

EXPOSE 5000

ENV FLASK_APP=app.py \
    FLASK_DEBUG=false \
    FLASK_HOST=0.0.0.0 \
    FLASK_PORT=5000

CMD ["flask", "run", "--host=0.0.0.0", "--port=5000"]
