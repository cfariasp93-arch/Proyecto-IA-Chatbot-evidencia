TECNICAS = ("RAG", "Fine-tuning completo", "PEFT")

# Cada respuesta con la evidencia de TU proyecto. Si alguna deja de ser cierta, cámbiala.
RESPUESTAS = {
    "informacion_cambia_seguido": True,
    "problema_de_formato_o_tono": True,
    "dataset_grande_y_de_calidad": False,
    "presupuesto_limitado_o_iterar_rapido": True,
    "necesita_multiples_variantes": False,
}

EVIDENCIA = {
    "informacion_cambia_seguido": (
        "El corpus son evaluaciones de programas; se espera que crezca con nuevas evaluaciones "
        "(hoy solo 3 documentos ficticios). [Hipótesis de diseño: confírmala con tu caso real.]"
    ),
    "problema_de_formato_o_tono": (
        "En tu documento de decisión, 3 de 18 respuestas salieron con palabras pegadas (16,7%), "
        "aunque el JSON fue válido en 20/20. Es un problema de formato real pero menor; "
        "por eso es la respuesta más discutible."
    ),
    "dataset_grande_y_de_calidad": (
        "No hay ejemplos etiquetados para entrenar: solo 20 casos de evaluación y las "
        "preguntas P1-P5. Eso no alcanza para ajustar un modelo."
    ),
    "presupuesto_limitado_o_iterar_rapido": (
        "Usas el nivel gratuito de Gemini con límites de uso; cada ajuste debe poder probarse "
        "en minutos, no en horas."
    ),
    "necesita_multiples_variantes": (
        "Hay un solo chatbot, un solo tema (prácticas pedagógicas inclusivas), un solo modelo base."
    ),
}


def recomendar_estrategia(respuestas):
    """Devuelve (puntos, ganadoras). `ganadoras` es una lista: si hay empate, trae todas."""
    puntos = {t: 0 for t in TECNICAS}
    if respuestas["informacion_cambia_seguido"]:
        puntos["RAG"] += 3
    if respuestas["problema_de_formato_o_tono"]:
        puntos["PEFT"] += 2
        puntos["Fine-tuning completo"] += 1
    if respuestas["dataset_grande_y_de_calidad"]:
        puntos["Fine-tuning completo"] += 2
        puntos["PEFT"] += 1
    if respuestas["presupuesto_limitado_o_iterar_rapido"]:
        puntos["RAG"] += 2
        puntos["PEFT"] += 1
    if respuestas["necesita_multiples_variantes"]:
        puntos["PEFT"] += 2
    maximo = max(puntos.values())
    ganadoras = [t for t, p in puntos.items() if p == maximo]
    return puntos, ganadoras


def analisis_de_sensibilidad(respuestas):
    """Cambia cada respuesta una vez y registra si la recomendación cambia."""
    _, base = recomendar_estrategia(respuestas)
    filas = []
    for clave, valor in respuestas.items():
        alterada = dict(respuestas, **{clave: not valor})
        puntos, ganadoras = recomendar_estrategia(alterada)
        filas.append({
            "clave": clave,
            "nuevo_valor": not valor,
            "puntos": puntos,
            "ganadoras": ganadoras,
            "cambia": ganadoras != base,
        })
    return filas


def main():
    puntos, ganadoras = recomendar_estrategia(RESPUESTAS)
    print("Respuestas y evidencia:")
    for clave, valor in RESPUESTAS.items():
        print(f"  {clave} = {valor}\n      {EVIDENCIA[clave]}")
    print("\nPuntos:", puntos)
    print("Recomendación:", ganadoras[0] if len(ganadoras) == 1 else f"EMPATE entre {ganadoras}")
    print("\nSensibilidad (una respuesta cambiada a la vez):")
    for f in analisis_de_sensibilidad(RESPUESTAS):
        marca = "CAMBIA" if f["cambia"] else "se mantiene"
        print(f"  {f['clave']} -> {f['nuevo_valor']}: {f['ganadoras']}  [{marca}]  {f['puntos']}")


if __name__ == "__main__":
    main()