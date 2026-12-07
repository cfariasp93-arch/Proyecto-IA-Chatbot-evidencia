import pytest

from src import grafo_supervision as g
from src import matriz_riesgos as m
from src.instrucciones_evidencia import INSTRUCCIONES
from src.registro_prompts import (
    RegistroDePrompts, construir_v2, diff_prompts, huella_prompt,
)


def test_huella_estable_y_sensible():
    assert huella_prompt("a") == huella_prompt("a") and len(huella_prompt("a")) == 12
    assert huella_prompt("a") != huella_prompt("b")


def test_registro_no_duplica_y_persiste(tmp_path):
    arch = tmp_path / "r.json"
    reg = RegistroDePrompts(arch)
    v1 = reg.registrar("hola", nota="primera")
    assert reg.registrar("hola", nota="otra") == v1 and len(reg.versiones) == 1
    reg.registrar("hola 2", nota="segunda")
    assert len(RegistroDePrompts(arch).versiones) == 2
    with pytest.raises(ValueError):
        reg.registrar("x", nota=" ")


def test_v2_agrega_reglas_y_diff_las_muestra():
    v2 = construir_v2()
    assert v2 != INSTRUCCIONES and "FORMATO:" in v2
    d = diff_prompts(INSTRUCCIONES, v2)
    assert "+8." in d and "+9." in d


def test_grafo_pausa_aprueba_y_rechaza():
    app = g.crear_app()
    c1 = g.iniciar(app, "AAA", "BBB")
    assert g.esta_pausado(app, c1)
    assert g.resolver(app, c1, True)["huella_activa"] == "BBB"
    c2 = g.iniciar(app, "AAA", "BBB")
    final = g.resolver(app, c2, False)
    assert final["huella_activa"] == "AAA" and "Rechazado" in final["resultado"]
    with pytest.raises(RuntimeError):
        g.resolver(app, c2, True)


def test_hilos_independientes():
    assert g.nuevo_thread_id() != g.nuevo_thread_id()


def test_matriz_cumple_las_reglas():
    assert m.verificar_matriz() == []


def test_categorias_y_limites():
    assert m.categoria_riesgo(m.puntaje_riesgo(3, 5)) == "CRITICO"
    assert m.categoria_riesgo(9) == "MEDIO" and m.categoria_riesgo(10) == "ALTO"
    assert m.esta_en_el_limite(15) and not m.esta_en_el_limite(12)


def test_matriz_detecta_riesgo_alto_sin_supervision():
    malo = [dict(m.RIESGOS[0], supervision=None)] + m.RIESGOS[1:]
    assert any("supervisión" in p for p in m.verificar_matriz(malo))