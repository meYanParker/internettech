"""
Самопроверка ПР 3: регистрация, вход, профиль, заявки, безопасность.

Запускается при поднятом сервере (python run.py) из папки backend:

    .venv/bin/python check_pr3.py

Скрипт создаёт отдельного пользователя с уникальным логином, проходит все
шаги и печатает отчёт. Данные тестового пользователя остаются в базе —
это нормально для учебного проекта.
"""

import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.request

# Путь к базе берём из настроек сервера, чтобы скрипт работал и с Docker-volume.
from app.config import DATABASE_PATH as DB_PATH

# Адрес можно переопределить переменной окружения BASE_URL (ПР 4).
BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")


def request(method, path, body=None, token=None):
    """Выполняет запрос к API и возвращает (статус, распарсенный JSON)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    if token:
        headers["Authorization"] = "Bearer " + token

    req = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as response:
            return response.status, json.loads(response.read().decode("utf-8") or "null")
    except urllib.error.HTTPError as error:
        payload = error.read().decode("utf-8")
        try:
            payload = json.loads(payload)
        except ValueError:
            pass
        return error.code, payload


def check(title, condition, details=""):
    status = "OK  " if condition else "FAIL"
    print(f"[{status}] {title}" + (f" — {details}" if details else ""))
    return bool(condition)


def main():
    results = []
    username = "checkuser" + str(int(time.time()))
    password = "secret123"

    print("=== 1. Служебные обработчики и каталог ===")
    status, body = request("GET", "/api/health")
    results.append(check("GET /api/health", status == 200 and body.get("status") == "ok"))

    status, cars = request("GET", "/api/cars")
    results.append(check("GET /api/cars — 16 позиций", status == 200 and len(cars) == 16, f"получено {len(cars)}"))

    status, body = request("GET", "/api/cars/999")
    results.append(check("GET /api/cars/999 — 404", status == 404, str(body)))

    status, body = request("GET", "/api/cars/1")
    results.append(check("GET /api/cars/1 — Toyota Camry", status == 200 and body.get("brand") == "Toyota"))

    status, body = request("GET", "/api/cars?brand=bmw")
    results.append(check("GET /api/cars?brand=bmw — фильтр", status == 200 and len(body) == 2, f"{len(body)} совпадений"))

    print("\n=== 2. Регистрация и вход ===")
    status, body = request("POST", "/api/register",
                           {"username": username, "email": username + "@example.com", "password": password})
    results.append(check("POST /api/register — 201", status == 201 and "token" in body, f"статус {status}"))
    token = body.get("token") if isinstance(body, dict) else None
    results.append(check("В ответе регистрации нет хеша пароля",
                         isinstance(body, dict) and "password_hash" not in body.get("user", {})))

    status, body = request("POST", "/api/register",
                           {"username": username, "email": username + "@example.com", "password": password})
    results.append(check("Повторная регистрация — 409", status == 409, str(body)))

    status, body = request("POST", "/api/register",
                           {"username": "x" + username, "email": "x" + username + "@example.com", "password": "123"})
    results.append(check("Короткий пароль — 422", status == 422))

    status, body = request("POST", "/api/login", {"username": username, "password": "wrong-password"})
    results.append(check("Неверный пароль — 401", status == 401, str(body)))

    status, body = request("POST", "/api/login", {"username": username, "password": password})
    results.append(check("Вход по логину и паролю — 200", status == 200 and "token" in body))
    token = body.get("token") if isinstance(body, dict) else token

    print("\n=== 3. Защищённые обработчики ===")
    status, body = request("GET", "/api/me")
    results.append(check("GET /api/me без токена — 401", status == 401, str(body)))

    status, body = request("GET", "/api/me", token=token)
    results.append(check("GET /api/me с токеном — 200", status == 200 and body.get("username") == username))

    status, body = request("GET", "/api/orders/my", token=token)
    results.append(check("GET /api/orders/my сначала пусто",
                         status == 200 and body.get("orders") == []))

    status, body = request("POST", "/api/orders",
                           {"car_id": 2, "comment": "Тест-драйв Land Cruiser"}, token=token)
    results.append(check("POST /api/orders — 201", status == 201 and body.get("car_id") == 2, f"статус {status}"))

    status, body = request("POST", "/api/orders", {"car_id": 999, "comment": ""}, token=token)
    results.append(check("Заявка на несуществующее авто — 404", status == 404))

    status, body = request("GET", "/api/orders/my", token=token)
    results.append(check("GET /api/orders/my содержит ровно свою заявку",
                         status == 200 and len(body.get("orders", [])) == 1))

    print("\n=== 4. Безопасность в базе ===")
    connection = sqlite3.connect(DB_PATH)
    try:
        row = connection.execute(
            "SELECT username, password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
        hash_value = row[1] if row else ""
        results.append(check("Пользователь сохранён в базе", row is not None))
        results.append(check("Пароль хранится хешем bcrypt", hash_value.startswith("$2"), hash_value[:7] + "…"))
        results.append(check("Открытого пароля в базе нет", bool(hash_value) and password not in hash_value))

        table_count = len(connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name IN ('users', 'cars', 'orders')"
        ).fetchall())
        results.append(check("Три таблицы на месте", table_count == 3))

        car_count = connection.execute("SELECT COUNT(*) FROM cars").fetchone()[0]
        results.append(check("Наполнение cars >= 15", car_count >= 15, f"{car_count} записей"))
    finally:
        connection.close()

    print("\n=== 5. Параметризация SQL ===")
    with open("app/database.py", encoding="utf-8") as source:
        sql_source = source.read()

    # Небезопасно: f-строка с SELECT (значения внутри текста запроса).
    # Безопасно: sql += "... LIKE ?" — в текст идёт только шаблон, значение
    # уходит отдельным элементом списка params.
    unsafe_fstring_select = 'f"SELECT' in sql_source or "f'SELECT" in sql_source
    results.append(check("Нет f-строк с SELECT в SQL", not unsafe_fstring_select))

    # Все пользовательские значения передаются через ?-подстановки.
    uses_placeholders = "LIKE ?" in sql_source and "= ?" in sql_source
    results.append(check("Значения передаются через ?-подстановки", uses_placeholders))

    # Текст запроса не склеивается со значением из ввода: каждая строка,
    # дописывающая условие в `sql`, должна содержать только литерал с
    # ?-подстановкой (или статичный ORDER BY) и не ссылаться на переменную.
    unsafe_lines = [
        line for line in sql_source.splitlines()
        if 'sql +=' in line and '+' in line.replace('sql +=', '', 1)
    ]
    results.append(check("Нет конкатенации значений с текстом SQL", not unsafe_lines, str(unsafe_lines)))

    failed = results.count(False)
    print("\nИтого: " + str(len(results) - failed) + " из " + str(len(results)) + " проверок пройдено.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
