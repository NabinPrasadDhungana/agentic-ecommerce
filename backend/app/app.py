import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi_pagination import add_pagination

from app.agent.router_model import laya_router
from app.db import create_tables
from app.mcp_server import mcp_http_app, mcp_server
from app.routers.agent_router import agent_router
from app.routers.auth_router import router as auth_router
from app.routers.cart_router import cart_router
from app.routers.product_router import product_router
from app.routers.support_router import support_router

description = """
Agentic E-Commerce API

Capabilities:
* **Product Catalog & Discovery** (Database + AI Semantic/Filtered Search)
* **Cart & Order Management** (Database + AI Conversational Checkout)
* **Customer Support & Order Tracking**
* **Admin Inventory & Sales Analytics** (Role-Scoped AI Assistant)
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    laya_router.load()
    try:
        async with mcp_server.session_manager.run():
            yield
    finally:
        laya_router.release()


app = FastAPI(
    title="Agentic E-Commerce API",
    description=description,
    summary="AI-Powered E-Commerce Backend with LangGraph & FastAPI",
    contact={
        "name": "Nabin Prasad Dhungana",
    },
    root_path="/api",
    lifespan=lifespan,
)


def _cors_origins() -> list[str]:
    raw_origins = os.getenv("CORS_ORIGINS", "")
    origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
    if origins:
        return origins
    return [
        "http://localhost:3000",
        "http://localhost",
        "http://127.0.0.1:3000",
        "http://127.0.0.1",
    ]


app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(product_router)
app.include_router(cart_router)
app.include_router(support_router)
app.include_router(auth_router)
app.include_router(agent_router)
add_pagination(app)

create_tables()


@app.get("/")
async def root():
    return {"message": "Agentic E-Commerce API is running"}


@app.get("/health")
async def health():
    return {"status": "ok"}


app.mount("/", mcp_http_app, name="mcp")
