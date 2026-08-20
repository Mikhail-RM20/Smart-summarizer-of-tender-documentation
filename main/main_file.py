from contextlib import asynccontextmanager

from database import Base, engine
from fastapi import FastAPI
from routes import get_tenders_route
from sqlalchemy import text


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.execute(
            text("DROP TABLE IF EXISTS news_version, news CASCADE")
        )
        await conn.run_sync(Base.metadata.create_all)

    yield
    await engine.dispose()


app = FastAPI(lifespan=lifespan)

app.include_router(get_tenders_route)
