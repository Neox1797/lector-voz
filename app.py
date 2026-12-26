"""Servidor web local para LectorVoz (PDF/TXT a voz offline)."""

import uuid
from pathlib import Path
from typing import Dict

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from text_processor import extract_pdf, extract_plain_text, extract_txt
from tts_manager import (
    download_voice,
    list_voices,
    synthesize_audio_async,
    synthesize_chunks_async,
)

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="LectorVoz", version="1.0.0")

# Almacén en memoria de documentos cargados en la sesión actual
DOCUMENTS: Dict[str, dict] = {}


class TTSRequest(BaseModel):
    text: str
    voice_id: str
    speed: float = 1.0


class TextPasteRequest(BaseModel):
    text: str
    title: str = "Texto pegado"


class ExportRequest(BaseModel):
    doc_id: str
    start_index: int
    end_index: int
    voice_id: str
    speed: float = 1.0


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


@app.post("/api/upload")
async def upload_document(file: UploadFile = File(...)):
    filename = file.filename or "documento"
    ext = Path(filename).suffix.lower()
    if ext not in (".pdf", ".txt"):
        raise HTTPException(
            status_code=400,
            detail="Formato no compatible. Sube un archivo .pdf o .txt.",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="El archivo está vacío.")

    try:
        parsed = extract_pdf(data) if ext == ".pdf" else extract_txt(data)
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Error al procesar el archivo: {exc}"
        ) from exc

    if parsed["total_chunks"] == 0:
        raise HTTPException(
            status_code=400,
            detail="No se encontró texto legible en el archivo (¿es un PDF escaneado como imagen?).",
        )

    doc_id = str(uuid.uuid4())
    DOCUMENTS[doc_id] = {
        "doc_id": doc_id,
        "filename": filename,
        "size": len(data),
        **parsed,
    }

    return DOCUMENTS[doc_id]


@app.post("/api/text")
def upload_pasted_text(req: TextPasteRequest):
    if not req.text or not req.text.strip():
        raise HTTPException(status_code=400, detail="El texto está vacío.")

    parsed = extract_plain_text(req.text)
    if parsed["total_chunks"] == 0:
        raise HTTPException(
            status_code=400,
            detail="No se encontró texto legible para procesar.",
        )

    doc_id = str(uuid.uuid4())
    title = (req.title or "Texto pegado").strip() or "Texto pegado"
    DOCUMENTS[doc_id] = {
        "doc_id": doc_id,
        "filename": title,
        "size": len(req.text.encode("utf-8")),
        **parsed,
    }
    return DOCUMENTS[doc_id]


@app.get("/api/voices")
def get_voices():
    return {"voices": list_voices()}


@app.post("/api/voices/{voice_id}/download")
def api_download_voice(voice_id: str):
    try:
        result = download_voice(voice_id)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500, detail=f"Error al descargar la voz: {exc}"
        ) from exc


@app.post("/api/tts")
async def api_tts(req: TTSRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Texto vacío.")
    try:
        audio_bytes, media_type = await synthesize_audio_async(
            req.text, req.voice_id, req.speed
        )
        return Response(content=audio_bytes, media_type=media_type)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al generar audio: {exc}") from exc


@app.post("/api/export")
async def api_export(req: ExportRequest):
    doc = DOCUMENTS.get(req.doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Documento no encontrado.")

    chunks = doc["chunks"]
    start = max(0, req.start_index)
    end = min(len(chunks) - 1, req.end_index)
    if start > end:
        raise HTTPException(status_code=400, detail="Rango de párrafos inválido.")

    texts = [c["text"] for c in chunks[start : end + 1]]
    try:
        audio_bytes, media_type, ext = await synthesize_chunks_async(
            texts, req.voice_id, req.speed
        )
        safe_name = Path(doc["filename"]).stem.replace(" ", "_")
        headers = {
            "Content-Disposition": f'attachment; filename="{safe_name}_p{start+1}-{end+1}.{ext}"'
        }
        return Response(content=audio_bytes, media_type=media_type, headers=headers)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Error al exportar audio: {exc}") from exc


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
