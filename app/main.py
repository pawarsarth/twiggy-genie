from fastapi import FastAPI
from .database import Base, engine
from .api import router
from . import models  # loads the table classes
from fastapi.responses import JSONResponse
from .guardrails import RuleError

Base.metadata.create_all(engine)  # creates missing tables
app = FastAPI(title="Twiggy Genie")

@app.get("/health")  # runs when someone visits /health
def health():
    return {"status": "ok"}


app.include_router(router)

@app.exception_handler(RuleError)
def rule_error(request, error):
    return JSONResponse({"error": str(error)}, status_code=400)