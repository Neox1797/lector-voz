#!/bin/bash
cd "$(dirname "$0")"
echo "Iniciando LectorVoz en http://127.0.0.1:8765 ..."
(sleep 1.5 && open "http://127.0.0.1:8765") &
./.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8765
