import os
import sys
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")


def leer(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8") if ruta.exists() else ""


def preflight_check(raiz: Path = RAIZ, simulado: bool = False):
    problemas = []

    indice = raiz / ("vectorstore_simulado" if simulado else "vectorstore")
    if not indice.is_dir() or not any(indice.iterdir()):
        problemas.append(f"{indice.name}/ no existe o está vacía: corriste 'python -m src.rag_evidencia --indexar'?")

    gitignore = leer(raiz / ".gitignore")
    if not gitignore:
        problemas.append("no existe .gitignore en este proyecto")
    else:
        lineas = {l.strip().rstrip("/") for l in gitignore.splitlines()}
        for carpeta in ("vectorstore", "vectorstore_simulado"):
            if carpeta not in lineas:
                problemas.append(f"{carpeta}/ no está en .gitignore (es contenido regenerable)")
        if ".env" not in lineas:
            problemas.append(".env no está en .gitignore: tu API key podría subirse a GitHub")

    ejemplo = leer(raiz / ".env.example")
    if "GEMINI_API_KEY" not in ejemplo:
        problemas.append(".env.example no menciona GEMINI_API_KEY (el código lee esa variable)")

    if not simulado and not os.getenv("GEMINI_API_KEY"):
        problemas.append("GEMINI_API_KEY no está definida (archivo .env)")

    return problemas


if __name__ == "__main__":
    simulado = "--simulado" in sys.argv
    problemas = preflight_check(simulado=simulado)
    if problemas:
        print("Preflight con problemas:")
        for problema in problemas:
            print(" -", problema)
        raise SystemExit(1)
    print("Preflight OK: índice presente, .env y vectorstore/ en .gitignore, GEMINI_API_KEY coherente")
