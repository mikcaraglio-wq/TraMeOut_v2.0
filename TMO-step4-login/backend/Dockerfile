# ---- Backend image: a recipe to build a box containing our API ----

# 1) Start from an existing image that already has Python 3.12 installed.
#    "slim" = a small Debian Linux without extras.
FROM python:3.12-slim

# Don't create .pyc files, and print logs immediately (not buffered):
# useful when reading `docker compose logs`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 2) All following commands run inside this folder (created if missing).
WORKDIR /app

# 3) Install dependencies FIRST, copying only requirements.txt.
#    Docker caches every step ("layer"). If requirements.txt did not change,
#    Docker reuses the cached install and rebuilds in seconds, even if you
#    edited your code. If we copied the code first, any code change would
#    reinstall every package.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 4) Now copy our code (changes often, so it goes after the install).
COPY app ./app

# 5) Documentation only: the app listens on port 8000 inside the box.
EXPOSE 8000

# 6) Every few seconds Docker asks "are you alive?" by calling /health.
HEALTHCHECK --interval=15s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# 7) The command that runs when the container starts.
#    --host 0.0.0.0 is ESSENTIAL: the default (127.0.0.1) means "only accept
#    connections from inside this box", so nothing from outside could reach it.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
