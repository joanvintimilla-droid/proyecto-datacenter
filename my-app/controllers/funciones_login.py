from flask import session
from werkzeug.security import check_password_hash, generate_password_hash

from conexion.conexionBD import connectionBD


VALID_ROLES = {"admin", "usuario"}


def existeAdministrador():
    with connectionBD() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM usuarios WHERE rol = 'admin' LIMIT 1"
            )
            return cursor.fetchone() is not None


def recibeInsertRegisterUser(
    email, name, surname, id_area, id_rol, pass_user, bootstrap=False
):
    if not email or not name or not surname or not pass_user:
        return False

    role = "admin" if bootstrap else id_rol
    if role not in VALID_ROLES:
        return False

    password_hash = generate_password_hash(pass_user, method="scrypt")
    area_id = id_area or None
    if role == "usuario" and not area_id:
        return False  # un usuario necesita un área asignada

    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            if bootstrap:
                cursor.execute("SELECT id_usuario FROM usuarios FOR UPDATE")
                cursor.fetchall()
                cursor.execute(
                    "SELECT 1 FROM usuarios WHERE rol = 'admin' LIMIT 1"
                )
                if cursor.fetchone():
                    return False

            cursor.execute(
                "SELECT 1 FROM usuarios WHERE email = %s LIMIT 1",
                (email,),
            )
            if cursor.fetchone():
                return False

            cursor.execute(
                """
                INSERT INTO usuarios
                    (nombre, apellido, email, password_hash, rol, id_area)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (name, surname, email, password_hash, role, area_id),
            )
            user_id = cursor.lastrowid
            cursor.execute(
                """
                INSERT INTO registros
                    (id_usuario, tipo_evento, tabla_afectada, descripcion)
                VALUES (%s, 'insert', 'usuarios', 'Cuenta creada')
                """,
                (user_id,),
            )
            connection.commit()
            return cursor.rowcount


def verificarPassword(password_hash, password):
    try:
        return check_password_hash(password_hash, password)
    except (TypeError, ValueError):
        return False


def info_perfil_session(user_id):
    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT u.id_usuario, u.nombre, u.apellido, u.email, u.id_area,
                       u.rol, u.activo, a.nombre AS nombre_area
                FROM usuarios AS u
                LEFT JOIN areas AS a ON a.id_area = u.id_area
                WHERE u.id_usuario = %s
                """,
                (user_id,),
            )
            account = cursor.fetchone()
            return [account] if account else []


def procesar_update_perfil(data_form, user_id):
    actor_is_admin = session.get("rol") == "admin"
    is_self = str(session.get("id")) == str(user_id)
    if not actor_is_admin and not is_self:
        return "forbidden"

    with connectionBD() as connection:
        with connection.cursor(dictionary=True) as cursor:
            cursor.execute(
                """
                SELECT id_usuario, nombre, apellido, email, id_area, rol,
                       password_hash
                FROM usuarios
                WHERE id_usuario = %s
                """,
                (user_id,),
            )
            account = cursor.fetchone()
            if not account:
                return 0

            name = data_form.get("name", "").strip()
            surname = data_form.get("surname", "").strip()
            email = data_form.get("email", account["email"]).strip()
            area_id = (
                data_form.get("selectArea") or None
                if actor_is_admin
                else account["id_area"]
            )
            role = (
                data_form.get("selectRol", account["rol"])
                if actor_is_admin
                else account["rol"]
            )
            if not name or not surname or role not in VALID_ROLES:
                return 3
            if role == "usuario" and not area_id:
                return 3  # un usuario necesita un área asignada

            new_password = data_form.get("new_pass_user", "")
            if new_password:
                if new_password != data_form.get("repetir_pass_user", ""):
                    return 2
                if is_self:
                    current_password = data_form.get("pass_actual", "")
                    if not current_password:
                        return 4
                    if not verificarPassword(
                        account["password_hash"], current_password
                    ):
                        return 0
                password_hash = generate_password_hash(
                    new_password, method="scrypt"
                )
                cursor.execute(
                    """
                    UPDATE usuarios
                    SET nombre = %s, apellido = %s, email = %s, id_area = %s,
                        rol = %s, password_hash = %s
                    WHERE id_usuario = %s
                    """,
                    (name, surname, email, area_id, role, password_hash, user_id),
                )
            else:
                cursor.execute(
                    """
                    UPDATE usuarios
                    SET nombre = %s, apellido = %s, email = %s, id_area = %s,
                        rol = %s
                    WHERE id_usuario = %s
                    """,
                    (name, surname, email, area_id, role, user_id),
                )

            cursor.execute(
                """
                INSERT INTO registros
                    (id_usuario, tipo_evento, tabla_afectada, descripcion)
                VALUES (%s, 'update', 'usuarios', 'Perfil actualizado')
                """,
                (user_id,),
            )
            connection.commit()
            return 1


def dataLoginSesion():
    return {
        "id": session["id"],
        "name": session["name"],
        "email": session["email"],
        "rol": session["rol"],
    }
