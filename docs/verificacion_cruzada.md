# Verificación cruzada del despliegue
Revisor: Nombre Apellido (autorrevisión)
Repositorio revisado: Proyecto-IA-Chatbot-evidencia (rama main)
Fecha: AAAA-MM-DD
Se siguió únicamente: README.md

## Resultado por criterio
- VC-1 (clon limpio): PASA - en un clon nuevo, docker compose up -d --build construye las dos imágenes sin archivos locales.
- VC-2 (configuración documentada): PASA - .env.example lista las cuatro variables y el README explica cada una.
- VC-3 (arranque con un comando): PASA - docker compose up -d --build levanta los dos servicios.
- VC-4 (servicios sanos y alcanzables): PASA - api e interfaz en healthy; responden en los puertos 8000 y 8080.
- VC-5 (comportamiento verificable): PASA - python verificar_stack.py cumple 7 de 7.
- VC-6 (sin secretos y apagado limpio): PASA - buscar_secretos.py da 5 de 5 y docker compose down no deja contenedores.

## Hallazgos
- Hallazgo 1 (VC-2): el README no explicaba qué pasa si GEMINI_API_KEY queda vacía.
  Decisión: aceptado - se agregó la explicación a la sección Configuración y a Problemas frecuentes.
- Hallazgo 2 (VC-4): el README no decía que la interfaz queda en el puerto 8080.
  Decisión: aceptado - se agregó la dirección http://127.0.0.1:8080 a la sección Cómo arrancar.