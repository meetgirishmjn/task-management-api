from enum import Enum
from sqlalchemy import Column, Integer, String, DateTime, Text, Enum as SAEnum
from sqlalchemy.sql import func
from database import Base


class StatusEnum(str, Enum):
    submitted = "submitted"
    in_progress = "in-progress"
    cancelled = "cancelled"
    completed = "completed"


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    status = Column(
        SAEnum(StatusEnum, native_enum=False),
        nullable=False,
        default=StatusEnum.submitted,
        index=True,
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())

    class Config:
        from_attributes = True
