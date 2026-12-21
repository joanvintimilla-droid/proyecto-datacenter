import time

from flask import flash, jsonify, redirect, render_template, request, session, url_for
from mysql.connector import Error as MySQLError

from app import app
from conexion.conexionBD import connectionBD
from controllers.funciones_areas import DURACION_ACCESO_SEGUNDOS
from controllers.funciones_codigos import consumirCodigo, demasiadosIntentos
# from controllers.funciones_home import lista_areasBD, lista_rolesBD
from controllers.funciones_home import (
    dataReportes,
    lista_areasBD,
    lista_rolesBD,
    lista_usuariosBD,
)
from controllers.funciones_login import (
    dataLoginSesion,
    existeAdministrador,
    info_perfil_session,
    procesar_update_perfil,
    recibeInsertRegisterUser,
    verificarPassword,
)


PATH_URL_LOGIN = "/public/login"


def _record_event(cursor, user_id, event_type, description):
    cursor.execute(
        """
        INSERT INTO registros
            (id_usuario, tipo_evento, tabla_afectada, descripcion, ip_address)
        VALUES (%s, %s, 'usuarios', %s, %s)
        """,
        (user_id, event_type, description, request.remote_addr),
    )


def _start_session(account):
    session.clear()
    session["conectado"] = True
    session["id"] = account["id_usuario"]
    session["name"] = f"{account['nombre']} {account['apellido']}"
    session["email"] = account["email"]
    session["rol"] = account["rol"]
    if account["rol"] == "usuario":
        # La luz del área permanece encendida 1 minuto desde el acceso
        session["acceso_hasta"] = int(time.time()) + DURACION_ACCESO_SEGUNDOS


def _render_login(email=""):
    try:
        initial_setup = not existeAdministrador()
    except MySQLError as error:
        app.logger.error("No se pudo consultar la configuración inicial: %s", error)
        initial_setup = False
    return render_template(
        f"{PATH_URL_LOGIN}/base_login.html",
        initial_setup=initial_setup,
        email=email,
    )


@app.before_request
def _verificar_fin_de_acceso():
    """El acceso de un usuario dura 1 minuto desde que entra. Al terminar,
    se cierra su sesión y debe pedir un código nuevo al administrador."""
    if request.endpoint in (None, "static", "loginCliente", "estadoDeAcceso", "cerraSesion"):
        return None
    if not (session.get("conectado") and session.get("rol") == "usuario"):
        return None
    if int(time.time()) < session.get("acceso_hasta", 0):
        return None

    user_id = session.get("id")
    try:
        with connectionBD() as connection:
            with connection.cursor() as cursor:
                _record_event(cursor, user_id, "logout", "Fin del acceso (venció el tiempo)")
                connection.commit()
    except MySQLError as error:
        app.logger.error("No se pudo registrar el fin del acceso: %s", error)
    session.clear()
    # El aviso se guarda en ambos casos: así se ve en el login aunque
    # quien detecte el fin del acceso sea la consulta automática de datos.
    flash("tu acceso terminó. Pide un código nuevo al administrador.", "error")
    if request.path.endswith("/datos"):
        return jsonify(error="Tu acceso terminó.", expirado=True), 401
    return redirect(url_for("inicio"))


#@app.route("/", methods=["GET"])
#def inicio():
#    if session.get("conectado"):
#       if session.get("rol") == "usuario":
#           return redirect(url_for("miArea"))
#       return render_template(
#           "public/base_cpanel.html", dataLogin=dataLoginSesion()
#       )
#    return _render_login()

 #Cambio  
@app.route("/", methods=["GET"])
def inicio():
    if session.get("conectado"):
        if session.get("rol") == "usuario":
            return redirect(url_for("miArea"))
        return render_template(
            "public/inicio_admin.html",
            dataLogin=dataLoginSesion(),
            areas=lista_areasBD(),
            usuarios=lista_usuariosBD(),
            registros=dataReportes()[:5],
        )
    return _render_login()


@app.route("/mi-perfil/<int:id>", methods=["GET"])
def perfil(id):
    if not session.get("conectado"):
        return redirect(url_for("inicio"))
    if session.get("rol") != "admin" and str(session.get("id")) != str(id):
        flash("No tienes permiso para ver este perfil.", "error")
        return redirect(url_for("inicio"))

    profile = info_perfil_session(id)
    if not profile:
        flash("No se encontró el usuario.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/perfil/perfil.html",
        info_perfil_session=profile,
        dataLogin=dataLoginSesion(),
        areas=lista_areasBD(),
        roles=lista_rolesBD(),
    )


@app.route("/register-user", methods=["GET"])
def cpanelRegisterUser():
    try:
        bootstrap = not existeAdministrador()
    except MySQLError as error:
        app.logger.error("No se pudo consultar la base de datos: %s", error)
        flash("No se pudo conectar a la base de datos.", "error")
        return redirect(url_for("inicio"))

    if not bootstrap and (
        not session.get("conectado") or session.get("rol") != "admin"
    ):
        flash("Solo un administrador puede registrar usuarios.", "error")
        return redirect(url_for("inicio"))

    return render_template(
        f"{PATH_URL_LOGIN}/auth_register.html",
        dataLogin=dataLoginSesion() if session.get("conectado") else None,
        areas=lista_areasBD(),
        roles=lista_rolesBD(),
        is_bootstrap=bootstrap,
    )


@app.route("/recovery-password", methods=["GET"])
def cpanelRecoveryPassUser():
    if session.get("conectado"):
        return redirect(url_for("inicio"))
    return render_template(f"{PATH_URL_LOGIN}/auth_forgot_password.html")


@app.route("/saved-register", methods=["POST"])
def cpanelRegisterUserBD():
    try:
        bootstrap = not existeAdministrador()
        if not bootstrap and (
            not session.get("conectado") or session.get("rol") != "admin"
        ):
            flash("Solo un administrador puede registrar usuarios.", "error")
            return redirect(url_for("inicio"))

        role = "admin" if bootstrap else request.form.get("selectRol", "usuario")
        if role == "usuario" and not request.form.get("selectArea"):
            flash("Un usuario debe tener un área asignada.", "error")
            return redirect(url_for("cpanelRegisterUser"))
        result = recibeInsertRegisterUser(
            request.form.get("email", "").strip().lower(),
            request.form.get("name", "").strip(),
            request.form.get("surname", "").strip(),
            request.form.get("selectArea"),
            role,
            request.form.get("pass_user", ""),
            bootstrap=bootstrap,
        )
        if not result:
            flash(
                "Verifica los datos: el correo podría existir o la configuración inicial ya se completó.",
                "error",
            )
            return redirect(url_for("cpanelRegisterUser"))

        flash(
            "Administrador inicial creado; ya puedes iniciar sesión."
            if bootstrap
            else "La cuenta fue creada correctamente.",
            "success",
        )
        return redirect(url_for("inicio" if bootstrap else "usuarios"))
    except MySQLError as error:
        app.logger.error("No se pudo crear el usuario: %s", error)
        flash("No se pudo crear la cuenta. Revisa los datos e inténtalo otra vez.", "error")
        return redirect(url_for("cpanelRegisterUser"))


@app.route("/actualizar-datos-perfil/<int:id>", methods=["POST"])
def actualizarPerfil(id):
    if not session.get("conectado"):
        flash("Primero debes iniciar sesión.", "error")
        return redirect(url_for("inicio"))

    respuesta = procesar_update_perfil(request.form, id)
    if respuesta == 1:
        if str(session.get("id")) == str(id):
            profile = info_perfil_session(id)[0]
            session["name"] = f"{profile['nombre']} {profile['apellido']}"
            session["email"] = profile["email"]
            session["rol"] = profile["rol"]
        flash("Los datos fueron actualizados correctamente.", "success")
        return redirect(url_for("perfil", id=id))
    if respuesta == 0:
        flash("La contraseña actual es incorrecta o el usuario no existe.", "error")
    elif respuesta == 2:
        flash("Las nuevas contraseñas no coinciden.", "error")
    elif respuesta == 4:
        flash("Ingresa tu contraseña actual para cambiarla.", "error")
    elif respuesta == "forbidden":
        flash("No tienes permiso para actualizar este perfil.", "error")
    else:
        flash("Revisa los datos del perfil (un usuario debe tener un área).", "error")
    return redirect(url_for("perfil", id=id))


@app.route("/login", methods=["GET", "POST"])
def loginCliente():
    if session.get("conectado"):
        return redirect(url_for("inicio"))
    if request.method == "GET":
        return _render_login()

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("pass_user", "")
    code = request.form.get("codigo_temporal", "").strip()
    if not email or not password:
        flash("Ingresa tu correo y contraseña.", "error")
        return _render_login(email)

    try:
        with connectionBD() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    """
                    SELECT u.id_usuario, u.nombre, u.apellido, u.email,
                           u.password_hash, u.rol, u.activo, u.id_area,
                           a.activo AS area_activa
                    FROM usuarios AS u
                    LEFT JOIN areas AS a ON a.id_area = u.id_area
                    WHERE u.email = %s
                    LIMIT 1
                    """,
                    (email,),
                )
                account = cursor.fetchone()

                if account and demasiadosIntentos(cursor, account["id_usuario"]):
                    flash(
                        "Demasiados intentos fallidos. Espera unos minutos "
                        "e inténtalo de nuevo.",
                        "error",
                    )
                    return _render_login(email)

                valid_password = bool(
                    account
                    and account["activo"]
                    and verificarPassword(account["password_hash"], password)
                )
                if not valid_password:
                    _record_event(
                        cursor,
                        account["id_usuario"] if account else None,
                        "login_fallido",
                        "Correo o contraseña incorrectos",
                    )
                    connection.commit()
                    flash("Correo, contraseña o código incorrectos.", "error")
                    return _render_login(email)

                if account["rol"] == "usuario":
                    # El usuario necesita un área activa Y el código temporal
                    motivo = None
                    if not account["id_area"]:
                        motivo = "No tienes un área asignada."
                    elif not account["area_activa"]:
                        motivo = "Tu área está inactiva."
                    elif not consumirCodigo(account["id_usuario"], code):
                        motivo = (
                            "El código temporal es incorrecto, ya se usó o "
                            "expiró. Pide uno nuevo al administrador."
                        )
                    if motivo:
                        _record_event(
                            cursor,
                            account["id_usuario"],
                            "login_fallido",
                            motivo[:200],
                        )
                        connection.commit()
                        flash(motivo, "error")
                        return _render_login(email)
                elif account["rol"] != "admin":
                    _record_event(
                        cursor,
                        account["id_usuario"],
                        "login_fallido",
                        "Rol de usuario no reconocido",
                    )
                    connection.commit()
                    flash("La cuenta no tiene un rol válido.", "error")
                    return _render_login(email)

                _record_event(
                    cursor,
                    account["id_usuario"],
                    "login_exitoso",
                    "Ingreso de administrador"
                    if account["rol"] == "admin"
                    else "Ingreso de usuario con código temporal",
                )
                connection.commit()
                _start_session(account)
                return redirect(url_for("inicio"))
    except MySQLError as error:
        app.logger.error("No se pudo completar el inicio de sesión: %s", error)
        flash("No se pudo completar el inicio de sesión. Revisa la conexión y vuelve a intentar.", "error")
        return _render_login(email)


@app.route("/closed-session", methods=["GET"])
def cerraSesion():
    if session.get("conectado"):
        try:
            with connectionBD() as connection:
                with connection.cursor() as cursor:
                    _record_event(
                        cursor,
                        session["id"],
                        "logout",
                        "Cierre de sesión",
                    )
                    connection.commit()
        except MySQLError as error:
            app.logger.error("No se pudo registrar el cierre de sesión: %s", error)
        session.clear()
        flash("Tu sesión fue cerrada correctamente.", "success")
    return redirect(url_for("inicio"))
