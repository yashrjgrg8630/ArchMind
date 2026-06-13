"""Sample FastAPI application for parser testing.

This fixture represents a typical Python FastAPI service with:
- FastAPI framework
- SQLAlchemy database connection
- httpx for HTTP calls
- Standard library imports (should be excluded from ExternalDep)
"""

import os
import json
import logging
from datetime import datetime

from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
import httpx
import redis
from pydantic import BaseModel

app = FastAPI(title="NoticeBoard API", version="1.0.0")

# Database setup
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./notices.db")
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Redis cache
cache = redis.Redis(host="localhost", port=6379, db=0)


class Notice(Base):
    __tablename__ = "notices"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True)
    content = Column(String)


class NoticeCreate(BaseModel):
    title: str
    content: str


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/api/notices")
async def list_notices(db: Session = Depends(get_db)):
    return db.query(Notice).all()


@app.post("/api/notices")
async def create_notice(notice: NoticeCreate, db: Session = Depends(get_db)):
    db_notice = Notice(**notice.dict())
    db.add(db_notice)
    db.commit()
    return db_notice


@app.get("/api/external-data")
async def fetch_external():
    async with httpx.AsyncClient() as client:
        response = await client.get("https://api.example.com/data")
        return response.json()
