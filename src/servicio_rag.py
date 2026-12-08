import argparse
import json
import logging
import sys

from src.grafo_supervision import crear_app, esta_pausado, iniciar, resolver
from src.instrucciones_evidencia import INSTRUCCIONES, casos
from src.observabilidad import (
    evento, filtrar_documentos_sospechosos, nuevo_trace_id, registrar_consumo, trace_id_var,
)
from src.rag_evidencia import (
    MODELO_CHAT, carpeta_indice, cargar_vectorstore, cita_es_valida, construir_prompt,
    crear_embeddings, crear_modelo, indexar_corpus, parsear_respuesta, texto_de,
)
from src.registro_prompts import ARCHIVO_REGISTRO, RegistroDePrompts, construir_v2, huella_prompt

SIN_CONTEXTO = "No tengo información suficiente y verificada para responder esto."
NO_VERIFICADA = "No pude entregar una respuesta con una fuente verificable. Intenta reformular la pregunta."
ERROR_SERVICIO = "El servicio tuvo un problema técnico y no pudo responder. Intenta de nuevo."


def cargar_indice(embeddings, carpeta):
    """Abre el índice persistido; solo indexa lo que falta (no se reconstruye en cada corrida)."""
    vectorstore, nuevos = indexar_corpus(embeddings, carpeta)
    return vectorstore, ("indice_creado" if nuevos else "indice_reutilizado")


def _resultado(auditoria, estado, respuesta, fuentes=(), tiempos=None, tokens=None, huella=None):
    return {
        "trace_id": trace_id_var.get(), "estado": estado, "respuesta": respuesta,
        "fuentes": list(fuentes), "tiempos_ms": tiempos or {}, "tokens": tokens,
        "huella_prompt": huella, "auditoria": auditoria,
    }


def responder(pregunta, k=3, simulado=False, carpeta=None, instrucciones=INSTRUCCIONES,
              embeddings=None, modelo=None):
    """Responde una pregunta con el flujo completo. Nunca lanza excepciones al llamador."""
    import time
    token = trace_id_var.set(nuevo_trace_id())
    auditoria, tiempos = [], {}
    huella = huella_prompt(instrucciones)
    try:
        embeddings = embeddings or crear_embeddings(simulado)
        modelo = modelo or crear_modelo(simulado)
        vectorstore, estado_indice = cargar_indice(embeddings, carpeta or carpeta_indice(simulado))

        evento(auditoria, "consulta_recibida", pregunta_len=len(pregunta), k=k, huella_prompt=huella)
        evento(auditoria, estado_indice)

        t = time.perf_counter()
        vector = embeddings.embed_query(pregunta)
        tiempos["embed_query"] = round((time.perf_counter() - t) * 1000, 2)

        t = time.perf_counter()
        documentos = vectorstore.similarity_search_by_vector(vector, k=k)
        tiempos["busqueda_vectorial"] = round((time.perf_counter() - t) * 1000, 2)
        evento(auditoria, "documentos_recuperados", n=len(documentos),
               ids=[d.metadata.get("fuente") for d in documentos])

        limpios, descartados = filtrar_documentos_sospechosos(documentos)
        if descartados:
            evento(auditoria, "documentos_descartados", nivel=logging.WARNING, n=len(descartados),
                   ids=[d.metadata.get("fuente") for d in descartados])
        if not limpios:
            evento(auditoria, "sin_contexto_confiable", nivel=logging.WARNING,
                   n_recuperados=len(documentos), n_descartados=len(descartados))
            return _resultado(auditoria, "sin_informacion", SIN_CONTEXTO, tiempos=tiempos, huella=huella)

        prompt = construir_prompt(pregunta, limpios, instrucciones)
        t = time.perf_counter()
        respuesta_modelo = modelo.invoke(prompt)
        tiempos["generacion"] = round((time.perf_counter() - t) * 1000, 2)
        registrar_consumo(auditoria, respuesta_modelo)
        tokens = dict(getattr(respuesta_modelo, "usage_metadata", None) or {}) or None

        texto = texto_de(respuesta_modelo)
        datos = parsear_respuesta(texto)
        ids_limpios = [d.metadata["fuente"] for d in limpios]
        if datos is None:
            evento(auditoria, "respuesta_json_invalida", nivel=logging.WARNING, respuesta_len=len(texto))
            return _resultado(auditoria, "no_verificada", NO_VERIFICADA, tiempos=tiempos, tokens=tokens, huella=huella)
        if datos.get("estado") == "sin_informacion":
            evento(auditoria, "sin_informacion_en_documentos")
            return _resultado(auditoria, "sin_informacion", str(datos.get("respuesta", SIN_CONTEXTO)),
                              tiempos=tiempos, tokens=tokens, huella=huella)

        fuentes = datos.get("fuentes") or []
        cita_en_texto = any(f in str(datos.get("respuesta", "")) for f in fuentes)
        if not (cita_es_valida(datos, ids_limpios) and cita_en_texto):
            evento(auditoria, "cita_invalida", nivel=logging.WARNING, fuentes_declaradas=len(fuentes),
                   cita_en_texto=cita_en_texto)
            return _resultado(auditoria, "no_verificada", NO_VERIFICADA, tiempos=tiempos, tokens=tokens, huella=huella)

        evento(auditoria, "respuesta_entregada", respuesta_len=len(str(datos["respuesta"])), n_fuentes=len(fuentes))
        return _resultado(auditoria, "respondida", str(datos["respuesta"]), fuentes=sorted(set(fuentes)),
                          tiempos=tiempos, tokens=tokens, huella=huella)
    except Exception as error:  # criterio 1: ninguna excepción sin capturar
        # Solo el tipo de error: el mensaje podría contener contenido de la consulta.
        evento(auditoria, "error_servicio", nivel=logging.ERROR, tipo=type(error).__name__)
        return _resultado(auditoria, "error_servicio", ERROR_SERVICIO, huella=huella)
    finally:
        trace_id_var.reset(token)


# ---------------------------------------------------------------------------
# Punto de supervisión humana (Bloque 32)
# ---------------------------------------------------------------------------

def proponer_nueva_version_de_prompt(decidir, registro=None):
    """Propone pasar del prompt v1 al v2 y pausa hasta que `decidir()` entregue True/False.
    `decidir` es una función sin argumentos (en el uso real, una persona respondiendo en consola).
    Devuelve el estado final del grafo."""
    registro = registro or RegistroDePrompts(ARCHIVO_REGISTRO)
    v1 = registro.registrar(INSTRUCCIONES, nota="Instrucciones validadas en el banco de prompts.")
    v2 = registro.registrar(construir_v2(), nota="Agrega reglas de seguridad. Pendiente de validar.")
    app = crear_app()
    config = iniciar(app, v1["huella"], v2["huella"])
    if not esta_pausado(app, config):
        raise RuntimeError("El grafo debía pausarse en el punto de supervisión")
    return resolver(app, config, decidir())


def main():
    parser = argparse.ArgumentParser(description="Servicio RAG de Chatbot Evidencia (Gate 2).")
    parser.add_argument("--pregunta", default=casos[0]["pregunta"])
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--simulado", action="store_true", help="modelo y embeddings de prueba (sin API key)")
    parser.add_argument("--supervision", action="store_true", help="propone el prompt v2 y pide tu aprobación")
    args = parser.parse_args()

    resultado = responder(args.pregunta, k=args.k, simulado=args.simulado)
    print("--- respuesta completa del servicio ---")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))

    if args.supervision:
        from src.agente_evidencia import esperar_aprobacion, registrar_aprobacion
        print("--- punto de supervisión humana ---")

        def decidir():
            aprobado = esperar_aprobacion("Activar la versión v2 del prompt (reglas de seguridad nuevas)")
            registrar_aprobacion("activar_prompt_v2", {"huella": huella_prompt(construir_v2())}, aprobado)
            return aprobado

        print("estado final:", proponer_nueva_version_de_prompt(decidir))

    if resultado["estado"] == "error_servicio":
        print("El servicio terminó con un error controlado (ver el evento error_servicio).")
        sys.exit(1)
    print("Proceso terminado sin errores.")


if __name__ == "__main__":
    main()