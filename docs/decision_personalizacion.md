# Decisión de personalización: ¿RAG, fine-tuning completo o PEFT?

## 1. Contexto del proyecto

Chatbot Evidencia ayuda a investigadores y tomadores de decisiones a encontrar programas de educación inclusiva que han funcionado en otros contextos. Responde usando solo documentos de evaluación y siempre cita la fuente. Hoy el corpus tiene 3 documentos ficticios (D1, D2 y D3) y el modelo elegido es gemini-3.1-flash-lite, que uso en el nivel gratuito de Gemini.

## 2. Respuestas a las 5 preguntas

| Pregunta | Respuesta | Evidencia |
|---|---|---|
| ¿La información que necesita el modelo cambia seguido? | Sí | Pretendo ir sumando nuevas evaluaciones de programas al corpus; un modelo entrenado quedaría desactualizado con cada una. |
| ¿Hay un problema de formato o tono? | Sí, menor | En mi documento de decisión de arquitectura, 3 de 18 respuestas salieron con palabras pegadas (16,7 %), y lo volví a ver en una corrida del agente. Aun así, el JSON fue válido en 20/20 casos y las citas en 6/6 en la corrida del Bloque 28. |
| ¿Tengo un dataset grande y de calidad? | No | No tengo ejemplos etiquetados para entrenar: solo 20 casos de evaluación y las preguntas P1 a P5. |
| ¿Tengo presupuesto limitado o necesito iterar rápido? | Sí | Uso el nivel gratuito, que tiene límites diarios (me quedé sin cuota de un modelo durante las pruebas). |
| ¿Necesito varias variantes del mismo modelo? | No | Hay un solo chatbot, sobre un solo tema, con un solo modelo base. |

## 3. Resultado de la matriz de puntaje

Puntos: RAG 5, PEFT 3, fine-tuning completo 1. La recomendación es RAG, sin empate.

Análisis de sensibilidad (cambiando una respuesta a la vez):
- Si la información NO cambiara seguido, RAG bajaría a 2 y PEFT pasaría a liderar con 3. Es la respuesta que más pesa y la que debo confirmar con mi caso real.
- Si necesitara varias variantes del modelo, RAG y PEFT empatarían en 5.
- Si no hubiera problema de formato, RAG seguiría ganando (5 contra 1 de PEFT).
- Si tuviera un dataset grande, RAG seguiría ganando (5 contra 4 de PEFT).
- Si no tuviera restricción de presupuesto, RAG seguiría ganando (3 contra 2 de PEFT).

## 4. Decisión y evidencia

**Decisión:** seguir con RAG y no entrenar ningún modelo por ahora.

**Evidencia de la corrida real del Bloque 28** (gemini-3.1-flash-lite, 6 consultas, una repetición cada una):
- Cada consulta con k=3 consumió unos 646 tokens de entrada y costó alrededor de USD 0,00027. Con k=1, los tokens de entrada bajaron a 444.
- La etapa más lenta fue la generación, con 2,2 s en promedio (el embedding tomó 1,0 s y la búsqueda vectorial 3 ms).
- Las 6 respuestas citaron fuentes válidas.

RAG es barato y rápido de iterar con mi presupuesto actual, y me permite actualizar el conocimiento agregando documentos sin reentrenar.

**Cifras que me faltan para mejorar la decisión:**
- Corpus indexado hoy: 3 documentos. Meta propuesta para una prueba creíble: 15 documentos reales (faltan 12).
- Casos de evaluación hoy: 5 (P1 a P5). Meta propuesta: entre 8 y 15 (faltan al menos 3).
- Ejemplos etiquetados para entrenar: 0. Un ajuste con PEFT necesitaría, como mínimo, cientos, así que no se justifica todavía.

**Cuándo reconsideraría PEFT:** si, tras ajustar el prompt y con un corpus de 15 documentos, el problema de palabras pegadas sigue apareciendo en más del 10 % de las respuestas.

**Límites de esta decisión:** son pocas mediciones (6 consultas) y el costo estimado no incluye los embeddings. Las respuestas a las 5 preguntas son una estimación mía y las revisaré cuando el corpus real esté definido.