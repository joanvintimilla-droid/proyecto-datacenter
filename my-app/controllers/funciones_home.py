import datetime
from pathlib import Path

import openpyxl
from flask import send_file, session

from conexion.conexionBD import connectionBD


def buscarAreaBD(search):
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id_area, nombre AS nombre_area
                FROM areas
                WHERE nombre LIKE %s
                ORDER BY nombre
                """,
                (f"%{search}%",),
            )
            return cursor.fetchall()


def lista_usuariosBD():
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT u.id_usuario, u.email, u.nombre AS nombre_usuario,
                       u.apellido AS apellido_usuario, u.id_area, u.rol,
                       u.activo, a.nombre AS nombre_area
                FROM usuarios AS u
                LEFT JOIN areas AS a ON a.id_area = u.id_area
                ORDER BY u.id_usuario
                """
            )
            return cursor.fetchall()


def lista_areasBD():
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                "SELECT id_area, nombre AS nombre_area FROM areas ORDER BY nombre"
            )
            return cursor.fetchall()


def lista_rolesBD():
    return [
        {"id_rol": "admin", "nombre_rol": "Administrador"},
        {"id_rol": "usuario", "nombre_rol": "Usuario"},
    ]


def eliminarUsuario(user_id):
    with connectionBD() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM usuarios WHERE id_usuario = %s", (user_id,))
            if cursor.rowcount:
                cursor.execute(
                    """
                    INSERT INTO registros
                        (id_usuario, tipo_evento, tabla_afectada, descripcion)
                    VALUES (%s, 'delete', 'usuarios', 'Usuario eliminado')
                    """,
                    (session["id"],),
                )
            connection.commit()
            return cursor.rowcount


def eliminarArea(area_id):
    with connectionBD() as connection:
        with connection.cursor() as cursor:
            cursor.execute("DELETE FROM areas WHERE id_area = %s", (area_id,))
            if cursor.rowcount:
                cursor.execute(
                    """
                    INSERT INTO registros
                        (id_usuario, tipo_evento, tabla_afectada, descripcion)
                    VALUES (%s, 'delete', 'areas', 'Área eliminada')
                    """,
                    (session["id"],),
                )
            connection.commit()
            return cursor.rowcount


def dataReportes():
    query = """
        SELECT r.id_registro, u.email, r.tipo_evento, r.tabla_afectada,
               r.descripcion, r.fecha_hora
        FROM registros AS r
        LEFT JOIN usuarios AS u ON u.id_usuario = r.id_usuario
    """
    params = ()
    if session.get("rol") != "admin":
        query += " WHERE r.id_usuario = %s"
        params = (session["id"],)
    query += " ORDER BY r.fecha_hora DESC, r.id_registro DESC"

    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(query, params)
            return cursor.fetchall()


def lastAccessBD(user_id):
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT fecha_hora, descripcion
                FROM registros
                WHERE id_usuario = %s AND tipo_evento = 'login_exitoso'
                ORDER BY fecha_hora DESC, id_registro DESC
                LIMIT 1
                """,
                (user_id,),
            )
            return cursor.fetchone()


def generarReporteExcel():
    reportes = dataReportes()
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.append(
        ("ID", "CORREO", "EVENTO", "TABLA", "DESCRIPCIÓN", "FECHA Y HORA")
    )

    for reporte in reportes:
        sheet.append(
            (
                reporte["id_registro"],
                reporte["email"],
                reporte["tipo_evento"],
                reporte["tabla_afectada"],
                reporte["descripcion"],
                reporte["fecha_hora"],
            )
        )

    report_dir = Path(__file__).resolve().parents[1] / "static" / "downloads-excel"
    report_dir.mkdir(parents=True, exist_ok=True)
    filename = (
        f"Reporte_registros_{session['id']}_"
        f"{datetime.datetime.now().strftime('%Y_%m_%d')}.xlsx"
    )
    report_path = report_dir / filename
    workbook.save(report_path)
    return send_file(report_path, as_attachment=True)


def guardarArea(area_name):
    with connectionBD() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "INSERT INTO areas (nombre) VALUES (%s)",
                (area_name,),
            )
            cursor.execute(
                """
                INSERT INTO registros
                    (id_usuario, tipo_evento, tabla_afectada, descripcion)
                VALUES (%s, 'insert', 'areas', 'Área creada')
                """,
                (session["id"],),
            )
            connection.commit()
            return cursor.rowcount


def actualizarArea(area_id, area_name):
    with connectionBD() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE areas SET nombre = %s WHERE id_area = %s",
                (area_name, area_id),
            )
            if cursor.rowcount:
                cursor.execute(
                    """
                    INSERT INTO registros
                        (id_usuario, tipo_evento, tabla_afectada, descripcion)
                    VALUES (%s, 'update', 'areas', 'Área actualizada')
                    """,
                    (session["id"],),
                )
            connection.commit()
            return cursor.rowcount
