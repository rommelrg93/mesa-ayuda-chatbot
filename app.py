"""Interfaz web del chatbot. Ejecutar con: streamlit run app.py"""
import streamlit as st

from nucleo.base_datos import ErrorPersistencia, RepositorioConFallo, RepositorioSQLite, RepositorioSupabase
from nucleo.clasificador import ClasificadorConRespaldo, ClasificadorGemini, ClasificadorReglas
from nucleo.conocimiento import BaseConocimiento
from nucleo.orquestador import Orquestador, Sesion

st.set_page_config(page_title="Mesa de ayuda de laboratorios", page_icon="🛠️")


def secreto(nombre: str, defecto: str = "") -> str:
    try:
        return st.secrets.get(nombre, defecto)
    except FileNotFoundError:
        return defecto


@st.cache_resource
def componentes():
    base = BaseConocimiento()
    clasificador = ClasificadorReglas(base)
    if secreto("GEMINI_API_KEY"):
        gemini = ClasificadorGemini(base, secreto("GEMINI_API_KEY"), secreto("GEMINI_MODELO", "gemini-3.5-flash-lite"))
        clasificador = ClasificadorConRespaldo(gemini, clasificador)
    if secreto("SUPABASE_URL") and secreto("SUPABASE_SECRET_KEY"):
        repo = RepositorioSupabase(secreto("SUPABASE_URL"), secreto("SUPABASE_SECRET_KEY"))
    else:
        repo = RepositorioSQLite()
    return base, clasificador, repo


BIENVENIDA = ("Hola. Soy el asistente virtual de Soporte Técnico de laboratorios. Puedo responder preguntas "
              "frecuentes o registrar una solicitud. ¿Qué necesitas?")

try:
    base, clasificador, repo = componentes()
except ErrorPersistencia:
    st.error("La base de datos no está disponible. Intenta más tarde.")
    st.stop()

if "sesion" not in st.session_state:
    st.session_state.sesion = Sesion()
    st.session_state.mensajes = [("assistant", BIENVENIDA)]
sesion = st.session_state.sesion

st.title("Mesa de ayuda de laboratorios")
st.caption("Prototipo académico de una organización ficticia. Usa solo datos inventados. "
           "Tus consultas pueden procesarse con Gemini.")

with st.sidebar:
    st.subheader("Panel de evaluación")
    st.write(f"**Base de datos:** {repo.nombre}")
    st.write(f"**Clasificador:** {'Gemini con respaldo de reglas' if secreto('GEMINI_API_KEY') else 'solo reglas'}")
    fallo = st.toggle("Simular caída de la base (P7)")
    if st.button("Nueva conversación"):
        del st.session_state.sesion
        st.rerun()

for rol, texto in st.session_state.mensajes:
    st.chat_message(rol).markdown(texto)

if entrada := st.chat_input("Escribe tu consulta"):
    st.chat_message("user").markdown(entrada)
    orquestador = Orquestador(clasificador, base, RepositorioConFallo(repo) if fallo else repo)
    with st.chat_message("assistant"):
        with st.spinner("Procesando..."):
            respuesta = orquestador.procesar(entrada, sesion)
        st.markdown(respuesta)
    st.session_state.mensajes += [("user", entrada), ("assistant", respuesta)]

if sesion.traza:
    with st.expander("Decisiones del orquestador", expanded=False):
        st.dataframe(sesion.traza, hide_index=True)
