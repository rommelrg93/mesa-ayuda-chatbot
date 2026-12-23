# Arquitectura y rutas de decisión

## Componentes

```mermaid
flowchart TD
    U[Usuario] --> I[Interfaz Streamlit]
    I --> O[Orquestador Python]
    O --> C{Clasificador: Gemini<br/>respaldo: reglas}
    C -->|informativa| K[Base de conocimiento]
    K --> R1[Responder con fuente]
    C -->|registro| V[Pedir y validar datos]
    V -->|inválido| V
    V -->|completo| A{Consentimiento}
    A -->|no| X[Descartar sin guardar]
    A -->|sí| B[(Supabase: insertar y recuperar)]
    B -->|fila coincide| R2[Confirmar con número]
    B -->|fallo| R3[Informar error y ofrecer reintento]
    C -->|fuera de alcance| D[Derivar con alternativas]
    O -.-> L[(log_ruteo)]
```

## Contratos entre componentes

| Componente | Recibe | Devuelve |
|---|---|---|
| Clasificador | Texto del usuario | `intencion`, `faq_id`, `motor`, `detalle` |
| Conocimiento | `faq_id` o texto | Pregunta frecuente con fuente, o nada |
| Validación | Campo y valor | Valor limpio, o `DatoInvalido` |
| Base de datos | Solicitud validada | Fila recuperada, o `ErrorPersistencia` |

## Rutas

| Situación | Condición evaluada | Operación | Acción posterior |
|---|---|---|---|
| Pregunta con respuesta | Existe una FAQ que la sustenta | `consultar_conocimiento` | Responder con fuente |
| Quiere registrar | Intención `registro` | `iniciar_registro` | Pedir datos uno a uno |
| Dato inválido | No cumple la regla del campo | `validar_dato` | Pedir corrección |
| Autoriza guardar | Consentimiento afirmativo | `insertar_y_recuperar` | Confirmar solo si la fila coincide |
| Falla la base | `ErrorPersistencia` | `insertar_y_recuperar` | Informar y permitir reintento sin duplicar |
| No autoriza | Respuesta negativa | `descartar_borrador` | No guardar |
| Sin evidencia | Ninguna FAQ responde | `derivar` | Ofrecer alternativas |

## Decisiones técnicas

- **Enfoque híbrido (Alternativa B).** Gemini entiende distintas formas de preguntar. Las respuestas salen textualmente de la base autorizada, así el modelo no puede inventar políticas.
- **La IA no escribe en la base.** Solo devuelve una intención, y el código comprueba que sea válida.
- **Insertar y volver a leer.** Es la prueba de persistencia previa a la confirmación.
- **Sin teléfono.** No hace falta para atender el caso, por eso se omite.
- **Sin n8n ni Make.** El registro automático lo hace `nucleo/orquestador.py`, con menos servicios que puedan fallar.
