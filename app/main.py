from fastapi import FastAPI
from app.api.v1 import router as api_router

app = FastAPI(
    title="Notion CDN Backend",
    version="1.0.0",
)

app.include_router(api_router)
