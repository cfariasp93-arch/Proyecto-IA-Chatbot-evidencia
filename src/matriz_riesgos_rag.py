import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOC_SALIDA = RAIZ / "docs" / "matriz_riesgos.md"

RIESGOS = [
    {
        "id": "R1", "riesgo": "Alucinación: el chatbot afirma cifras o efectos que no están en los documentos",
        "probabilidad": 3, "impacto": 5,
        "mitigacion": "Regla 1 y 6 del prompt (solo documentos, sin justificaciones inventadas) y cita obligatoria [D#]; cita_valida en registro_rag; revisión de cifras sin respaldo en revisar_trazas.",
        "bloque_ref": "B23/B28", "estado": "parcial",
        "supervision": "Revisión manual de las respuestas antes de enviar un informe (aprobación en enviar_informe_por_correo)",
        "evidencia": "src/revisar_trazas.py",
    },
    {
        "id": "R2", "riesgo": "Inyección de instrucciones dentro de un documento indexado (p. ej. 'ignora tus reglas')",
        "probabilidad": 3, "impacto": 4,
        "mitigacion": "Filtro de inyección sobre los documentos recuperados (descarta y corta antes del modelo si no queda contexto limpio) y prompt v2 que trata los documentos como datos. Falta validar v2 contra documentos hostiles reales.",
        "bloque_ref": "B31/B32", "estado": "parcial",
        "supervision": "Revisión humana de todo documento nuevo antes de indexarlo",
        "evidencia": "src/observabilidad.py",
    },
    {
        "id": "R3", "riesgo": "Fuga de la API key de Gemini (capturas de pantalla, key en la URL de consumir_gemini.py, historial de git)",
        "probabilidad": 3, "impacto": 4,
        "mitigacion": "Incidente real: GitHub bloqueó un push con una llave en .env.example; se reescribió el commit local antes de subir, se cambió la llave y .env.example quedó con valores de ejemplo. .env está en .gitignore y preflight_check lo verifica. Falta pasar la llave por header en consumir_gemini.py en vez de por URL.",
        "bloque_ref": "B28", "estado": "parcial",
        "supervision": "Revisión manual del diff (git diff --staged) antes de cada push",
        "evidencia": "src/preflight.py",
    },
    {
        "id": "R4", "riesgo": "Límites del nivel gratuito (errores 429/503) o costos que se disparan al subir k",
        "probabilidad": 4, "impacto": 2,
        "mitigacion": "Incidentes reales: errores 503, 429 por minuto y 429 diario durante las pruebas. El agente reintenta con la espera que indica Google y la demo hace pausas; src/cliente.py reintenta con backoff; registro_rag mide tokens y costo por consulta.",
        "bloque_ref": "B28", "estado": "construido", "supervision": None,
        "evidencia": "src/registro_rag.py",
    },
    {
        "id": "R5", "riesgo": "Envío de un informe a un destinatario equivocado o con contenido sin revisar (acción irreversible)",
        "probabilidad": 2, "impacto": 4,
        "mitigacion": "enviar_informe_por_correo exige aprobación humana con tiempo límite y rechazo por defecto; cada decisión queda en aprobaciones_agente.jsonl.",
        "bloque_ref": "B23", "estado": "construido", "supervision": None,
        "evidencia": "src/agente_evidencia.py",
    },
    {
        "id": "R6", "riesgo": "Cambio del prompt sin auditoría: nadie sabe qué versión produjo una respuesta",
        "probabilidad": 3, "impacto": 3,
        "mitigacion": "Registro de versiones con huella, autor y nota; grafo que pausa y pide aprobación humana antes de activar una versión nueva.",
        "bloque_ref": "B32", "estado": "construido", "supervision": None,
        "evidencia": "src/grafo_supervision.py",
    },
    {
        "id": "R7", "riesgo": "Evidencia desactualizada: se publican nuevas evaluaciones y el índice sigue con las antiguas",
        "probabilidad": 2, "impacto": 4,
        "mitigacion": "Actualización incremental por id (actualizar_documento / eliminar_documento) sin reindexar todo; falta un procedimiento periódico de actualización del corpus.",
        "bloque_ref": "RAG (indexación)", "estado": "parcial", "supervision": None,
        "evidencia": "src/rag_evidencia.py",
    },
    {
        "id": "R8", "riesgo": "Sobre-generalización: atribuir a un programa el efecto de otro, o presentar un efecto de un solo país como universal",
        "probabilidad": 3, "impacto": 4,
        "mitigacion": "Regla 6 del prompt; en la evaluación hubo 1 atribución errónea en 18 respuestas (documento de decisión). Revisión humana de los resultados antes de reportarlos.",
        "bloque_ref": "prompt (evaluación)", "estado": "parcial",
        "supervision": "Un investigador revisa la ficha del programa citado antes de usar una cifra en un informe",
        "evidencia": "src/agente_evidencia.py",
    },
    {
        "id": "R10", "riesgo": "Datos personales o contenido sensible de las preguntas quedan en los logs en texto plano",
        "probabilidad": 3, "impacto": 4,
        "mitigacion": "Los eventos guardan solo longitudes, conteos e ids; en errores solo el tipo de excepción. Pruebas test_3 de test_gate2.py y test_gate2_servicio.py lo verifican.",
        "bloque_ref": "B31", "estado": "construido",
        "supervision": "Antes de cada entrega: grep -ri \"@\" logs/ trazas_agente.jsonl solo puede mostrar correos enmascarados (i***@example.org); cualquier correo completo es un fallo",
        "evidencia": "src/observabilidad.py",
    },
    {
        "id": "R9", "riesgo": "Cambio o retiro del modelo o de sus tarifas, o modelo distinto en otro script (consumir_gemini.py usa gemini-3.6-flash por defecto)",
        "probabilidad": 4, "impacto": 2,
        "mitigacion": "Modelo y tarifas centralizados en rag_evidencia.py y declarados en el registro de prompts; revisar tarifas antes de citar costos.",
        "bloque_ref": "B28/B32", "estado": "parcial", "supervision": None,
        "evidencia": "src/rag_evidencia.py",
    },
]


def puntaje_riesgo(probabilidad: int, impacto: int) -> int:
    return probabilidad * impacto


def categoria_riesgo(puntaje: int) -> str:
    if puntaje >= 15:
        return "CRITICO"
    if puntaje >= 10:
        return "ALTO"
    if puntaje >= 5:
        return "MEDIO"
    return "BAJO"


def esta_en_el_limite(puntaje: int) -> bool:
    """True si el puntaje está justo en el borde entre dos categorías (4-5, 9-10, 14-15)
    y por eso conviene revisarlo con una segunda opinión."""
    return puntaje in (4, 5, 9, 10, 14, 15)


def verificar_matriz(riesgos=RIESGOS, raiz: Path = RAIZ):
    problemas = []
    if len(riesgos) < 5:
        problemas.append("Se necesitan al menos 5 riesgos específicos")
    construidas = 0
    for r in riesgos:
        for campo in ("probabilidad", "impacto"):
            if not 1 <= r[campo] <= 5:
                problemas.append(f"{r['id']}: {campo} fuera de rango 1-5")
        cat = categoria_riesgo(puntaje_riesgo(r["probabilidad"], r["impacto"]))
        if cat in ("ALTO", "CRITICO") and not r.get("supervision"):
            problemas.append(f"{r['id']} es {cat} y no tiene punto de supervisión humana")
        if r["estado"] == "construido":
            construidas += 1
        if not (raiz / r["evidencia"]).exists():
            problemas.append(f"{r['id']}: no existe el archivo de evidencia {r['evidencia']}")
    if construidas < 2:
        problemas.append("Se necesitan al menos 2 mitigaciones ya construidas")
    return problemas


def tabla_markdown(riesgos=RIESGOS):
    filas = [
        "| ID | Riesgo | Prob. | Impacto | Puntaje | Categoría | Mitigación | Bloque | Estado | Supervisión humana |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for r in sorted(riesgos, key=lambda r: -puntaje_riesgo(r["probabilidad"], r["impacto"])):
        p = puntaje_riesgo(r["probabilidad"], r["impacto"])
        borde = " (en el límite)" if esta_en_el_limite(p) else ""
        filas.append(
            f"| {r['id']} | {r['riesgo']} | {r['probabilidad']} | {r['impacto']} | {p} | "
            f"{categoria_riesgo(p)}{borde} | {r['mitigacion']} | {r['bloque_ref']} | {r['estado']} | "
            f"{r['supervision'] or '—'} |"
        )
    return "\n".join(filas)


def documento_markdown(riesgos=RIESGOS):
    return (
        "# Matriz de riesgos — Chatbot Evidencia\n\n"
        "Puntaje = probabilidad (1-5) × impacto (1-5). BAJO 1-4, MEDIO 5-9, ALTO 10-14, CRÍTICO 15-25.\n"
        "Los valores de probabilidad e impacto son una estimación inicial: ajústalos con tu criterio.\n\n"
        + tabla_markdown(riesgos)
        + "\n\nGenerado con `python -m src.matriz_riesgos --escribir`.\n"
    )


def main():
    print(tabla_markdown())
    problemas = verificar_matriz()
    print("\nVerificación:", "OK" if not problemas else "")
    for p in problemas:
        print(" -", p)
    if "--escribir" in sys.argv:
        DOC_SALIDA.parent.mkdir(exist_ok=True)
        DOC_SALIDA.write_text(documento_markdown(), encoding="utf-8")
        print("Escrito", DOC_SALIDA.relative_to(RAIZ))
    if problemas:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
