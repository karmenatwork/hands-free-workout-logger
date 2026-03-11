from fastapi import FastAPI

from backend.app.api.router import api_router
from backend.app.core.config import settings
from backend.app.core.database import engine
from backend.app.models.base import Base
import backend.app.models.workout  # noqa: F401
import backend.app.models.workout_session  # noqa: F401
import backend.app.models.workout_set  # noqa: F401

app = FastAPI(title=settings.app_name)


@app.on_event("startup")
def on_startup() -> None:
    Base.metadata.create_all(bind=engine)


app.include_router(api_router, prefix=settings.api_prefix)
