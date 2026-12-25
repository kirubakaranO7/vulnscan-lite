# Step 1: build the React page
FROM node:24-slim AS web
WORKDIR /web
COPY frontend/ .
RUN npm install && npm run build

# Step 2: Python server, worker and Redis in one container
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends redis-server
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=web /web/dist frontend/dist
CMD redis-server --daemonize yes && (celery -A worker worker --pool=solo &) && exec uvicorn api:app --host 0.0.0.0 --port ${PORT:-10000} --proxy-headers --forwarded-allow-ips='*'
