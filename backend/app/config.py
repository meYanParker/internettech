"""
Настройки приложения.

Все параметры читаются из переменных окружения, чтобы ПР 4 (развёртывание)
не требовала правки кода: значения по умолчанию рассчитаны на локальный запуск.
"""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent          # папка backend/
PROJECT_DIR = BASE_DIR.parent                              # корень проекта

# Окружение: "development" (по умолчанию) или "production" (ПР 4, Docker/хостинг).
# В production сервер отказывается стартовать с настройками по умолчанию.
ENV = os.getenv("CAR_CATALOG_ENV", "development").strip().lower()
IS_PRODUCTION = ENV == "production"

DEV_SECRET_KEY = "dev-secret-change-me-in-production"

# Путь к файлу SQLite. В контейнере задаётся абсолютный путь на volume,
# например CAR_CATALOG_DB=/data/car_catalog.db.
DATABASE_PATH = os.getenv("CAR_CATALOG_DB", str(BASE_DIR / "car_catalog.db"))

# Секрет для подписи токенов доступа.
# В production значение ОБЯЗАТЕЛЬНО задаётся переменной окружения,
# иначе сервер падает при старте с понятной ошибкой.
SECRET_KEY = os.getenv("CAR_CATALOG_SECRET", DEV_SECRET_KEY)

if IS_PRODUCTION and SECRET_KEY == DEV_SECRET_KEY:
    raise RuntimeError(
        "CAR_CATALOG_SECRET не задан. Для CAR_CATALOG_ENV=production "
        "задайте собственный секрет в переменных окружения (.env)."
    )

# Время жизни токена доступа в секундах (8 часов по умолчанию).
TOKEN_TTL_SECONDS = int(os.getenv("CAR_CATALOG_TOKEN_TTL", str(8 * 60 * 60)))

# Разрешённые источники для CORS. "*" удобен для локальной разработки:
# страницы могут открываться и как file://, и с другого порта.
CORS_ORIGINS = [origin.strip() for origin in os.getenv("CAR_CATALOG_CORS", "*").split(",") if origin.strip()]

# Создавать ли демонстрационную учётную запись (testuser/secret123) при старте.
# Нужно, чтобы тестовая учётка из README существовала на чистой машине.
SEED_DEMO_USER = os.getenv("CAR_CATALOG_SEED_DEMO", "1") == "1"
DEMO_USERNAME = "testuser"
DEMO_EMAIL = "testuser@example.com"
DEMO_PASSWORD = "secret123"

