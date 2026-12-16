# syntax=docker/dockerfile:1
# ==========================================================
# Образ приложения «Четкий Дром» (ПР 4).
#
# Сборка из корня проекта:
#     docker build -t car-catalog .
# Запуск:
#     docker run --rm -p 8000:8000 --env-file .env car-catalog
#
# Статика проекта (index.html, images/…) копируется в /app,
# база SQLite живёт в /data (её надо вынести на volume).
# ==========================================================

# ---------- stage 1: установка зависимостей ----------
FROM python:3.11-slim AS builder

WORKDIR /build

# Компилятор нужен только на этапе сборки колёс, в итоговый образ не попадает.
RUN apt-get update \
 && apt-get install -y --no-install-recommends build-essential \
 && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- stage 2: рабочий образ ----------
FROM python:3.11-slim

# Скрипт проверки здоровья контейнера (см. HEALTHCHECK ниже).
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --create-home --uid 1000 appuser

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CAR_CATALOG_ENV=production \
    CAR_CATALOG_DB=/data/car_catalog.db \
    HOST=0.0.0.0 \
    PORT=8000 \
    RELOAD=0

# Зависимости из builder-стадии.
COPY --from=builder /install /usr/local

WORKDIR /app

# Код сервера и статика из корня проекта.
# Статика копируется в /app (это PROJECT_DIR = родитель папки backend/).
COPY backend/ ./backend/
COPY index.html catalog.html car.html compare.html contacts.html login.html profile.html ./
COPY style.css script.js api.js auth.js data.js ./
COPY images/ ./images/

# Точка монтирования базы; создаём заранее и отдаём пользователю appuser.
RUN mkdir -p /data && chown -R appuser:appuser /data /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -fsS "http://127.0.0.1:${PORT}/api/health" || exit 1

# WORKDIR на папку backend, чтобы import app.* находил пакет.
WORKDIR /app/backend

CMD ["python", "run.py"]
