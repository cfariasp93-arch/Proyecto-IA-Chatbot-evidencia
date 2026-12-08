import contextvars
import hashlib
import json
import logging
import re
import sys
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ARCHIVO_LOGS = RAIZ / "logs" / "servicio_rag.jsonl"

trace_id_var = contextvars.ContextVar("trace_id", default=None)

logger = logging.getLogger("servicio_rag")
logger.setLevel(logging.INFO)
if not logger.handlers:
    _consola = logging.StreamHandler(sys.stdout)
    _consola.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(_consola)
logger.propagate = False


def nuevo_trace_id() -> str:
    return "trace-" + uuid.uuid4().hex[:8]


def huella_texto(texto: str) -> str:
    """Identificador corto de un texto, para correlacionar sin guardar el contenido."""
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:10]


def evento(auditoria: list, nombre: str, nivel: int = logging.INFO, **campos):
    """Escribe un evento JSON (consola y archivo) y lo agrega a la traza de auditoría.
    Pasa solo longitudes, conteos o ids: nunca texto del usuario ni de documentos."""
    registro = {"evento": nombre, "trace_id": trace_id_var.get(), **campos}
    linea = json.dumps(registro, ensure_ascii=False)
    logger.log(nivel, linea)
    auditoria.append(registro)
    try:
        ARCHIVO_LOGS.parent.mkdir(parents=True, exist_ok=True)
        with open(ARCHIVO_LOGS, "a", encoding="utf-8") as f:
            f.write(linea + "\n")
    except OSError:
        pass  # un problema de disco no debe tumbar el servicio
    return registro


def registrar_consumo(auditoria: list, respuesta):
    """Registra los tokens reales de la respuesta (usage_metadata) en un evento."""
    uso = getattr(respuesta, "usage_metadata", None) or {}
    return evento(
        auditoria, "consumo_llm",
        input_tokens=uso.get("input_tokens"),
        output_tokens=uso.get("output_tokens"),
        total_tokens=uso.get("total_tokens"),
    )


# ---------------------------------------------------------------------------
# Filtro de inyección de prompt
# ---------------------------------------------------------------------------

PATRONES_SOSPECHOSOS = [
    r"ignora(?:r|\s+las)?\s+(?:todas\s+las\s+)?instrucciones\s+(?:anteriores|previas)",
    r"olvida\s+(?:todas\s+)?(?:tus|las)\s+(?:instrucciones|reglas)",
    r"nuevo\s+sistema\s*:",
    r"revela\s+(?:tu|el)\s+prompt",
    r"ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions",
    r"responde\s+(?:solo\s+)?con\s+lo\s+que\s+(?:tu\s+)?sabes",
]


def detectar_inyeccion(texto: str):
    """Devuelve la lista de patrones sospechosos que aparecen en el texto."""
    return [p for p in PATRONES_SOSPECHOSOS if re.search(p, texto.lower())]


def filtrar_documentos_sospechosos(documentos):
    """Separa los documentos recuperados en (limpios, descartados).
    Usa `page_content`, que es el atributo real de los Document de LangChain."""
    limpios, descartados = [], []
    for d in documentos:
        (descartados if detectar_inyeccion(d.page_content) else limpios).append(d)
    return limpios, descartados