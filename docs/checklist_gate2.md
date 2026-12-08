# Checklist Gate 2 — qué evidencia respalda cada punto de la rúbrica

Estado: Probado en modo simulado y con Gemini real (ver README).

## Cuatro criterios no compensables (verifícalos primero)

| Criterio | Dónde está en el código | Comando | Estado |
|---|---|---|---|
| Pipeline sin excepciones | `responder()` en `src/servicio_rag.py` captura todo y devuelve `error_servicio` | `python -m pytest test_gate2.py -k test_1 -v` | Hecho: corrida real con `GATE2_REAL=1` (la primera falló por `GoogleAPIError`; ver README) |
| Cada respuesta cita su fuente | Solo se entrega "respondida" si la fuente fue recuperada y aparece en el texto | `python -m pytest test_gate2.py -k test_2 -v` | Hecho: corrida real con `GATE2_REAL=1` (ver README) |
| Logs sin contenido crudo | `src/observabilidad.py`: solo longitudes, conteos, ids | `python -m pytest test_gate2.py -k test_3 -v` y `grep -ri "@" logs/` | Hecho: revisado, solo aparecen correos enmascarados (`i***@example.org`) |
| Supervisión humana funcionando | `src/grafo_supervision.py` (`interrupt()` + `Command`) | `python -m pytest test_gate2.py -k test_4 -v` y `python -m src.servicio_rag --supervision` | Hecho: corrido a mano aprobando y rechazando |

## Seis dimensiones

| Dimensión (peso) | Evidencia | Estado |
|---|---|---|
| Pipeline RAG funcional (25 %) | `src/servicio_rag.py`, índice persistido en `vectorstore/`, actualización incremental (`actualizar_documento`) | Hecho: corrida real con `python -m src.servicio_rag` |
| Recuperación y citación (15 %) | `src/metricas_recuperacion.py` (precisión y recall sobre P1–P5), `cita_valida` | Hecho con embeddings reales (`metricas_recuperacion.json`). Con `--simulado` los números no significan nada |
| Costo, latencia y checklist (10 %) | `src/registro_rag.py`, `src/preflight.py` | Hecho: `registros_latencia_costo.jsonl` con la evaluación real |
| Personalización justificada (15 %) | `docs/decision_personalizacion.md` | Hecho: confirmadas las 5 respuestas |
| Observabilidad (15 %) | `src/observabilidad.py`, `logs/servicio_rag.jsonl`, consumo por consulta | Hecho |
| Seguridad, versionado y gobernanza (20 %) | Filtro de inyección, `prompts/registro_versiones.json`, `docs/matriz_riesgos.md` (10 riesgos) | **Pendiente:** validar el prompt v2 contra P1–P5 |

## Límites conocidos (honestos)

- Con solo 3 documentos ficticios, la recuperación es un caso muy pequeño; las métricas reales con k=1 y k=2 se verán muy variables.
- El filtro de inyección es por patrones de texto: detecta frases conocidas, no ataques nuevos.
- `InMemorySaver` pierde el estado si el programa se reinicia durante la pausa.
- El envío de correo del agente (Bloque 23) sigue siendo simulado.
- La validación del prompt v2 contra P1–P5 y una prueba con documento hostil siguen pendientes; por eso la autoevaluación queda en 78,0, por debajo del umbral de 80.