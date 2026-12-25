"""
Сервер приложения «Четкий Дром» (ПР 3).

Запуск (из папки backend):
    uvicorn app.main:app --reload --port 8000

Обработчики:
    GET  /api/cars              — список автомобилей (с фильтрами из query)
    GET  /api/cars/{car_id}     — один автомобиль по id
    POST /api/register          — регистрация, возвращает токен
    POST /api/login             — вход, возвращает токен
    GET  /api/me                — профиль текущего пользователя (нужен токен)
    POST /api/orders            — создать заявку (нужен токен)
    GET  /api/orders/my         — заявки текущего пользователя (нужен токен)
    GET  /api/health            — проверка работоспособности

Статические файлы (index.html, style.css, images/…) раздаются тем же сервером,
поэтому frontend обращается к API по относительному пути ``/api``.
"""

import os
from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import database as db
from .config import CORS_ORIGINS, PROJECT_DIR, SEED_DEMO_USER
from .schemas import (
    AuthResponse,
    Car,
    ContactMessageRequest,  # pravka
    LoginRequest,
    OrderCreateRequest,
    OrderOut,
    OrdersResponse,
    RegisterRequest,
    UserPublic,
)
from .security import (  # pravka
    create_token,  # pravka
    hash_password,  # pravka
    hash_token,  # pravka
    read_token,  # pravka
    verify_password,  # pravka
)  # pravka


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Перед началом работы создаём таблицы и наполняем каталог."""
    db.init_database()
    # Тестовая учётная запись из README создаётся автоматически (ПР 4).
    if SEED_DEMO_USER:
        db.ensure_demo_user()
    yield


app = FastAPI(title="Четкий Дром API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----------------------------------------------------------
# Зависимость: текущий пользователь по токену
# ----------------------------------------------------------

def get_current_user(authorization: Optional[str] = Header(default=None)):
    """
    Достаёт пользователя из заголовка ``Authorization: Bearer <token>``.

    Если токена нет, он просрочен или подпись не совпадает — 401.
    Проверка прав выполняется на сервере, а не только в браузере.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Требуется вход в аккаунт")

    token = authorization[len("Bearer "):].strip()
    # pravka: токен мог быть отозван при выходе из аккаунта
    if db.is_token_revoked(hash_token(token)):  # pravka
        raise HTTPException(  # pravka
            status_code=401,  # pravka
            detail="Сессия завершена, войдите снова",  # pravka
        )  # pravka
    user_id = read_token(token)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Сессия истекла, войдите снова")

    user_row = db.get_user_by_id(user_id)
    if user_row is None:
        raise HTTPException(status_code=401, detail="Пользователь не найден")

    return user_row


# ----------------------------------------------------------
# Служебные
# ----------------------------------------------------------

@app.get("/api/health")
def health():
    """Простая проверка, что сервер поднялся."""
    return {"status": "ok"}


# ----------------------------------------------------------
# Автомобили
# ----------------------------------------------------------

@app.get("/api/cars", response_model=List[Car])
def get_cars(
    brand: Optional[str] = Query(default=None, description="Марка или её часть"),
    price_min: Optional[int] = Query(default=None, ge=0),
    price_max: Optional[int] = Query(default=None, ge=0),
    year_min: Optional[int] = Query(default=None),
    year_max: Optional[int] = Query(default=None),
    mileage_max: Optional[int] = Query(default=None, ge=0),
):
    """Список автомобилей с необязательной фильтрацией; сортировка — на клиенте."""
    return db.list_cars(
        brand=brand,
        price_min=price_min,
        price_max=price_max,
        year_min=year_min,
        year_max=year_max,
        mileage_max=mileage_max,
    )


@app.get("/api/cars/{car_id}", response_model=Car)
def get_car(car_id: int):
    """Один автомобиль; если id нет в базе — 404 с понятным сообщением."""
    car = db.get_car(car_id)
    if car is None:
        raise HTTPException(status_code=404, detail="Автомобиль не найден")
    return car


# ----------------------------------------------------------
# Учетные записи
# ----------------------------------------------------------

@app.post("/api/register", response_model=AuthResponse, status_code=201)
def register(payload: RegisterRequest):
    """Регистрация: пароль хешируется, открытый текст в базу не попадает."""
    taken = db.username_or_email_taken(payload.username, payload.email)
    if taken == "username":
        raise HTTPException(status_code=409, detail="Такой логин уже занят")
    if taken == "email":
        raise HTTPException(status_code=409, detail="Этот email уже зарегистрирован")

    user = db.create_user(
        username=payload.username,
        email=payload.email,
        password_hash=hash_password(payload.password),
    )
    return {"token": create_token(user["id"]), "user": user}


@app.post("/api/login", response_model=AuthResponse)
def login(payload: LoginRequest):
    """Вход по логину (или email) и паролю."""
    user_row = db.get_user_by_login(payload.username)
    # Одинаковый текст ошибки для «нет пользователя» и «неверный пароль»,
    # чтобы нельзя было перебором узнать существующие логины.
    if user_row is None or not verify_password(payload.password, user_row["password_hash"]):
        raise HTTPException(status_code=401, detail="Неверный логин или пароль")

    user = db.row_to_user(user_row)
    return {"token": create_token(user["id"]), "user": user}


@app.post("/api/logout")  # pravka
def logout(authorization: Optional[str] = Header(default=None)):  # pravka
    """Выход: токен из заголовка попадает в список отозванных."""  # pravka
    if not authorization or not authorization.startswith("Bearer "):  # pravka
        raise HTTPException(status_code=401, detail="Требуется вход в аккаунт")  # pravka
    token = authorization[len("Bearer "):].strip()  # pravka
    db.revoke_token(hash_token(token))  # pravka
    return {"status": "ok"}  # pravka


@app.get("/api/me", response_model=UserPublic)
def me(current_user=Depends(get_current_user)):
    """Профиль текущего пользователя — недоступен без токена."""
    return db.row_to_user(current_user)


# ----------------------------------------------------------
# Заявки пользователя
# ----------------------------------------------------------

@app.post("/api/orders", response_model=OrderOut, status_code=201)
def create_order(payload: OrderCreateRequest, current_user=Depends(get_current_user)):
    """Создаёт заявку на автомобиль от имени текущего пользователя."""
    if db.get_car(payload.car_id) is None:
        raise HTTPException(status_code=404, detail="Автомобиль не найден")
    # pravka: одну машину нельзя заказать дважды, пока открыта прежняя заявка
    if db.has_open_order(current_user["id"], payload.car_id):  # pravka
        raise HTTPException(  # pravka
            status_code=409,  # pravka
            detail="У вас уже есть открытая заявка на этот автомобиль",  # pravka
        )  # pravka
    return db.create_order(current_user["id"], payload.car_id, payload.comment)


# pravka: отмена своей открытой заявки
@app.post("/api/orders/{order_id}/cancel", response_model=OrderOut)  # pravka
def cancel_order(order_id: int, current_user=Depends(get_current_user)):  # pravka
    """Отменяет свою заявку в статусе 'new'; чужие и закрытые — 404."""  # pravka
    order = db.cancel_order_for_user(order_id, current_user["id"])  # pravka
    if order is None:  # pravka
        raise HTTPException(  # pravka
            status_code=404,  # pravka
            detail="Заявка не найдена или уже закрыта",  # pravka
        )  # pravka
    return order  # pravka


@app.get("/api/orders/my", response_model=OrdersResponse)
def my_orders(current_user=Depends(get_current_user)):
    """Только заявки текущего пользователя: чужие запросом не достать."""
    return {"orders": db.list_orders_for_user(current_user["id"])}


# ----------------------------------------------------------
# Форма обратной связи
# ----------------------------------------------------------

@app.post("/api/contacts", status_code=201)  # pravka
def create_contact(payload: ContactMessageRequest):  # pravka
    """Сохраняет сообщение из формы контактов в БД."""  # pravka
    saved = db.create_contact_message(  # pravka
        payload.name.strip(),  # pravka
        payload.phone.strip(),  # pravka
        payload.message.strip(),  # pravka
    )  # pravka
    return {"status": "ok", "id": saved["id"]}  # pravka


# ----------------------------------------------------------
# Статика проекта (в конце — чтобы не перекрыть /api)
# ----------------------------------------------------------

class CacheControlStaticFiles(StaticFiles):
    """
    Статика с явными заголовками кеша.

    Без них браузер после деплоя может долго держать старые JS/CSS
    (интерфейс работает по устаревшему коду). Правило простое:
      * HTML — не кешировать, всегда проверять свежесть (no-store);
      * JS/CSS — кешировать ненадолго и обязательно проверять (must-revalidate);
      * остальное (картинки) — обычное поведение StaticFiles.
    """

    # pravka: отдаём только фронтенд-файлы, всё остальное — 404
    ALLOWED_ROOT_SUFFIXES = (".html", ".htm", ".css", ".js")  # pravka
    ALLOWED_IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png", ".webp", ".gif", ".svg", ".ico")  # pravka

    def _is_allowed_path(self, path):  # pravka
        """Разрешает только index.html/страницы, css/js в корне и images/*."""  # pravka
        if not path:  # pravka
            return True  # pravka
        path = path.replace("\\", "/")  # pravka
        if path.startswith("/"):  # pravka
            path = path.lstrip("/")  # pravka
        if path.startswith("./"):  # pravka
            path = path[2:]  # pravka

        parts = [part for part in path.split("/") if part and part != "."]  # pravka
        # pravka: "." и "./" — это корень, html=True сам отдаст index.html
        if not parts:  # pravka
            return True  # pravka
        if ".." in parts:  # pravka
            return False  # pravka

        file_name = parts[-1]  # pravka
        suffix = os.path.splitext(file_name)[1].lower()  # pravka

        if len(parts) == 1:  # pravka
            return suffix in self.ALLOWED_ROOT_SUFFIXES  # pravka

        # pravka: images/... — только изображения, без вложенных подпапок
        if len(parts) == 2 and parts[0] == "images":  # pravka
            return suffix in self.ALLOWED_IMAGE_SUFFIXES  # pravka

        return False  # pravka

    def get_response(self, path, scope):  # pravka
        """Блокирует исходники, backend, БД и прочие служебные файлы."""  # pravka
        if not self._is_allowed_path(path):  # pravka
            raise HTTPException(status_code=404)  # pravka
        return super().get_response(path, scope)  # pravka

    def file_response(self, full_path, stat_result, scope, status_code=200):
        # Сигнатура как в starlette 0.49: путь приходит первым аргументом.
        response = super().file_response(full_path, stat_result, scope, status_code)

        # Заголовки выставляем только для успешного ответа с файлом:
        # у 304 (NotModifiedResponse) их уже не нужно переписывать.
        if status_code == 200:
            suffix = os.path.splitext(str(full_path))[1].lower()
            if suffix in (".html", ".htm"):
                response.headers["Cache-Control"] = "no-store, must-revalidate"
            elif suffix in (".js", ".css"):
                response.headers["Cache-Control"] = "public, max-age=300, must-revalidate"

        return response


app.mount(
    "/",
    CacheControlStaticFiles(directory=str(PROJECT_DIR), html=True),
    name="static",
)
