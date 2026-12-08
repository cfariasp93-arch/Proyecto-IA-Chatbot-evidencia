# Chatbot Evidencia

Proyecto de la Especialización en Desarrollo con IA Generativa (Accenture).

Chatbot Evidencia ayuda a investigadores y a tomadores de decisiones de programas sociales y políticas públicas a encontrar programas o políticas que han funcionado en otros contextos y han mostrado un impacto positivo. La primera temática es **prácticas pedagógicas inclusivas**.

## Qué debe cumplir

- Entregar respuestas que citen los documentos utilizados (RAG), para poder verificar la fuente, y que sean precisas, claras y redactadas en español.
- Si no encuentra la respuesta, o se le pregunta por un tema que no tiene documentación, señalar que no tiene esa información, reduciendo al máximo las alucinaciones.
- Tener calidad y un costo razonables para una consulta que dé confianza a los usuarios, y usar un modelo vigente y estable.

## Arquitectura

![Diagrama de arquitectura](docs/Diagrama_Arquitectura.png)

La decisión de arquitectura (elección del modelo, comparación de candidatos y alternativas descartadas) está en [`docs/documento_decision_arquitectura.md`](docs/documento_decision_arquitectura.md).

## Estado del proyecto

- Conexión autenticada con la API de Gemini funcionando (evidencias en `docs/`).
- Comparación de tres modelos de Gemini con un mismo conjunto de preguntas. Modelo elegido, de forma provisional: **gemini-3.1-flash-lite**.
- Banco de prompts con salida en JSON y una prueba que mide su consistencia.
- Servicio RAG modular (`src/servicio_rag.py`) sobre un índice persistido en `vectorstore/`, con respuestas que citan su fuente, `trace_id` y registro estructurado sin contenido crudo.
- Agente con herramientas y aprobación humana para acciones de riesgo (el envío de correo es **simulado**).
- Registro de versiones de prompts, grafo de supervisión humana con LangGraph, filtro de inyección y matriz de 10 riesgos.
- El corpus actual son tres documentos ficticios (D1–D3), por lo que las métricas son un caso muy pequeño.

## Estructura del repositorio

```
.
├── src/
│   ├── consumir_gemini.py        # conexión con la API de Gemini
│   ├── evaluacion_modelos.py     # comparación de modelos (latencia, costo y calidad)
│   ├── rag_evidencia.py          # corpus, índice vectorial, prompt y costo
│   ├── servicio_rag.py           # servicio RAG de punta a punta (Gate 2)
│   ├── observabilidad.py         # logging estructurado con trace_id
│   ├── metricas_recuperacion.py  # precisión y recall de la recuperación
│   ├── registro_rag.py           # latencia, tokens y costo por etapa
│   ├── agente_evidencia.py       # agente con herramientas y aprobación humana
│   ├── revisar_trazas.py         # revisión de las trazas del agente
│   ├── decision_personalizacion.py  # matriz RAG / PEFT / fine-tuning
│   ├── registro_prompts.py       # versionado de prompts con huella
│   ├── grafo_supervision.py      # supervisión humana con LangGraph
│   ├── matriz_riesgos.py         # matriz de riesgos (versión del Bloque 32)
│   └── matriz_riesgos_rag.py     # matriz de riesgos del Gate 2 (10 riesgos)
├── prompts/
│   ├── banco.py                  # banco de prompts (BANCO_DE_PROMPTS)
│   ├── test_consistencia.py      # prueba de consistencia del banco
│   ├── registro_resultados.json  # resultados de la última prueba (lo genera el script)
│   └── registro_versiones.json   # versiones de prompts con su huella
├── docs/                         # decisiones, matriz de riesgos, checklist y evidencias
├── tests/                        # pruebas del código (43)
├── test_gate2.py                 # los 4 criterios no compensables del Gate 2
├── verificar_entorno.py          # comprueba entorno, clave e índice
├── rubrica_gate2.py              # autoevaluación del Gate 2
├── requirements.txt              # dependencias de Python
├── .env.example                  # plantilla de variables de entorno, sin valores reales
└── .gitignore                    # archivos ignorados por Git (entorno virtual, .env)
```

- **`src/consumir_gemini.py`**: funciones para armar la petición (`armar_peticion`, con instrucción de sistema y esquema JSON opcionales), enviarla (`enviar_peticion`), extraer el texto (`extraer_texto`), convertirlo en JSON (`parsear_respuesta_json`) y calcular el costo (`calcular_costo`).
- **`src/evaluacion_modelos.py`**: ejecuta 5 preguntas, 4 veces cada una, sobre 3 modelos, y revisa automáticamente si la respuesta tiene el estado, las fuentes y las cifras esperadas.
- **`prompts/`**: el banco de prompts, el script que lo prueba y su registro de resultados.

## Cómo empezar

1. Clona el repositorio y entra a la carpeta del proyecto.
2. Crea tu entorno virtual y actívalo:
   ```bash
   python3 -m venv venv
   source venv/bin/activate        # en Windows: venv\Scripts\activate
   ```
3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Copia `.env.example` a un archivo nuevo llamado `.env` y completa tu llave de la API de Gemini (`GEMINI_API_KEY`), que se obtiene en Google AI Studio. El archivo `.env` nunca se sube al repositorio: ya está excluido en `.gitignore`.

## Cómo ejecutar

Todos los comandos se ejecutan desde la **raíz del proyecto**, con el entorno virtual activo, usando `python -m` y el nombre del módulo **sin** `.py`.

| Qué hace | Comando |
|---|---|
| Probar la conexión con la API | `python -m src.consumir_gemini` |
| Comparar los tres modelos | `python -m src.evaluacion_modelos` |
| Probar la consistencia del banco de prompts | `python -m prompts.test_consistencia` |

La comparación de modelos hace 60 llamadas y la prueba del banco hace 20. Con una cuenta del nivel gratuito de Google pueden aparecer errores de cuota (429) o de alta demanda (503). Si el mensaje menciona un límite por día, hay que esperar al día siguiente.

## Banco de prompts

El banco (`prompts/banco.py`) reúne cuatro prompts de la aplicación, cada uno con su instrucción de sistema, un ejemplo de entrada y la estructura JSON que se espera como salida:

| Prompt | Para qué sirve |
|---|---|
| `responder_con_evidencia` | Responder citando los documentos, o indicar que no hay información |
| `clasificar_consulta` | Decidir si la consulta está en el alcance y qué tipo de consulta es |
| `extraer_ficha_programa` | Extraer los datos de un programa desde un fragmento de documento |
| `verificar_afirmacion` | Contrastar una afirmación del usuario con los documentos |

`prompts/test_consistencia.py` ejecuta cada prompt varias veces contra la API real y comprueba que la respuesta sea un JSON válido, con las claves, los tipos y los valores esperados. El resultado queda en `prompts/registro_resultados.json`.

## Reglas que se mantienen durante todo el programa

- Ningún secreto (contraseña, llave de API, token) va escrito directamente en el código ni en ningún archivo que se suba al repositorio.
- Cada proyecto nuevo tiene su propio entorno virtual: no se comparten dependencias entre proyectos distintos.
- Todo el trabajo que se entrega en este programa vive en un repositorio de GitHub, sin excepción.

## Instalación y uso (Gate 2)

Requisitos: Python 3.10 o superior (probado con 3.14).

```bash
python -m venv venv
source venv/bin/activate         # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # y pega tu GEMINI_API_KEY en .env (nunca se sube a Git)
python verificar_entorno.py      # confirma entorno, clave (sin mostrarla) e índice
```

Indexar el corpus (idempotente: no recalcula lo que ya está indexado):

```bash
python -m src.rag_evidencia --indexar
```

Agregar o reemplazar un documento sin reindexar todo:

```bash
python -m src.rag_evidencia --actualizar D4 --titulo "Titulo" --texto "Contenido del documento"
```

Consultar de punta a punta (respuesta con fuente, trace_id y registro de consumo):

```bash
python -m src.servicio_rag --pregunta "¿Qué efecto tuvo la co-docencia en Aula Abierta?"
```

Sin API key (modelo y embeddings de prueba): agrega `--simulado`.
Punto de supervisión humana (propone el prompt v2 y espera tu aprobación): agrega `--supervision`.

Medición y pruebas:

```bash
python -m src.metricas_recuperacion     # precisión y recall de la recuperación
python -m src.registro_rag --evaluacion # latencia y costo por etapa
python -m pytest -q                     # todas las pruebas
python -m pytest test_gate2.py -v       # los 4 criterios no compensables
```

Documentos: `docs/decision_personalizacion.md`, `docs/matriz_riesgos.md`, `docs/limites_autonomia_agente.md`, `docs/checklist_gate2.md`.

## Gate 2: evidencia de ejecución y límites conocidos

### Pruebas automáticas (modo simulado, sin llamar a Gemini)

- `python -m pytest -q`: 43 pruebas en `tests/`, todas pasan.
- `python -m pytest test_gate2.py -v`: 4 pruebas, una por cada criterio no compensable, todas pasan.

### Corrida real con Gemini (`GATE2_REAL=1 python -m pytest test_gate2.py -v`)

- **Primera corrida: 2 pruebas fallaron.** `test_1_pipeline_sin_excepciones` y `test_2_respuesta_cita_fuente` fallaron con `GoogleAPIError` en la etapa de generación. La corrida tardó 69 s. El servicio no se cayó: capturó el error, lo registró como `error_servicio` y devolvió una respuesta controlada. La prueba lo cuenta como fallo porque no hubo respuesta con fuente. No se guardó el mensaje completo del error, así que la causa exacta no está confirmada. Lo más probable es saturación o cuota del nivel gratuito de Gemini, como en los errores 503 y 429 que ya aparecieron en el agente.
- **Segunda corrida: 4 de 4 pruebas pasan** (38,8 s), sin cambios en el código entre ambas corridas.
- Interpretación: el fallo fue intermitente y externo al código. No se volvió a medir la tasa de fallos y por eso no se puede afirmar que no se repetirá.

### Corridas manuales

- `python -m src.servicio_rag`: respuesta con cita `[D1]`, 643 tokens de entrada y 88 de salida, y `trace_id` en cada evento del log. Tiempos de la etapa de generación observados: 1,6 s, 6,7 s y 1,5 s (la variación es alta).
- `python -m src.servicio_rag --supervision`: probado dos veces, aprobando (`s`, la versión v2 queda activa) y rechazando (`n`, se mantiene la versión v1).
- `python -m src.metricas_recuperacion` (embeddings reales, P1–P5; P3 y P4 quedan fuera del promedio porque no tienen fuentes esperadas): k=1 con precisión 1,0 y recall 0,83; k=2 con precisión 0,67 y recall 1,0. El corpus tiene solo 3 documentos, por eso las cifras son muy variables.

### Registro y datos personales

- Los logs guardan solo longitudes, conteos e ids. `grep -ri "@" logs/` no devuelve coincidencias.

### Qué NO está verificado

- El prompt v2 no se validó contra las preguntas P1–P5 con el modelo real.
- El filtro de inyección detecta frases conocidas con patrones de texto. No se probó con documentos hostiles reales.
- El envío de correo del agente es simulado.
- No se midió la tasa de fallos de la API en un número grande de corridas.

### Autoevaluación

Resultado de `python rubrica_gate2.py` con puntajes estimados: **promedio ponderado 78,0 sobre 100; los 4 criterios no compensables cumplidos; aprueba: no (umbral 80)**.

| Dimensión | Peso | Puntaje estimado |
|---|---|---|
| Pipeline RAG funcional | 25 % | 85 |
| Recuperación y citación | 15 % | 75 |
| Costo, latencia y checklist | 10 % | 75 |
| Personalización justificada | 15 % | 80 |
| Observabilidad | 15 % | 80 |
| Seguridad, versionado y gobernanza | 20 % | 70 |

Criterios no compensables (todos verificados con `test_gate2.py` y corridas manuales): pipeline sin excepciones, respuestas con fuente, logs sin contenido crudo y supervisión humana funcionando.

El puntaje más bajo es el de seguridad y gobernanza, porque el prompt v2 no se ha validado contra P1–P5 y el filtro de inyección no se ha probado con documentos hostiles reales. Es el siguiente trabajo pendiente para llegar al umbral de 80.


## Requisitos

- Docker Desktop, que incluye Docker Compose. Compruébalo con `docker compose version`.
- Los puertos 8000 y 8080 libres en tu equipo.
- Una clave de la API de Gemini (opcional: sin clave puedes usar el modo simulado, ver Configuración).
- Opcional, para los verificadores: Python 3.10 o superior y las librerías de `requirements.txt`.

## Configuración

1. Copia el archivo de ejemplo: `cp .env.example .env`
2. Completa los valores en `.env`. El archivo `.env` no se sube a git.

- `GEMINI_API_KEY` (secreto): clave de la API de Gemini, que se obtiene en Google AI Studio. Puede quedar vacía: el servicio arranca igual y `/salud` dice "sin clave", pero las consultas responden 503.
- `GEMINI_MODEL` (configuración, opcional): modelo de chat. Por omisión, `gemini-3.1-flash-lite`.
- `ENTORNO` (configuración): `desarrollo` o `produccion`. Por omisión, `desarrollo`.
- `SERVICIO_SIMULADO` (configuración): con `1` el servicio usa un modelo y unos embeddings de prueba, sin clave y sin gastar cuota. Por omisión, `0` (modelo real).

El índice de documentos se guarda en la carpeta `vectorstore/`, que el contenedor monta como volumen. Si no existe, el servicio lo crea en la primera consulta.

## Cómo arrancar

    docker compose up -d --build

Cuando termine, la solución queda en estas direcciones:

- API y su documentación: http://127.0.0.1:8000/docs
- Interfaz web: http://127.0.0.1:8080

## Cómo comprobar que funciona

1. `docker compose ps` debe mostrar `api` e `interfaz` en `healthy`.
2. Abre http://127.0.0.1:8000/salud: debe responder `"estado": "ok"`.
3. Abre http://127.0.0.1:8080, escribe "¿Qué efecto tuvo la co-docencia en el programa Aula Abierta?" y pulsa Preguntar: debe aparecer una respuesta con sus fuentes (por ejemplo `D1`).
4. Opcional: `python verificar_stack.py` levanta la composición, ejecuta la tabla de casos y la apaga; debe terminar con "7 de 7 comprobaciones cumplidas".
5. Opcional: `python verificar_entrega.py` debe terminar con "7 de 7 comprobaciones cumplidas".

## Cómo detener

    docker compose down

## Problemas frecuentes

- **Bind for 0.0.0.0:8000 failed: port is already allocated.** Otro programa usa el puerto (por ejemplo, un `uvicorn` que dejaste corriendo). Ciérralo o cambia el número de la izquierda en `ports` de `compose.yaml`.
- **`/salud` dice "sin clave" y las consultas responden 503.** No definiste `GEMINI_API_KEY` en `.env`. Defínela y recrea los contenedores con `docker compose up -d`, o usa `SERVICIO_SIMULADO=1`.
- **Las consultas responden 503 aunque hay clave.** Puede ser cuota agotada o alta demanda de Gemini (errores 429 o 503). Espera un minuto, o usa `SERVICIO_SIMULADO=1`.
- **La interfaz responde 502.** La API no está disponible: mira `docker compose logs api`.
- **Error al abrir el índice.** El índice de `vectorstore/` se creó con otra versión de Chroma. Borra la carpeta `vectorstore/` y vuelve a arrancar: se crea de nuevo.
- **Cuidado:** `docker compose config` muestra los valores de `.env`, incluida tu clave. No lo ejecutes delante de una captura de pantalla.


## Evidencia de ejecución (Bloque 38)

- `docs/evidencia_compose.png`: salida de `docker compose ps` con `api` e `interfaz` en `healthy`, en los puertos 8000 y 8080.
- `docs/evidencia_interfaz.png`: la interfaz en http://127.0.0.1:8080 respondiendo "¿Qué efecto tuvo la co-docencia en el programa Aula Abierta?" con el estado `respondida` y la fuente `D1`.
- Modo de la corrida: [real con Gemini / simulado].
- Verificadores: `verificar_dockerfile.py` 7 de 7 para `Dockerfile` e `interfaz/Dockerfile`; `buscar_secretos.py` 5 de 5 para la imagen `chatbot-evidencia/api:0.1` [y para `chatbot-evidencia/interfaz:0.1`]; `verificar_stack.py` [7 de 7].

### Qué falló y cómo se resolvió

- **Primeras consultas con Gemini real: 503.** La API respondió `servicio_no_disponible` porque la etapa de generación falló con `GoogleAPIError`. El servicio lo capturó y devolvió el error controlado, sin detalles internos. El mensaje exacto no se guardó, así que la causa no está confirmada (lo probable es cuota o saturación del nivel gratuito). Al reintentar, la consulta respondió con normalidad.
- **`buscar_secretos.py` dio un falso positivo** en la comprobación de la imagen: la imagen base `python:3.11-slim` trae la variable pública `GPG_KEY` (huella para verificar la descarga de Python). Se excluyó esa variable en el verificador; no hay ningún secreto propio en la imagen.
- **Verificación cruzada: no realizada.**
