"""Validación de los datos de una solicitud, independiente del modelo de IA."""
import re

TIPOS = {
    "1": "Falla de equipo",
    "2": "Red o internet",
    "3": "Instalación de software",
    "4": "Reserva de laboratorio",
    "5": "Otro",
}

CAMPOS = ("nombre", "correo_electronico", "tipo_consulta", "laboratorio", "descripcion")

PREGUNTAS = {
    "nombre": "¿Cuál es tu nombre y apellido?",
    "correo_electronico": "¿A qué correo electrónico te respondemos?",
    "tipo_consulta": "¿Qué tipo de solicitud es? Escribe el número:\n\n"
    + "\n".join(f"{n}. {t}" for n, t in TIPOS.items()),
    "laboratorio": "¿En qué laboratorio? (por ejemplo: Laboratorio 3)",
    "descripcion": "Describe el problema o pedido, con el número del equipo si aplica. No incluyas contraseñas.",
}

CORREO = re.compile(r"[A-Za-z0-9_%+-]+(\.[A-Za-z0-9_%+-]+)*@([A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,}")


class DatoInvalido(ValueError):
    """El mensaje de la excepción se muestra al usuario."""


def validar_campo(campo: str, valor: str) -> str:
    valor = " ".join(valor.split())
    if campo == "nombre":
        if not 3 <= len(valor) <= 80 or not all(c.isalpha() or c in " '.-" for c in valor):
            raise DatoInvalido("El nombre debe tener entre 3 y 80 caracteres y solo letras.")
    elif campo == "correo_electronico":
        if len(valor) > 120 or not CORREO.fullmatch(valor):
            raise DatoInvalido("Ese correo no es válido. Usa un formato como nombre@dominio.com.")
        valor = valor.lower()
    elif campo == "tipo_consulta":
        if valor.rstrip(".") in TIPOS:
            return TIPOS[valor.rstrip(".")]
        coincide = [t for t in TIPOS.values() if t.lower() == valor.lower()]
        if not coincide:
            raise DatoInvalido("Elige una opción escribiendo un número del 1 al 5.")
        return coincide[0]
    elif campo == "laboratorio":
        if not 1 <= len(valor) <= 60:
            raise DatoInvalido("Indica el laboratorio en un máximo de 60 caracteres.")
    elif campo == "descripcion":
        if not 10 <= len(valor) <= 500:
            raise DatoInvalido("La descripción debe tener entre 10 y 500 caracteres.")
    else:
        raise DatoInvalido("Campo desconocido.")
    return valor


def validar_solicitud(datos: dict) -> dict:
    """Segunda revisión de todos los campos, justo antes de escribir."""
    faltan = [c for c in CAMPOS if not datos.get(c)]
    if faltan:
        raise DatoInvalido("Faltan datos: " + ", ".join(faltan))
    return {c: validar_campo(c, datos[c]) for c in CAMPOS}
