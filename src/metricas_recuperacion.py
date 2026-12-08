import argparse
import json
from datetime import datetime, timezone

from src.instrucciones_evidencia import casos
from src.rag_evidencia import (
    RAIZ, carpeta_indice, cargar_vectorstore, crear_embeddings, indexar_corpus,
)


def precision_recall(recuperados, esperados):
    """(precision, recall) para una consulta. None si no hay documentos esperados."""
    if not esperados:
        return None, None
    aciertos = len(set(recuperados) & set(esperados))
    precision = aciertos / len(recuperados) if recuperados else 0.0
    return precision, aciertos / len(set(esperados))


def evaluar_recuperacion(k, simulado=False, carpeta=None, lista_casos=None):
    embeddings = crear_embeddings(simulado)
    vectorstore, _ = indexar_corpus(embeddings, carpeta or carpeta_indice(simulado))
    filas = []
    for caso in (lista_casos or casos):
        docs = vectorstore.similarity_search_by_vector(embeddings.embed_query(caso["pregunta"]), k=k)
        ids = [d.metadata["fuente"] for d in docs]
        p, r = precision_recall(ids, caso["fuentes"])
        filas.append({"id": caso["id"], "recuperados": ids, "esperados": caso["fuentes"],
                      "precision": p, "recall": r})
    con_valor = [f for f in filas if f["precision"] is not None]
    return {
        "k": k,
        "simulado": simulado,
        "casos": filas,
        "precision_promedio": round(sum(f["precision"] for f in con_valor) / len(con_valor), 3) if con_valor else None,
        "recall_promedio": round(sum(f["recall"] for f in con_valor) / len(con_valor), 3) if con_valor else None,
        "casos_sin_esperados": [f["id"] for f in filas if f["precision"] is None],
    }


def main():
    parser = argparse.ArgumentParser(description="Precisión y recall de la recuperación (Bloque 27).")
    parser.add_argument("--simulado", action="store_true")
    parser.add_argument("--k", type=int, nargs="+", default=[1, 2])
    args = parser.parse_args()
    try:
        resultados = [evaluar_recuperacion(k, args.simulado) for k in args.k]
    except ValueError as error:
        raise SystemExit(f"Error: {error}")
    for r in resultados:
        print(f"k={r['k']}  precision={r['precision_promedio']}  recall={r['recall_promedio']}  "
              f"(sin esperados, fuera del promedio: {r['casos_sin_esperados']})")
        for f in r["casos"]:
            print(f"   {f['id']}: recuperó {f['recuperados']}  esperaba {f['esperados']}")
    salida = RAIZ / ("metricas_recuperacion_simulado.json" if args.simulado else "metricas_recuperacion.json")
    salida.write_text(json.dumps({"fecha": datetime.now(timezone.utc).isoformat(), "resultados": resultados},
                                 ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nGuardado en {salida.name}" + ("  (SIMULADO: no mide calidad real)" if args.simulado else ""))


if __name__ == "__main__":
    main()
