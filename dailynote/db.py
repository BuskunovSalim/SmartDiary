# dailynote/db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from pathlib import Path

DATABASE_URL = "sqlite:///" + str(Path(__file__).parent.parent / "notes.db")

engine = create_engine(DATABASE_URL, echo=False, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

def init_db():
    """Создать все таблицы, если их ещё нет."""
    Base.metadata.create_all(bind=engine)

def get_session():
    """Контекстный менеджер для сессии."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()