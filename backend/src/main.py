from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routers.cases import router as cases_router
from src.api.routers.kb import router as kb_router
from src.core.config import get_settings


app = FastAPI(title="Pasofirme API", version="0.1.0")
settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(kb_router)
app.include_router(cases_router)


@app.get("/health")
def healthcheck() -> dict[str, str]:
    return {"status": "ok"}