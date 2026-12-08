LARGA = "a" * 600  # supera el máximo de 500 caracteres

CASOS = [
    # --- Válidos (V-xx): lo que el servicio promete ---
    {"id": "V-01", "descripcion": "CA-01: consulta con respuesta, fuentes y trace_id",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Qué efecto tuvo la co-docencia en el programa Aula Abierta?"},
     "estado": 200, "contiene": '"fuentes"'},
    {"id": "V-02", "descripcion": "consulta con k=2 documentos",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Qué efecto tuvo la tutoría entre pares?", "k": 2},
     "estado": 200, "contiene": '"trace_id"'},
    {"id": "V-03", "descripcion": "CA-04: documento existente",
     "metodo": "GET", "ruta": "/documentos/D1",
     "estado": 200, "contiene": "Aula Abierta"},
    {"id": "V-04", "descripcion": "lista de los documentos del corpus",
     "metodo": "GET", "ruta": "/documentos",
     "estado": 200, "contiene": "D3"},
    {"id": "V-05", "descripcion": "resultado vacío: tema que ningún documento menciona",
     "metodo": "GET", "ruta": "/documentos?tema=robotica",
     "estado": 200, "contiene": '"documentos":[]'},
    {"id": "V-06", "descripcion": "comprobación de salud",
     "metodo": "GET", "ruta": "/salud",
     "estado": 200, "contiene": "ok"},

    # --- Inválidos (I-xx): lo que el servicio debe rechazar bien ---
    {"id": "I-01", "descripcion": "falta el campo pregunta",
     "metodo": "POST", "ruta": "/consultas", "json": {},
     "estado": 422, "contiene": "entrada_invalida"},
    {"id": "I-02", "descripcion": "pregunta vacía",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": ""},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-03", "descripcion": "pregunta solo con espacios",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": "   "},
     "estado": 422, "contiene": "at least 3 characters"},
    {"id": "I-04", "descripcion": "pregunta de 600 caracteres",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": LARGA},
     "estado": 422, "contiene": "at most 500 characters"},
    {"id": "I-05", "descripcion": "pregunta con tipo incorrecto",
     "metodo": "POST", "ruta": "/consultas", "json": {"pregunta": 123},
     "estado": 422, "contiene": "valid string"},
    {"id": "I-06", "descripcion": "cuerpo que no es JSON válido",
     "metodo": "POST", "ruta": "/consultas", "contenido": '{"pregunta": ',
     "estado": 422, "contiene": "JSON decode error"},
    {"id": "I-07", "descripcion": "k fuera de rango (0)",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Qué es el DUA?", "k": 0},
     "estado": 422, "contiene": "greater than or equal to 1"},
    {"id": "I-08", "descripcion": "k fuera de rango (9)",
     "metodo": "POST", "ruta": "/consultas",
     "json": {"pregunta": "¿Qué es el DUA?", "k": 9},
     "estado": 422, "contiene": "less than or equal to 5"},
    {"id": "I-09", "descripcion": "identificador de documento mal formado",
     "metodo": "GET", "ruta": "/documentos/ABC",
     "estado": 422, "contiene": "doc_id"},
    {"id": "I-10", "descripcion": "CA-04: documento que no existe",
     "metodo": "GET", "ruta": "/documentos/D99",
     "estado": 404, "contiene": "no_encontrado"},
    {"id": "I-11", "descripcion": "método no permitido",
     "metodo": "GET", "ruta": "/consultas",
     "estado": 405, "contiene": "metodo_no_permitido"},
    {"id": "I-12", "descripcion": "ruta que no existe",
     "metodo": "GET", "ruta": "/ruta-inexistente",
     "estado": 404, "contiene": "no_encontrado"},
]


def ejecutar_caso(cliente, caso):
    """Envía el caso con cualquier cliente que tenga .request() (TestClient o httpx2.Client)."""
    if "contenido" in caso:
        r = cliente.request(
            caso["metodo"],
            caso["ruta"],
            content=caso["contenido"],
            headers={"Content-Type": "application/json"},
        )
    else:
        r = cliente.request(caso["metodo"], caso["ruta"], json=caso.get("json"))
    ok = r.status_code == caso["estado"] and caso["contiene"] in r.text
    return ok, r.status_code, r.text