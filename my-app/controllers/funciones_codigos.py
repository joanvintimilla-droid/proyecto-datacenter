"""Códigos temporales de acceso (doble validación).

El administrador genera para un usuario un código de 4 dígitos que vale
1 minuto y se puede usar una sola vez. Todas las fechas usan el reloj de
MySQL (NOW()) para que creación y expiración siempre sean coherentes.
"""
import secrets

from conexion.conexionBD import connectionBD

DURACION_CODIGO_SEGUNDOS = 60
LONGITUD_CODIGO = 4
MAX_INTENTOS_FALLIDOS = 5       # intentos fallidos permitidos...
VENTANA_INTENTOS_MINUTOS = 5    # ...dentro de esta ventana de tiempo


def _nuevo_codigo():
    return str(secrets.randbelow(10 ** LONGITUD_CODIGO)).zfill(LONGITUD_CODIGO)


def generarCodigoUsuario(id_usuario, id_admin):
    """Crea un código nuevo e invalida los anteriores del usuario.

    Devuelve un dict con el código y los segundos de vigencia, o None si el
    usuario no existe, no está activo, no es de rol 'usuario' o no tiene un
    área activa asignada.
    """
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT u.id_usuario
                FROM usuarios AS u
                JOIN areas AS a ON a.id_area = u.id_area
                WHERE u.id_usuario = %s AND u.rol = 'usuario'
                  AND u.activo = 1 AND a.activo = 1
                """,
                (id_usuario,),
            )
            if not cursor.fetchone():
                return None

            # Solo puede haber un código vigente por usuario
            cursor.execute(
                "UPDATE generar_codigo SET usado = 1 "
                "WHERE id_usuario = %s AND usado = 0",
                (id_usuario,),
            )
            codigo = _nuevo_codigo()
            cursor.execute(
                """
                INSERT INTO generar_codigo
                    (id_usuario, generado_por, codigo, fecha_creacion,
                     fecha_expiracion)
                VALUES (%s, %s, %s, NOW(),
                        DATE_ADD(NOW(), INTERVAL %s SECOND))
                """,
                (id_usuario, id_admin, codigo, DURACION_CODIGO_SEGUNDOS),
            )
            cursor.execute(
                """
                INSERT INTO registros
                    (id_usuario, tipo_evento, tabla_afectada, descripcion)
                VALUES (%s, 'insert', 'generar_codigo', %s)
                """,
                (id_admin, f"Código temporal generado para usuario {id_usuario}"),
            )
            connection.commit()
            return {"codigo": codigo, "segundos": DURACION_CODIGO_SEGUNDOS}


def consumirCodigo(id_usuario, codigo):
    """Marca el código como usado si es correcto y sigue vigente.

    La comprobación y el marcado son una sola sentencia UPDATE, así dos
    intentos simultáneos no pueden usar el mismo código dos veces.
    """
    if not codigo or len(codigo) != LONGITUD_CODIGO or not codigo.isdigit():
        return False
    with connectionBD() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                UPDATE generar_codigo SET usado = 1
                WHERE id_usuario = %s AND codigo = %s AND usado = 0
                  AND fecha_expiracion > NOW()
                """,
                (id_usuario, codigo),
            )
            connection.commit()
            return cursor.rowcount == 1


def hayCodigoVigente(cursor, id_usuario):
    cursor.execute(
        """
        SELECT 1 FROM generar_codigo
        WHERE id_usuario = %s AND usado = 0 AND fecha_expiracion > NOW()
        LIMIT 1
        """,
        (id_usuario,),
    )
    return cursor.fetchone() is not None


def demasiadosIntentos(cursor, id_usuario):
    """Bloqueo temporal tras varios inicios de sesión fallidos seguidos."""
    cursor.execute(
        """
        SELECT COUNT(*) AS n FROM registros
        WHERE id_usuario = %s AND tipo_evento = 'login_fallido'
          AND fecha_hora > DATE_SUB(NOW(), INTERVAL %s MINUTE)
        """,
        (id_usuario, VENTANA_INTENTOS_MINUTOS),
    )
    return cursor.fetchone()["n"] >= MAX_INTENTOS_FALLIDOS


def estadoAcceso(email):
    """True si ese correo puede entrar ahora (alimenta el foquito del login).

    Un correo inexistente devuelve lo mismo que uno sin permiso (False),
    para no revelar qué cuentas existen.
    """
    if not email:
        return False
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT u.id_usuario, u.rol, u.activo,
                       a.activo AS area_activa
                FROM usuarios AS u
                LEFT JOIN areas AS a ON a.id_area = u.id_area
                WHERE u.email = %s LIMIT 1
                """,
                (email,),
            )
            cuenta = cursor.fetchone()
            if not cuenta or not cuenta["activo"]:
                return False
            if cuenta["rol"] == "admin":
                return True
            if not cuenta["area_activa"]:
                return False
            return hayCodigoVigente(cursor, cuenta["id_usuario"])
