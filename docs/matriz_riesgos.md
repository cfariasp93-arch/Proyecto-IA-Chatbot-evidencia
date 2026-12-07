# Matriz de riesgos — Chatbot Evidencia

Puntaje = probabilidad (1-5) × impacto (1-5). BAJO 1-4, MEDIO 5-9, ALTO 10-14, CRÍTICO 15-25.
Los valores de probabilidad e impacto son una estimación inicial: ajústalos con tu criterio.

| ID | Riesgo | Prob. | Impacto | Puntaje | Categoría | Mitigación | Bloque | Estado | Supervisión humana |
|---|---|---|---|---|---|---|---|---|---|
| R1 | Alucinación: el chatbot afirma cifras o efectos que no están en los documentos | 3 | 5 | 15 | CRITICO (en el límite) | Regla 1 y 6 del prompt (solo documentos, sin justificaciones inventadas) y cita obligatoria [D#]; cita_valida en registro_rag; revisión de cifras sin respaldo en revisar_trazas. | B23/B28 | parcial | Revisión manual de las respuestas antes de enviar un informe (aprobación en enviar_informe_por_correo) |
| R2 | Inyección de instrucciones dentro de un documento indexado (p. ej. 'ignora tus reglas') | 3 | 4 | 12 | ALTO | Prompt v2 declara que los documentos son datos y no instrucciones. Falta probarlo con documentos hostiles (Bloque 31). | B31 | pendiente | Revisión humana de todo documento nuevo antes de indexarlo |
| R3 | Fuga de la API key de Gemini (capturas de pantalla, key en la URL de consumir_gemini.py, historial de git) | 3 | 4 | 12 | ALTO | Revocar la key expuesta y crear otra; .env en .gitignore; pasar la key por header y no por URL; preflight_check verifica .env ignorado. | B28 | parcial | Revisión manual del diff (git diff --staged) antes de cada push |
| R8 | Sobre-generalización: atribuir a un programa el efecto de otro, o presentar un efecto de un solo país como universal | 3 | 4 | 12 | ALTO | Regla 6 del prompt; en la evaluación hubo 1 atribución errónea en 18 respuestas (documento de decisión). Revisión humana de los resultados antes de reportarlos. | prompt (evaluación) | parcial | Un investigador revisa la ficha del programa citado antes de usar una cifra en un informe |
| R6 | Cambio del prompt sin auditoría: nadie sabe qué versión produjo una respuesta | 3 | 3 | 9 | MEDIO (en el límite) | Registro de versiones con huella, autor y nota; grafo que pausa y pide aprobación humana antes de activar una versión nueva. | B32 | construido | — |
| R4 | Límites del nivel gratuito (errores 429/503) o costos que se disparan al subir k | 4 | 2 | 8 | MEDIO | Reintentos con backoff en src/cliente.py; medición de tokens y costo por consulta en registro_rag. | B28 | construido | — |
| R5 | Envío de un informe a un destinatario equivocado o con contenido sin revisar (acción irreversible) | 2 | 4 | 8 | MEDIO | enviar_informe_por_correo exige aprobación humana con tiempo límite y rechazo por defecto; cada decisión queda en aprobaciones_agente.jsonl. | B23 | construido | — |
| R7 | Evidencia desactualizada: se publican nuevas evaluaciones y el índice sigue con las antiguas | 2 | 4 | 8 | MEDIO | indexar_corpus es idempotente y permite reindexar; falta un procedimiento periódico de actualización del corpus. | RAG (indexación) | pendiente | — |
| R9 | Cambio o retiro del modelo o de sus tarifas, o modelo distinto en otro script (consumir_gemini.py usa gemini-3.6-flash por defecto) | 4 | 2 | 8 | MEDIO | Modelo y tarifas centralizados en rag_evidencia.py y declarados en el registro de prompts; revisar tarifas antes de citar costos. | B28/B32 | parcial | — |

Generado con `python -m src.matriz_riesgos --escribir`.
