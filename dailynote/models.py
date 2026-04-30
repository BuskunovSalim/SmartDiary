# dailynote/models.py
from sqlalchemy import Column, Integer, String, DateTime, func
from .db import Base

class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    content = Column(String, nullable=False)
    tags = Column(String, default="")            # теги через запятую
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    def __repr__(self):
        return f"<Note(id={self.id}, tags='{self.tags}')>"