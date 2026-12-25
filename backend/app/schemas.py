"""
Pydantic-схемы запросов и ответов API.

Они же дают валидацию входа: FastAPI сам вернёт 422, если тело запроса
не соответствует схеме (пустой логин, пароль короче 6 символов и т.п.).
"""

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator  # pravka

from .security import PASSWORD_HASH_MAX_BYTES  # pravka


# ----------------------------------------------------------
# Учетные записи
# ----------------------------------------------------------

class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6)  # pravka

    @field_validator("username", "email", mode="before")  # pravka
    @classmethod  # pravka
    def normalize_register_fields(cls, value):  # pravka
        if isinstance(value, str):  # pravka
            return value.strip().lower()  # pravka
        return value  # pravka

    @field_validator("password")  # pravka
    @classmethod  # pravka
    def validate_password_bytes(cls, value):  # pravka
        if len(value.encode("utf-8")) > PASSWORD_HASH_MAX_BYTES:  # pravka
            raise ValueError(  # pravka
                f"Пароль не должен превышать {PASSWORD_HASH_MAX_BYTES} байт в UTF-8"  # pravka
            )  # pravka
        return value  # pravka


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1)  # pravka

    @field_validator("username", mode="before")  # pravka
    @classmethod  # pravka
    def normalize_login_username(cls, value):  # pravka
        if isinstance(value, str):  # pravka
            return value.strip().lower()  # pravka
        return value  # pravka

    @field_validator("password")  # pravka
    @classmethod  # pravka
    def validate_password_bytes(cls, value):  # pravka
        if len(value.encode("utf-8")) > PASSWORD_HASH_MAX_BYTES:  # pravka
            raise ValueError(  # pravka
                f"Пароль не должен превышать {PASSWORD_HASH_MAX_BYTES} байт в UTF-8"  # pravka
            )  # pravka
        return value  # pravka


class UserPublic(BaseModel):
    """Данные пользователя, которые можно отдавать клиенту (без хеша пароля)."""

    id: int
    username: str
    email: str
    created_at: str


class AuthResponse(BaseModel):
    token: str
    user: UserPublic


# ----------------------------------------------------------
# Автомобили
# ----------------------------------------------------------

class Car(BaseModel):
    id: int
    brand: str
    model: str
    price: int
    year: int
    mileage: int
    power: int
    drive: str
    transmission: str
    image: str
    description: str
    is_popular: bool = False  # pravka: признак популярной модели


# ----------------------------------------------------------
# Заявки (orders)
# ----------------------------------------------------------

class OrderCreateRequest(BaseModel):
    car_id: int = Field(gt=0)
    comment: str = Field(default="", max_length=500)


class OrderOut(BaseModel):
    id: int
    car_id: int
    comment: str
    status: str
    created_at: str
    car: Optional[Car] = None


class OrdersResponse(BaseModel):
    orders: List[OrderOut]


# ----------------------------------------------------------
# Форма обратной связи
# ----------------------------------------------------------

class ContactMessageRequest(BaseModel):  # pravka
    name: str = Field(min_length=2, max_length=100)  # pravka
    phone: str = Field(min_length=5, max_length=40)  # pravka
    message: str = Field(min_length=10, max_length=2000)  # pravka
