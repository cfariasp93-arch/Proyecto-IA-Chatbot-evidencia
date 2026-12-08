from pydantic import BaseModel, ConfigDict, Field


class Consulta(BaseModel):
    # Quita los espacios del inicio y del final antes de validar.
    model_config = ConfigDict(str_strip_whitespace=True)

    pregunta: str = Field(
        description="Pregunta del usuario, en lenguaje natural.",
        examples=["¿Qué efecto tuvo la co-docencia en el programa Aula Abierta?"],
        min_length=3,
        max_length=500,  # evita preguntas gigantes (cuestan tokens)
    )
    k: int = Field(
        default=3,
        ge=1,
        le=5,
        description="Cuántos documentos recuperar para armar la respuesta.",
    )


class Respuesta(BaseModel):
    trace_id: str | None = Field(default=None, description="Identificador de la consulta en los logs.")
    estado: str = Field(description="respondida, sin_informacion o no_verificada.")
    respuesta: str = Field(description="Texto de la respuesta.")
    fuentes: list[str] = Field(description="Ids de los documentos citados (D1, D2...). Vacía si no hay.")
    huella_prompt: str | None = Field(default=None, description="Versión del prompt que generó la respuesta.")
    tiempos_ms: dict[str, float] = Field(default_factory=dict, description="Tiempo de cada etapa, en milisegundos.")


class DocumentoResumen(BaseModel):
    id: str = Field(description="Identificador del documento, por ejemplo D1.")
    titulo: str


class Documento(DocumentoResumen):
    texto: str = Field(description="Contenido del documento indexado.")


class ListaDocumentos(BaseModel):
    documentos: list[DocumentoResumen]


class ErrorRespuesta(BaseModel):
    codigo: str = Field(description="Etiqueta corta del error, por ejemplo no_encontrado.")
    mensaje: str = Field(description="Explicación legible, sin detalles internos.")