"""
Pydantic-схемы запросов и ответов API.

Они же дают валидацию входа: FastAPI сам вернёт 422, если тело запроса
не соответствует схеме (пустой логин, пароль короче 6 символов и т.п.).
"""

from typing import List, Optional

from pydantic import BaseModel, Field


# ----------------------------------------------------------
# Учетные записи
# ----------------------------------------------------------

class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    email: str = Field(min_length=5, max_length=120)
    password: str = Field(min_length=6, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=120)
    password: str = Field(min_length=1, max_length=128)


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
