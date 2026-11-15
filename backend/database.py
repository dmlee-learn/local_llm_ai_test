"""DB 세션 관리 (프로토타입: SQLite, 운영: PostgreSQL로 DATABASE_URL만 교체)."""
from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_URL

# SQLite는 체크스패인 스레드 접근을 허용해야 한다 (FastAPI sync endpoint)
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    """FastAPI 의존성 — 요청별 세션."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """모든 테이블 생성 (앱 기동 시 main에서 호출)."""
    Base.metadata.create_all(bind=engine)
