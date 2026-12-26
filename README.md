# LectorVoz

Aplicación web local para leer archivos **PDF** y **TXT** largos con voces neuronales descargables (100% offline una vez descargadas).

## Cómo iniciar

Haz doble clic en `iniciar.command` o ejecuta en terminal:

```bash
cd /Users/ar-1180/Proyects/lector-voz
./.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765
```

Luego abre `http://127.0.0.1:8765` en tu navegador.
