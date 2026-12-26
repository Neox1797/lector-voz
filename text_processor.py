"""Extracción y limpieza inteligente de texto para archivos PDF y TXT largos."""

import re
from collections import Counter
from typing import List
from urllib.parse import urlparse

import pymupdf


def _clean_text(raw: str) -> str:
    """Limpia saltos de línea artificiales, URLs largas y ruido común."""
    text = raw.replace("\r\n", "\n").replace("\r", "\n")
    # Unir palabras cortadas por guion al final de línea: "pal-\nabra" -> "palabra"
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text)
    # Acortar URLs largas para que la voz no deletree parámetros infinitos
    def _shorten_url(match: re.Match) -> str:
        url = match.group(0)
        try:
            host = urlparse(url).netloc.replace("www.", "")
            return f"enlace a {host}" if host else "enlace"
        except Exception:
            return "enlace"

    text = re.sub(r"https?://\S+", _shorten_url, text)
    return text


def _is_noise_line(line: str) -> bool:
    """Detecta líneas que no deben leerse (números de página, índices con puntos)."""
    s = line.strip()
    if not s:
        return True
    # Números de página sueltos o "Página 12" / "Page 12 of 50"
    if re.fullmatch(r"(?:p[aá]gina|page|p[aá]g\.?)?\s*\d{1,4}(?:\s*(?:de|of|/)\s*\d{1,4})?", s, re.I):
        return True
    # Líneas de índice con muchos puntos seguidos: "Capítulo 1 ....... 14"
    if re.search(r"\.{4,}\s*\d*\s*$", s):
        return True
    # Separadores decorativos (---, ===, ***)
    if re.fullmatch(r"[-_=*~•·\s]{3,}", s):
        return True
    return False


def _split_into_sentences(paragraph: str, max_chars: int = 220) -> List[str]:
    """Divide párrafos en fragmentos de 1-2 oraciones para lectura fluida y precisa."""
    if len(paragraph) <= max_chars:
        return [paragraph]

    sentences = re.split(r"(?<=[.!?…])\s+", paragraph)
    chunks: List[str] = []
    current = ""

    for sentence in sentences:
        s = sentence.strip()
        if not s:
            continue
        if len(current) + len(s) + 1 <= max_chars:
            current = f"{current} {s}".strip() if current else s
        else:
            if current:
                chunks.append(current)
            if len(s) > max_chars * 1.4:
                parts = re.split(r"(?<=[,;:])\s+", s)
                sub = ""
                for part in parts:
                    if len(sub) + len(part) + 1 <= max_chars:
                        sub = f"{sub} {part}".strip() if sub else part
                    else:
                        if sub:
                            chunks.append(sub)
                        sub = part
                if sub:
                    chunks.append(sub)
                current = ""
            else:
                current = s

    if current:
        chunks.append(current)

    return chunks


def _text_to_chunks(text: str) -> List[str]:
    """Convierte un bloque de texto en fragmentos limpios listos para leer."""
    cleaned = _clean_text(text)
    raw_paragraphs = re.split(r"\n\s*\n+", cleaned)
    result: List[str] = []

    for para in raw_paragraphs:
        lines = [ln.strip() for ln in para.split("\n") if not _is_noise_line(ln)]
        if not lines:
            continue
        joined = re.sub(r"\s{2,}", " ", " ".join(lines)).strip()
        if not joined:
            continue
        result.extend(_split_into_sentences(joined))

    return result


def extract_plain_text(text: str) -> dict:
    """Procesa texto plano pegado directamente."""
    sentences = _text_to_chunks(text)
    chunks = [
        {"index": i, "text": s, "page": 1}
        for i, s in enumerate(sentences)
    ]
    total_chars = sum(len(c["text"]) for c in chunks)
    return {
        "total_pages": 1,
        "total_chunks": len(chunks),
        "total_chars": total_chars,
        "chunks": chunks,
    }


def extract_txt(data: bytes) -> dict:
    """Extrae texto de un archivo .txt intentando varias codificaciones."""
    text = None
    for encoding in ("utf-8-sig", "utf-8", "latin-1", "cp1252"):
        try:
            text = data.decode(encoding)
            break
        except UnicodeDecodeError:
            continue

    if text is None:
        text = data.decode("utf-8", errors="replace")

    return extract_plain_text(text)


def _normalize_edge_line(line: str) -> str:
    """Normaliza encabezados/pies de página reemplazando dígitos para detectar repeticiones."""
    return re.sub(r"\d+", "#", line.strip().lower())


def extract_pdf(data: bytes) -> dict:
    """Extrae texto de un PDF limpiando encabezados/pies repetidos entre páginas."""
    doc = pymupdf.open(stream=data, filetype="pdf")
    total_pages = len(doc)
    raw_pages: List[str] = [doc[i].get_text("text") or "" for i in range(total_pages)]
    doc.close()

    # Detectar encabezados/pies repetidos si hay al menos 3 páginas
    repeated_edges = set()
    if total_pages >= 3:
        edge_counts: Counter = Counter()
        for page_text in raw_pages:
            lines = [ln.strip() for ln in page_text.splitlines() if ln.strip()]
            if not lines:
                continue
            candidates = {lines[0], lines[-1]}
            for cand in candidates:
                if len(cand) <= 90:
                    edge_counts[_normalize_edge_line(cand)] += 1

        threshold = max(3, int(total_pages * 0.4))
        repeated_edges = {k for k, count in edge_counts.items() if count >= threshold}

    chunks: List[dict] = []
    idx = 0

    for page_num, page_text in enumerate(raw_pages):
        if not page_text.strip():
            continue

        if repeated_edges:
            lines = page_text.splitlines()
            # Quitar primera o última línea no vacía si coincide con encabezado/pie repetido
            non_empty_idx = [i for i, ln in enumerate(lines) if ln.strip()]
            if non_empty_idx:
                first_i = non_empty_idx[0]
                if _normalize_edge_line(lines[first_i]) in repeated_edges:
                    lines[first_i] = ""
                last_i = non_empty_idx[-1]
                if _normalize_edge_line(lines[last_i]) in repeated_edges:
                    lines[last_i] = ""
            page_text = "\n".join(lines)

        sentences = _text_to_chunks(page_text)
        for s in sentences:
            chunks.append({
                "index": idx,
                "text": s,
                "page": page_num + 1,
            })
            idx += 1

    total_chars = sum(len(c["text"]) for c in chunks)
    return {
        "total_pages": total_pages,
        "total_chunks": len(chunks),
        "total_chars": total_chars,
        "chunks": chunks,
    }
