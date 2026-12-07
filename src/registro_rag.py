import argparse
import json
import time
from contextlib import contextmanager
from datetime import datetime, timezone

from src.registro_prompts import huella_prompt
from src.rag_evidencia import (
    INSTRUCCIONES,
    MODELO_CHAT,
    RAIZ,
    aprox_tokens,
    calcular_costo_usd,
    carpeta_indice,
    cargar_vectorstore,
    cita_es_valida,
    construir_prompt,
    crear_embeddings,
    crear_modelo,
    formatear_contexto,
    indexar_corpus,
    parsear_respuesta,
    texto_de,
)

ARCHIVO_REAL = RAIZ / "registros_latencia_costo.jsonl"
ARCHIVO_SIMULADO = RAIZ / "registros_latencia_costo_simulado.jsonl"
PAUSA_ENTRE_CONSULTAS = 5  # segundos; el nivel gratuito limita las llamadas por minuto


@contextmanager
def medir(tiempos: dict, etapa: str):
    inicio = time.perf_counter()
    try:
        yield
    finally:
        tiempos[etapa] = time.perf_counter() - inicio


def registrar_consulta(pregunta, k=3, simulado=False, carpeta=None, instrucciones=INSTRUCCIONES):
    """Corre una consulta RAG midiendo el tiempo de cada etapa y los tokens reales.
    Devuelve el registro (un dict listo para escribir como una línea JSON)."""
    tiempos = {}
    carpeta = carpeta or carpeta_indice(simulado)
    embeddings = crear_embeddings(simulado)
    modelo = crear_modelo(simulado)
    vectorstore = cargar_vectorstore(embeddings, carpeta)
    if vectorstore._collection.count() == 0:
        raise RuntimeError(
            f"El índice en {carpeta} está vacío: corre primero "
            "'python -m src.rag_evidencia --indexar'" + (" --simulado" if simulado else "")
        )

    with medir(tiempos, "embed_query"):
        vector = embeddings.embed_query(pregunta)

    with medir(tiempos, "busqueda_vectorial"):
        docs = vectorstore.similarity_search_by_vector(vector, k=k)

    prompt = construir_prompt(pregunta, docs, instrucciones)

    with medir(tiempos, "generacion"):
        respuesta = modelo.invoke(prompt)

    uso = dict(respuesta.usage_metadata) if getattr(respuesta, "usage_metadata", None) else None
    costo = None
    if uso:
        entrada = uso.get("input_tokens", 0)
        # total - entrada incluye los tokens de razonamiento, que se cobran como salida.
        salida = uso.get("total_tokens", entrada + uso.get("output_tokens", 0)) - entrada
        costo = round(calcular_costo_usd(entrada, salida), 8)

    ids = [d.metadata.get("fuente") for d in docs]
    datos = parsear_respuesta(texto_de(respuesta))
    _, citas = formatear_contexto(docs)

    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "simulado": simulado,
        "modelo": "simulado" if simulado else MODELO_CHAT,
        "huella_prompt": huella_prompt(instrucciones),
        "pregunta": pregunta,
        "k": k,
        "fuentes_recuperadas": ids,
        "citas_disponibles": citas,
        "tiempos_ms": {etapa: round(s * 1000, 2) for etapa, s in tiempos.items()},
        "tiempo_total_ms": round(sum(tiempos.values()) * 1000, 2),
        "tokens": uso,
        "tokens_prompt_aprox": aprox_tokens(prompt),
        "costo_estimado_usd": costo,
        "estado_respuesta": datos.get("estado") if datos else "json_invalido",
        "cita_valida": cita_es_valida(datos, ids),
    }


def guardar_registro(registro, archivo=None):
    archivo = archivo or (ARCHIVO_SIMULADO if registro["simulado"] else ARCHIVO_REAL)
    with open(archivo, "a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return archivo


def leer_registros(archivo):
    if not archivo.exists():
        return []
    with open(archivo, encoding="utf-8") as f:
        return [json.loads(linea) for linea in f if linea.strip()]


def resumir(registros):
    """Imprime lo esencial de cada corrida y el promedio por etapa."""
    if not registros:
        print("No hay registros todavía.")
        return
    for r in registros:
        entrada = r["tokens"]["input_tokens"] if r.get("tokens") else None
        costo = r.get("costo_estimado_usd")
        print(
            f"k={r['k']}  input_tokens={entrada}  total={r['tiempo_total_ms']} ms  "
            f"costo=${costo}  cita_valida={r['cita_valida']}  {r['pregunta'][:40]}"
        )
    etapas = registros[0]["tiempos_ms"].keys()
    print("\nPromedio por etapa (ms):")
    for etapa in etapas:
        valores = [r["tiempos_ms"][etapa] for r in registros]
        print(f"  {etapa}: {sum(valores) / len(valores):.2f}")
    mas_lenta = max(etapas, key=lambda e: sum(r["tiempos_ms"][e] for r in registros))
    print(f"Etapa más lenta en promedio: {mas_lenta}")


def preguntas_de_evaluacion():
    """Las 5 preguntas de tu evaluación (instrucciones_evidencia.py) (P1 a P5)."""
    from src.instrucciones_evidencia import casos

    return [c["pregunta"] for c in casos]


def correr_evaluacion(simulado, pausa):
    preguntas = preguntas_de_evaluacion()
    # k=3 en todas, y P1 con k=1: con solo 3 documentos en el índice, k=6 devolvería
    # lo mismo que k=3, así que la comparación de k se hace entre 1 y 3.
    plan = [(p, 3) for p in preguntas] + [(preguntas[0], 1)]
    escritos = []
    for i, (pregunta, k) in enumerate(plan, start=1):
        print(f"[{i}/{len(plan)}] k={k}: {pregunta[:60]}")
        registro = registrar_consulta(pregunta, k=k, simulado=simulado)
        escritos.append(registro)
        guardar_registro(registro)
        if not simulado and i < len(plan):
            time.sleep(pausa)
    return escritos


def main():
    parser = argparse.ArgumentParser(description="Latencia y costo del flujo RAG (Bloque 28).")
    parser.add_argument("--evaluacion", action="store_true", help="corre las preguntas de tu evaluación")
    parser.add_argument("--pregunta", help="una pregunta puntual")
    parser.add_argument("--k", type=int, default=3)
    parser.add_argument("--leer", action="store_true", help="resume los registros guardados")
    parser.add_argument("--simulado", action="store_true", help="embeddings y modelo de prueba")
    parser.add_argument("--pausa", type=float, default=PAUSA_ENTRE_CONSULTAS)
    args = parser.parse_args()

    archivo = ARCHIVO_SIMULADO if args.simulado else ARCHIVO_REAL
    try:
        if args.leer:
            resumir(leer_registros(archivo))
        elif args.evaluacion:
            indexar_corpus(crear_embeddings(args.simulado), carpeta_indice(args.simulado))
            resumir(correr_evaluacion(args.simulado, args.pausa))
            print(f"\nRegistro guardado en {archivo.name}")
        elif args.pregunta:
            indexar_corpus(crear_embeddings(args.simulado), carpeta_indice(args.simulado))
            registro = registrar_consulta(args.pregunta, k=args.k, simulado=args.simulado)
            guardar_registro(registro)
            print(json.dumps(registro, indent=2, ensure_ascii=False))
        else:
            parser.print_help()
    except (ValueError, RuntimeError) as error:
        raise SystemExit(f"Error: {error}")


if __name__ == "__main__":
    main()
