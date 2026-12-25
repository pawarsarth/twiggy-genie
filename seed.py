import json
from sqlalchemy import insert, select, func
from app.database import Base, engine, SessionLocal
from app.models import Restaurant, Dish

def load(filename):
    with open(f"data/{filename}", encoding="utf-8") as f:
        return json.load(f)  # JSON becomes a list of dictionaries

Base.metadata.create_all(engine)

with SessionLocal() as db:  # opens a session, closes it automatically
    if db.scalar(select(func.count()).select_from(Restaurant)) == 0:
        db.execute(insert(Restaurant), load("restaurants.json"))
        dishes = load("dishes.json")
        for i in range(0, len(dishes), 500):  # 0, 500, 1000...
            db.execute(insert(Dish).values(dishes[i:i + 500]))  # 500 rows in one query
            print("Sent", min(i + 500, len(dishes)), "dishes")
        db.commit()  # save for real
        print("Data added")
    else:
        print("Data already there")

    print("Restaurants:", db.scalar(select(func.count()).select_from(Restaurant)))
    print("Dishes:", db.scalar(select(func.count()).select_from(Dish)))