from typing import Annotated

from fastapi import FastAPI, HTTPException, Path, Query

from servicio import config, logica
from servicio.errores import registrar
from servicio.esquemas import (
    Consulta,
    Documento,
    ErrorRespuesta,
    ListaDocumentos,
    Respuesta,
)

app = FastAPI(
    title="Chatbot Evidencia",
    version="0.1.0",
    description=(
        "Responde sobre programas y políticas de prácticas pedagógicas inclusivas, "
        "citando los documentos que respaldan cada respuesta."
    ),
)
registrar(app)

ERRORES_ENTRADA = {422: {"model": ErrorRespuesta, "description": "Entrada invalida."}}
ERRORES_DOCUMENTO = {
    404: {"model": ErrorRespuesta, "description": "El documento no existe."},
    422: {"model": ErrorRespuesta, "description": "Identificador mal formado."},
}
ERRORES_CONSULTA = {
    **ERRORES_ENTRADA,
    503: {"model": ErrorRespuesta, "description": "El servicio no pudo responder (por ejemplo, sin clave o sin cuota)."},
}


@app.get("/salud", tags=["sistema"], summary="Comprobar el servicio")
def salud():
    return {"estado": "ok", "entorno": config.entorno(), "modelo": config.estado_modelo()}


@app.post(
    "/consultas",
    response_model=Respuesta,
    tags=["consultas"],
    summary="Consultar la evidencia",
    responses=ERRORES_CONSULTA,
)
def consultar(consulta: Consulta):
    """Devuelve la respuesta y los documentos que la respaldan (o dice que no hay información)."""
    resultado = logica.responder(consulta.pregunta, k=consulta.k)
    if resultado["estado"] == "error_servicio":
        raise HTTPException(status_code=503, detail=resultado["respuesta"])
    return Respuesta(
        trace_id=resultado["trace_id"],
        estado=resultado["estado"],
        respuesta=resultado["respuesta"],
        fuentes=resultado["fuentes"],
        huella_prompt=resultado["huella_prompt"],
        tiempos_ms=resultado["tiempos_ms"],
    )


@app.get(
    "/documentos",
    response_model=ListaDocumentos,
    tags=["documentos"],
    summary="Listar los documentos del corpus",
    responses=ERRORES_ENTRADA,
)
def listar_documentos(
    tema: Annotated[
        str | None,
        Query(max_length=100, description="Palabra para filtrar por título o contenido."),
    ] = None,
):
    """Lista los documentos indexados. Con `tema`, solo los que lo mencionan (lista vacía si ninguno)."""
    return ListaDocumentos(documentos=logica.listar_documentos(tema))


@app.get(
    "/documentos/{doc_id}",
    response_model=Documento,
    tags=["documentos"],
    summary="Consultar un documento por su id",
    responses=ERRORES_DOCUMENTO,
)
def consultar_documento(
    doc_id: Annotated[
        str,
        Path(pattern=r"^D\d{1,3}$", description="Identificador con formato D1, D2...", examples=["D1"]),
    ],
):
    """Devuelve el título y el texto de un documento del corpus."""
    documento = logica.obtener_documento(doc_id)
    if documento is None:
        raise HTTPException(status_code=404, detail=f"No se encontro el documento {doc_id}")
    return Documento(**documento)