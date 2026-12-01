from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

import models
from database import engine
from routers import login, user, record, wearable, action, support

models.Base.metadata.create_all(bind=engine)


def _migrate():
    """幂等补齐已有表缺失的列（create_all 不会给已存在的表加列）。"""
    with engine.connect() as conn:
        cols = [r[1] for r in conn.execute(text("PRAGMA table_info(records)"))]
        if "recorded_at" not in cols:
            conn.execute(text("ALTER TABLE records ADD COLUMN recorded_at DATETIME"))
        conn.commit()


_migrate()

app = FastAPI(title="照见后端")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(login.router)
app.include_router(user.router)
app.include_router(record.router)
app.include_router(wearable.router)
app.include_router(action.router)
app.include_router(support.router)