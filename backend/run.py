"""
Удобный запуск сервера без запоминания аргументов uvicorn.

    python backend/run.py

Значения по умолчанию зависят от окружения (ПР 4):
* development — слушает 127.0.0.1, авто-перезагрузка включена;
* production  — слушает 0.0.0.0 (нужно в контейнере), перезагрузка выключена.

Все параметры можно переопределить переменными HOST, PORT, RELOAD.
"""

import os

import uvicorn

from app.config import IS_PRODUCTION

# В контейнере/на хостинге сервер обязан слушать все интерфейсы,
# иначе он будет доступен только внутри контейнера.
DEFAULT_HOST = "0.0.0.0" if IS_PRODUCTION else "127.0.0.1"
DEFAULT_RELOAD = "0" if IS_PRODUCTION else "1"

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=os.getenv("HOST", DEFAULT_HOST),
        port=int(os.getenv("PORT", "8000")),
        reload=os.getenv("RELOAD", DEFAULT_RELOAD) == "1",
    )

