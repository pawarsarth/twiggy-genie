from fastapi import FastAPI
from .database import Base, engine
from . import models  # loads the table classes

Base.metadata.create_all(engine)  # creates missing tables
app = FastAPI(title="Twiggy Genie")

@app.get("/health")  # runs when someone visits /health
def health():
    return {"status": "ok"}