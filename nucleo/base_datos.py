"""Persistencia. Supabase es la base del proyecto; SQLite sirve para probar sin cuentas."""
import sqlite3
from datetime import datetime, timezone

COLUMNAS = ("id_solicitud", "nombre", "correo_electronico", "tipo_consulta", "laboratorio",
            "descripcion", "consentimiento", "origen")
COLUMNAS_LOG = ("sesion", "intencion", "motor", "condicion", "operacion", "resultado", "accion_posterior")


class ErrorPersistencia(Exception):
    """La operación no pudo completarse o comprobarse."""


class RepositorioSupabase:
    nombre = "Supabase"

    def __init__(self, url: str, clave: str):
        from supabase import create_client
        self.cliente = create_client(url, clave)

    def insertar(self, solicitud: dict) -> None:
        try:
            self.cliente.table("solicitudes").insert({c: solicitud[c] for c in COLUMNAS}).execute()
        except Exception as error:
            raise ErrorPersistencia(type(error).__name__) from error

    def recuperar(self, id_solicitud: str) -> dict | None:
        try:
            filas = self.cliente.table("solicitudes").select("*").eq("id_solicitud", id_solicitud).execute().data
        except Exception as error:
            raise ErrorPersistencia(type(error).__name__) from error
        return filas[0] if filas else None

    def registrar_ruteo(self, evento: dict) -> None:
        try:
            self.cliente.table("log_ruteo").insert({c: evento[c] for c in COLUMNAS_LOG}).execute()
        except Exception as error:
            raise ErrorPersistencia(type(error).__name__) from error


class RepositorioSQLite:
    nombre = "SQLite local (solo pruebas)"

    def __init__(self, ruta: str = "pruebas_local.db"):
        self.ruta = ruta
        self._ejecutar("""create table if not exists solicitudes (
            id_solicitud text primary key, nombre text not null, correo_electronico text not null,
            tipo_consulta text not null, laboratorio text not null, descripcion text not null,
            consentimiento integer not null check (consentimiento = 1), origen text not null,
            estado text not null default 'Pendiente', fecha_registro text not null)""")
        self._ejecutar("""create table if not exists log_ruteo (
            id integer primary key, fecha text not null, sesion text, intencion text, motor text,
            condicion text, operacion text, resultado text, accion_posterior text)""")

    def _ejecutar(self, sql: str, valores=()) -> list[dict]:
        conexion = None
        try:
            conexion = sqlite3.connect(self.ruta)
            conexion.row_factory = sqlite3.Row
            with conexion:
                return [dict(f) for f in conexion.execute(sql, valores).fetchall()]
        except sqlite3.Error as error:
            raise ErrorPersistencia(type(error).__name__) from error
        finally:
            if conexion:
                conexion.close()

    def _insertar(self, tabla: str, columnas, fila: dict, columna_fecha: str) -> None:
        nombres = [*columnas, columna_fecha]
        valores = [fila[c] for c in columnas] + [datetime.now(timezone.utc).isoformat()]
        self._ejecutar(f"insert into {tabla} ({','.join(nombres)}) values ({','.join('?' * len(nombres))})", valores)

    def insertar(self, solicitud: dict) -> None:
        self._insertar("solicitudes", COLUMNAS, solicitud, "fecha_registro")

    def recuperar(self, id_solicitud: str) -> dict | None:
        filas = self._ejecutar("select * from solicitudes where id_solicitud = ?", (id_solicitud,))
        return filas[0] if filas else None

    def registrar_ruteo(self, evento: dict) -> None:
        self._insertar("log_ruteo", COLUMNAS_LOG, evento, "fecha")


class RepositorioConFallo:
    """Simula la caída de la tabla de solicitudes (prueba P7)."""

    def __init__(self, real):
        self.real = real
        self.nombre = real.nombre

    def insertar(self, solicitud: dict) -> None:
        raise ErrorPersistencia("FalloSimulado")

    def recuperar(self, id_solicitud: str) -> dict | None:
        raise ErrorPersistencia("FalloSimulado")

    def registrar_ruteo(self, evento: dict) -> None:
        self.real.registrar_ruteo(evento)
