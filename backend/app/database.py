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
    description  TEXT NOT NULL,
    is_popular   INTEGER NOT NULL DEFAULT 0  -- pravka: признак «Популярная модель»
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

-- pravka: отозванные токены (выход из аккаунта на сервере)
CREATE TABLE IF NOT EXISTS revoked_tokens (  -- pravka
    token_hash TEXT PRIMARY KEY,  -- pravka
    revoked_at TEXT NOT NULL DEFAULT (datetime('now'))  -- pravka
);  -- pravka

-- pravka: сообщения из формы обратной связи
CREATE TABLE IF NOT EXISTS contact_messages (  -- pravka
    id         INTEGER PRIMARY KEY AUTOINCREMENT,  -- pravka
    name       TEXT NOT NULL,  -- pravka
    phone      TEXT NOT NULL,  -- pravka
    message    TEXT NOT NULL,  -- pravka
    created_at TEXT NOT NULL DEFAULT (datetime('now'))  -- pravka
);  -- pravka
"""

# 16 автомобилей — те же позиции, что в клиентском каталоге ПР 1-2.
# Данные осмысленные: реальные марки, модели и характеристики.
SEED_CARS = [
    ("Toyota", "Camry 3.5", 2500000, 2021, 45000, 249, "Передний", "Автомат (8 ступеней)",
     "images/camry.jpg",
     "Легендарный бизнес-седан. Мотор 3.5 литра, 249 лошадиных сил. Кожаный салон, "
     "вентиляция сидений и максимальная надежность.",
     1),  # pravka: популярная модель по умолчанию
    ("Toyota", "Land Cruiser 200", 4800000, 2019, 78000, 309, "Полный", "Автомат (6 ступеней)",
     "images/cruiser.jpg",
     "Настоящий рамный внедорожник. Турбодизель и полный привод не оставляют шансов бездорожью.",
     1),  # pravka: популярная модель по умолчанию
    ("Лада", "Семерка", 150000, 2012, 180000, 72, "Задний", "Механика (5 ступеней)",
     "images/semera.jpg",
     "Классика, которая не подводит. Простая в обслуживании и понятная каждому водителю.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Лада", "99", 200000, 2003, 240000, 93, "Передний", "Механика (5 ступеней)",
     "images/99.jpeg",
     "Бодрый переднеприводный седан. Отличный вариант для города и первых поездок.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Toyota", "Mark II", 1200000, 1998, 320000, 200, "Задний", "Автомат (4 ступени)",
     "images/mark 2.jpeg",
     "Легендарный японский заднеприводный седан. Турбомотор и комфортная подвеска.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Mitsubishi", "Galant 8 рестайлинг", 700000, 2006, 210000, 150, "Передний", "Автомат (4 ступени)",
     "images/galant.webp",
     "Надежный семейный седан с богатой комплектацией и плавным ходом.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Geely", "Monjaro", 3500000, 2023, 12000, 238, "Полный", "Автомат (8 ступеней)",
     "images/geele.jpeg",
     "Современный кроссовер с полным приводом, богатой электроникой и турбомотором.",
     1),  # pravka: популярная модель по умолчанию
    ("Mitsubishi", "Lancer 9", 500000, 2005, 260000, 98, "Передний", "Механика (5 ступеней)",
     "images/lancer.jpeg",
     "Проверенный временем городской седан. Дешев в обслуживании, запчасти есть везде.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Mercedes-Benz", "W140", 800000, 1996, 350000, 279, "Задний", "Автомат (5 ступеней)",
     "images/w140.webp",
     "Последний из настоящих «кабанов». Немецкий комфорт, тяжелый кузов и стальной характер.",
     1),  # pravka: популярная модель по умолчанию
    ("BMW", "E36", 600000, 1995, 300000, 140, "Задний", "Механика (5 ступеней)",
     "images/e36.jpg",
     "Классический заднеприводный BMW. Хорошо управляется и отлично подходит для тюнинга.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("BMW", "E60", 1100000, 2008, 230000, 218, "Задний", "Автомат (6 ступеней)",
     "images/e60.webp",
     "Бизнес-седан с узнаваемым дизайном. Динамичный мотор и комфорт на трассе.",
     1),  # pravka: популярная модель по умолчанию
    ("Dodge", "Challenger", 3000000, 2016, 65000, 305, "Задний", "Автомат (8 ступеней)",
     "images/challenger.jpeg",
     "Американский маслкар с брутальным V6. Если хочется, чтобы на светофоре оборачивались.",
     1),  # pravka: популярная модель по умолчанию
    ("Mercedes-Benz", "W220", 900000, 2002, 280000, 224, "Задний", "Автомат (5 ступеней)",
     "images/w220.webp",
     "Представительский седан с пневмоподвеской и тихим салоном.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Volkswagen", "Polo", 800000, 2018, 95000, 90, "Передний", "Автомат (6 ступеней)",
     "images/polo.jpg",
     "Аккуратный городской автомобиль. Малый расход топлива и легко парковать.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Audi", "A4 B8", 1250000, 2012, 190000, 170, "Полный", "Вариатор",
     "images/audi.jpeg",  # pravka
     "Немецкий бизнес-класс с полным приводом quattro. Уверенно ведёт себя на скользкой дороге.",
     0),  # pravka: не входит в блок «Популярные модели»
    ("Kia", "Rio IV", 1050000, 2020, 60000, 123, "Передний", "Автомат (6 ступеней)",
     "images/kiorio.jpeg",  # pravka
     "Современный бюджетный седан. Экономичный мотор, гарантия и дешёвое обслуживание.",
     0),  # pravka: не входит в блок «Популярные модели»
]


def init_database():
    """Создаёт таблицы и наполняет каталог, если он пуст. Безопасна для повторного вызова."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.executescript(SCHEMA_SQL)

        # pravka: безопасная миграция для уже существующей БД —
        # в старой таблице cars колонки is_popular может не быть
        cursor.execute("PRAGMA table_info(cars)")  # pravka
        car_columns = [column["name"] for column in cursor.fetchall()]  # pravka
        if "is_popular" not in car_columns:  # pravka
            cursor.execute(  # pravka
                "ALTER TABLE cars ADD COLUMN is_popular INTEGER NOT NULL DEFAULT 0"  # pravka
            )  # pravka

        cursor.execute("SELECT COUNT(*) AS total FROM cars")
        if cursor.fetchone()["total"] == 0:
            cursor.executemany(
                """
                INSERT INTO cars (
                    brand, model, price, year, mileage, power,
                    drive, transmission, image, description, is_popular
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                SEED_CARS,
            )

        # pravka: если ни одна машина ещё не отмечена популярной — расставляем флаги
        # (нужно и для БД, наполненной до появления колонки is_popular)
        cursor.execute("SELECT COUNT(*) AS total FROM cars WHERE is_popular = 1")  # pravka
        if cursor.fetchone()["total"] == 0:  # pravka
            POPULAR_CARS = [  # pravka
                ("Toyota", "Camry 3.5"),  # pravka
                ("Toyota", "Land Cruiser 200"),  # pravka
                ("Geely", "Monjaro"),  # pravka
                ("Mercedes-Benz", "W140"),  # pravka
                ("BMW", "E60"),  # pravka
                ("Dodge", "Challenger"),  # pravka
            ]  # pravka
            cursor.executemany(  # pravka
                "UPDATE cars SET is_popular = 1 WHERE brand = ? AND model = ?",  # pravka
                POPULAR_CARS,  # pravka
            )  # pravka

        # pravka: обновляем картинки и в уже существующей БД (после сидов)
        cursor.execute(  # pravka
            "UPDATE cars SET image = ? WHERE brand = ? AND model = ?",  # pravka
            ("images/audi.jpeg", "Audi", "A4 B8"),  # pravka
        )  # pravka
        cursor.execute(  # pravka
            "UPDATE cars SET image = ? WHERE brand = ? AND model = ?",  # pravka
            ("images/kiorio.jpeg", "Kia", "Rio IV"),  # pravka
        )  # pravka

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
        # pravka: сравниваем без учёта пробелов и регистра
        cursor.execute(  # pravka
            "SELECT id FROM users WHERE LOWER(TRIM(username)) = ?",  # pravka
            (normalize_identifier(DEMO_USERNAME),),  # pravka
        )  # pravka
        if cursor.fetchone() is not None:
            return
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            # pravka: нормализуем логин и email перед записью
            (  # pravka
                normalize_identifier(DEMO_USERNAME),  # pravka
                normalize_identifier(DEMO_EMAIL),  # pravka
                hash_password(DEMO_PASSWORD),  # pravka
            ),  # pravka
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
        "is_popular": bool(row["is_popular"]),  # pravka: признак популярной модели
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

def normalize_identifier(value):  # pravka
    """Нормализует логин/email: без пробелов по краям и без учёта регистра."""  # pravka
    return value.strip().lower()  # pravka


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
    normalized = normalize_identifier(login)  # pravka
    with db_cursor() as cursor:
        # pravka: LOWER(TRIM(...)) — корректно и со старыми записями в БД
        cursor.execute(  # pravka
            "SELECT * FROM users "  # pravka
            "WHERE LOWER(TRIM(username)) = ? OR LOWER(TRIM(email)) = ?",  # pravka
            (normalized, normalized),  # pravka
        )
        return cursor.fetchone()


def username_or_email_taken(username, email):
    """Проверяет занятость логина и email перед регистрацией."""
    normalized_username = normalize_identifier(username)  # pravka
    normalized_email = normalize_identifier(email)  # pravka
    with db_cursor() as cursor:
        # pravka: сравнение без учёта регистра и пробелов
        cursor.execute(  # pravka
            "SELECT username, email FROM users "  # pravka
            "WHERE LOWER(TRIM(username)) IN (?, ?) "  # pravka
            "OR LOWER(TRIM(email)) IN (?, ?)",  # pravka
            (  # pravka
                normalized_username,  # pravka
                normalized_email,  # pravka
                normalized_username,  # pravka
                normalized_email,  # pravka
            ),  # pravka
        )
        row = cursor.fetchone()
        if not row:
            return None
        # pravka: сравниваем нормализованные значения обеих записей
        if normalize_identifier(row["username"]) == normalized_username:  # pravka
            return "username"
        return "email"


def revoke_token(token_hash):  # pravka
    """Добавляет хеш токена в список отозванных (идемпотентно)."""  # pravka
    with db_cursor() as cursor:  # pravka
        cursor.execute(  # pravka
            "INSERT OR IGNORE INTO revoked_tokens (token_hash) VALUES (?)",  # pravka
            (token_hash,),  # pravka
        )  # pravka


def is_token_revoked(token_hash):  # pravka
    """Проверяет, отозван ли токен."""  # pravka
    with db_cursor() as cursor:  # pravka
        cursor.execute(  # pravka
            "SELECT 1 FROM revoked_tokens WHERE token_hash = ? LIMIT 1",  # pravka
            (token_hash,),  # pravka
        )  # pravka
        return cursor.fetchone() is not None  # pravka


def create_user(username, email, password_hash):
    """Создаёт пользователя и возвращает его публичные данные."""
    # pravka: логин и email храним без пробелов и в нижнем регистре
    normalized_username = normalize_identifier(username)  # pravka
    normalized_email = normalize_identifier(email)  # pravka
    with db_cursor() as cursor:
        cursor.execute(
            "INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)",
            (normalized_username, normalized_email, password_hash),  # pravka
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


def row_to_contact_message(row):  # pravka
    """Строка contact_messages -> словарь для JSON-ответа."""  # pravka
    return {  # pravka
        "id": row["id"],  # pravka
        "name": row["name"],  # pravka
        "phone": row["phone"],  # pravka
        "message": row["message"],  # pravka
        "created_at": row["created_at"],  # pravka
    }  # pravka


def create_contact_message(name, phone, message):  # pravka
    """Сохраняет сообщение формы обратной связи и возвращает созданную запись."""  # pravka
    with db_cursor() as cursor:  # pravka
        cursor.execute(  # pravka
            "INSERT INTO contact_messages (name, phone, message) VALUES (?, ?, ?)",  # pravka
            (name, phone, message),  # pravka
        )  # pravka
        message_id = cursor.lastrowid  # pravka
        cursor.execute(  # pravka
            "SELECT * FROM contact_messages WHERE id = ?",  # pravka
            (message_id,),  # pravka
        )  # pravka
        return row_to_contact_message(cursor.fetchone())  # pravka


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


def has_open_order(user_id, car_id):  # pravka
    """Проверяет, есть ли у пользователя открытая ('new') заявка на эту машину."""  # pravka
    with db_cursor() as cursor:  # pravka
        cursor.execute(  # pravka
            "SELECT 1 FROM orders "  # pravka
            "WHERE user_id = ? AND car_id = ? AND status = 'new' LIMIT 1",  # pravka
            (user_id, car_id),  # pravka
        )  # pravka
        return cursor.fetchone() is not None  # pravka


def cancel_order_for_user(order_id, user_id):  # pravka
    """Отменяет свою открытую заявку и возвращает её; None — если отменять нечего."""  # pravka
    with db_cursor() as cursor:  # pravka
        cursor.execute(  # pravka
            "UPDATE orders SET status = 'cancelled' "  # pravka
            "WHERE id = ? AND user_id = ? AND status = 'new'",  # pravka
            (order_id, user_id),  # pravka
        )  # pravka
        if cursor.rowcount == 0:  # pravka
            return None  # pravka: заявки нет, она чужая или уже закрыта
        cursor.execute(  # pravka
            ORDER_SELECT_SQL + " WHERE o.id = ?",  # pravka
            (order_id,),  # pravka
        )  # pravka
        row = cursor.fetchone()  # pravka
        return row_to_order(row) if row else None  # pravka

