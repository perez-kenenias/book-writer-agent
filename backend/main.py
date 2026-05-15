import json
import os

from dotenv import load_dotenv

load_dotenv()

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from claude_agent import generate_book_outline, generate_chapter, generate_chapter_summary
from database import Base, engine, get_db
from exporter import export_to_docx, export_to_pdf, export_to_txt
from providers import get_provider
import models
import schemas

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Book Writer Agent", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def root():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


@app.get("/api/provider")
def provider_info():
    try:
        p = get_provider()
        return {"provider": p.name, "status": "ok"}
    except Exception as e:
        return {"provider": os.getenv("LLM_PROVIDER", "anthropic"), "status": "error", "detail": str(e)}


@app.get("/book/{book_id}")
def book_page(book_id: int):
    return FileResponse(os.path.join(FRONTEND_DIR, "book.html"))


# ── BOOKS ─────────────────────────────────────────────────────────────────────

@app.get("/api/books", response_model=list[schemas.BookOut])
def list_books(db: Session = Depends(get_db)):
    return db.query(models.Book).order_by(models.Book.created_at.desc()).all()


@app.post("/api/books", response_model=schemas.BookOut)
def create_book(book: schemas.BookCreate, db: Session = Depends(get_db)):
    db_book = models.Book(**book.model_dump())
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


@app.get("/api/books/{book_id}", response_model=schemas.BookOut)
def get_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    return book


@app.put("/api/books/{book_id}", response_model=schemas.BookOut)
def update_book(book_id: int, data: schemas.BookUpdate, db: Session = Depends(get_db)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    for k, v in data.model_dump().items():
        setattr(book, k, v)
    db.commit()
    db.refresh(book)
    return book


@app.delete("/api/books/{book_id}")
def delete_book(book_id: int, db: Session = Depends(get_db)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Libro no encontrado")
    db.delete(book)
    db.commit()
    return {"ok": True}


@app.get("/api/books/{book_id}/stats")
def book_stats(book_id: int, db: Session = Depends(get_db)):
    chapters = db.query(models.Chapter).filter(models.Chapter.book_id == book_id).all()
    total_words = sum(c.word_count for c in chapters)
    return {
        "total_chapters": len(chapters),
        "generated_chapters": sum(1 for c in chapters if c.content),
        "total_words": total_words,
        "estimated_pages": round(total_words / 250),
    }


# ── CHARACTERS ────────────────────────────────────────────────────────────────

@app.get("/api/books/{book_id}/characters", response_model=list[schemas.CharacterOut])
def list_characters(book_id: int, db: Session = Depends(get_db)):
    return db.query(models.Character).filter(models.Character.book_id == book_id).all()


@app.post("/api/books/{book_id}/characters", response_model=schemas.CharacterOut)
def add_character(book_id: int, char: schemas.CharacterCreate, db: Session = Depends(get_db)):
    db_char = models.Character(book_id=book_id, **char.model_dump())
    db.add(db_char)
    db.commit()
    db.refresh(db_char)
    return db_char


@app.put("/api/characters/{char_id}", response_model=schemas.CharacterOut)
def update_character(char_id: int, char: schemas.CharacterCreate, db: Session = Depends(get_db)):
    db_char = db.query(models.Character).filter(models.Character.id == char_id).first()
    if not db_char:
        raise HTTPException(status_code=404, detail="Personaje no encontrado")
    for k, v in char.model_dump().items():
        setattr(db_char, k, v)
    db.commit()
    db.refresh(db_char)
    return db_char


@app.delete("/api/characters/{char_id}")
def delete_character(char_id: int, db: Session = Depends(get_db)):
    db_char = db.query(models.Character).filter(models.Character.id == char_id).first()
    if not db_char:
        raise HTTPException(status_code=404, detail="Personaje no encontrado")
    db.delete(db_char)
    db.commit()
    return {"ok": True}


# ── CHAPTERS ──────────────────────────────────────────────────────────────────

@app.get("/api/books/{book_id}/chapters", response_model=list[schemas.ChapterOut])
def list_chapters(book_id: int, db: Session = Depends(get_db)):
    return (
        db.query(models.Chapter)
        .filter(models.Chapter.book_id == book_id)
        .order_by(models.Chapter.number)
        .all()
    )


@app.post("/api/books/{book_id}/chapters", response_model=schemas.ChapterOut)
def create_chapter(book_id: int, chapter: schemas.ChapterCreate, db: Session = Depends(get_db)):
    db_ch = models.Chapter(book_id=book_id, **chapter.model_dump())
    db.add(db_ch)
    db.commit()
    db.refresh(db_ch)
    return db_ch


@app.put("/api/chapters/{chapter_id}", response_model=schemas.ChapterOut)
def update_chapter(chapter_id: int, data: schemas.ChapterUpdate, db: Session = Depends(get_db)):
    ch = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Capítulo no encontrado")
    updates = data.model_dump(exclude_none=True)
    if "content" in updates:
        updates["word_count"] = len(updates["content"].split())
    for k, v in updates.items():
        setattr(ch, k, v)
    db.commit()
    db.refresh(ch)
    return ch


@app.delete("/api/chapters/{chapter_id}")
def delete_chapter(chapter_id: int, db: Session = Depends(get_db)):
    ch = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Capítulo no encontrado")
    db.delete(ch)
    db.commit()
    return {"ok": True}


@app.post("/api/chapters/{chapter_id}/generate", response_model=schemas.ChapterOut)
def generate_chapter_endpoint(
    chapter_id: int,
    req: schemas.GenerateRequest,
    db: Session = Depends(get_db),
):
    ch = db.query(models.Chapter).filter(models.Chapter.id == chapter_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Capítulo no encontrado")

    book = db.query(models.Book).filter(models.Book.id == ch.book_id).first()
    characters = db.query(models.Character).filter(models.Character.book_id == book.id).all()
    prev_chapters = (
        db.query(models.Chapter)
        .filter(models.Chapter.book_id == book.id, models.Chapter.number < ch.number, models.Chapter.content != "")
        .order_by(models.Chapter.number)
        .all()
    )

    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY no configurada en .env")

    try:
        content = generate_chapter(book, characters, prev_chapters, ch, req.word_target, req.instructions)
        summary = generate_chapter_summary(content, ch.number, ch.title)
        ch.content = content
        ch.summary = summary
        ch.word_count = len(content.split())
        ch.status = "generado"
        db.commit()
        db.refresh(ch)
        return ch
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── AI OUTLINE ────────────────────────────────────────────────────────────────

@app.post("/api/generate-outline")
def outline_endpoint(req: schemas.OutlineRequest):
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise HTTPException(status_code=500, detail="ANTHROPIC_API_KEY no configurada en .env")
    try:
        raw = generate_book_outline(req.idea, req.genre, req.chapters_count, req.language)
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Claude devolvió JSON inválido: {e}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── EXPORT ────────────────────────────────────────────────────────────────────

@app.get("/api/books/{book_id}/export/{fmt}")
def export_book(book_id: int, fmt: str, db: Session = Depends(get_db)):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Libro no encontrado")

    chapters = (
        db.query(models.Chapter)
        .filter(models.Chapter.book_id == book_id, models.Chapter.content != "")
        .order_by(models.Chapter.number)
        .all()
    )
    if not chapters:
        raise HTTPException(status_code=400, detail="No hay capítulos con contenido para exportar")

    try:
        if fmt == "docx":
            path = export_to_docx(book, chapters)
            media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif fmt == "pdf":
            path = export_to_pdf(book, chapters)
            media = "application/pdf"
        elif fmt == "txt":
            path = export_to_txt(book, chapters)
            media = "text/plain; charset=utf-8"
        else:
            raise HTTPException(status_code=400, detail="Formato debe ser docx, pdf o txt")

        return FileResponse(path, media_type=media, filename=os.path.basename(path))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
