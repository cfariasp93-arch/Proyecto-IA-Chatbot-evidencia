from src.decision_personalizacion import RESPUESTAS, analisis_de_sensibilidad, recomendar_estrategia


def test_recomendacion_del_proyecto():
    puntos, ganadoras = recomendar_estrategia(RESPUESTAS)
    assert puntos == {"RAG": 5, "Fine-tuning completo": 1, "PEFT": 3}
    assert ganadoras == ["RAG"]


def test_empate_se_reporta_completo():
    r = dict.fromkeys(RESPUESTAS, False)
    r.update(problema_de_formato_o_tono=True, dataset_grande_y_de_calidad=True)
    puntos, ganadoras = recomendar_estrategia(r)
    assert puntos["Fine-tuning completo"] == puntos["PEFT"] == 3
    assert ganadoras == ["Fine-tuning completo", "PEFT"]


def test_sensibilidad_cubre_todas_las_respuestas():
    filas = analisis_de_sensibilidad(RESPUESTAS)
    assert len(filas) == len(RESPUESTAS)
    assert any(f["cambia"] for f in filas)