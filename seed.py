import json
from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert
from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish

def load(filename):
    with open(f"data/{filename}", encoding="utf-8") as f:
        return json.load(f)

def save(table, rows):
    for i in range(0, len(rows), 200):
        with SessionLocal() as db:
            query = insert(table).values(rows[i:i + 200])
            db.execute(query.on_conflict_do_nothing())  # skip ids already saved
            db.commit()  # keep this batch even if a later one fails
        print(table.__tablename__, min(i + 200, len(rows)), "of", len(rows), flush=True)

Base.metadata.create_all(engine)
save(Restaurant, load("restaurants.json"))
save(Dish, load("dishes.json"))

with SessionLocal() as db:
    print("Restaurants:", db.scalar(select(func.count()).select_from(Restaurant)))
    print("Dishes:", db.scalar(select(func.count()).select_from(Dish)))