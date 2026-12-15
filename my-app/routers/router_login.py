from flask import flash, redirect, render_template, request, session, url_for
from mysql.connector import Error as MySQLError

from app import app
from conexion.conexionBD import connectionBD
from controllers.funciones_home import lista_areasBD, lista_rolesBD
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


def _render_login():
    try:
        initial_setup = not existeAdministrador()
    except MySQLError as error:
        app.logger.error("No se pudo consultar la configuración inicial: %s", error)
        initial_setup = False
    return render_template(
        f"{PATH_URL_LOGIN}/base_login.html",
        initial_setup=initial_setup,
    )


@app.route("/", methods=["GET"])
def inicio():
    if session.get("conectado"):
        return render_template(
            "public/base_cpanel.html", dataLogin=dataLoginSesion()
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
        flash("Revisa los datos del perfil.", "error")
    return redirect(url_for("perfil", id=id))


@app.route("/login", methods=["GET", "POST"])
def loginCliente():
    if session.get("conectado"):
        return redirect(url_for("inicio"))
    if request.method == "GET":
        return _render_login()

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("pass_user", "")
    if not email or not password:
        flash("Ingresa tu correo y contraseña.", "error")
        return _render_login()

    try:
        with connectionBD() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    """
                    SELECT id_usuario, nombre, apellido, email, password_hash,
                           rol, activo
                    FROM usuarios
                    WHERE email = %s
                    LIMIT 1
                    """,
                    (email,),
                )
                account = cursor.fetchone()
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
                    flash("Correo o contraseña incorrectos.", "error")
                    return _render_login()

                if account["rol"] == "usuario":
                    if not app.config["OTP_LOCAL_TEST"]:
                        flash(
                            "El envío de códigos OTP no está configurado. "
                            "Activa OTP_LOCAL_TEST solo para pruebas locales.",
                            "error",
                        )
                        return _render_login()

                    cursor.callproc(
                        "sp_generar_codigo", (account["id_usuario"],)
                    )
                    test_code = None
                    for result in cursor.stored_results():
                        row = result.fetchone()
                        if row:
                            test_code = row.get("codigo")
                    if not test_code:
                        raise RuntimeError(
                            "sp_generar_codigo no devolvió el código creado."
                        )
                    connection.commit()

                    session.clear()
                    session["otp_pending_user_id"] = account["id_usuario"]
                    session["otp_test_code"] = test_code
                    return redirect(url_for("verificarCodigo"))

                if account["rol"] != "admin":
                    _record_event(
                        cursor,
                        account["id_usuario"],
                        "login_fallido",
                        "Rol de usuario no reconocido",
                    )
                    connection.commit()
                    flash("La cuenta no tiene un rol válido.", "error")
                    return _render_login()

                _record_event(
                    cursor,
                    account["id_usuario"],
                    "login_exitoso",
                    "Ingreso de administrador",
                )
                connection.commit()
                _start_session(account)
                return redirect(url_for("inicio"))
    except (MySQLError, RuntimeError) as error:
        app.logger.error("No se pudo completar el inicio de sesión: %s", error)
        flash("No se pudo completar el inicio de sesión. Revisa la conexión y vuelve a intentar.", "error")
        return _render_login()


@app.route("/verify-code", methods=["GET", "POST"])
def verificarCodigo():
    user_id = session.get("otp_pending_user_id")
    if not user_id:
        return redirect(url_for("inicio"))
    if not app.config["OTP_LOCAL_TEST"]:
        session.clear()
        flash("La verificación OTP local está desactivada.", "error")
        return redirect(url_for("inicio"))
    if request.method == "GET":
        return render_template(
            f"{PATH_URL_LOGIN}/auth_otp.html",
            test_code=session.get("otp_test_code"),
        )

    code = request.form.get("code", "")
    if len(code) != 6 or not code.isdigit():
        flash("El código debe tener exactamente 6 dígitos.", "error")
        return render_template(
            f"{PATH_URL_LOGIN}/auth_otp.html",
            test_code=session.get("otp_test_code"),
        )

    try:
        with connectionBD() as connection:
            with connection.cursor(dictionary=True) as cursor:
                cursor.execute(
                    """
                    SELECT id_usuario, nombre, apellido, email, rol, activo
                    FROM usuarios
                    WHERE id_usuario = %s
                    """,
                    (user_id,),
                )
                account = cursor.fetchone()
                if not account or not account["activo"]:
                    session.clear()
                    flash("La cuenta no está activa.", "error")
                    return redirect(url_for("inicio"))

                result = cursor.callproc(
                    "sp_validar_codigo",
                    (user_id, code, request.remote_addr or "", 0),
                )
                if int(result[3]) == 1:
                    connection.commit()
                    _start_session(account)
                    return redirect(url_for("inicio"))

                connection.commit()
                flash("El código es incorrecto, ya se usó o expiró.", "error")
                return render_template(
                    f"{PATH_URL_LOGIN}/auth_otp.html",
                    test_code=session.get("otp_test_code"),
                )
    except MySQLError as error:
        app.logger.error("No se pudo validar el código OTP: %s", error)
        flash("No se pudo validar el código. Inténtalo otra vez.", "error")
        return render_template(
            f"{PATH_URL_LOGIN}/auth_otp.html",
            test_code=session.get("otp_test_code"),
        )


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
