import logging

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("servicio")

CODIGOS = {
    404: "no_encontrado",
    405: "metodo_no_permitido",
    503: "servicio_no_disponible",
}


def error(estado, codigo, mensaje, **extra):
    contenido = {"codigo": codigo, "mensaje": mensaje, **extra}
    return JSONResponse(status_code=estado, content=contenido)


async def error_http(request, exc):
    """404, 405, 503 y cualquier otro error HTTP lanzado a propósito."""
    codigo = CODIGOS.get(exc.status_code, f"http_{exc.status_code}")
    return error(exc.status_code, codigo, str(exc.detail))


async def entrada_invalida(request, exc):
    """422: indica qué campos fallaron, sin devolver el valor recibido (podría ser sensible)."""
    campos = []
    for e in exc.errors():
        partes = [p for p in e["loc"][1:] if isinstance(p, str)]
        campos.append({"campo": ".".join(partes) or "cuerpo", "problema": e["msg"]})
    return error(
        422,
        "entrada_invalida",
        "La peticion no cumple el formato esperado.",
        campos=campos,
    )


async def error_interno(request, exc):
    """500: el detalle queda solo en los registros del servidor; el cliente recibe un mensaje genérico."""
    logger.error(
        "error interno en %s %s: %s", request.method, request.url.path, type(exc).__name__
    )
    return error(500, "error_interno", "Ocurrio un error inesperado.")


def registrar(app):
    app.add_exception_handler(RequestValidationError, entrada_invalida)
    app.add_exception_handler(StarletteHTTPException, error_http)
    app.add_exception_handler(Exception, error_interno)