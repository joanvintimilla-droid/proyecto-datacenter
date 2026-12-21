"""Acceso por área y datos de demostración de cada área."""
import random
import unicodedata

from flask import session

from conexion.conexionBD import connectionBD

DURACION_ACCESO_SEGUNDOS = 60  # tiempo que permanece encendida la luz


def slugArea(nombre):
    """'Baterías' -> 'baterias' (para elegir la plantilla del área)."""
    texto = unicodedata.normalize("NFKD", nombre or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.strip().lower().replace(" ", "-")


def obtenerArea(id_area):
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id_area, nombre AS nombre_area, descripcion, activo "
                "FROM areas WHERE id_area = %s",
                (id_area,),
            )
            return cursor.fetchone()


def areaDelUsuario(id_usuario):
    """Área asignada al usuario (consulta la BD en cada petición, así un
    cambio hecho por el admin se aplica de inmediato)."""
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT u.id_area, u.activo AS usuario_activo
                FROM usuarios AS u WHERE u.id_usuario = %s
                """,
                (id_usuario,),
            )
            return cursor.fetchone()


def puedeEntrarAlArea(id_area):
    """Reglas de acceso: el admin ve todo; el usuario SOLO su área y solo
    si el área está activa."""
    if not session.get("conectado"):
        return False, "Primero debes iniciar sesión."
    area = obtenerArea(id_area)
    if not area:
        return False, "El área no existe."
    if session.get("rol") == "admin":
        return True, area
    cuenta = areaDelUsuario(session["id"])
    if not cuenta or not cuenta["usuario_activo"]:
        return False, "Tu cuenta no está activa."
    if cuenta["id_area"] != area["id_area"]:
        return False, "No tienes permiso para entrar a esta área."
    if not area["activo"]:
        return False, "El área está inactiva."
    return True, area


# ---------------------------------------------------------------------
# Datos simulados (no hay sensores reales; sirven para la demostración)
# ---------------------------------------------------------------------
def datosArea(slug):
    r = random.uniform
    if slug == "monitoreo":
        return {
            "temperatura": round(r(21, 26), 1),
            "humedad": round(r(40, 55), 1),
            "alertas": random.choice([0, 0, 0, 1, 2]),
            "puertas": random.choice(["Cerradas", "Cerradas", "Cerradas", "1 abierta"]),
        }
    if slug == "baterias":
        return {
            "bancos": [
                {"nombre": f"Banco {i}", "carga": round(r(72, 100)),
                 "estado": random.choice(["Cargando", "Completo", "En espera"])}
                for i in range(1, 5)
            ],
            "autonomia_min": round(r(35, 60)),
            "modo": random.choice(["Red eléctrica", "Red eléctrica", "Respaldo"]),
        }
    if slug == "servidores":
        return {
            "servidores": [
                {"nombre": f"SRV-{i:02d}",
                 "rack": f"Rack {1 + (i - 1) // 3}",
                 "estado": random.choice(["En línea"] * 5 + ["Fuera de línea"]),
                 "cpu": round(r(8, 92)), "ram": round(r(25, 88))}
                for i in range(1, 7)
            ],
        }
    if slug == "ventilacion":
        return {
            "ventiladores": [
                {"nombre": f"Ventilador {i}", "rpm": round(r(1400, 2600)),
                 "estado": random.choice(["Normal"] * 5 + ["Alto"])}
                for i in range(1, 5)
            ],
            "zonas": [
                {"zona": z, "temp": round(r(20, 28), 1)}
                for z in ("Pasillo frío", "Pasillo caliente", "Techo")
            ],
        }
    return {}
