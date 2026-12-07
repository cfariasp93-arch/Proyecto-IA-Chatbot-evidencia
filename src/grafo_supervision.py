import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from src.instrucciones_evidencia import INSTRUCCIONES
from src.registro_prompts import construir_v2, huella_prompt


class EstadoDespliegue(TypedDict, total=False):
    huella_activa: str
    huella_nueva: str
    aprobado: bool
    resultado: str


def proponer(estado: EstadoDespliegue):
    return {"resultado": f"Propuesto: pasar del prompt {estado['huella_activa']} al {estado['huella_nueva']}"}


def supervisar(estado: EstadoDespliegue):
    # Aquí el grafo se detiene. El valor que devuelve interrupt() es el que se
    # entregue en Command(resume=...).
    decision = interrupt({
        "pregunta": "¿Apruebas desplegar esta versión del prompt?",
        "huella_activa": estado["huella_activa"],
        "huella_nueva": estado["huella_nueva"],
    })
    return {"aprobado": bool(decision)}


def decidir(estado: EstadoDespliegue):
    return "aplicar" if estado.get("aprobado") else "rechazar"


def aplicar(estado: EstadoDespliegue):
    return {"huella_activa": estado["huella_nueva"], "resultado": "Aprobado: nueva versión activa"}


def rechazar(estado: EstadoDespliegue):
    return {"resultado": "Rechazado: se mantiene la versión activa"}


def crear_app(checkpointer=None):
    grafo = StateGraph(EstadoDespliegue)
    grafo.add_node("proponer", proponer)
    grafo.add_node("supervisar", supervisar)
    grafo.add_node("aplicar", aplicar)
    grafo.add_node("rechazar", rechazar)
    grafo.add_edge(START, "proponer")
    grafo.add_edge("proponer", "supervisar")
    grafo.add_conditional_edges("supervisar", decidir, {"aplicar": "aplicar", "rechazar": "rechazar"})
    grafo.add_edge("aplicar", END)
    grafo.add_edge("rechazar", END)
    return grafo.compile(checkpointer=checkpointer or InMemorySaver())


def nuevo_thread_id() -> str:
    return f"despliegue-{uuid.uuid4()}"


def iniciar(app, huella_activa: str, huella_nueva: str):
    """Arranca el flujo; queda pausado en supervisar. Devuelve el config (thread_id)."""
    config = {"configurable": {"thread_id": nuevo_thread_id()}}
    app.invoke({"huella_activa": huella_activa, "huella_nueva": huella_nueva}, config)
    return config


def esta_pausado(app, config) -> bool:
    return "supervisar" in app.get_state(config).next


def resolver(app, config, aprobar: bool):
    """Reanuda un flujo pausado con la decisión humana. Falla si no hay nada pausado."""
    if not esta_pausado(app, config):
        raise RuntimeError("No hay una decisión pendiente en este hilo")
    return app.invoke(Command(resume=aprobar), config)


def main():
    app = crear_app()
    activa, nueva = huella_prompt(INSTRUCCIONES), huella_prompt(construir_v2())

    print("== Caso 1: se aprueba ==")
    c1 = iniciar(app, activa, nueva)
    print("¿Pausado esperando a una persona?", esta_pausado(app, c1))
    print("Resultado:", resolver(app, c1, True)["resultado"])

    print("\n== Caso 2: se rechaza ==")
    c2 = iniciar(app, activa, nueva)
    final = resolver(app, c2, False)
    print("Resultado:", final["resultado"], "| huella activa:", final["huella_activa"])


if __name__ == "__main__":
    main()