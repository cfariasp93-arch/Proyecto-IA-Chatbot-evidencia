PESOS = {
    "pipeline_funcional": 0.25, "recuperacion_citacion": 0.15, "costo_latencia": 0.10,
    "personalizacion": 0.15, "observabilidad": 0.15, "seguridad_gobernanza": 0.20,
}

# COMPLETA con tu estimación honesta (0-100). Qué mirar en cada una: docs/checklist_gate2.md
mi_puntaje = {
    "pipeline_funcional": 85, "recuperacion_citacion": 75, "costo_latencia": 75,
    "personalizacion": 80, "observabilidad": 80, "seguridad_gobernanza": 70,
}

no_compensables = {
    "pipeline_corre_de_punta_a_punta": True,
    "respuestas_citan_fuente": True,
    "logs_sin_contenido_crudo": True,
    "supervision_humana_funciona": True,
}


def promedio_ponderado(puntajes, pesos=PESOS):
    return sum(puntajes[d] * pesos[d] for d in pesos)


def evaluar_gate(puntajes, no_compensables_ok, umbral=80):
    promedio = promedio_ponderado(puntajes)
    return promedio, promedio >= umbral and no_compensables_ok


if __name__ == "__main__":
    assert abs(sum(PESOS.values()) - 1.0) < 1e-9, "los pesos deben sumar 1.0"
    if any(v is None for v in mi_puntaje.values()) or any(v is None for v in no_compensables.values()):
        raise SystemExit("Completa mi_puntaje y no_compensables en este archivo antes de correrlo.")
    promedio, aprueba = evaluar_gate(mi_puntaje, all(no_compensables.values()))
    print(f"promedio: {promedio:.1f}, no compensables OK? {all(no_compensables.values())} -> aprueba? {aprueba}")
    for nombre, ok in no_compensables.items():
        if not ok:
            print("  PENDIENTE (no compensable):", nombre)