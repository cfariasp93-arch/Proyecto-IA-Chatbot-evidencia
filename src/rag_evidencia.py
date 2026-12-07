import argparse
import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_core.messages import AIMessage

from src.instrucciones_evidencia import INSTRUCCIONES

load_dotenv()

RAIZ = Path(__file__).resolve().parent.parent

# Mismo modelo que elegiste en docs/documento_decision_arquitectura.md.
MODELO_CHAT = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")
MODELO_EMBEDDINGS = os.getenv("GEMINI_EMBEDDINGS", "models/gemini-embedding-001")

# vectorstore/ y vectorstore_simulado/ van en .gitignore: son contenido regenerable.
CARPETA_INDICE = RAIZ / "vectorstore"
CARPETA_INDICE_SIMULADO = RAIZ / "vectorstore_simulado"
COLECCION = "evidencia"
DIMENSION_SIMULADA = 768

# Tarifas del documento de decisión (gemini-3.1-flash-lite, nivel de pago estándar,
# consultadas el 31 de octubre de 2026). Vuelve a revisarlas antes de citar un costo.
TARIFA_ENTRADA_USD_POR_MILLON = 0.25
TARIFA_SALIDA_USD_POR_MILLON = 1.50

# Corpus de práctica: los mismos tres documentos ficticios de evaluacion_modelos.py.
CORPUS = [
    {
        "id": "D1",
        "titulo": "Evaluación del programa 'Aula Abierta' (Chile, 2021) [ficticio]",
        "texto": (
            "El programa instaló co-docencia entre profesor regular y profesor "
            "especialista en 45 escuelas básicas. Con un diseño cuasi-experimental, "
            "tras dos años se observó un aumento de 0,18 desviaciones estándar en "
            "lectura en estudiantes con necesidades educativas especiales. No hubo "
            "efecto significativo en matemática. Los mejores resultados se dieron en "
            "escuelas donde la pareja docente tuvo al menos 2 horas semanales de "
            "planificación conjunta."
        ),
    },
    {
        "id": "D2",
        "titulo": "Revisión sistemática sobre Diseño Universal para el Aprendizaje, DUA (2022) [ficticio]",
        "texto": (
            "Revisión de 23 estudios en educación básica. El efecto promedio sobre la "
            "participación en clase fue positivo (0,25 desviaciones estándar). La "
            "evidencia sobre logros de aprendizaje a largo plazo es limitada. La mayoría "
            "de los estudios se realizó en países de ingresos altos. Los programas que "
            "incluyeron al menos 40 horas de capacitación docente mostraron mayores efectos."
        ),
    },
    {
        "id": "D3",
        "titulo": "Informe del programa 'Tutores Pares' (Colombia, 2020) [ficticio]",
        "texto": (
            "Tutoría entre pares evaluada con un ensayo controlado aleatorizado en 30 "
            "colegios rurales. La comprensión lectora mejoró 0,12 desviaciones estándar. "
            "El ausentismo de estudiantes con discapacidad bajó 10%. El costo fue de "
            "USD 35 por estudiante al año."
        ),
    },
]


# ---------------------------------------------------------------------------
# Utilidades de tokens y costo
# ---------------------------------------------------------------------------

def aprox_tokens(texto: str) -> int:
    """Aproximación habitual: ~4 caracteres por token. Solo para estimar (o para
    el modo simulado): el costo real usa el conteo que devuelve la API."""
    return len(texto) // 4


def calcular_costo_usd(tokens_entrada: int, tokens_salida: int) -> float:
    """Costo en USD de una llamada. Los tokens de razonamiento se cobran como
    salida (lo descubriste en docs/documento_decision_arquitectura.md)."""
    return (
        tokens_entrada * TARIFA_ENTRADA_USD_POR_MILLON
        + tokens_salida * TARIFA_SALIDA_USD_POR_MILLON
    ) / 1_000_000


# ---------------------------------------------------------------------------
# Embeddings y modelo (reales o simulados)
# ---------------------------------------------------------------------------

def obtener_clave() -> str:
    clave = os.getenv("GEMINI_API_KEY")
    if not clave:
        raise ValueError(
            "Falta GEMINI_API_KEY en el archivo .env (copia .env.example a .env). "
            "Si solo quieres probar el código, agrega --simulado."
        )
    return clave


def crear_embeddings(simulado: bool = False):
    if simulado:
        from langchain_core.embeddings import DeterministicFakeEmbedding

        return DeterministicFakeEmbedding(size=DIMENSION_SIMULADA)
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    return GoogleGenerativeAIEmbeddings(model=MODELO_EMBEDDINGS, api_key=obtener_clave())


class ModeloSimulado:
    """Modelo de prueba: responde con el primer documento del contexto y devuelve
    usage_metadata aproximado. Sirve para comprobar el código sin gastar cuota."""

    nombre = "simulado"

    def invoke(self, prompt: str) -> AIMessage:
        _, _, seccion = prompt.partition("DOCUMENTOS DISPONIBLES:")
        seccion, _, _ = seccion.partition("PREGUNTA DEL USUARIO:")
        ids = re.findall(r"\[(D\d+)\]", seccion)
        if ids:
            cuerpo = {
                "estado": "respondida",
                "respuesta": f"Respuesta simulada basada en el documento [{ids[0]}].",
                "fuentes": [ids[0]],
            }
        else:
            cuerpo = {
                "estado": "sin_informacion",
                "respuesta": "No tengo esa información en los documentos disponibles.",
                "fuentes": [],
            }
        texto = json.dumps(cuerpo, ensure_ascii=False)
        entrada, salida = aprox_tokens(prompt), aprox_tokens(texto)
        return AIMessage(
            content=texto,
            usage_metadata={
                "input_tokens": entrada,
                "output_tokens": salida,
                "total_tokens": entrada + salida,
            },
        )


def crear_modelo(simulado: bool = False):
    if simulado:
        return ModeloSimulado()
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
        model=MODELO_CHAT,
        api_key=obtener_clave(),
        temperature=0,
        timeout=30,
        max_retries=1,
    )


def texto_de(respuesta) -> str:
    """El contenido de un AIMessage puede ser un str o una lista de bloques
    (con razonamiento incluido): devuelve solo el texto."""
    contenido = respuesta.content
    if isinstance(contenido, str):
        return contenido
    return "".join(
        bloque.get("text", "")
        for bloque in contenido
        if isinstance(bloque, dict) and bloque.get("type") == "text"
    )


# ---------------------------------------------------------------------------
# Indexación y recuperación
# ---------------------------------------------------------------------------

def carpeta_indice(simulado: bool = False) -> Path:
    return CARPETA_INDICE_SIMULADO if simulado else CARPETA_INDICE


def cargar_vectorstore(embeddings, carpeta):
    from langchain_chroma import Chroma

    return Chroma(
        collection_name=COLECCION,
        embedding_function=embeddings,
        persist_directory=str(carpeta),
    )


def indexar_corpus(embeddings, carpeta, corpus=None):
    """Indexa el corpus en Chroma con ids explícitos. Es idempotente: solo calcula
    embeddings de los documentos que todavía no están en el índice (no gasta
    cuota cada vez que corres el script)."""
    corpus = corpus or CORPUS
    vectorstore = cargar_vectorstore(embeddings, carpeta)
    existentes = set(vectorstore.get(ids=[d["id"] for d in corpus])["ids"])
    nuevos = [d for d in corpus if d["id"] not in existentes]
    if nuevos:
        vectorstore.add_documents(
            documents=[
                Document(
                    page_content=d["texto"],
                    metadata={"fuente": d["id"], "titulo": d["titulo"]},
                )
                for d in nuevos
            ],
            ids=[d["id"] for d in nuevos],
        )
    return vectorstore, len(nuevos)


def actualizar_documento(vectorstore, id_documento: str, titulo: str, texto: str):
    """Actualización incremental del índice (Bloque 25): agrega un documento nuevo o
    reemplaza uno existente con el mismo id, sin tocar ni recalcular los demás.
    Devuelve "agregado" o "reemplazado"."""
    existia = bool(vectorstore.get(ids=[id_documento])["ids"])
    if existia:
        vectorstore.delete(ids=[id_documento])
    vectorstore.add_documents(
        documents=[Document(page_content=texto, metadata={"fuente": id_documento, "titulo": titulo})],
        ids=[id_documento],
    )
    return "reemplazado" if existia else "agregado"


def eliminar_documento(vectorstore, id_documento: str) -> bool:
    """Quita un documento del índice por su id. Devuelve False si no estaba."""
    if not vectorstore.get(ids=[id_documento])["ids"]:
        return False
    vectorstore.delete(ids=[id_documento])
    return True


def formatear_contexto(docs):
    """Contexto con tus ids de documento y mapa de citas {id: titulo}."""
    bloques, citas = [], {}
    for doc in docs:
        fuente = doc.metadata.get("fuente", "desconocida")
        titulo = doc.metadata.get("titulo", "")
        bloques.append(f"[{fuente}] {titulo}\n{doc.page_content}")
        citas[fuente] = titulo
    return "\n\n".join(bloques), citas


def construir_prompt(pregunta: str, docs, instrucciones: str = INSTRUCCIONES) -> str:
    """Misma estructura de evaluacion_modelos.construir_prompt, pero con los
    documentos recuperados (no los tres siempre)."""
    contexto, _ = formatear_contexto(docs)
    return (
        f"{instrucciones}\n\nDOCUMENTOS DISPONIBLES:\n{contexto}"
        f"\n\nPREGUNTA DEL USUARIO:\n{pregunta}"
    )


def parsear_respuesta(texto: str):
    """Devuelve el JSON de la respuesta, o None si no es un JSON válido."""
    limpio = re.sub(r"^```(?:json)?|```$", "", texto.strip(), flags=re.MULTILINE).strip()
    try:
        datos = json.loads(limpio)
    except json.JSONDecodeError:
        return None
    return datos if isinstance(datos, dict) else None


def cita_es_valida(datos, ids_recuperados) -> bool:
    """Una respuesta 'respondida' debe citar al menos una fuente, y todas las que
    cite deben haber sido recuperadas. Una 'sin_informacion' no debe citar nada."""
    if not datos:
        return False
    fuentes = datos.get("fuentes") or []
    if datos.get("estado") == "sin_informacion":
        return not fuentes
    return bool(fuentes) and set(fuentes) <= set(ids_recuperados)


def main():
    parser = argparse.ArgumentParser(description="Indexa el corpus de Chatbot Evidencia.")
    parser.add_argument("--indexar", action="store_true", help="indexa el corpus (idempotente)")
    parser.add_argument("--simulado", action="store_true", help="embeddings de prueba, sin API key")
    parser.add_argument("--actualizar", metavar="ID", help="agrega o reemplaza un documento por id (requiere --titulo y --texto)")
    parser.add_argument("--titulo")
    parser.add_argument("--texto")
    args = parser.parse_args()
    if args.actualizar:
        if not (args.titulo and args.texto):
            raise SystemExit("--actualizar necesita --titulo y --texto")
        try:
            vs, _ = indexar_corpus(crear_embeddings(args.simulado), carpeta_indice(args.simulado))
            print(f"{args.actualizar}: {actualizar_documento(vs, args.actualizar, args.titulo, args.texto)}")
        except ValueError as error:
            raise SystemExit(f"No se pudo actualizar: {error}")
        return
    if not args.indexar:
        parser.print_help()
        return
    carpeta = carpeta_indice(args.simulado)
    try:
        vectorstore, agregados = indexar_corpus(crear_embeddings(args.simulado), carpeta)
    except ValueError as error:
        raise SystemExit(f"No se pudo indexar: {error}")
    total = vectorstore._collection.count()
    print(f"Índice en {carpeta.name}/: {total} chunks ({agregados} nuevos en esta corrida)")


if __name__ == "__main__":
    main()