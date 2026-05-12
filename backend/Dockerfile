FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

WORKDIR /app

# - build-essential + libpq-dev: compile psycopg2-binary if no wheel
# - curl: used by the Docker healthcheck
# - fonts-dejavu-core: Unicode font registered by the PDF generator so
#   Slovak diacritics (č, ž, ť, ľ, ĺ, ŕ) render correctly. Required.
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

RUN mkdir -p /app/storage/pdfs \
 && chmod +x /app/scripts/start.sh

EXPOSE 8000

# Container-level healthcheck mirrors the compose-level one; either is enough
# but having both makes `docker ps` show STATUS=healthy even without compose.
HEALTHCHECK --interval=15s --timeout=5s --start-period=45s --retries=10 \
  CMD curl -fsS http://localhost:8000/health || exit 1

CMD ["/app/scripts/start.sh"]
