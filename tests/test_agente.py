import json
import types

from src import agente_evidencia as ag
from src import revisar_trazas as rt


def paso(herramienta, entrada, observacion):
    return (types.SimpleNamespace(tool=herramienta, tool_input=entrada), observacion)


def test_toda_herramienta_tiene_nivel_de_riesgo():
    assert {h.name for h in ag.HERRAMIENTAS} == set(ag.NIVEL_RIESGO)
    assert ag.NIVEL_RIESGO["enviar_informe_por_correo"] == "alto"


def test_envio_rechazado_no_envia(monkeypatch, tmp_path):
    monkeypatch.setattr(ag, "esperar_aprobacion", lambda *a, **k: False)
    monkeypatch.setattr(ag, "ARCHIVO_APROBACIONES", tmp_path / "ap.jsonl")
    out = ag.enviar_informe_por_correo.invoke(
        {"destinatario": "ana@example.org", "asunto": "x", "cuerpo": "y"})
    assert "cancelado" in out.lower()
    assert ag.APROBACIONES[-1]["aprobado"] is False


def test_envio_aprobado_simulado_y_correo_oculto(monkeypatch, tmp_path):
    monkeypatch.setattr(ag, "esperar_aprobacion", lambda *a, **k: True)
    monkeypatch.setattr(ag, "ARCHIVO_APROBACIONES", tmp_path / "ap.jsonl")
    out = ag.enviar_informe_por_correo.invoke(
        {"destinatario": "ana@example.org", "asunto": "x", "cuerpo": "y"})
    assert "SIMULADO" in out and "ana@" not in out
    linea = json.loads((tmp_path / "ap.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert linea["aprobado"] and "ana@" not in json.dumps(linea)


def test_sin_respuesta_es_rechazo(monkeypatch):
    monkeypatch.setattr(ag.sys, "platform", "win32")
    monkeypatch.setattr(ag, "_leer_con_hilo", lambda t: None)
    assert ag.esperar_aprobacion("algo", timeout=1) is False


def test_respuesta_si_aprueba(monkeypatch):
    monkeypatch.setattr(ag.sys, "platform", "win32")
    monkeypatch.setattr(ag, "_leer_con_hilo", lambda t: "s")
    assert ag.esperar_aprobacion("algo", timeout=1) is True


def test_herramientas_de_lectura():
    assert "D1" in ag.buscar_programas.invoke({"tema": "co-docencia"})
    assert "0,12" in ag.consultar_ficha_programa.invoke({"id_documento": "d3"})
    assert "No existe" in ag.consultar_ficha_programa.invoke({"id_documento": "D9"})


def test_traza_y_revision(tmp_path):
    pasos = [paso("consultar_ficha_programa", {"id_documento": "D1"}, "efecto 0,18")] * 3
    res = {"intermediate_steps": pasos, "output": [{"type": "text", "text": "El efecto fue 0,18 y 99 [D1]"}]}
    arch = tmp_path / "t.jsonl"
    reg = ag.registrar_traza("¿Efecto? escribe a ana@example.org", res, arch)
    assert "ana@" not in reg["entrada"]
    trazas = rt.leer_trazas(arch)
    assert len(trazas) == 1
    assert rt.marcar_repeticiones_sospechosas(trazas)
    sin_respaldo = rt.marcar_cifras_sin_respaldo(trazas)
    assert sin_respaldo and "99" in sin_respaldo[0][1] and "0.18" not in sin_respaldo[0][1]


def test_traza_oculta_correos_en_respuesta_y_observacion(tmp_path):
    res = {"intermediate_steps": [paso("enviar_informe_por_correo", {"destinatario": "ana@example.org"}, "enviado a ana@example.org")],
           "output": "Enviado a ana@example.org"}
    reg = ag.registrar_traza("x", res, tmp_path / "t.jsonl")
    assert "ana@" not in json.dumps(reg)


def test_reintenta_ante_503_y_no_ante_otros_errores(tmp_path, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)

    class Ejecutor:
        def __init__(self, errores):
            self.errores, self.llamadas = list(errores), 0

        def invoke(self, datos):
            self.llamadas += 1
            if self.errores:
                raise self.errores.pop(0)
            return {"intermediate_steps": [], "output": "ok"}

    ej = Ejecutor([RuntimeError("503 UNAVAILABLE high demand")] * 2)
    assert ag.ejecutar_con_traza(ej, "hola", tmp_path / "t.jsonl")["respuesta_final"] == "ok" and ej.llamadas == 3
    malo = Ejecutor([ValueError("clave inválida")])
    import pytest
    with pytest.raises(ValueError):
        ag.ejecutar_con_traza(malo, "hola", tmp_path / "t.jsonl")
    assert malo.llamadas == 1


def test_espera_sugerida_por_google():
    assert ag.segundos_de_espera(RuntimeError("Please retry in 58.6s"), 5) == pytest_approx_60()
    assert ag.segundos_de_espera(RuntimeError("sin pista"), 7) == 7
    assert ag.es_error_transitorio(RuntimeError("429 RESOURCE_EXHAUSTED"))


def pytest_approx_60():
    return 58.6 + 2


def test_no_reintenta_si_hubo_decision_humana_y_deja_traza_de_error(tmp_path, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)

    class Ejecutor:
        llamadas = 0

        def invoke(self, datos):
            Ejecutor.llamadas += 1
            ag.APROBACIONES.append({"aprobado": False})  # simula una decisión humana en este intento
            raise RuntimeError("429 RESOURCE_EXHAUSTED")

    import pytest
    arch = tmp_path / "t.jsonl"
    with pytest.raises(RuntimeError):
        ag.ejecutar_con_traza(Ejecutor(), "envía a ana@example.org", arch)
    assert Ejecutor.llamadas == 1
    linea = json.loads(arch.read_text(encoding="utf-8"))
    assert linea["error"] == "RuntimeError" and "ana@" not in json.dumps(linea)


def test_alto_riesgo_sin_aprobacion_se_marca():
    traza = {"session_id": "s", "timestamp": "t", "entrada": "", "respuesta_final": "",
             "acciones": [{"herramienta": "enviar_informe_por_correo", "observacion": "Correo SIMULADO enviado"}]}
    assert rt.marcar_alto_riesgo_sin_aprobacion([traza], [])
    ok = [{"session_id": "s", "herramienta": "enviar_informe_por_correo", "aprobado": True}]
    assert not rt.marcar_alto_riesgo_sin_aprobacion([traza], ok)