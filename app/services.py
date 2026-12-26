import math, os, secrets
from datetime import datetime, timedelta, timezone
from sqlalchemy import select
from .models import Restaurant, Dish, Cart, CartItem, Preview, Order
from .guardrails import RuleError, problem

SPEED = float(os.getenv("SIM_SPEED", "5"))  # demo clock runs 5x faster

def now():
    return datetime.now(timezone.utc).replace(tzinfo=None)

def travel_minutes(user, r):  # straight-line distance, 3 minutes per km
    dx = (r.lng - user.lng) * 111 * math.cos(math.radians(user.lat))
    dy = (r.lat - user.lat) * 111
    return math.ceil(math.hypot(dx, dy) * 3)

def dish_info(user, d, r):  # note: no restaurant description, ever
    return {"dish_id": d.id, "name": d.name, "restaurant_id": r.id,
            "restaurant": r.name, "price": d.price, "spice_level": d.spice_level,
            "rating": d.rating, "eta_minutes": d.prep_minutes + travel_minutes(user, r)}
DESSERTS = ["gulab jamun", "rasmalai", "fruit custard", "chocolate brownie", "peanut chikki"]

def search(db, user, query="", cuisine="", veg_only=False, max_price=None,
           min_rating=0, max_eta=None, min_spice=1, exclude_allergens=()):
    dessert = "dessert" in f"{query} {cuisine}".lower()
    if dessert:
        query = cuisine = ""  # nothing else on this line

    rows = db.execute(
        select(Dish, Restaurant).join(Restaurant, Dish.restaurant_id == Restaurant.id)
        .where(Restaurant.city == user.city, Restaurant.is_open)
    ).all()
    results = []
    for d, r in rows:
        info = dish_info(user, d, r)
        if (problem(user, d, exclude_allergens)
                or (dessert and not any(n in d.name.lower() for n in DESSERTS))
                or query.lower() not in f"{d.name} {r.name}".lower()
                or cuisine.lower() not in r.cuisine.lower()
                or (veg_only and d.veg_type != "veg")
                or (max_price is not None and d.price > max_price)
                or r.rating < min_rating or d.spice_level < min_spice
                or (max_eta is not None and info["eta_minutes"] > max_eta)):
            continue  # skip this dish
        results.append(info)
    results.sort(key=lambda x: (-x["rating"], x["eta_minutes"]))
    return results[:5]

def get_menu(db, user, restaurant_id):
    r = db.get(Restaurant, restaurant_id)
    if not r:
        raise RuleError("Restaurant not found")
    dishes = db.scalars(select(Dish).where(Dish.restaurant_id == r.id)).all()
    return {"restaurant": r.name, "is_open": r.is_open,
            "dishes": [dish_info(user, d, r) for d in dishes if not problem(user, d)]}

def cart_rows(db, user):
    return db.execute(
        select(CartItem, Dish).join(Dish, CartItem.dish_id == Dish.id)
        .where(CartItem.user_id == user.id).order_by(CartItem.id)
    ).all()

def get_cart(db, user):
    cart = db.get(Cart, user.id)
    if not cart:
        cart = Cart(user_id=user.id, extra_allergens=[])
        db.add(cart)
    return cart

def view_cart(db, user):
    items, total, eta = [], 0, 0
    for item, d in cart_rows(db, user):
        r = db.get(Restaurant, d.restaurant_id)
        items.append({"dish_id": d.id, "name": d.name, "restaurant": r.name,
                      "price": d.price, "quantity": item.quantity})
        total += d.price * item.quantity
        eta = max(eta, d.prep_minutes + travel_minutes(user, r))
    return {"items": items, "total": total, "eta_minutes": eta,
            "over_budget": total > user.budget}

def add_to_cart(db, user, dish_id, quantity=1, exclude_allergens=()):
    """A negative quantity removes items."""
    dish = db.get(Dish, dish_id)
    if not dish:
        raise RuleError("Dish not found")
    cart = get_cart(db, user)
    extra = list(set(cart.extra_allergens) | set(exclude_allergens))
    rows = cart_rows(db, user)
    item = next((i for i, d in rows if d.id == dish_id), None)

    if quantity > 0:
        r = db.get(Restaurant, dish.restaurant_id)
        if not r.is_open:
            raise RuleError("Restaurant is closed")
        if r.city != user.city:
            raise RuleError("Restaurant does not deliver to your city")
        if problem(user, dish, extra):
            raise RuleError(problem(user, dish, extra))
        if any(d.restaurant_id != r.id for _, d in rows):
            raise RuleError("Cart has another restaurant's items. Remove them first")

    cart.extra_allergens = extra
    if item:
        item.quantity += quantity
        if item.quantity <= 0:
            db.delete(item)
    elif quantity > 0:
        db.add(CartItem(user_id=user.id, dish_id=dish_id, quantity=quantity))
    db.commit()
    return view_cart(db, user)

def check_cart(db, user):  # re-check everything before money is involved
    rows = cart_rows(db, user)
    if not rows:
        raise RuleError("Cart is empty")
    cart = get_cart(db, user)
    for _, d in rows:
        r = db.get(Restaurant, d.restaurant_id)
        if not r.is_open or r.city != user.city:
            raise RuleError(f"{r.name} cannot take this order")
        if problem(user, d, cart.extra_allergens):
            raise RuleError(problem(user, d, cart.extra_allergens))
    return view_cart(db, user)

def preview_order(db, user):
    snapshot = check_cart(db, user)
    preview = Preview(id=secrets.token_urlsafe(8), user_id=user.id,
                      snapshot=snapshot, expires_at=now() + timedelta(minutes=5))
    db.add(preview)
    db.commit()
    return {"confirmation_id": preview.id, **snapshot,
            "needs_extra_confirmation": snapshot["total"] > 2000}

def place_order(db, user, confirmation_id, confirm_high_value=False):
    p = db.get(Preview, confirmation_id, with_for_update=True)  # lock: no double orders
    if not p or p.user_id != user.id or p.used or p.expires_at < now():
        raise RuleError("Invalid or expired confirmation id. Preview again")
    cart = check_cart(db, user)
    if cart != p.snapshot:
        raise RuleError("Cart changed. Preview again")
    if cart["total"] > 2000 and not confirm_high_value:
        raise RuleError("Total is above ₹2000. Ask the user to confirm again")
    order = Order(user_id=user.id, items=cart["items"], total=cart["total"],
                  eta_minutes=cart["eta_minutes"], created_at=now())
    db.add(order)
    p.used = True
    for item, _ in cart_rows(db, user):
        db.delete(item)
    get_cart(db, user).extra_allergens = []
    db.commit()
    return track_order(db, user, order.id)

def find_order(db, user, order_id):
    order = db.get(Order, order_id)
    if not order or order.user_id != user.id:
        raise RuleError("Order not found")
    return order

def track_order(db, user, order_id):  # status comes from time passed
    o = find_order(db, user, order_id)
    done = (now() - o.created_at).total_seconds() / 60 * SPEED / o.eta_minutes
    if o.cancelled:
        status = "CANCELLED"
    elif done < 0.05:
        status = "PLACED"
    elif done < 0.15:
        status = "ACCEPTED"
    elif done < 0.6:
        status = "PREPARING"
    elif done < 1:
        status = "OUT_FOR_DELIVERY"
    else:
        status = "DELIVERED"
    return {"order_id": o.id, "status": status, "items": o.items,
            "total": o.total, "eta_minutes": o.eta_minutes}

def cancel_order(db, user, order_id):
    if track_order(db, user, order_id)["status"] not in ["PLACED", "ACCEPTED", "PREPARING"]:
        raise RuleError("This order can no longer be cancelled")
    find_order(db, user, order_id).cancelled = True
    db.commit()
    return track_order(db, user, order_id)