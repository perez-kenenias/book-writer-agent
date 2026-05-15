# Book Writer Agent

Agente de escritura de libros con IA configurable. Genera capítulos completos con coherencia narrativa entre sí, administra personajes y tramas, y exporta el libro terminado en múltiples formatos listos para publicar en cualquier plataforma.

Soporta **Claude, OpenAI, DeepSeek, Gemini y modelos locales via Ollama** — se cambia con una variable de entorno.

---

## Características

- **Multi-proveedor** — cambia entre Claude, GPT-4o, DeepSeek, Gemini o Llama local con una línea en `.env`
- **Coherencia entre capítulos** — el agente recibe resúmenes de capítulos anteriores como contexto antes de escribir el siguiente
- **Prompt caching** — (solo Anthropic) el contexto del libro se cachea, reduce costos hasta 90% en capítulos consecutivos
- **Base de datos local** — SQLite, sin configuración extra, portátil
- **Editor web** — interfaz oscura para gestionar libros, personajes, capítulos y editar el contenido generado
- **Generación de estructura con IA** — de una idea a título + trama + personajes + capítulos con premisas en 30 segundos
- **Exportación** — DOCX, PDF y TXT listos para subir a plataformas de publicación

---

## Arquitectura

```
┌─────────────────────────────────────────────────────┐
│                   Navegador Web                      │
│                                                     │
│   index.html              book.html                 │
│   (Biblioteca)            (Editor)                  │
│   - Lista libros          - Info del libro          │
│   - Crear manual          - Personajes              │
│   - Generar con IA        - Capítulos + generación  │
│   - Badge proveedor       - Exportar                │
└──────────────────────┬──────────────────────────────┘
                       │ HTTP / REST JSON
                       ▼
┌─────────────────────────────────────────────────────┐
│              FastAPI  (backend/main.py)              │
│                                                     │
│  GET  /api/provider              proveedor activo   │
│  CRUD /api/books                 libros             │
│  CRUD /api/characters            personajes         │
│  CRUD /api/chapters              capítulos          │
│  POST /api/chapters/:id/generate genera con IA      │
│  POST /api/generate-outline      estructura con IA  │
│  GET  /api/books/:id/export/:fmt descarga archivo   │
└────────┬─────────────────────────┬──────────────────┘
         │                         │
         ▼                         ▼
┌─────────────────┐    ┌───────────────────────────────────┐
│   SQLite DB     │    │   providers.py  (abstracción)     │
│   (books.db)    │    │                                   │
│                 │    │   LLM_PROVIDER=anthropic           │
│  books          │    │   ┌─────────────────────────────┐ │
│  characters     │    │   │ AnthropicProvider           │ │
│  chapters       │    │   │  - SDK nativo               │ │
└─────────────────┘    │   │  - Prompt caching activo    │ │
                       │   └─────────────────────────────┘ │
                       │                                   │
                       │   LLM_PROVIDER=openai|deepseek    │
                       │              |gemini|ollama       │
                       │   ┌─────────────────────────────┐ │
                       │   │ OpenAICompatibleProvider    │ │
                       │   │  - openai SDK               │ │
                       │   │  - base_url configurable    │ │
                       │   └─────────────────────────────┘ │
                       └───────────────────────────────────┘
                                        │
         ┌──────────────────────────────┘
         ▼
┌─────────────────────────────────────────────────────┐
│              Exportador  (exporter.py)               │
│                                                     │
│   .docx  →  python-docx  (Word, KDP, Smashwords)   │
│   .pdf   →  reportlab    (Lulu, Apple Books)        │
│   .txt   →  built-in     (texto plano)              │
└─────────────────────────────────────────────────────┘
```

### Cómo funciona el sistema de proveedores

`providers.py` define una clase base `BaseLLMProvider` con un único método `generate(system, user, max_tokens)`. Cada proveedor implementa ese método con su SDK correspondiente. La función `get_provider()` lee `LLM_PROVIDER` del `.env` y devuelve la instancia correcta.

```
.env: LLM_PROVIDER=deepseek
          │
          ▼
get_provider()  →  OpenAICompatibleProvider(
                     base_url="https://api.deepseek.com",
                     model="deepseek-chat"
                   )
```

DeepSeek, Gemini y Ollama usan el mismo `OpenAICompatibleProvider` — solo cambia la `base_url` y el `api_key`. No hay código duplicado.

### Flujo de generación de un capítulo

```
1. Usuario pulsa "✨ Generar capítulo"
        │
        ▼
2. API carga desde DB:
   - Datos del libro (título, género, estilo, trama, mundo)
   - Todos los personajes con descripción y personalidad
   - Resúmenes de capítulos anteriores (solo los ya generados)
        │
        ▼
3. claude_agent.py construye el system prompt con todo el contexto
   (Si proveedor=anthropic → se marca con cache_control: ephemeral)
        │
        ▼
4. providers.py llama al LLM activo con system + user prompt
        │
        ▼
5. LLM genera el capítulo (20–90 seg según modelo y longitud)
        │
        ▼
6. Se genera resumen automático del capítulo (misma llamada al LLM)
   → guardado en DB para contexto de capítulos futuros
        │
        ▼
7. Capítulo guardado: content, summary, word_count, status="generado"
```

---

## Estructura de archivos

```
book-writer-agent/
│
├── backend/
│   ├── main.py           FastAPI — todas las rutas y endpoints
│   ├── providers.py      Abstracción multi-LLM (Anthropic, OpenAI, DeepSeek, Gemini, Ollama)
│   ├── claude_agent.py   Lógica de generación (usa providers.py)
│   ├── models.py         Modelos SQLAlchemy (Book, Character, Chapter)
│   ├── schemas.py        Esquemas Pydantic para validación de API
│   ├── database.py       Configuración SQLAlchemy + SQLite
│   ├── exporter.py       Exportación a DOCX, PDF, TXT
│   ├── requirements.txt  Dependencias Python
│   └── .env              Variables de entorno (editar antes de iniciar)
│
├── frontend/
│   ├── index.html        Biblioteca — lista libros, crea nuevos, badge de proveedor activo
│   └── book.html         Editor — información, personajes, capítulos, exportar
│
├── exports/              Archivos generados (DOCX, PDF, TXT)
├── .env.example          Plantilla con todos los proveedores documentados
├── start.bat             Inicio rápido Windows (crea venv + instala + arranca)
└── start.sh              Inicio rápido Linux/Mac
```

---

## Modelos de datos

### Book (Libro)
| Campo | Descripción |
|-------|-------------|
| `title` | Título del libro |
| `description` | Descripción / sinopsis |
| `genre` | Género literario |
| `language` | Idioma de escritura |
| `target_audience` | Audiencia objetivo |
| `plot_summary` | Resumen completo de la trama (la IA lo usa como guía) |
| `world_building` | Descripción del mundo y ambientación |
| `themes` | Temas principales |
| `style` | Instrucciones de estilo para la IA (narrador, tono, ritmo, etc.) |

### Character (Personaje)
| Campo | Descripción |
|-------|-------------|
| `name` | Nombre |
| `role` | protagonista / antagonista / secundario / otro |
| `description` | Descripción física |
| `personality` | Personalidad y comportamiento |
| `backstory` | Historia de fondo y motivaciones |

### Chapter (Capítulo)
| Campo | Descripción |
|-------|-------------|
| `number` | Número de capítulo |
| `title` | Título del capítulo |
| `premise` | Qué debe ocurrir (guía para la IA) |
| `content` | Texto completo generado o escrito manualmente |
| `summary` | Resumen automático — la IA lo lee antes de escribir el siguiente capítulo |
| `word_count` | Conteo de palabras |
| `status` | `pendiente` / `generado` / `revisado` |

---

## Configuración de proveedores

Edita `backend/.env` y cambia `LLM_PROVIDER` al proveedor que quieras usar:

### Anthropic (Claude) — predeterminado

```env
LLM_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-api03-...
ANTHROPIC_MODEL=claude-sonnet-4-6
```

Obtener API key: [console.anthropic.com](https://console.anthropic.com)

Modelos disponibles: `claude-opus-4-7`, `claude-sonnet-4-6`, `claude-haiku-4-5-20251001`

> Único proveedor con **prompt caching** activo. El contexto del libro se reutiliza entre llamadas, reduciendo costos ~90% al generar capítulos consecutivos del mismo libro.

---

### OpenAI (GPT)

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o
```

Obtener API key: [platform.openai.com](https://platform.openai.com)

Modelos recomendados: `gpt-4o`, `gpt-4o-mini`, `gpt-4.1`

---

### DeepSeek

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=sk-...
DEEPSEEK_MODEL=deepseek-chat
```

Obtener API key: [platform.deepseek.com](https://platform.deepseek.com)

Modelos disponibles: `deepseek-chat`, `deepseek-reasoner`

> DeepSeek es significativamente más barato que GPT-4o y Claude con calidad comparable para texto narrativo.

---

### Gemini (Google)

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza...
GEMINI_MODEL=gemini-2.0-flash
```

Obtener API key: [aistudio.google.com](https://aistudio.google.com)

Modelos recomendados: `gemini-2.0-flash`, `gemini-2.0-pro`, `gemini-1.5-pro`

> Gemini 2.0 Flash tiene nivel gratuito generoso, útil para pruebas.

---

### Ollama (modelos locales, sin costo)

Requiere [Ollama](https://ollama.ai) instalado y corriendo localmente.

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434/v1
OLLAMA_MODEL=llama3.2
```

Descargar un modelo:
```bash
ollama pull llama3.2        # 2GB, rápido
ollama pull mistral         # 4GB, mejor calidad narrativa
ollama pull deepseek-r1     # razonamiento avanzado
```

> Sin costo de API. Requiere GPU para velocidad aceptable. Calidad inferior a los modelos cloud para narrativa larga.

---

## Inicio rápido

### Requisitos previos

- Python 3.10 o superior
- API key del proveedor elegido (o Ollama instalado para uso local)

### Windows

```bat
start.bat
```

### Linux / Mac

```bash
chmod +x start.sh
./start.sh
```

El script crea entorno virtual, instala dependencias e inicia el servidor en `http://localhost:8000`.

### Instalación manual

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

---

## Uso

### Crear un libro nuevo

**Manual:** `+ Nuevo libro` → título, género, idioma → completar detalles en el editor.

**Con IA (`✨ Generar con IA`):** describe tu idea con detalle. El LLM activo genera:
- Título, descripción, sinopsis
- Trama completa, temas, ambientación
- Lista de personajes con personalidades e historias de fondo
- Estructura completa de capítulos con premisas

Ejemplo de idea:
```
Una detective de los años 40 en Buenos Aires descubre que su ciudad
está controlada por una sociedad secreta de inmigrantes europeos que
llegaron después de la guerra con tecnología fuera de época. Debe
infiltrarse sin revelar su identidad mientras investiga el asesinato
de su mentor.
```

### Gestionar personajes

En la pestaña **Personajes**, define cada personaje antes de generar capítulos:
- Rol (protagonista, antagonista, secundario)
- Descripción física
- Personalidad y valores
- Historia de fondo y motivaciones

Cuanta más información, más consistente el comportamiento del personaje entre capítulos.

### Generar capítulos

En la pestaña **Capítulos**:

1. Rellena la **Premisa** — qué eventos, conflictos y resoluciones deben ocurrir
2. Elige extensión objetivo (1.000–5.000 palabras)
3. Agrega **Instrucciones adicionales** opcionales: _"termina con cliffhanger"_, _"más diálogo"_, _"narración en primera persona"_
4. Pulsa `✨ Generar capítulo`

El agente recibe automáticamente el contexto de todos los capítulos anteriores.

Una vez generado, puedes editar el contenido y marcarlo como "revisado".

### Exportar y publicar

En la pestaña **Exportar**, descarga el libro en:

| Formato | Plataformas compatibles |
|---------|------------------------|
| **DOCX** | Amazon KDP, Smashwords, Draft2Digital, Lulu |
| **PDF** | Lulu, Apple Books, Google Play Books, IngramSpark |
| **TXT** | Texto plano, conversión manual a otros formatos |

Solo se exportan capítulos con contenido generado.

---

## API REST

Swagger UI interactivo disponible en `http://localhost:8000/docs`.

```
GET    /api/provider                       Proveedor LLM activo y estado

GET    /api/books                          Lista todos los libros
POST   /api/books                          Crea un libro
GET    /api/books/{id}                     Obtiene un libro
PUT    /api/books/{id}                     Actualiza un libro
DELETE /api/books/{id}                     Elimina libro y contenido

GET    /api/books/{id}/stats               Estadísticas (palabras, páginas)
GET    /api/books/{id}/export/{fmt}        Descarga DOCX, PDF o TXT

GET    /api/books/{id}/characters          Lista personajes
POST   /api/books/{id}/characters          Añade personaje
PUT    /api/characters/{id}               Edita personaje
DELETE /api/characters/{id}               Elimina personaje

GET    /api/books/{id}/chapters            Lista capítulos
POST   /api/books/{id}/chapters            Crea capítulo
PUT    /api/chapters/{id}                 Edita capítulo
DELETE /api/chapters/{id}                 Elimina capítulo
POST   /api/chapters/{id}/generate        Genera contenido con IA

POST   /api/generate-outline              Genera estructura completa con IA
```

### Ejemplos

```bash
# Ver proveedor activo
curl http://localhost:8000/api/provider

# Generar capítulo
curl -X POST http://localhost:8000/api/chapters/5/generate \
  -H "Content-Type: application/json" \
  -d '{"word_target": 2000, "instructions": "Termina con cliffhanger"}'

# Generar estructura de libro
curl -X POST http://localhost:8000/api/generate-outline \
  -H "Content-Type: application/json" \
  -d '{
    "idea": "Un músico ciego descubre que puede ver el futuro cuando toca cierta melodía",
    "genre": "Thriller psicológico",
    "chapters_count": 15,
    "language": "Español"
  }'
```

---

## Comparativa de proveedores

| Proveedor | Calidad narrativa | Velocidad | Costo | Requiere internet |
|-----------|-----------------|-----------|-------|-------------------|
| Claude Sonnet | ★★★★★ | Media | ~$0.015/cap | Sí |
| GPT-4o | ★★★★★ | Media | ~$0.020/cap | Sí |
| DeepSeek Chat | ★★★★☆ | Rápida | ~$0.003/cap | Sí |
| Gemini 2.0 Flash | ★★★★☆ | Muy rápida | Gratis/bajo | Sí |
| Ollama (Llama3.2) | ★★★☆☆ | Lenta* | Gratis | No |

*Depende del hardware. GPU recomendada.

### Costos estimados — libro completo de 20 capítulos (2.000 palabras/cap)

| Proveedor | Costo estimado |
|-----------|----------------|
| Claude Sonnet (con cache) | $0.20–$0.40 |
| GPT-4o | $0.60–$1.00 |
| DeepSeek Chat | $0.05–$0.10 |
| Gemini 2.0 Flash | $0.01–$0.05 |
| Ollama | $0.00 |

---

## Dependencias

```
fastapi          Framework web API
uvicorn          Servidor ASGI
sqlalchemy       ORM para SQLite
anthropic        SDK de Anthropic (Claude)
openai           SDK compatible con OpenAI, DeepSeek, Gemini y Ollama
python-docx      Exportación a Word (.docx)
reportlab        Exportación a PDF
python-dotenv    Variables de entorno desde .env
pydantic         Validación de datos
aiofiles         Archivos estáticos async
```

---

## Solución de problemas

**`Provider 'X' no soportado`**
→ Verifica que `LLM_PROVIDER` en `.env` sea uno de: `anthropic`, `openai`, `deepseek`, `gemini`, `ollama`.

**`ANTHROPIC_API_KEY no está configurada`**
→ Agrega la API key del proveedor activo en `backend/.env`.

**Badge rojo en la interfaz**
→ El proveedor tiene error de configuración. Revisa la clave de API y el nombre del modelo en `.env`. Consulta `http://localhost:8000/api/provider` para ver el error exacto.

**`Error de módulo no encontrado`**
→ El entorno virtual no está activado. Corre `start.bat` / `start.sh` en lugar de `uvicorn` directamente.

**`No hay capítulos con contenido para exportar`**
→ Genera al menos un capítulo antes de exportar.

**La generación tarda mucho**
→ Normal para modelos cloud: 20–90 segundos según longitud. Con Ollama local sin GPU puede tardar varios minutos.

**Capítulos inconsistentes**
→ Define todos los personajes antes de generar y rellena bien la premisa de cada capítulo. Considera usar Claude o GPT-4o para narrativa larga — DeepSeek y Gemini Flash son mejores para capítulos cortos.

**JSON inválido al generar estructura**
→ Algunos modelos más pequeños (Ollama, Gemini Flash) a veces incluyen texto extra en el JSON. Reintenta o usa un modelo más capaz para la generación de estructura.
