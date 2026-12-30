# 1. Build the Vue pages
FROM node:26-alpine AS pages
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. Python with the libraries
FROM python:3.14-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# 3. For local work: also the test tools. compose.yaml shares the code with this container.
FROM base AS dev
COPY backend/requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt
COPY --from=pages /frontend/dist /pages

# 4. For the public server: one image with the API and the pages
FROM base AS live
COPY backend/ ./
COPY --from=pages /frontend/dist /pages
RUN useradd --create-home app
USER app
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
