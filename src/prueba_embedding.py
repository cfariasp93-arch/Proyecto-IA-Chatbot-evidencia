from dotenv import load_dotenv
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_chroma import Chroma

load_dotenv()

embedding = GoogleGenerativeAIEmbeddings(model="models/gemini-embedding-001")

try:
    vector = embedding.embed_query("hola, como estas?")
    vector2= embedding.embed_query("Que tal, como va todo?")
except Exception as error:
    mensaje = str(error)
    if "429" in mensaje or "RESOURCE_EXHAUSTED" in mensaje:
        print("limite de peticiones alcanzado.")
    else:
        print("No se pudo generar el embedding:", mensaje)

print("Dimension:", len(vector))
print("primeros valores", vector [:5])
print("******")
print("Dimension:", len(vector2))
print("primeros valores", vector2 [:5])

#Inciializando el vector store
vector_store= Chroma(
    collection_name="ejemplo_rag",
    embedding_function=embedding,
    persist_directory="./chroma_db"
)
# Agrega un chunk de texto, luego de agregarlo dejarla como comentario, si no corre de nuevo
#vector_store.add_texts(["pablito clavo un clavito"])

datos = vector_store.get()
print("IDs alamacenados: ", datos["ids"])
print("Textos guardados: ", datos["documents"])

#Consulta/busqueda
consulta = "¿que ocurre si mi red falla?"
documentos_recuperados = vector_store.similarity_search(consulta, k=2)

for doc in documentos_recuperados:
    print("Contenido encontrado: ", doc.page_content)