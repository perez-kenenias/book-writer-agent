from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class Book(Base):
    __tablename__ = "books"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    genre = Column(String(100), default="")
    style = Column(Text, default="")
    target_audience = Column(String(100), default="")
    plot_summary = Column(Text, default="")
    world_building = Column(Text, default="")
    themes = Column(Text, default="")
    language = Column(String(50), default="Español")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    chapters = relationship("Chapter", back_populates="book", order_by="Chapter.number", cascade="all, delete-orphan")
    characters = relationship("Character", back_populates="book", cascade="all, delete-orphan")


class Character(Base):
    __tablename__ = "characters"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"))
    name = Column(String(255), nullable=False)
    role = Column(String(100), default="secundario")
    description = Column(Text, default="")
    personality = Column(Text, default="")
    backstory = Column(Text, default="")

    book = relationship("Book", back_populates="characters")


class Chapter(Base):
    __tablename__ = "chapters"

    id = Column(Integer, primary_key=True, index=True)
    book_id = Column(Integer, ForeignKey("books.id", ondelete="CASCADE"))
    number = Column(Integer, nullable=False)
    title = Column(String(255), default="")
    premise = Column(Text, default="")
    content = Column(Text, default="")
    summary = Column(Text, default="")
    word_count = Column(Integer, default=0)
    status = Column(String(50), default="pendiente")
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    book = relationship("Book", back_populates="chapters")
