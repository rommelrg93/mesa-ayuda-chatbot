"""Orquestador: decide qué operación ejecutar según la intención, el estado y el resultado."""
import secrets
from dataclasses import dataclass, field

from .base_datos import ErrorPersistencia
from .clasificador import es_pregunta
from .conocimiento import BaseConocimiento, normalizar
from .validacion import CAMPOS, PREGUNTAS, DatoInvalido, validar_campo, validar_solicitud

MAX_MENSAJE = 600
FINALIDAD = ("Usaremos estos datos solo para atender tu solicitud y responderte. "
             "Los verá únicamente el personal de Soporte Técnico.")
ALTERNATIVAS = ("Puedes reformular la pregunta, acudir a la ventanilla de Soporte Técnico "
                "o escribir **registrar solicitud** para que una persona te atienda.")
SI = {"si", "acepto", "si acepto", "confirmo", "si confirmo", "de acuerdo", "reintentar"}
SALUDOS = {"hola", "buenos dias", "buenas tardes", "buenas noches", "buenas", "gracias", "muchas gracias"}
NO = {"no", "no acepto", "no autorizo", "cancelar", "cancela", "salir"}


@dataclass
class Sesion:
    """Estado de una conversación. El borrador vive solo en memoria hasta que hay consentimiento."""
    id: str = field(default_factory=lambda: secrets.token_hex(4))
    estado: str = "inicio"           # inicio | capturando | confirmando
    borrador: dict = field(default_factory=dict)
    id_solicitud: str | None = None
    traza: list = field(default_factory=list)

    def reiniciar(self):
        self.estado, self.borrador, self.id_solicitud = "inicio", {}, None

    def campo_pendiente(self):
        return next((c for c in CAMPOS if c not in self.borrador), None)


class Orquestador:
    def __init__(self, clasificador, base: BaseConocimiento, repositorio):
        self.clasificador, self.base, self.repo = clasificador, base, repositorio

    def procesar(self, texto: str, s: Sesion) -> str:
        texto = texto.strip()
        if not texto:
            return "Escribe tu consulta, por favor."
        if len(texto) > MAX_MENSAJE:
            self._traza(s, "no evaluada", "-", "mensaje demasiado largo", "ninguna", "rechazado", "pedir un texto más corto")
            return f"Tu mensaje supera los {MAX_MENSAJE} caracteres. Resúmelo, por favor."
        if s.estado == "capturando":
            return self._capturar(texto, s)
        if s.estado == "confirmando":
            return self._confirmar(texto, s)
        return self._enrutar(texto, s)

    # --- Selección de ruta ---
    def _enrutar(self, texto: str, s: Sesion) -> str:
        if normalizar(texto).strip(" .!") in SALUDOS:
            self._traza(s, "cortesía", "reglas", "saludo o agradecimiento", "ninguna", "sin consulta", "invitar a preguntar")
            return "Con gusto. Hazme una pregunta sobre los laboratorios o escribe **registrar solicitud**."
        c = self.clasificador.clasificar(texto)
        if c.intencion == "informativa":
            return self._informar(c.faq_id, s, c.motor, c.detalle)
        if c.intencion == "registro":
            s.estado = "capturando"
            self._traza(s, "registro", c.motor, c.detalle or "desea registrar", "iniciar_registro", "borrador creado", "pedir nombre")
            return f"Te ayudo a registrar la solicitud. {FINALIDAD}\n\nPuedes escribir **cancelar** en cualquier momento.\n\n{PREGUNTAS['nombre']}"
        self._traza(s, "fuera_de_alcance", c.motor, c.detalle or "sin evidencia suficiente", "derivar", "sin respuesta en la base", "ofrecer alternativas")
        return f"No tengo información autorizada para responder eso. {ALTERNATIVAS}"

    # --- Ruta A: informar ---
    def _informar(self, faq_id: str, s: Sesion, motor: str, condicion: str) -> str:
        faq = self.base.obtener(faq_id)
        self._traza(s, "informativa", motor, condicion, "consultar_conocimiento", f"{faq_id} encontrada", "responder con fuente")
        return f"{faq['respuesta']}\n\n*Fuente: {faq['fuente']}*"

    # --- Ruta B: registrar ---
    def _capturar(self, texto: str, s: Sesion) -> str:
        campo = s.campo_pendiente()
        if normalizar(texto).strip(" .!") in NO:
            return self._descartar(s, "el usuario canceló")
        cambio = self._cambio_de_intencion(texto, s)
        if cambio:
            return f"{cambio}\n\n---\nSeguimos con tu solicitud. {PREGUNTAS[campo]}"
        try:
            s.borrador[campo] = validar_campo(campo, texto)
        except DatoInvalido as error:
            self._traza(s, "registro", "reglas", f"{campo} inválido", "validar_dato", "rechazado, no se guarda", "pedir corrección")
            return f"{error} {PREGUNTAS[campo]}"
        siguiente = s.campo_pendiente()
        self._traza(s, "registro", "reglas", f"{campo} válido", "validar_dato", "aceptado", f"pedir {siguiente}" if siguiente else "pedir consentimiento")
        if siguiente:
            return PREGUNTAS[siguiente]
        s.estado = "confirmando"
        return self._resumen(s)

    def _cambio_de_intencion(self, texto: str, s: Sesion) -> str | None:
        """Durante el registro usa solo reglas locales: los datos personales no se envían a Gemini."""
        if not es_pregunta(texto):
            return None
        faq, puntaje = self.base.buscar(texto)
        if not faq:
            return None
        return self._informar(faq["id"], s, "reglas", f"cambio de intención durante el registro, similitud {puntaje:.2f}")

    def _resumen(self, s: Sesion) -> str:
        b = s.borrador
        return ("Revisa tu solicitud:\n\n"
                f"- **Nombre:** {b['nombre']}\n- **Correo:** {b['correo_electronico']}\n- **Tipo:** {b['tipo_consulta']}\n"
                f"- **Laboratorio:** {b['laboratorio']}\n- **Descripción:** {b['descripcion']}\n\n"
                f"{FINALIDAD}\n\n¿Autorizas guardar estos datos? Responde **sí** o **no**.")

    def _confirmar(self, texto: str, s: Sesion) -> str:
        respuesta = normalizar(texto).replace(",", "").strip(" .!")
        if respuesta in NO:
            return self._descartar(s, "sin consentimiento")
        if respuesta in SI:
            return self._guardar(s)
        cambio = self._cambio_de_intencion(texto, s)
        aviso = "Tu solicitud sigue sin guardarse. Responde **sí** para autorizarla o **no** para descartarla."
        if cambio:
            return f"{cambio}\n\n---\n{aviso}"
        self._traza(s, "registro", "reglas", "respuesta ambigua al consentimiento", "ninguna", "no se guarda", "repetir pregunta")
        return aviso

    def _guardar(self, s: Sesion) -> str:
        """Escribe y vuelve a leer. Solo confirma si la fila recuperada coincide."""
        try:
            datos = validar_solicitud(s.borrador)
        except DatoInvalido as error:
            s.reiniciar()
            self._traza(s, "registro", "reglas", "validación final fallida", "validar_solicitud", "rechazado", "reiniciar registro")
            return f"No guardé la solicitud. {error} Escribe **registrar solicitud** para empezar de nuevo."
        reintento = s.id_solicitud is not None
        s.id_solicitud = s.id_solicitud or f"ST-{secrets.token_hex(4).upper()}"
        try:
            # En un reintento, la fila pudo guardarse antes de perder la conexión: así no se duplica
            fila = self.repo.recuperar(s.id_solicitud) if reintento else None
            if fila is None:
                self.repo.insertar({**datos, "id_solicitud": s.id_solicitud, "consentimiento": True, "origen": "chatbot_web"})
                fila = self.repo.recuperar(s.id_solicitud)
            if fila is None or any(fila[c] != datos[c] for c in CAMPOS):
                raise ErrorPersistencia("LecturaNoCoincide")
        except ErrorPersistencia as error:
            self._traza(s, "registro", "reglas", "consentimiento otorgado", "insertar_y_recuperar", f"fallo: {error}", "informar error y ofrecer reintento")
            return ("**No pude confirmar el registro** por un problema con la base de datos, así que no lo des por hecho. "
                    "Responde **sí** para reintentar, **no** para descartar o acude a la ventanilla de Soporte Técnico.")
        numero, estado = s.id_solicitud, fila["estado"]
        s.reiniciar()
        self._traza(s, "registro", "reglas", "consentimiento otorgado", "insertar_y_recuperar", f"éxito: {numero}", "confirmar al usuario")
        return f"Solicitud registrada. Tu número es **{numero}** y su estado es **{estado}**.\n\n¿Necesitas algo más?"

    def _descartar(self, s: Sesion, motivo: str) -> str:
        incierto = s.id_solicitud is not None
        s.reiniciar()
        self._traza(s, "registro", "reglas", motivo, "descartar_borrador", "sin nuevas escrituras", "ofrecer otra ayuda")
        if incierto:
            return ("Descarté el borrador. Como hubo un error al guardar, confirma en la ventanilla que no quedó "
                    "ningún registro. ¿Te ayudo con otra cosa?")
        return "No guardé ningún dato y descarté el borrador. ¿Te ayudo con otra cosa?"

    # --- Trazabilidad: nunca incluye el texto del usuario ni datos personales ---
    def _traza(self, s: Sesion, intencion, motor, condicion, operacion, resultado, accion):
        evento = {"sesion": s.id, "intencion": intencion, "motor": motor, "condicion": condicion,
                  "operacion": operacion, "resultado": resultado, "accion_posterior": accion}
        try:
            self.repo.registrar_ruteo(evento)
            guardado = "sí"
        except ErrorPersistencia:
            guardado = "no"
        s.traza.append({**evento, "log_guardado": guardado})
