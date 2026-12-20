import time

from flask import (
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from mysql.connector import IntegrityError, Error as MySQLError

from app import app
from controllers.funciones_areas import (
    areaDelUsuario,
    datosArea,
    puedeEntrarAlArea,
    slugArea,
)
from controllers.funciones_codigos import estadoAcceso, generarCodigoUsuario
from controllers.funciones_home import (
    actualizarArea,
    cambiarEstadoArea,
    dataReportes,
    eliminarArea,
    eliminarUsuario,
    generarReporteExcel,
    guardarArea,
    lastAccessBD,
    lista_areasBD,
    lista_usuariosBD,
    lista_usuarios_con_areaBD,
)
from controllers.funciones_login import dataLoginSesion


def _is_admin():
    return session.get("conectado") and session.get("rol") == "admin"


@app.route("/lista-de-areas", methods=["GET"])
def lista_areas():
    if not _is_admin():
        flash("Solo un administrador puede gestionar las áreas.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/usuarios/lista_areas.html",
        areas=lista_areasBD(),
        dataLogin=dataLoginSesion(),
    )


@app.route("/lista-de-usuarios", methods=["GET"])
def usuarios():
    if not _is_admin():
        flash("Solo un administrador puede gestionar los usuarios.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/usuarios/lista_usuarios.html",
        resp_usuariosBD=lista_usuariosBD(),
        dataLogin=dataLoginSesion(),
    )


@app.route("/borrar-usuario/<int:id>", methods=["GET"])
def borrarUsuario(id):
    if not _is_admin():
        flash("Solo un administrador puede eliminar usuarios.", "error")
        return redirect(url_for("inicio"))
    if id == session.get("id"):
        flash("No puedes eliminar tu propia cuenta.", "error")
        return redirect(url_for("usuarios"))

    try:
        if eliminarUsuario(id):
            flash("El usuario fue eliminado correctamente.", "success")
        else:
            flash("No se encontró el usuario.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo eliminar el usuario: %s", error)
        flash("No se pudo eliminar el usuario.", "error")
    return redirect(url_for("usuarios"))


@app.route("/borrar-area/<int:id_area>", methods=["GET"])
def borrarArea(id_area):
    if not _is_admin():
        flash("Solo un administrador puede eliminar áreas.", "error")
        return redirect(url_for("inicio"))
    try:
        if eliminarArea(id_area):
            flash("El área fue eliminada correctamente.", "success")
        else:
            flash("No se encontró el área.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo eliminar el área: %s", error)
        flash("No se pudo eliminar el área.", "error")
    return redirect(url_for("lista_areas"))


@app.route("/descargar-informe-accesos", methods=["GET"])
def reporteBD():
    if not session.get("conectado"):
        flash("Primero debes iniciar sesión.", "error")
        return redirect(url_for("inicio"))
    return generarReporteExcel()


@app.route("/reporte-accesos", methods=["GET"])
def reporteAccesos():
    if not session.get("conectado"):
        flash("Primero debes iniciar sesión.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/perfil/reportes.html",
        reportes=dataReportes(),
        lastAccess=lastAccessBD(session["id"]),
        dataLogin=dataLoginSesion(),
    )


@app.route("/crear-area", methods=["POST"])
def crearArea():
    if not _is_admin():
        flash("Solo un administrador puede crear áreas.", "error")
        return redirect(url_for("inicio"))

    area_name = request.form.get("nombre_area", "").strip()
    if not area_name:
        flash("El nombre del área es obligatorio.", "error")
        return redirect(url_for("lista_areas"))
    try:
        guardarArea(area_name, request.form.get("activo", "1") == "1")
        flash("El área fue creada correctamente.", "success")
    except IntegrityError:
        flash("Ya existe un área con ese nombre.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo crear el área: %s", error)
        flash("No se pudo crear el área.", "error")
    return redirect(url_for("lista_areas"))


@app.route("/actualizar-area", methods=["POST"])
def updateArea():
    if not _is_admin():
        flash("Solo un administrador puede actualizar áreas.", "error")
        return redirect(url_for("inicio"))

    area_name = request.form.get("nombre_area", "").strip()
    area_id = request.form.get("id_area", "")
    if not area_name or not area_id.isdigit():
        flash("Revisa los datos del área.", "error")
        return redirect(url_for("lista_areas"))
    try:
        if actualizarArea(
            area_id, area_name, request.form.get("activo", "1") == "1"
        ):
            flash("El área fue actualizada correctamente.", "success")
        else:
            flash("No se encontró el área.", "error")
    except IntegrityError:
        flash("Ya existe un área con ese nombre.", "error")
    except MySQLError as error:
        app.logger.error("No se pudo actualizar el área: %s", error)
        flash("No se pudo actualizar el área.", "error")
    return redirect(url_for("lista_areas"))


@app.route("/cambiar-estado-area/<int:id_area>", methods=["POST"])
def cambiarEstadoDeArea(id_area):
    if not _is_admin():
        flash("Solo un administrador puede cambiar el estado de un área.", "error")
        return redirect(url_for("inicio"))
    try:
        nuevo = cambiarEstadoArea(id_area)
        if nuevo is None:
            flash("No se encontró el área.", "error")
        else:
            flash(
                "El área fue activada." if nuevo else "El área fue desactivada.",
                "success",
            )
    except MySQLError as error:
        app.logger.error("No se pudo cambiar el estado del área: %s", error)
        flash("No se pudo cambiar el estado del área.", "error")
    return redirect(url_for("lista_areas"))


# --------------------------------------------------------------------
# Código temporal (lo genera el administrador)
# --------------------------------------------------------------------
@app.route("/generar-codigo", methods=["GET"])
def paginaGenerarCodigo():
    if not _is_admin():
        flash("Solo un administrador puede generar códigos.", "error")
        return redirect(url_for("inicio"))
    return render_template(
        "public/usuarios/generar_clave.html",
        usuarios_codigo=lista_usuarios_con_areaBD(),
        dataLogin=dataLoginSesion(),
    )


@app.route("/generar-codigo/<int:id_usuario>", methods=["POST"])
def generarCodigo(id_usuario):
    if not _is_admin():
        return jsonify(error="Solo un administrador puede generar códigos."), 403
    try:
        resultado = generarCodigoUsuario(id_usuario, session["id"])
    except MySQLError as error:
        app.logger.error("No se pudo generar el código: %s", error)
        return jsonify(error="No se pudo generar el código."), 500
    if not resultado:
        return (
            jsonify(
                error="El usuario no existe, está inactivo o su área "
                "está inactiva o sin asignar."
            ),
            400,
        )
    return jsonify(resultado)


@app.route("/estado-acceso", methods=["GET"])
def estadoDeAcceso():
    """Alimenta el foquito de la pantalla de login (verde/rojo)."""
    email = request.args.get("email", "").strip().lower()
    try:
        permitido = estadoAcceso(email)
    except MySQLError as error:
        app.logger.error("No se pudo consultar el estado de acceso: %s", error)
        permitido = False
    return jsonify(permitido=permitido)


# --------------------------------------------------------------------
# Páginas de cada área: el usuario SOLO ve la suya
# --------------------------------------------------------------------
@app.route("/mi-area", methods=["GET"])
def miArea():
    if not session.get("conectado"):
        flash("Primero debes iniciar sesión.", "error")
        return redirect(url_for("inicio"))
    if session.get("rol") == "admin":
        return redirect(url_for("lista_areas"))
    cuenta = areaDelUsuario(session["id"])
    if not cuenta or not cuenta["id_area"]:
        flash("Todavía no tienes un área asignada. Habla con el administrador.", "error")
        return render_template(
            "public/base_cpanel.html", dataLogin=dataLoginSesion()
        )
    return redirect(url_for("verArea", id_area=cuenta["id_area"]))


@app.route("/area/<int:id_area>", methods=["GET"])
def verArea(id_area):
    permitido, resultado = puedeEntrarAlArea(id_area)
    if not permitido:
        flash(resultado, "error")
        return redirect(url_for("inicio"))
    area = resultado
    slug = slugArea(area["nombre_area"])
    plantillas = {"monitoreo", "baterias", "servidores", "ventilacion"}
    plantilla = slug if slug in plantillas else "generica"
    restante = None  # el administrador no tiene límite de tiempo
    if session.get("rol") == "usuario":
        restante = max(0, session.get("acceso_hasta", 0) - int(time.time()))
    return render_template(
        f"public/areas/{plantilla}.html",
        area=area,
        datos=datosArea(slug),
        segundos_restantes=restante,
        dataLogin=dataLoginSesion(),
    )


@app.route("/area/<int:id_area>/datos", methods=["GET"])
def datosDelArea(id_area):
    permitido, resultado = puedeEntrarAlArea(id_area)
    if not permitido:
        return jsonify(error=resultado), 403
    return jsonify(datosArea(slugArea(resultado["nombre_area"])))
