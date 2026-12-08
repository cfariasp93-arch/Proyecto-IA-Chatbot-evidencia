import sys

import httpx2

from casos import CASOS, ejecutar_caso


def main(base_url):
    # Comprobación previa: ¿el servicio está sano?
    with httpx2.Client(base_url=base_url, timeout=5) as previo:
        salud = previo.get("/salud")
        if salud.status_code != 200:
            print(f"El servicio respondió con estado {salud.status_code} en /salud.")
            return False
    cumplidos = 0
    with httpx2.Client(base_url=base_url, timeout=60) as cliente:
        for caso in CASOS:
            ok, estado, _ = ejecutar_caso(cliente, caso)
            veredicto = "PASA " if ok else "FALLA"
            print(
                f"{veredicto} {caso['id']} {caso['metodo']} {caso['ruta']} "
                f"-> esperado {caso['estado']}, obtenido {estado}"
            )
            cumplidos += 1 if ok else 0
    print(f"\n{cumplidos} de {len(CASOS)} casos cumplidos")
    return cumplidos == len(CASOS)


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
    try:
        resultado = main(base)
    except httpx2.ConnectError:
        sys.exit(f"No se pudo conectar a {base}. Arranca el servicio.")
    sys.exit(0 if resultado else 1)