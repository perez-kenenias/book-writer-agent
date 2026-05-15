from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class CharacterCreate(BaseModel):
    name: str
    role: str = "secundario"
    description: str = ""
    personality: str = ""
    backstory: str = ""


class CharacterOut(CharacterCreate):
    id: int
    book_id: int

    class Config:
        from_attributes = True


class BookCreate(BaseModel):
    title: str
    description: str = ""
    genre: str = ""
    style: str = ""
    target_audience: str = ""
    plot_summary: str = ""
    world_building: str = ""
    themes: str = ""
    language: str = "Español"


class BookUpdate(BookCreate):
    pass


class BookOut(BookCreate):
    id: int
    created_at: datetime
    updated_at: datetime
    characters: List[CharacterOut] = []

    class Config:
        from_attributes = True


class ChapterCreate(BaseModel):
    number: int
    title: str = ""
    premise: str = ""


class ChapterUpdate(BaseModel):
    title: Optional[str] = None
    premise: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    status: Optional[str] = None


class ChapterOut(BaseModel):
    id: int
    book_id: int
    number: int
    title: str
    premise: str
    content: str
    summary: str
    word_count: int
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class GenerateRequest(BaseModel):
    word_target: int = 2000
    instructions: str = ""


class OutlineRequest(BaseModel):
    idea: str
    genre: str = ""
    chapters_count: int = 10
    language: str = "Español"
