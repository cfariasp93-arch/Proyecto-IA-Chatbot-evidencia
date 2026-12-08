import re
import subprocess
import sys
from pathlib import Path

CLAVE_GOOGLE = re.compile(r"AIza[0-9A-Za-z_\-]{35}")
NOMBRE = r"[A-Za-z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD)[A-Za-z0-9_]*"
NOMBRE_SECRETO = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)
# NOMBRE=valor  o  NOMBRE: valor  (archivos .env, yaml, md...)
ASIGNACION = re.compile(rf"\b{NOMBRE}\s*[=:]\s*[\"']?([A-Za-z0-9_\-./+]{{12,}})", re.IGNORECASE)
# nombre = "valor"  (código Python)
ASIGNACION_PY = re.compile(rf"\b{NOMBRE}\s*=\s*[\"']([^\"'\s]{{12,}})[\"']", re.IGNORECASE)
# Valores que son marcadores de posición, no secretos reales.
MARCADORES = ("aqui", "tu_", "tu-", "xxx", "example", "ejemplo", "your", "falsa", "fake", "dummy", "changeme", "placeholder")
EXTENSIONES = {".py", ".md", ".txt", ".yaml", ".yml", ".json", ".jsonl", ".toml", ".cfg", ".ini", ".html", ".sh", ".example"}
CARPETAS_IGNORADAS = {".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache", "vectorstore", "vectorstore_simulado"}


def ocultar(valor):
    return f"{valor[:4]}...({len(valor)} caracteres)"


def es_marcador(valor):
    bajo = valor.lower()
    return valor.startswith(("$", "<", "{")) or any(m in bajo for m in MARCADORES)


def git(*args):
    try:
        r = subprocess.run(["git", *args], capture_output=True, text=True)
    except FileNotFoundError:
        return 127, ""
    return r.returncode, r.stdout.strip()


def archivos():
    """Archivos de texto del repositorio: los que git sigue y los nuevos que no ignora."""
    codigo, listado = git("ls-files", "--cached", "--others", "--exclude-standard")
    if codigo == 0:
        rutas = [Path(r) for r in listado.splitlines() if r]
    else:
        rutas = [p for p in Path(".").rglob("*") if p.is_file() and not CARPETAS_IGNORADAS & set(p.parts)]
    return [r for r in rutas if r.suffix in EXTENSIONES and r.is_file() and r.name != Path(__file__).name]


def buscar_en_archivos():
    hallazgos = []
    for ruta in archivos():
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for n, linea in enumerate(texto.splitlines(), start=1):
            for m in CLAVE_GOOGLE.finditer(linea):
                hallazgos.append(f"{ruta}:{n} {ocultar(m.group())}")
            regla = ASIGNACION_PY if ruta.suffix == ".py" else ASIGNACION
            for m in regla.finditer(linea):
                if not es_marcador(m.group(1)):
                    hallazgos.append(f"{ruta}:{n} valor {ocultar(m.group(1))}")
    return hallazgos


def archivos_limpios():
    hallazgos = buscar_en_archivos()
    if hallazgos:
        return False, f"{len(hallazgos)} hallazgos: {hallazgos[:3]}"
    return True, "ningun valor con forma de secreto"


def env_ignorado():
    codigo, _ = git("check-ignore", "-q", ".env")
    return codigo == 0, ".env figura en .gitignore"


def env_no_versionado():
    codigo, listado = git("ls-files", ".env")
    return codigo == 0 and listado == "", "git no sigue el archivo .env"


def ejemplo_sin_valores():
    ruta = Path(".env.example")
    if not ruta.exists():
        return False, "no existe .env.example"
    con_valor = []
    for linea in ruta.read_text(encoding="utf-8").splitlines():
        if linea.lstrip().startswith("#"):
            continue
        nombre, _, valor = linea.partition("=")
        if NOMBRE_SECRETO.search(nombre) and valor.strip():
            con_valor.append(nombre)
    if con_valor:
        return False, f"secretos con valor: {con_valor}"
    return True, ".env.example existe y no trae secretos"


def docker_salida(*args):
    try:
        r = subprocess.run(["docker", *args], capture_output=True, text=True)
    except FileNotFoundError:
        return 127, ""
    return r.returncode, r.stdout.strip()


def imagen_limpia():
    if len(sys.argv) < 2:
        return True, "sin imagen indicada: no se reviso"
    imagen = sys.argv[1]
    c1, entorno = docker_salida("image", "inspect", "-f", "{{range .Config.Env}}{{println .}}{{end}}", imagen)
    c2, historial = docker_salida("history", "--no-trunc", "--format", "{{.CreatedBy}}", imagen)
    if c1 != 0 or c2 != 0:
        return False, f"no se pudo inspeccionar la imagen {imagen} (Docker abierto? imagen construida?)"
    sospechosos = []
    for linea in (entorno + "\n" + historial).splitlines():
        m = ASIGNACION.search(linea)
        if m and not es_marcador(m.group(1)) and "GPG_KEY" not in linea:
            sospechosos.append(ocultar(m.group(1)))
    if sospechosos:
        return False, f"{imagen} guarda {len(sospechosos)} valores"
    return True, f"{imagen} no guarda valores de secretos"


COMPROBACIONES = [
    ("SEC-1", "archivos sin secretos", archivos_limpios),
    ("SEC-2", ".env ignorado por git", env_ignorado),
    ("SEC-3", ".env fuera del repositorio", env_no_versionado),
    ("SEC-4", ".env.example sin secretos", ejemplo_sin_valores),
    ("SEC-5", "imagen sin secretos", imagen_limpia),
]


def ejecutar():
    cumplidas = 0
    for id_, descripcion, prueba in COMPROBACIONES:
        ok, evidencia = prueba()
        estado = "PASA " if ok else "FALLA"
        print(f"{estado} {id_} {descripcion} -> {evidencia}")
        cumplidas += 1 if ok else 0
    total = len(COMPROBACIONES)
    print(f"\n{cumplidas} de {total} comprobaciones cumplidas")
    return cumplidas == total


if __name__ == "__main__":
    sys.exit(0 if ejecutar() else 1)