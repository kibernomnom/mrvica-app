FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /srv

COPY requirements.txt .
RUN pip install -r requirements.txt \
 && useradd --system --uid 10001 --home /srv app

COPY app ./app
COPY static ./static
COPY catalog.json .
RUN mkdir -p /srv/data && chown -R app:app /srv/data

USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/healthz',timeout=2)"

# Single worker: rate limiter is in-memory. Trust X-Forwarded-For only from the reverse proxy.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", \
     "--proxy-headers", "--forwarded-allow-ips", "172.16.0.0/12,127.0.0.1", "--no-server-header"]
