import os

from dotenv import load_dotenv

# Lee el archivo .env si existe (en el contenedor no hay .env: las variables llegan desde compose.yaml).
# No pisa las variables que ya estén definidas en el entorno.
load_dotenv()


def entorno():
    return os.environ.get("ENTORNO", "desarrollo")


def simulado():
    return os.environ.get("SERVICIO_SIMULADO", "0") == "1"


def modelo_configurado():
    return bool(os.environ.get("GEMINI_API_KEY"))


def estado_modelo():
    """Texto para /salud: nunca devuelve la clave, solo si existe."""
    if simulado():
        return "simulado"
    return "configurado" if modelo_configurado() else "sin clave"