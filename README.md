# 🎧 LectorVoz

Aplicación web local para leer y escuchar documentos **PDF**, **TXT** o texto pegado como un audiolibro, con resaltado en vivo y soporte híbrido de voces neuronales (**Edge TTS** online y **Piper TTS** 100% offline).

---

## ✨ Características principales

- **Carga flexible de contenido:** sube archivos `.pdf` o `.txt` (arrastrando o desde el selector) o pega texto directamente con título opcional.
- **Limpieza inteligente de texto:** elimina números de página, índices con puntos suspensivos, separadores decorativos, une palabras cortadas por guion al final de línea y acorta URLs largas para una lectura natural.
- **Motor de voz híbrido:**
  - **Edge TTS (Online):** voces neuronales en Español (MX, ES, AR) e Inglés (US) listas sin descarga previa (formato MP3).
  - **Piper TTS (Offline):** voces neuronales descargables desde Hugging Face (Español e Inglés) que funcionan 100% sin conexión una vez descargadas (formato WAV).
- **Control de reproducción:** ajuste de velocidad de lectura (`0.5x` a `2.5x`) y seguimiento por fragmentos/oraciones.
- **Exportación de audio:** descarga un rango seleccionado de párrafos en `.mp3` (Edge TTS) o `.wav` (Piper TTS).

---

## 🛠️ Tecnologías

- **Backend:** Python, FastAPI, Uvicorn, Pydantic
- **Procesamiento de PDF/Texto:** PyMuPDF (`pymupdf`)
- **Síntesis de voz (TTS):** `edge-tts` y `piper-tts`
- **Frontend:** HTML5, CSS3 y JavaScript vanilla

---

## 📂 Estructura del proyecto

```text
lector-voz/
├── app.py               # Servidor FastAPI y endpoints (/api/upload, /api/text, /api/tts, /api/export, /api/voices)
├── text_processor.py    # Extracción, limpieza y segmentación de PDF/TXT/texto
├── tts_manager.py       # Catálogo de voces, descarga de modelos Piper y síntesis de audio
├── static/              # Interfaz web (index.html, style.css, app.js)
├── voices/              # Carpeta donde se almacenan los modelos .onnx descargados (ignorada en Git)
├── requirements.txt     # Dependencias de Python
└── iniciar.command      # Lanzador rápido para macOS
```

---

## 🚀 Instalación y uso local

### Requisitos previos
- Python 3.10 o superior

### 1. Clonar e instalar dependencias
```bash
git clone https://github.com/Neox1797/lector-voz.git
cd lector-voz

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Iniciar la aplicación

**Opción A — En macOS (doble clic):**
Haz doble clic en `iniciar.command` desde Finder.

**Opción B — Desde la terminal:**
```bash
./.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765
```

Luego abre `http://127.0.0.1:8765` en tu navegador.
