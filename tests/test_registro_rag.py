import json

import pytest

from src import registro_rag
from src.rag_evidencia import (
    CORPUS, cita_es_valida, crear_embeddings, indexar_corpus, parsear_respuesta,
)

CLAVES = {"timestamp", "pregunta", "k", "tiempos_ms", "tiempo_total_ms", "tokens"}


@pytest.fixture
def indice(tmp_path):
    carpeta = tmp_path / "indice"
    indexar_corpus(crear_embeddings(True), carpeta)
    return carpeta


def test_indexar_es_idempotente(tmp_path):
    carpeta = tmp_path / "i"
    emb = crear_embeddings(True)
    _, nuevos1 = indexar_corpus(emb, carpeta)
    vs, nuevos2 = indexar_corpus(emb, carpeta)
    assert nuevos1 == len(CORPUS) and nuevos2 == 0
    assert vs._collection.count() == len(CORPUS)


def test_registro_tiene_claves_y_tres_etapas(indice):
    r = registro_rag.registrar_consulta("¿Qué efecto tuvo Aula Abierta?", k=3, simulado=True, carpeta=indice)
    assert CLAVES <= set(r)
    assert set(r["tiempos_ms"]) == {"embed_query", "busqueda_vectorial", "generacion"}
    assert r["tokens"]["input_tokens"] > 0 and r["simulado"] is True
    assert r["tiempo_total_ms"] == pytest.approx(sum(r["tiempos_ms"].values()), abs=0.05)


def test_mas_k_sube_los_tokens_de_entrada(indice):
    p = "¿Qué programas mejoraron la lectura?"
    k1 = registro_rag.registrar_consulta(p, k=1, simulado=True, carpeta=indice)
    k3 = registro_rag.registrar_consulta(p, k=3, simulado=True, carpeta=indice)
    assert k3["tokens"]["input_tokens"] > k1["tokens"]["input_tokens"]
    assert k3["costo_estimado_usd"] > k1["costo_estimado_usd"]


def test_indice_vacio_da_error_claro(tmp_path):
    with pytest.raises(RuntimeError, match="vacío"):
        registro_rag.registrar_consulta("hola", simulado=True, carpeta=tmp_path / "vacio")


def test_guardar_y_leer_jsonl_separa_simulado(tmp_path, indice):
    r = registro_rag.registrar_consulta("pregunta", k=2, simulado=True, carpeta=indice)
    archivo = tmp_path / "x.jsonl"
    registro_rag.guardar_registro(r, archivo)
    assert registro_rag.leer_registros(archivo)[0]["pregunta"] == "pregunta"
    assert registro_rag.ARCHIVO_SIMULADO != registro_rag.ARCHIVO_REAL


def test_cita_valida_y_parseo():
    assert cita_es_valida({"estado": "respondida", "fuentes": ["D1"]}, ["D1", "D2"])
    assert not cita_es_valida({"estado": "respondida", "fuentes": ["D3"]}, ["D1"])
    assert not cita_es_valida({"estado": "respondida", "fuentes": []}, ["D1"])
    assert cita_es_valida({"estado": "sin_informacion", "fuentes": []}, [])
    assert parsear_respuesta("```json\n{\"a\": 1}\n```") == {"a": 1}
    assert parsear_respuesta("no es json") is None


def test_corpus_coincide_con_banco_de_prompts():
    banco = pytest.importorskip("prompts.banco")
    assert [(d["id"], d["texto"]) for d in CORPUS] == [(d["id"], d["texto"]) for d in banco.DOCUMENTOS]