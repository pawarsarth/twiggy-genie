from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from .database import Base, engine, SessionLocal
from . import models
from .api import router
from .guardrails import RuleError
from .mcp_server import mcp, find_user
from fastapi.middleware.cors import CORSMiddleware
from .agent import router as agent_router


Base.metadata.create_all(engine)
mcp_app = mcp.streamable_http_app()

@asynccontextmanager
async def lifespan(app):  # starts MCP when the server starts
    async with mcp.session_manager.run():
        yield

app = FastAPI(title="Twiggy Genie", lifespan=lifespan)

@app.middleware("http")
async def protect_mcp(request, call_next):  # no valid token, no MCP
    if request.url.path.startswith("/mcp"):
        with SessionLocal() as db:
            if not find_user(db, request.headers.get("authorization", "")):
                return JSONResponse({"error": "Invalid token"}, status_code=401)
    return await call_next(request)

@app.exception_handler(RuleError)
def rule_error(request, error):
    return JSONResponse({"error": str(error)}, status_code=400)

@app.get("/health")
def health():
    return {"status": "ok"}

app.include_router(router)

app.add_middleware(CORSMiddleware, allow_origins=["*"],
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(agent_router)

app.mount("/", mcp_app)  # keep this last; it serves /mcp