import secrets
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, func
from .auth import get_db, hash_password, check_password, current_user
from .models import User, Restaurant

router = APIRouter(prefix="/api")

class Profile(BaseModel):  # FastAPI rejects data that doesn't match
    diet: Literal["veg", "jain", "eggetarian", "nonveg"]
    allergens: list[str] = []
    city: str
    budget: int = 500
    address: str = ""

class Signup(Profile):  # a profile plus login details
    email: str
    password: str

class Login(BaseModel):
    email: str
    password: str

def profile_values(db, data):
    # No map service, so the user's location is the average of the city's restaurants
    lat, lng = db.execute(
        select(func.avg(Restaurant.lat), func.avg(Restaurant.lng))
        .where(Restaurant.city == data.city)
    ).one()
    if lat is None:
        raise HTTPException(400, "We don't deliver in this city")
    return dict(diet=data.diet, allergens=[a.lower() for a in data.allergens],
                city=data.city, budget=data.budget, address=data.address,
                lat=lat, lng=lng)

def create_user(db, email, password, data):
    user = User(email=email, password_hash=hash_password(password),
                token=secrets.token_urlsafe(32), **profile_values(db, data))
    db.add(user)
    db.commit()
    return user

@router.post("/signup")
def signup(data: Signup, db=Depends(get_db)):
    if db.scalar(select(User).where(User.email == data.email)):
        raise HTTPException(400, "Email already registered")
    return {"token": create_user(db, data.email, data.password, data).token}

@router.post("/login")
def login(data: Login, db=Depends(get_db)):
    user = db.scalar(select(User).where(User.email == data.email))
    if not user or not check_password(data.password, user.password_hash):
        raise HTTPException(401, "Wrong email or password")
    return {"token": user.token}

@router.post("/eval/token")  # used by their automated tests
def eval_token(data: Profile, db=Depends(get_db)):
    email = f"eval-{secrets.token_hex(8)}@test.local"
    return {"token": create_user(db, email, secrets.token_hex(16), data).token}

@router.get("/profile")
def get_profile(user=Depends(current_user)):
    return {k: getattr(user, k) for k in
            ["email", "diet", "allergens", "city", "budget", "address"]}

@router.put("/profile")
def update_profile(data: Profile, user=Depends(current_user), db=Depends(get_db)):
    for key, value in profile_values(db, data).items():
        setattr(user, key, value)
    db.commit()
    return {"status": "saved"}




from . import services

@router.get("/search")
def search(query: str = "", cuisine: str = "", veg_only: bool = False,
           max_price: int | None = None, min_rating: float = 0,
           max_eta: int | None = None, min_spice: int = 1,
           user=Depends(current_user), db=Depends(get_db)):
    return services.search(db, user, query, cuisine, veg_only, max_price,
                           min_rating, max_eta, min_spice)

@router.get("/restaurants/{restaurant_id}/menu")
def menu(restaurant_id: str, user=Depends(current_user), db=Depends(get_db)):
    return services.get_menu(db, user, restaurant_id)

@router.get("/cart")
def cart(user=Depends(current_user), db=Depends(get_db)):
    return services.view_cart(db, user)

@router.post("/cart")
def add(dish_id: str, quantity: int = 1, user=Depends(current_user), db=Depends(get_db)):
    return services.add_to_cart(db, user, dish_id, quantity)

@router.post("/orders/preview")
def preview(user=Depends(current_user), db=Depends(get_db)):
    return services.preview_order(db, user)

@router.post("/orders")
def place(confirmation_id: str, confirm_high_value: bool = False,
          user=Depends(current_user), db=Depends(get_db)):
    return services.place_order(db, user, confirmation_id, confirm_high_value)

@router.get("/orders/{order_id}")
def track(order_id: int, user=Depends(current_user), db=Depends(get_db)):
    return services.track_order(db, user, order_id)

@router.post("/orders/{order_id}/cancel")
def cancel(order_id: int, user=Depends(current_user), db=Depends(get_db)):
    return services.cancel_order(db, user, order_id)