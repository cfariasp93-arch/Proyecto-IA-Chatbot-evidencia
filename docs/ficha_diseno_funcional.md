# Ficha de Diseño Funcional

## 1. Problema de negocio
Investigadores y personas que toman decisiones sobre programas sociales y políticas públicas de educación inclusiva necesitan saber qué intervenciones han funcionado en otros contextos antes de recomendar o financiar una. Hoy buscan a mano entre informes de evaluación y revisiones sistemáticas dispersos, y es fácil citar la cifra de otro programa, o de otro país, como si fuera general. Una consulta puede tomar entre 30 y 60 minutos (estimación) y el resultado depende de quién la haga. Se espera que cualquier persona obtenga en menos de un minuto una respuesta con los documentos que la respaldan, o la indicación clara de que no hay evidencia disponible.

## 2. Requerimientos y alcance (MVP)
### Requerimientos funcionales
- RF-01: El usuario envía una pregunta de texto a un endpoint de consulta y recibe una respuesta en JSON.
- RF-02: Cada respuesta incluye los documentos citados (D1, D2...) o indica que no hay información suficiente.
- RF-03: El servicio permite consultar el título y el texto de un documento del corpus por su identificador.
- RF-04: Una persona aprueba o rechaza antes de activar una nueva versión del prompt.
- RF-05: Una interfaz web muestra el historial de consultas.
- RF-06: El servicio incorpora evaluaciones reales desde una biblioteca externa.
### Requerimientos no funcionales
- RNF-01: El endpoint de consulta responde en menos de 8 segundos en al menos 9 de cada 10 consultas de prueba.
- RNF-02: En los registros de las 10 consultas de prueba, ninguna línea contiene el texto de la pregunta, de los documentos ni de la respuesta, solo longitudes, conteos e ids.
- RNF-03: El servicio levanta desde cero con Docker Compose, siguiendo solo el README, en menos de 10 minutos.
### Alcance
Imprescindible: RF-01, RF-02, RF-03
Deseable: RF-04
Fuera de alcance: RF-05 (solo se entrega una interfaz mínima de consulta, sin historial), RF-06 (requiere acceso a sistemas y datos reales)

## 3. Arquitectura de la solución
Diagrama: docs/Diagrama_Arquitectura.png
- Modelo: Gemini (gemini-3.1-flash-lite) mediante API, con la clave en el archivo .env.
- Vector store: Chroma persistido en la carpeta vectorstore/.
- Orquestación: recuperación con k documentos, filtro de inyección, prompt versionado y verificación de la cita antes de responder; aprobación humana con LangGraph para cambiar de versión de prompt.
- Exposición: servicio FastAPI (carpeta servicio/) con endpoints de consulta, de documentos y de salud.
- Empaquetado: Docker Compose con dos servicios (la API y una interfaz mínima) y el índice montado como volumen.

## 4. Criterios de aceptación
- CA-01 (RF-01): Al enviar POST /consultas con la pregunta "¿Qué efecto tuvo la co-docencia en el programa Aula Abierta?", la respuesta es un JSON con los campos "estado", "respuesta", "fuentes" y "trace_id".
- CA-02 (RF-02): Con el modelo real, para esa misma pregunta, "estado" es "respondida", "fuentes" contiene "D1" y el texto de la respuesta cita "[D1]".
- CA-03 (RF-02): Con el modelo real, ante la pregunta "¿Qué dicen los documentos sobre robótica educativa?", que el corpus no cubre, "estado" es "sin_informacion" y "fuentes" va vacía.
- CA-04 (RF-03): GET /documentos/D1 responde 200 con un título que contiene "Aula Abierta", y GET /documentos/D99 responde 404.
- CA-05 (RF-04): Al proponer el prompt v2 con "python -m src.servicio_rag --supervision", el programa se detiene hasta recibir "s" o "n"; con "n" se mantiene la versión anterior del prompt.
- CA-06 (RNF-01): En 10 consultas de prueba, al menos 9 responden en menos de 8 segundos.
- CA-07 (RNF-02): Tras ejecutar las 10 consultas de prueba, ninguna línea de logs/servicio_rag.jsonl contiene el texto completo de una pregunta.
- CA-08 (RNF-03): Siguiendo solo el README en un equipo limpio, "docker compose up -d --build" deja la API respondiendo en /salud a los 10 minutos o antes desde el inicio.

## 5. Plan de construcción por hitos
Horas disponibles: 20 h
Margen de imprevistos: 4 h
- H1 (4 h): Servicio FastAPI con el endpoint de consulta y la consulta de documentos. Cubre: RF-01, RF-03. Se comprueba con: CA-01, CA-04.
- H2 (1 h): Respuestas con fuente desde el índice persistido. Cubre: RF-02. Se comprueba con: CA-02, CA-03.
- H3 (3 h): Servicio e interfaz mínima empaquetados con Docker Compose. Cubre: RNF-03. Se comprueba con: CA-08.
- H4 (2 h): Aprobación humana antes de activar una versión de prompt. Cubre: RF-04. Se comprueba con: CA-05.
- H5 (6 h): Pruebas, documentación y ensayo de la defensa. Cubre: RNF-01, RNF-02. Se comprueba con: CA-06, CA-07.
