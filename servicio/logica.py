import unicodedata

from servicio import config


def _normalizar(texto):
    sin_tildes = unicodedata.normalize("NFD", texto)
    return "".join(c for c in sin_tildes if unicodedata.category(c) != "Mn").lower()


def responder(pregunta, k=3):
    """Importa el flujo al usarlo, para que /salud y /documentos no carguen el modelo."""
    from src.servicio_rag import responder as flujo_rag

    return flujo_rag(pregunta, k=k, simulado=config.simulado())


def listar_documentos(tema=None):
    from src.rag_evidencia import CORPUS

    documentos = CORPUS
    if tema:
        buscado = _normalizar(tema)
        documentos = [
            d for d in CORPUS if buscado in _normalizar(d["titulo"] + " " + d["texto"])
        ]
    return [{"id": d["id"], "titulo": d["titulo"]} for d in documentos]


def obtener_documento(doc_id):
    from src.rag_evidencia import CORPUS

    for d in CORPUS:
        if d["id"] == doc_id:
            return {"id": d["id"], "titulo": d["titulo"], "texto": d["texto"]}
    return None