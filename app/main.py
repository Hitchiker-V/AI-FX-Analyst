from contextlib import asynccontextmanager
from fastapi import FastAPI
from pydantic import BaseModel

from app.config import settings
from app.database import engine, Base
import app.models
from app.routers import rates, orders, users, analyst, admin
from app.tasks.background import start_background_tasks

# Create tables
Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting up FX Analyst API...")
    await start_background_tasks()
    yield
    # Shutdown
    print("Shutting down FX Analyst API...")

app = FastAPI(title="FX AI Analyst API", lifespan=lifespan)

app.include_router(rates.router)
app.include_router(orders.router)
app.include_router(users.router)
app.include_router(analyst.router)
app.include_router(admin.router)

@app.get("/health")
def health_check():
    return {"status": "ok", "db": settings.database_url}
