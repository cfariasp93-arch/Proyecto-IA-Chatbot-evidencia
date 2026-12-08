# Registro de pruebas de la API
Fecha: 2026-12-08
Servicio probado: http://127.0.0.1:8000 (cliente: httpx2)
Modelo del servicio: simulado
Resultado: 18 de 18 casos cumplidos

| Caso | Descripción | Petición | Esperado | Obtenido | Resultado |
|---|---|---|---|---|---|
| V-01 | CA-01: consulta con respuesta, fuentes y trace_id | POST /consultas {"pregunta": "¿Qué efecto tuvo la co-doc... | 200 | 200 | PASA |
| V-02 | consulta con k=2 documentos | POST /consultas {"pregunta": "¿Qué efecto tuvo la tutorí... | 200 | 200 | PASA |
| V-03 | CA-04: documento existente | GET /documentos/D1 | 200 | 200 | PASA |
| V-04 | lista de los documentos del corpus | GET /documentos | 200 | 200 | PASA |
| V-05 | resultado vacío: tema que ningún documento menciona | GET /documentos?tema=robotica | 200 | 200 | PASA |
| V-06 | comprobación de salud | GET /salud | 200 | 200 | PASA |
| I-01 | falta el campo pregunta | POST /consultas {} | 422 | 422 | PASA |
| I-02 | pregunta vacía | POST /consultas {"pregunta": ""} | 422 | 422 | PASA |
| I-03 | pregunta solo con espacios | POST /consultas {"pregunta": "   "} | 422 | 422 | PASA |
| I-04 | pregunta de 600 caracteres | POST /consultas {"pregunta": "aaaaaaaaaaaaaaaaaaaaaaaaaa... | 422 | 422 | PASA |
| I-05 | pregunta con tipo incorrecto | POST /consultas {"pregunta": 123} | 422 | 422 | PASA |
| I-06 | cuerpo que no es JSON válido | POST /consultas {"pregunta":  | 422 | 422 | PASA |
| I-07 | k fuera de rango (0) | POST /consultas {"pregunta": "¿Qué es el DUA?", "k": 0} | 422 | 422 | PASA |
| I-08 | k fuera de rango (9) | POST /consultas {"pregunta": "¿Qué es el DUA?", "k": 9} | 422 | 422 | PASA |
| I-09 | identificador de documento mal formado | GET /documentos/ABC | 422 | 422 | PASA |
| I-10 | CA-04: documento que no existe | GET /documentos/D99 | 404 | 404 | PASA |
| I-11 | método no permitido | GET /consultas | 405 | 405 | PASA |
| I-12 | ruta que no existe | GET /ruta-inexistente | 404 | 404 | PASA |
