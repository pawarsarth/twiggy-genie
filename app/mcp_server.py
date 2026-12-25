from pydantic import BaseModel
from sqlalchemy import select
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.transport_security import TransportSecuritySettings
from . import services
from .database import SessionLocal
from .models import User

mcp = FastMCP("twiggy", stateless_http=True, json_response=True,
    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))

# Output shapes: these become the typed output schemas
class DishInfo(BaseModel):
    dish_id: str
    name: str
    restaurant_id: str
    restaurant: str
    price: int
    spice_level: int
    rating: float
    eta_minutes: int

class Menu(BaseModel):
    restaurant: str
    is_open: bool
    dishes: list[DishInfo]

class Item(BaseModel):
    dish_id: str
    name: str
    restaurant: str
    price: int
    quantity: int

class CartOut(BaseModel):
    items: list[Item]
    total: int
    eta_minutes: int
    over_budget: bool

class PreviewOut(CartOut):
    confirmation_id: str
    needs_extra_confirmation: bool

class OrderOut(BaseModel):
    order_id: int
    status: str
    items: list[Item]
    total: int
    eta_minutes: int

def find_user(db, header):
    token = header.removeprefix("Bearer ").strip()
    return db.scalar(select(User).where(User.token == token))

def run(ctx, function, *args, **kwargs):  # who is calling? then do the work
    header = ctx.request_context.request.headers.get("authorization", "")
    with SessionLocal() as db:
        return function(db, find_user(db, header), *args, **kwargs)

@mcp.tool()
def search_restaurants(ctx: Context, query: str = "", cuisine: str = "",
        veg_only: bool = False, max_price: int | None = None, min_rating: float = 0,
        max_eta: int | None = None, min_spice: int = 1,
        exclude_allergens: list[str] = []) -> list[DishInfo]:
    """Find safe dishes from open restaurants. query matches dish names. Use min_spice=3 for spicy."""
    return run(ctx, services.search, query, cuisine, veg_only, max_price,
               min_rating, max_eta, min_spice, exclude_allergens)

@mcp.tool()
def get_menu(ctx: Context, restaurant_id: str) -> Menu:
    """Dishes at one restaurant that are safe for this user."""
    return run(ctx, services.get_menu, restaurant_id)

@mcp.tool()
def add_to_cart(ctx: Context, dish_id: str, quantity: int = 1,
                exclude_allergens: list[str] = []) -> CartOut:
    """Add a dish. A negative quantity removes it. Pass allergens the user mentions."""
    return run(ctx, services.add_to_cart, dish_id, quantity, exclude_allergens)

@mcp.tool()
def view_cart(ctx: Context) -> CartOut:
    """Show the cart."""
    return run(ctx, services.view_cart)

@mcp.tool()
def preview_order(ctx: Context) -> PreviewOut:
    """Show the total and get a confirmation_id. Show this to the user before ordering."""
    return run(ctx, services.preview_order)

@mcp.tool()
def place_order(ctx: Context, confirmation_id: str,
                confirm_high_value: bool = False) -> OrderOut:
    """Order only after the user says yes. Above 2000 rupees, ask a second time."""
    return run(ctx, services.place_order, confirmation_id, confirm_high_value)

@mcp.tool()
def track_order(ctx: Context, order_id: int) -> OrderOut:
    """Current status of an order."""
    return run(ctx, services.track_order, order_id)

@mcp.tool()
def cancel_order(ctx: Context, order_id: int) -> OrderOut:
    """Cancel an order that is not yet out for delivery."""
    return run(ctx, services.cancel_order, order_id)