FROM python:3.12-slim

WORKDIR /app

# Install dependencies first so Docker caches this layer
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# The git commit SHA is passed in at build time and stored in the image
ARG APP_VERSION=unknown
ENV APP_VERSION=${APP_VERSION}

# Run as a non-root user
RUN useradd -m appuser
USER appuser

EXPOSE 5000
CMD ["gunicorn","--preload", "--bind", "0.0.0.0:5000", "--workers", "2", "app:app"]
