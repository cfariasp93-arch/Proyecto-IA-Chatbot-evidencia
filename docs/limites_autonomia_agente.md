# Límites de autonomía del agente — Chatbot Evidencia

Describe el agente de `src/agente_evidencia.py`. Todo lo que dice este documento
corresponde a código que existe; lo que aún no está construido se marca como pendiente.

## 1. Herramientas y nivel de riesgo

| Herramienta | Riesgo | Qué hace | Por qué ese nivel |
|---|---|---|---|
| `buscar_programas` | Bajo | Busca documentos del corpus por tema | Solo lee; no cambia nada |
| `consultar_ficha_programa` | Bajo | Devuelve el texto de un documento por id | Solo lee |
| `guardar_nota_investigador` | Medio | Guarda una nota en memoria | Escribe, pero la nota se puede borrar y no sale del sistema |
| `enviar_informe_por_correo` | Alto | Envía un informe a un correo | Sale de la organización y no se puede deshacer |

La clasificación vive en el diccionario `NIVEL_RIESGO` del código y una prueba
(`tests/test_b23_agente.py`) verifica que toda herramienta tenga nivel asignado.
**Importante:** el envío de correo está SIMULADO (no se conecta a ningún servicio de correo);
lo real es el punto de supervisión.

## 2. Acciones que requieren aprobación humana

Solo `enviar_informe_por_correo`. Antes de "enviar", la herramienta llama a
`esperar_aprobacion(...)`, que muestra a la persona qué se enviará y a quién, y espera
"s" por consola durante 30 segundos. Cualquier otra respuesta, o el silencio, cuenta como
rechazo (se niega por defecto) y el correo no se envía. Cada decisión se guarda con
`registrar_aprobacion(...)` en `aprobaciones_agente.jsonl` (herramienta, argumentos con el
correo oculto, aprobado sí/no, fecha). Se puede comprobar con
`grep -rn "esperar_aprobacion(" src/`.

Pendiente: la nota de riesgo medio no pide aprobación; si en el futuro se persiste en un
archivo compartido, conviene reevaluarlo.

## 3. Cómo se revisan las trazas

Cada ejecución del agente agrega una línea a `trazas_agente.jsonl` (entrada, cada acción con
su observación y la respuesta final; los correos se guardan ocultos). `python -m src.revisar_trazas`
marca tres patrones:

1. la misma herramienta repetida 3 o más veces seguidas (posible bucle);
2. una acción de riesgo alto sin registro de aprobación;
3. una respuesta con cifras que ninguna observación respalda.

Frecuencia sugerida: revisar a mano al menos una traza completa después de cada cambio de
prompt o de herramientas, y correr el script antes de cada entrega.

**Verificación en tu máquina (corrida con gemini-3.1-flash-lite):**
antidad de trazas: 4 (2 terminaron en error de cuota del modelo y 2 se completaron: una con aprobación y otra con rechazo) · aprobaciones registradas: 2 (1 aprobada, 1 rechazada) · hallazgos del script: ninguno. Leí a mano la traza del rechazo: la herramienta de riesgo alto devolvió "Envío cancelado" y el agente informó que no se envió nada.

## 4. Qué hacer ante un comportamiento inesperado

1. Detener la sesión (Ctrl+C). Ninguna acción de riesgo alto se ejecuta sin aprobación, así que
   lo peor que pudo pasar queda en las trazas.
2. Abrir `trazas_agente.jsonl` y `aprobaciones_agente.jsonl` y reconstruir qué herramienta se llamó con qué argumentos.
3. Si se envió algo que no debía (en una versión real, no simulada): avisar al destinatario y anotar el incidente en la matriz de riesgos.
4. Reproducir con la misma entrada, corregir el prompt (`src/agente_evidencia.py`, `INSTRUCCIONES_AGENTE`) o la herramienta, y registrar la nueva versión del prompt (`src/registro_prompts.py`).
5. Agregar una prueba que cubra el caso.
