from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.api.v1.router import router as api_router
from app.config import settings
from app.pages.router import router as pages_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.include_router(api_router)
app.include_router(pages_router)  # страницы: /, /app, /privacy, /terms, /cookies, /pricing

app.mount("/static", StaticFiles(directory="static"), name="static")
