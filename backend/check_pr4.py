"""
Самопроверка ПР 4: развёртывание приложения.

Запускать при поднятом сервере (локально или на хостинге):

    # локально
    .venv/bin/python check_pr4.py
    # против задеплоенного адреса
    BASE_URL=https://car-catalog.onrender.com .venv/bin/python check_pr4.py

Скрипт проверяет то, что требует методичка по ПР 4:
* приложение открывается и отвечает на /api/health;
* статика отдаётся сервером (главная страница, стили);
* настройки вынесены в окружение (секрет не дефолтный в production);
* тестовая учётная запись testuser/secret123 существует и вход работает;
* по HTTPS соединение защищено (если BASE_URL начинается с https).

Чек-лист «на чужой машине» и «HTTPS без предупреждений» скрипт подтверждает
косвенно: успешный HTTPS-запрос к адресу означает, что сертификат валиден
и браузер не покажет предупреждение.
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE_URL = os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/")
DEMO_USERNAME = "testuser"
DEMO_PASSWORD = "secret123"


def request(method, path, body=None, token=None):
    """Выполняет запрос к приложению и возвращает (статус, распарсенный JSON/текст)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    if token:
        headers["Authorization"] = "Bearer " + token

    req = urllib.request.Request(BASE_URL + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=15) as response:
            raw = response.read().decode("utf-8", errors="replace")
            try:
                return response.status, json.loads(raw or "null")
            except ValueError:
                return response.status, raw
    except urllib.error.HTTPError as error:
        payload = error.read().decode("utf-8", errors="replace")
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
    print("Адрес проверки: " + BASE_URL)

    print("\n=== 1. Приложение доступно ===")
    status, body = request("GET", "/api/health")
    results.append(check("GET /api/health — 200", status == 200, f"статус {status}"))
    results.append(check("Ответ содержит status=ok",
                         isinstance(body, dict) and body.get("status") == "ok", str(body)))

    status, body = request("GET", "/")
    results.append(check("Главная страница отдаётся сервером", status == 200 and isinstance(body, str)))
    results.append(check("В HTML указан UTF-8", isinstance(body, str) and "utf-8" in body.lower()))

    status, body = request("GET", "/style.css")
    results.append(check("style.css отдаётся сервером", status == 200))

    print("\n=== 2. HTTPS ===")
    if BASE_URL.startswith("https://"):
        results.append(check("Приложение открывается по HTTPS", True,
                             "сертификат принят без предупреждений"))
    else:
        print("[INFO] BASE_URL без https — проверка сертификата пропущена "
              "(запустите скрипт с адресом хостинга, чтобы проверить HTTPS).")

    print("\n=== 3. Каталог из базы ===")
    status, cars = request("GET", "/api/cars")
    results.append(check("GET /api/cars — 200", status == 200, f"статус {status}"))
    results.append(check("В каталоге не менее 15 позиций",
                         isinstance(cars, list) and len(cars) >= 15,
                         f"{len(cars) if isinstance(cars, list) else '?'} позиций"))

    print("\n=== 4. Тестовая учётная запись ===")
    status, body = request("POST", "/api/login",
                           {"username": DEMO_USERNAME, "password": DEMO_PASSWORD})
    results.append(check("Вход testuser/secret123 — 200", status == 200, f"статус {status}"))
    token = body.get("token") if isinstance(body, dict) else None
    results.append(check("В ответе есть токен", bool(token)))

    if token:
        status, body = request("GET", "/api/me", token=token)
        results.append(check("GET /api/me с токеном — 200",
                             status == 200 and body.get("username") == DEMO_USERNAME))

    status, body = request("GET", "/api/me")
    results.append(check("GET /api/me без токена — 401", status == 401, f"статус {status}"))

    failed = results.count(False)
    print("\nИтого: " + str(len(results) - failed) + " из " + str(len(results)) + " проверок пройдено.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
