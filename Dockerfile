# OwlSOC backend image — serves BOTH processes from one build (LAUNCH_REVIEW):
#   API:        python -m uvicorn api.main:app --host 0.0.0.0 --port $PORT   (default CMD)
#   Scheduler:  python -m scripts.run_scheduler                              (worker override)
#   Migrations: python -m db.migrate                                         (release/pre-deploy)
#
# Runs from the SOURCE TREE (not a wheel) so SQL migrations + replay fixtures are always present.
# All wheels are prebuilt for 3.12-slim (psycopg[binary], uvicorn[standard], cryptography) — no
# compiler needed. Non-root user; configuration comes exclusively from environment variables.

FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Patch the build toolchain first: python:3.12-slim ships pip 26.1.1 (PYSEC-2026-196 — unsanitised
# console_scripts path). pip is build-only (never a runtime dep), but pin the fixed version so the
# install stage itself is clean (OWLSOC_SECURITY_AUDIT DEP-01).
RUN python -m pip install --no-cache-dir 'pip==26.1.2'

# Dependencies first (layer-cached) from the PINNED, hash-verified export of uv.lock — the image
# installs exactly what was tested, never a floating `>=` resolution (LAUNCH_REVIEW GAP-05).
# Regenerate after dependency changes: uv export --frozen --no-dev --no-emit-project -o requirements.txt
COPY requirements.txt ./
RUN pip install --no-cache-dir --require-hashes -r requirements.txt

# Then the source tree. The app runs FROM the tree (WORKDIR /app) — no package install needed, so
# SQL migrations + replay fixtures are always present and the build can't break on packaging.
COPY . .

# Drop root: nothing here needs privileges; config is env-only and the app writes no files.
RUN useradd --create-home --shell /usr/sbin/nologin owlsoc && chown -R owlsoc:owlsoc /app
USER owlsoc

EXPOSE 8000

# Liveness for docker-level checks; platforms should use /health (liveness) + /health/ready
# (readiness, 503 when the DB is unreachable).
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request,os;urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"8000\")}/health')" || exit 1

CMD ["sh", "-c", "python -m uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
