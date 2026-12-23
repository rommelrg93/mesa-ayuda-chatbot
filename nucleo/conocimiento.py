"""Base de conocimiento: carga las preguntas frecuentes y busca por palabras clave."""
import json
import re
import unicodedata
from pathlib import Path

RUTA = Path(__file__).resolve().parent.parent / "conocimiento" / "preguntas_frecuentes.json"
UMBRAL = 0.5  # el parecido (0 a 1) debe superar este valor
GENERICAS = {"labor"}  # "laboratorio" aparece en casi todo: por sí sola no es evidencia

VACIAS = set(
    "a al algo como con cual cuales cuando cuanta cuanto de del donde el en es esta este hay "
    "hola la las lo los me mi mis necesito o para pero por porque puedo puede pueden que quien "
    "quiero quisiera se si sin son su sus tengo tiene un una uno y ya hacer hago favor gracias "
    "buenas buenos dias tardes noches saber informacion".split()
)


def normalizar(texto: str) -> str:
    """Minúsculas y sin tildes."""
    texto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in texto if unicodedata.category(c) != "Mn")


def palabras_clave(texto: str) -> set[str]:
    """Palabras útiles, recortadas a 5 letras para igualar 'reservo' y 'reservar'."""
    return {p[:5] for p in re.findall(r"[a-z0-9]+", normalizar(texto)) if p not in VACIAS and len(p) > 1}


class BaseConocimiento:
    def __init__(self, ruta: Path = RUTA):
        self.faqs = json.loads(Path(ruta).read_text(encoding="utf-8"))
        self._por_id = {f["id"]: f for f in self.faqs}

    def obtener(self, faq_id):
        return self._por_id.get(faq_id)

    def buscar(self, texto: str):
        """Devuelve (faq, puntaje). faq es None si no hay evidencia suficiente."""
        consulta = palabras_clave(texto)
        if not consulta:
            return None, 0.0
        mejor, puntaje = None, 0.0
        for faq in self.faqs:
            for frase in [faq["pregunta"], *faq["variantes"]]:
                claves = palabras_clave(frase)
                compartidas = consulta & claves
                comunes = len(compartidas) if compartidas - GENERICAS else 0
                # Coeficiente de Dice: exige parecido en ambos sentidos
                valor = 2 * comunes / (len(consulta) + len(claves)) if claves else 0
                if valor > puntaje:
                    mejor, puntaje = faq, valor
        return (mejor, puntaje) if puntaje > UMBRAL else (None, puntaje)
