# Railway / Procfile-style process types (LAUNCH_REVIEW). Same three roles as render.yaml:
web: python -m uvicorn api.main:app --host 0.0.0.0 --port $PORT
worker: python -m scripts.run_scheduler
release: python -m db.migrate
