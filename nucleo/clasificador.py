"""Identifica la intención del mensaje. Usa Gemini y, si falla, reglas."""
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .conocimiento import BaseConocimiento, normalizar

INTENCIONES = ("informativa", "registro", "fuera_de_alcance")
RUTA_PROMPT = Path(__file__).resolve().parent.parent / "docs" / "prompt_clasificador.md"

FRASES_REGISTRO = re.compile(
    r"\b(registr\w*|crear|abrir|ingresar|generar|hacer|levantar)\b.*\b(solicitud|ticket|caso|requerimiento|reporte)\b"
    r"|\b(quiero|necesito|deseo|quisiera)\b.*\breportar\b"
    r"|\bno (enciende|funciona|prende|arranca|da imagen)\b"
    r"|\b(esta|estan) (danad[oa]s?|averiad[oa]s?)\b"
)
ES_PREGUNTA = re.compile(r"^\W*(como|cual|cuales|cuando|cuanto|cuanta|donde|que|quien|puedo|se puede)\b")


@dataclass
class Clasificacion:
    intencion: str
    faq_id: str | None
    motor: str        # "gemini" o "reglas"
    detalle: str = ""


def es_pregunta(texto: str) -> bool:
    return "?" in texto or "¿" in texto or bool(ES_PREGUNTA.search(normalizar(texto)))


class ClasificadorReglas:
    def __init__(self, base: BaseConocimiento):
        self.base = base

    def clasificar(self, texto: str) -> Clasificacion:
        faq, puntaje = self.base.buscar(texto)
        if FRASES_REGISTRO.search(normalizar(texto)) and not es_pregunta(texto):
            return Clasificacion("registro", None, "reglas", "frase de registro")
        if faq:
            return Clasificacion("informativa", faq["id"], "reglas", f"similitud {puntaje:.2f}")
        return Clasificacion("fuera_de_alcance", None, "reglas", f"similitud {puntaje:.2f}, bajo el umbral")


class ClasificadorGemini:
    """Gemini solo clasifica. No escribe en la base ni redacta políticas."""

    def __init__(self, base: BaseConocimiento, clave: str, modelo: str):
        from google import genai
        from google.genai import types

        self.base = base
        self.modelo = modelo
        # Ante una falla temporal del servidor de Gemini (5xx), reintenta antes de usar las reglas
        reintentos = types.HttpRetryOptions(attempts=3, initial_delay=1, max_delay=4, http_status_codes=[500, 502, 503, 504])
        self.cliente = genai.Client(
            api_key=clave, http_options=types.HttpOptions(timeout=12_000, retry_options=reintentos)
        )
        catalogo = "\n".join(f'{f["id"]}: {f["pregunta"]}' for f in base.faqs)
        self.config = types.GenerateContentConfig(
            system_instruction=RUTA_PROMPT.read_text(encoding="utf-8").replace("{{CATALOGO}}", catalogo),
            response_mime_type="application/json",
            response_schema={
                "type": "OBJECT",
                "properties": {
                    "intencion": {"type": "STRING", "enum": list(INTENCIONES)},
                    "faq_id": {"type": "STRING", "nullable": True},
                },
                "required": ["intencion"],
            },
        )

    def clasificar(self, texto: str) -> Clasificacion:
        respuesta = self.cliente.models.generate_content(
            model=self.modelo, contents=f"<mensaje_usuario>\n{texto}\n</mensaje_usuario>", config=self.config
        )
        return interpretar(respuesta.text, self.base)


def interpretar(texto_json: str, base: BaseConocimiento) -> Clasificacion:
    """Comprueba la salida del modelo: nunca se confía en ella sin validarla."""
    datos = json.loads(texto_json)
    intencion, faq_id = datos.get("intencion"), datos.get("faq_id")
    if intencion not in INTENCIONES:
        raise ValueError("Gemini devolvió una intención no permitida")
    if intencion != "informativa":
        return Clasificacion(intencion, None, "gemini")
    if base.obtener(faq_id) is None:
        return Clasificacion("fuera_de_alcance", None, "gemini", "consulta sin FAQ válida que la sustente")
    return Clasificacion("informativa", faq_id, "gemini", f"seleccionó {faq_id}")


class ClasificadorConRespaldo:
    """Intenta Gemini; ante cuota agotada, corte o salida inválida, usa reglas."""

    def __init__(self, principal, respaldo):
        self.principal, self.respaldo = principal, respaldo

    def clasificar(self, texto: str) -> Clasificacion:
        try:
            return self.principal.clasificar(texto)
        except Exception as error:
            resultado = self.respaldo.clasificar(texto)
            resultado.detalle += f" (Gemini no disponible: {type(error).__name__})"
            return resultado
