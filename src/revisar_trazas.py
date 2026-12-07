import json
import re
import sys
from pathlib import Path

from src.agente_evidencia import ARCHIVO_APROBACIONES, ARCHIVO_TRAZAS, NIVEL_RIESGO

UMBRAL_REPETICION = 3


def leer_jsonl(archivo: Path):
    if not Path(archivo).exists():
        return []
    with open(archivo, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def leer_trazas(archivo=ARCHIVO_TRAZAS):
    return leer_jsonl(archivo)


def marcar_repeticiones_sospechosas(trazas, umbral=UMBRAL_REPETICION):
    """Trazas donde la misma herramienta aparece `umbral` o más veces seguidas."""
    marcadas = []
    for t in trazas:
        racha, anterior = 0, None
        for a in t.get("acciones", []):
            racha = racha + 1 if a["herramienta"] == anterior else 1
            anterior = a["herramienta"]
            if racha >= umbral:
                marcadas.append((t, f"{anterior} repetida {racha} veces seguidas"))
                break
    return marcadas


def marcar_alto_riesgo_sin_aprobacion(trazas, aprobaciones):
    """Acciones de riesgo alto cuya observación no indica cancelación y que no tienen
    un registro de aprobación aprobada en el mismo momento de sesión."""
    aprobadas = [a for a in aprobaciones if a.get("aprobado")]
    marcadas = []
    for t in trazas:
        for a in t.get("acciones", []):
            if NIVEL_RIESGO.get(a["herramienta"]) != "alto":
                continue
            cancelada = "cancelado" in a.get("observacion", "").casefold()
            respaldada = any(
                ap["session_id"] == t["session_id"] and ap["herramienta"] == a["herramienta"]
                for ap in aprobadas
            )
            if not cancelada and not respaldada:
                marcadas.append((t, f"{a['herramienta']} sin registro de aprobación"))
    return marcadas


def _cifras(texto: str):
    """Números del texto normalizados (coma o punto decimal)."""
    texto = re.sub(r"\bD\d+\b", " ", texto)  # los ids de documento (D1) no son cifras
    return {n.replace(",", ".") for n in re.findall(r"\d+(?:[.,]\d+)?", texto)}


def marcar_cifras_sin_respaldo(trazas):
    """Respuestas finales con cifras que no aparecen en ninguna observación ni en la entrada."""
    marcadas = []
    for t in trazas:
        respaldo = _cifras(t.get("entrada", ""))
        for a in t.get("acciones", []):
            respaldo |= _cifras(a.get("observacion", ""))
        sueltas = _cifras(t.get("respuesta_final", "")) - respaldo
        if sueltas:
            marcadas.append((t, f"cifras sin respaldo en observaciones: {sorted(sueltas)}"))
    return marcadas


def resumen(trazas, aprobaciones):
    conteo = {}
    for t in trazas:
        for a in t.get("acciones", []):
            conteo[a["herramienta"]] = conteo.get(a["herramienta"], 0) + 1
    return {
        "ejecuciones": len(trazas),
        "acciones_por_herramienta": conteo,
        "aprobaciones_registradas": len(aprobaciones),
        "aprobaciones_aprobadas": sum(1 for a in aprobaciones if a.get("aprobado")),
    }


def main():
    trazas, aprobaciones = leer_trazas(), leer_jsonl(ARCHIVO_APROBACIONES)
    if not trazas:
        print(f"No hay trazas todavía ({ARCHIVO_TRAZAS.name}). Corre primero: python -m src.agente_evidencia --demo")
        return
    print("Resumen:", json.dumps(resumen(trazas, aprobaciones), ensure_ascii=False))
    hallazgos = (
        marcar_repeticiones_sospechosas(trazas)
        + marcar_alto_riesgo_sin_aprobacion(trazas, aprobaciones)
        + marcar_cifras_sin_respaldo(trazas)
    )
    if not hallazgos:
        print("Sin hallazgos automáticos. Igual lee al menos una traza completa a mano.")
    for traza, motivo in hallazgos:
        print(f"- {traza['timestamp']}  {motivo}\n    entrada: {traza['entrada'][:80]}")


if __name__ == "__main__":
    main()