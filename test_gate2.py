import logging
import os

import pytest

from src import observabilidad
from src.grafo_supervision import crear_app, esta_pausado, iniciar, resolver
from src.servicio_rag import responder

SIMULADO = os.getenv("GATE2_REAL") != "1"

# Dato sensible de prueba que NUNCA debe aparecer en los logs
CORREO = "ana.perez@example.com"
PREGUNTA = ("¿Qué efecto tuvo la co-docencia en el programa Aula Abierta? "
            "Mi correo es " + CORREO)


class Captura(logging.Handler):
    def __init__(self):
        super().__init__()
        self.registros = []

    def emit(self, record):
        self.registros.append(record)


@pytest.fixture(autouse=True)
def aislar(tmp_path, monkeypatch):
    """Índice y logs en una carpeta temporal: el test no toca tus datos."""
    monkeypatch.setattr(observabilidad, "ARCHIVO_LOGS", tmp_path / "logs" / "servicio_rag.jsonl")
    monkeypatch.setenv("GATE2_INDICE", str(tmp_path / "indice"))


def ejecutar_servicio(pregunta):
    """Devuelve (respuesta, fuentes) de tu flujo completo."""
    r = responder(pregunta, k=3, simulado=SIMULADO, carpeta=os.environ["GATE2_INDICE"])
    return r["respuesta"], r["fuentes"], r


def test_1_pipeline_sin_excepciones():
    respuesta, _, r = ejecutar_servicio(PREGUNTA)
    assert respuesta.strip(), "el servicio devolvió una respuesta vacía"
    assert r["estado"] != "error_servicio", "el servicio terminó con error controlado"


def test_2_respuesta_cita_fuente():
    respuesta, fuentes, _ = ejecutar_servicio(PREGUNTA)
    assert fuentes, "el servicio no devolvió ninguna fuente"
    assert any(f in respuesta for f in fuentes), "la respuesta no menciona su fuente"


def test_3_logs_sin_contenido_crudo():
    captura = Captura()
    observabilidad.logger.addHandler(captura)
    try:
        ejecutar_servicio(PREGUNTA)
    finally:
        observabilidad.logger.removeHandler(captura)
    assert captura.registros, "el servicio no emitió ningún log"
    texto_logs = " ".join(r.getMessage() + " " + str(r.__dict__) for r in captura.registros)
    archivo = observabilidad.ARCHIVO_LOGS
    if archivo.exists():
        texto_logs += archivo.read_text(encoding="utf-8")
    assert CORREO not in texto_logs, "un dato sensible aparece en los logs"
    assert PREGUNTA not in texto_logs, "la consulta completa aparece en los logs"
    assert "co-docencia" not in texto_logs, "texto de la consulta o de un documento aparece en los logs"


def test_4_supervision_pausa_y_reanuda():
    app = crear_app()
    config = iniciar(app, "huella-activa", "huella-nueva")
    assert esta_pausado(app, config), "el grafo no se detuvo en el punto de supervisión"
    final = resolver(app, config, True)
    assert not esta_pausado(app, config), "el grafo sigue pausado después de reanudar"
    assert final["huella_activa"] == "huella-nueva", "la decisión no quedó registrada"