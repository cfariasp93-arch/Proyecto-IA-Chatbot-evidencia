# Checklist Gate 2 — qué evidencia respalda cada punto de la rúbrica

Estado: Probado en modo simulado y con Gemini real (ver README)..

## Cuatro criterios no compensables (verifícalos primero)

| Criterio | Dónde está en el código | Comando | Falta |
|---|---|---|---|
| Pipeline sin excepciones | `responder()` en `src/servicio_rag.py` captura todo y devuelve `error_servicio` | `python -m pytest test_gate2.py -k test_1 -v` | Correr con `GATE2_REAL=1` |
| Cada respuesta cita su fuente | Solo se entrega "respondida" si la fuente fue recuperada y aparece en el texto | `python -m pytest test_gate2.py -k test_2 -v` | Correr con `GATE2_REAL=1` |
| Logs sin contenido crudo | `src/observabilidad.py`: solo longitudes, conteos, ids | `python -m pytest test_gate2.py -k test_3 -v` y `grep -ri "@" logs/` | Revisar tus logs reales |
| Supervisión humana funcionando | `src/grafo_supervision.py` (`interrupt()` + `Command`) | `python -m pytest test_gate2.py -k test_4 -v` y `python -m src.servicio_rag --supervision` | Correrlo tú, a mano, una vez aprobando y otra rechazando |

## Seis dimensiones

| Dimensión (peso) | Evidencia | Falta |
|---|---|---|
| Pipeline RAG funcional (25 %) | `src/servicio_rag.py`, índice persistido en `vectorstore/`, actualización incremental (`actualizar_documento`) | Una corrida real: `python -m src.servicio_rag` |
| Recuperación y citación (15 %) | `src/metricas_recuperacion.py` (precisión y recall sobre P1–P5), `cita_valida` | **Correrlo con embeddings reales:** `python -m src.metricas_recuperacion`. Con `--simulado` los números no significan nada |
| Costo, latencia y checklist (10 %) | `src/registro_rag.py`, `src/preflight.py` | `python -m src.registro_rag --evaluacion` (real) |
| Personalización justificada (15 %) | `docs/decision_personalizacion.md` | Confirmar tus 5 respuestas |
| Observabilidad (15 %) | `src/observabilidad.py`, `logs/servicio_rag.jsonl`, consumo por consulta | — |
| Seguridad, versionado y gobernanza (20 %) | Filtro de inyección, `prompts/registro_versiones.json`, `docs/matriz_riesgos.md` (10 riesgos) | Validar prompt v2 contra P1–P5 |

## Límites conocidos (honestos)

- Con solo 3 documentos ficticios, la recuperación es un caso muy pequeño; las métricas reales con k=1 y k=2 se verán muy variables.
- El filtro de inyección es por patrones de texto: detecta frases conocidas, no ataques nuevos.
- `InMemorySaver` pierde el estado si el programa se reinicia durante la pausa.
- El envío de correo del agente (Bloque 23) sigue siendo simulado.