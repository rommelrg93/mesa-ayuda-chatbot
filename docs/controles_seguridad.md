# Controles de seguridad y limitaciones

| Control | Aplicación | Evidencia |
|---|---|---|
| Datos ficticios | Aviso en la interfaz | Captura de la app |
| Finalidad y consentimiento | Se informan antes de guardar; la tabla rechaza filas sin consentimiento | P6 y `sql/esquema.sql` |
| Validación independiente | En Python y con restricciones de la tabla | P5 |
| Acceso restringido | RLS sin políticas; la clave pública no tiene permisos | Consultas 4 y 5 de `consultas_evidencia.sql` |
| Privilegio mínimo | El servidor inserta y lee; no modifica ni borra | Consulta 5 |
| Credenciales | En *Secrets*; `secrets.toml` está en `.gitignore` | Captura del repositorio |
| Instrucciones adversariales | La IA solo elige entre tres intenciones y el código las verifica | P9 |
| Registro de decisiones sin datos personales | `log_ruteo` no guarda el texto del usuario | Consulta 2 |

## Limitaciones

- El chat no autentica al usuario: el correo se valida por formato, no por propiedad.
- Los mensajes iniciales se envían a Gemini. Los datos del registro no, pero si alguien escribe datos personales en su primer mensaje, sí llegan.
- No hay límite de solicitudes por persona.
- Si Gemini no responde, las reglas reconocen menos formas de preguntar.
- Cualquier visitante puede activar la simulación de fallo; solo afecta a su sesión.
- No hay un plazo de eliminación automática de los registros.
