from datetime import datetime
from sqlalchemy import JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    token: Mapped[str] = mapped_column(unique=True)
    diet: Mapped[str]
    allergens: Mapped[list] = mapped_column(JSON, default=list)
    city: Mapped[str]
    address: Mapped[str] = mapped_column(default="")
    lat: Mapped[float]
    lng: Mapped[float]
    budget: Mapped[int] = mapped_column(default=500)

class Restaurant(Base):
    __tablename__ = "restaurants"
    id: Mapped[str] = mapped_column(primary_key=True)
    name: Mapped[str]
    city: Mapped[str]
    cuisine: Mapped[str]
    description: Mapped[str]
    lat: Mapped[float]
    lng: Mapped[float]
    rating: Mapped[float]
    open_hours: Mapped[str]
    is_open: Mapped[bool]
    price_band: Mapped[int]

class Dish(Base):
    __tablename__ = "dishes"
    id: Mapped[str] = mapped_column(primary_key=True)
    restaurant_id: Mapped[str] = mapped_column(ForeignKey("restaurants.id"))
    name: Mapped[str]
    veg_type: Mapped[str]
    jain_friendly: Mapped[bool]
    spice_level: Mapped[int]
    allergens: Mapped[list] = mapped_column(JSON)
    price: Mapped[int]
    prep_minutes: Mapped[int]
    rating: Mapped[float]

class Cart(Base):
    __tablename__ = "carts"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    extra_allergens: Mapped[list] = mapped_column(JSON, default=list)

class CartItem(Base):
    __tablename__ = "cart_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    dish_id: Mapped[str] = mapped_column(ForeignKey("dishes.id"))
    quantity: Mapped[int]

class Preview(Base):
    __tablename__ = "previews"
    id: Mapped[str] = mapped_column(primary_key=True)  # confirmation id
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    snapshot: Mapped[dict] = mapped_column(JSON)
    expires_at: Mapped[datetime]
    used: Mapped[bool] = mapped_column(default=False)

class Order(Base):
    __tablename__ = "orders"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    items: Mapped[list] = mapped_column(JSON)
    total: Mapped[int]
    eta_minutes: Mapped[int]
    cancelled: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now())