from providers import get_provider


def _build_system_prompt(book, characters, previous_chapters):
    char_text = ""
    for c in characters:
        char_text += f"\n- **{c.name}** ({c.role}): {c.description}"
        if c.personality:
            char_text += f" | Personalidad: {c.personality}"
        if c.backstory:
            char_text += f" | Historia: {c.backstory}"

    prev_text = ""
    for ch in previous_chapters:
        if ch.summary:
            prev_text += f"\n- Cap.{ch.number} '{ch.title}': {ch.summary}"

    return f"""Eres un escritor profesional. Escribe capítulos para este libro con coherencia absoluta.

LIBRO: {book.title}
GÉNERO: {book.genre}
IDIOMA: {book.language}
AUDIENCIA: {book.target_audience}

DESCRIPCIÓN: {book.description}

TRAMA: {book.plot_summary}

MUNDO/AMBIENTACIÓN: {book.world_building}

TEMAS: {book.themes}

ESTILO: {book.style if book.style else "Narrativa fluida y descriptiva con diálogos naturales."}

PERSONAJES:{char_text if char_text else " Sin personajes definidos."}

RESÚMENES CAPÍTULOS ANTERIORES:{prev_text if prev_text else " Ninguno (primer capítulo)."}

REGLAS:
- Mantén consistencia total con personajes, eventos y detalles ya establecidos
- No contradigas lo ocurrido en capítulos anteriores
- Diálogos naturales acordes a cada personalidad
- Escribe SOLO en {book.language}"""


def generate_chapter(book, characters, previous_chapters, chapter, word_target=2000, extra_instructions=""):
    provider = get_provider()
    system = _build_system_prompt(book, characters, previous_chapters)
    user = f"""Escribe el **Capítulo {chapter.number}: {chapter.title}**

QUÉ DEBE OCURRIR:
{chapter.premise if chapter.premise else "Continúa la historia de forma natural y coherente."}

EXTENSIÓN: aproximadamente {word_target} palabras

{f"INSTRUCCIONES ADICIONALES: {extra_instructions}" if extra_instructions else ""}

Comienza directamente con el texto del capítulo, sin preámbulos ni meta-comentarios."""

    return provider.generate(system=system, user=user, max_tokens=8192)


def generate_chapter_summary(content, number, title):
    provider = get_provider()
    return provider.generate(
        system="Eres un asistente que resume capítulos de libros de forma concisa.",
        user=f"Resume en máximo 120 palabras los eventos clave del Capítulo {number} '{title}'. Solo hechos, sin opiniones:\n\n{content[:5000]}",
        max_tokens=400,
    )


def generate_book_outline(idea, genre, chapters_count, language="Español"):
    provider = get_provider()
    result = provider.generate(
        system="Eres un escritor profesional experto en estructurar libros. Respondes SOLO con JSON válido, sin texto adicional, sin bloques de código markdown.",
        user=f"""Crea estructura completa para un libro. Responde SOLO con JSON válido.

IDEA: {idea}
GÉNERO: {genre}
IDIOMA: {language}
CAPÍTULOS: {chapters_count}

JSON requerido:
{{
  "title": "título del libro",
  "description": "descripción del libro (2-3 párrafos)",
  "genre": "{genre}",
  "language": "{language}",
  "plot_summary": "resumen completo de la trama",
  "themes": "temas principales",
  "world_building": "descripción del mundo y ambientación",
  "style": "estilo narrativo recomendado",
  "target_audience": "audiencia objetivo",
  "characters": [
    {{"name": "nombre", "role": "protagonista", "description": "descripción física", "personality": "personalidad", "backstory": "historia de fondo"}}
  ],
  "chapters": [
    {{"number": 1, "title": "título", "premise": "qué ocurre en detalle en este capítulo"}}
  ]
}}""",
        max_tokens=6000,
    )

    # Strip markdown code fences if model added them anyway
    text = result.strip()
    for prefix in ("```json", "```"):
        if text.startswith(prefix):
            text = text[len(prefix):]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()
