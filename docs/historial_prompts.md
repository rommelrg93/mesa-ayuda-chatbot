# Historial de cambios

## Prompt del clasificador

| Versión | Fecha | Cambio | Motivo | Resultado de repetir la prueba |
|---|---|---|---|---|
| 1 | 23/12/2026 | Versión inicial (`prompt_clasificador.md`) | | Pendiente de probar con Gemini |
| 2 | | *Completar cuando corrijas una respuesta incorrecta* | | |

## Error detectado durante la construcción (búsqueda por reglas)

- **Entrada:** «¿Puedo imprimir en el laboratorio?»
- **Esperado:** derivar, porque ningún documento habla de impresión.
- **Observado:** respondía el horario (FAQ-01, similitud 0,50), porque ambas frases comparten la palabra «laboratorio».
- **Corrección:** en `nucleo/conocimiento.py`, «laboratorio» por sí sola ya no cuenta como evidencia y la similitud debe superar 0,50.
- **Repetición:** deriva correctamente. El caso quedó en `test_p3_sin_evidencia`.

## Error detectado en la app publicada (prueba P2)

- **Fecha:** 23/12/2026.
- **Entrada:** «no me acuerdo de mi contraseña»
- **Esperado:** explicar cómo restablecerla, con la fuente DOC-03, Sección 2.
- **Observado:** derivó. La traza muestra motor `reglas`, similitud 0,40 y «Gemini no disponible: ServerError».
- **Causa:** el servidor de Gemini falló y las reglas de respaldo no reconocían esa forma de preguntar.
- **Corrección:** hasta 3 intentos ante fallas 5xx de Gemini (`nucleo/clasificador.py`) y dos variantes nuevas en FAQ-10.
- **Repetición:** *completar con el resultado observado en la app publicada.*

## Cómo reproducir el error de la búsqueda por reglas

Cambia `GENERICAS = {"labor"}` por `GENERICAS = set()` y `> UMBRAL` por `>= UMBRAL`, y ejecuta la app sin clave de Gemini.
