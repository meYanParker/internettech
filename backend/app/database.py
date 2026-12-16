"""
Работа с базой данных SQLite.

Схема состоит из трёх связанных таблиц:

    users  ──1:N──> orders ──N:1──> cars

* ``users``  — учетные записи (логин, email, хеш пароля, дата регистрации);
* ``cars``   — каталог автомобилей (марка, модель, цена, параметры подбора);
* ``orders`` — заявки пользователей на конкретный автомобиль.

Все запросы параметризованные: значения передаются отдельными аргументами
``?``-подстановок, а не склеиваются с текстом SQL.
"""

import sqlite3
from contextlib import contextmanager

from .config import DATABASE_PATH


# ----------------------------------------------------------
# Подключение
# ----------------------------------------------------------

def get_connection():
    """Открывает соединение с базой и включает доступ к колонкам по имени."""
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    # Внешние ключи в SQLite по умолчанию выключены — включаем явно,
    # чтобы связь orders.car_id -> cars.id соблюдалась.
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


@contextmanager
def db_cursor():
    """Контекстный менеджер: сам коммитит изменения и закрывает соединение."""
    connection = get_connection()
    try:
        yield connection.cursor()
        connection.commit()
    finally:
        connection.close()


# ----------------------------------------------------------
# Создание схемы
# ----------------------------------------------------------

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS cars (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    brand        TEXT NOT NULL,
    model        TEXT NOT NULL,
    price        INTEGER NOT NULL,
    year         INTEGER NOT NULL,
    mileage      INTEGER NOT NULL,
    power        INTEGER NOT NULL,
    drive        TEXT NOT NULL,
    transmission TEXT NOT NULL,
    image        TEXT NOT NULL,
    description  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    car_id      INTEGER NOT NULL,
    comment     TEXT NOT NULL DEFAULT '',
    status      TEXT NOT NULL DEFAULT 'new',
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (car_id)  REFERENCES cars  (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_orders_user ON orders (user_id);
"""

# 16 автомобилей — те же позиции, что в клиентском каталоге ПР 1-2.
# Данные осмысленные: реальные марки, модели и характеристики.
SEED_CARS = [
    ("Toyota", "Camry 3.5", 2500000, 2021, 45000, 249, "Передний", "Автомат (8 ступеней)",
     "images/camry.jpg",
     "Легендарный бизнес-седан. Мотор 3.5 литра, 249 лошадиных сил. Кожаный салон, "
     "вентиляция сидений и максимальная надежность."),
    ("Toyota", "Land Cruiser 200", 4800000, 2019, 78000, 309, "Полный", "Автомат (6 ступеней)",
     "images/cruiser.jpg",
     "Настоящий рамный внедорожник. Турбодизель и полный привод не оставляют шансов бездорожью."),
    ("Лада", "Семерка (ВАЗ-2107)", 150000, 2012, 180000, 72, "Задний", "Механика (5 ступеней)",
     "images/semera.jpg",
     "Классика, которая не подводит. Простая в обслуживании и понятная каждому водителю."),
    ("Лада", "99", 200000, 2003, 240000, 93, "Передний", "Механика (5 ступеней)",
     "images/99.jpeg",
     "Бодрый переднеприводный седан. Отличный вариант для города и первых поездок."),
    ("Toyota", "Mark II", 1200000, 1998, 320000, 200, "Задний", "Автомат (4 ступени)",
     "images/mark 2.jpeg",
     "Легендарный японский заднеприводный седан. Турбомотор и комфортная подвеска."),
    ("Mitsubishi", "Galant 8 рестайлинг", 700000, 2006, 210000, 150, "Передний", "Автомат (4 ступени)",
     "images/galant.webp",
     "Надежный семейный седан с богатой комплектацией и плавным ходом."),
    ("Geely", "Monjaro", 3500000, 2023, 12000, 238, "Полный", "Автомат (8 ступеней)",
     "images/geele.jpeg",
     "Современный кроссовер с полным приводом, богатой электроникой и турбомотором."),
    ("Mitsubishi", "Lancer 9", 500000, 2005, 260000, 98, "Передний", "Механика (5 ступеней)",
     "images/lancer.jpeg",
     "Проверенный временем городской седан. Дешев в обслуживании, запчасти есть везде."),
    ("Mercedes-Benz", "W140", 800000, 1996, 350000, 279, "Задний", "Автомат (5 ступеней)",
     "images/w140.webp",
     "Последний из настоящих «кабанов». Немецкий комфорт, тяжелый кузов и стальной характер."),
    ("BMW", "E36", 600000, 1995, 300000, 140, "Задний", "Механика (5 ступеней)",
     "images/e36.jpg",
     "Классический заднеприводный BMW. Хорошо управляется и отлично подходит для тюнинга."),
    ("BMW", "E60", 1100000, 2008, 230000, 218, "Задний", "Автомат (6 ступеней)",
     "images/e60.webp",
     "Бизнес-седан с узнаваемым дизайном. Динамичный мотор и комфорт на трассе."),
    ("Dodge", "Challenger", 3000000, 2016, 65000, 305, "Задний", "Автомат (8 ступеней)",
     "images/challenger.jpeg",
     "Американский маслкар с брутальным V6. Если хочется, чтобы на светофоре оборачивались."),
    ("Mercedes-Benz", "W220", 900000, 2002, 280000, 224, "Задний", "Автомат (5 ступеней)",
     "images/w220.webp",
     "Представительский седан с пневмоподвеской и тихим салоном."),
    ("Volkswagen", "Polo", 800000, 2018, 95000, 90, "Передний", "Автомат (6 ступеней)",
     "images/polo.jpg",
     "Аккуратный городской автомобиль. Малый расход топлива и легко парковать."),
    ("Audi", "A4 B8", 1250000, 2012, 190000, 170, "Полный", "Вариатор",
     "images/e60.webp",
     "Немецкий бизнес-класс с полным приводом quattro. Уверенно ведёт себя на скользкой дороге."),
    ("Kia", "Rio IV", 1050000, 2020, 60000, 123, "Передний", "Автомат (6 ступеней)",
     "images/polo.jpg",
     "Современный бюджетный седан. Экономичный мотор, гарантия и дешёвое обслуживание."),
]


def init_database():
    """Создаёт таблицы и наполняет каталог, если он пуст. Безопасна для повторного вызова."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.executescript(SCHEMA_SQL)

        cursor.execute("SELECT COUNT(*) AS total FROM cars")
        if cursor.fetchone()["total"] == 0:
            cursor.executemany(
                """
                INSERT INTO cars (
                    brand, model, price, year, mileage, power,
                    drive, transmission, image, description
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                SEED_CARS,
            )

        connection.commit()
    finally:
        connection.close()


def ensure_demo_user():
    """
    Создаёт демонстрационную учётную запись для проверки из README.

    Функция идемпотентна: если пользователь ``testuser`` уже есть, ничего не
    меняет. Пароль хешируется тем же способом, что и при регистрации, —
    открытого пароля в базе нет.
    """
    from .config import DEMO_EMAIL, DEMO_PASSWORD, DEMO_USERNAME
    from .security import hash_password

    with db_cursor() as cursor:
        cursor.execute("SELECT id FROM users WHERE username = ?", (DEMO_USERNAME,))
        if cursor.fetchone() is not None:
            return
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (DEMO_USERNAME, DEMO_EMAIL, hash_password(DEMO_PASSWORD)),
        )


# ----------------------------------------------------------
# Автомобили
# ----------------------------------------------------------

def row_to_car(row):
    """Преобразует строку БД в словарь для JSON-ответа."""
    return {
        "id": row["id"],
        "brand": row["brand"],
        "model": row["model"],
        "price": row["price"],
        "year": row["year"],
        "mileage": row["mileage"],
        "power": row["power"],
        "drive": row["drive"],
        "transmission": row["transmission"],
        "image": row["image"],
        "description": row["description"],
    }


def list_cars(brand=None, price_min=None, price_max=None,
              year_min=None, year_max=None, mileage_max=None):
    """
    Возвращает автомобили с необязательной фильтрацией.

    Каждое условие добавляется параметризованным фрагментом: значения идут
    в список ``params`` и передаются драйверу SQLite отдельно от текста
    запроса, поэтому склейки строк с пользовательским вводом нет.
    """
    sql = "SELECT * FROM cars WHERE 1 = 1"
    params = []

    if brand:
        sql += " AND LOWER(brand) LIKE ?"
        params.append("%" + brand.lower() + "%")
    if price_min is not None:
        sql += " AND price >= ?"
        params.append(price_min)
    if price_max is not None:
        sql += " AND price <= ?"
        params.append(price_max)
    if year_min is not None:
        sql += " AND year >= ?"
        params.append(year_min)
    if year_max is not None:
        sql += " AND year <= ?"
        params.append(year_max)
    if mileage_max is not None:
        sql += " AND mileage <= ?"
        params.append(mileage_max)

    sql += " ORDER BY id"

    with db_cursor() as cursor:
        cursor.execute(sql, params)
        return [row_to_car(row) for row in cursor.fetchall()]


def get_car(car_id):
    """Возвращает один автомобиль по id или None, если такого нет."""
    with db_cursor() as cursor:
        cursor.execute("SELECT * FROM cars WHERE id = ?", (car_id,))
        row = cursor.fetchone()
        return row_to_car(row) if row else None


# ----------------------------------------------------------
# Пользователи
# ----------------------------------------------------------

def row_to_user(row):
    """Публичные поля пользователя: без password_hash."""
    return {
        "id": row["id"],
        "username": row["username"],
        "email": row["email"],
        "created_at": row["created_at"],
    }


def get_user_by_id(user_id):
    with db_cursor() as cursor:
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return cursor.fetchone()


def get_user_by_login(login):
    """Ищет пользователя по логину или email (вход возможен по любому)."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (login, login),
        )
        return cursor.fetchone()


def username_or_email_taken(username, email):
    """Проверяет занятость логина и email перед регистрацией."""
    with db_cursor() as cursor:
        cursor.execute(
            "SELECT username, email FROM users WHERE username = ? OR email = ?",
            (username, email),
        )
        row = cursor.fetchone()
        if not row:
            return None
        if row["username"] == username:
            return "username"
        return "email"


def create_user(username, email, password_hash):
    """Создаёт пользователя и возвращает его публичные данные."""
    with db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (username, email, password_hash),
        )
        user_id = cursor.lastrowid
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        return row_to_user(cursor.fetchone())


# ----------------------------------------------------------
# Заявки (orders)
# ----------------------------------------------------------

def row_to_order(row):
    """Заявка вместе с автомобилем (JOIN по car_id)."""
    return {
        "id": row["id"],
        "car_id": row["car_id"],
        "comment": row["comment"],
        "status": row["status"],
        "created_at": row["created_at"],
        "car": {
            "id": row["car_id"],
            "brand": row["brand"],
            "model": row["model"],
            "price": row["price"],
            "year": row["year"],
            "mileage": row["mileage"],
            "power": row["power"],
            "drive": row["drive"],
            "transmission": row["transmission"],
            "image": row["image"],
            "description": row["description"],
        },
    }


ORDER_SELECT_SQL = """
    SELECT o.id, o.car_id, o.comment, o.status, o.created_at,
           c.brand, c.model, c.price, c.year, c.mileage, c.power,
           c.drive, c.transmission, c.image, c.description
    FROM orders AS o
    JOIN cars AS c ON c.id = o.car_id
"""


def create_order(user_id, car_id, comment):
    """Создаёт заявку пользователя на автомобиль."""
    with db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO orders (user_id, car_id, comment) VALUES (?, ?, ?)",
            (user_id, car_id, comment),
        )
        order_id = cursor.lastrowid
        cursor.execute(ORDER_SELECT_SQL + " WHERE o.id = ?", (order_id,))
        return row_to_order(cursor.fetchone())


def list_orders_for_user(user_id):
    """Все заявки конкретного пользователя, сначала новые."""
    with db_cursor() as cursor:
        cursor.execute(
            ORDER_SELECT_SQL + " WHERE o.user_id = ? ORDER BY o.id DESC",
            (user_id,),
        )
        return [row_to_order(row) for row in cursor.fetchall()]

